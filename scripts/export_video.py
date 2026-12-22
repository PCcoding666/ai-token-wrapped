#!/usr/bin/env python3
"""Render an offline Token Wrapped MP4 from an aggregate and optional story."""

import argparse
import asyncio
import base64
import math
from pathlib import Path
import shutil
import sys
import tempfile
import time

import render_wrapped as renderer


VIEWPORT = {"width": 1440, "height": 810}
SAMPLE_RATE = 44100


async def open_film(browser, html, width):
    # Only the HTML rendered here can be opened. Nothing else may be fetched.
    page = await browser.new_page(
        viewport=VIEWPORT,
        device_scale_factor=width / VIEWPORT["width"],
        offline=True,
        service_workers="block",
    )
    url = html.as_uri()

    async def local_only(route):
        if route.request.url == url:
            await route.continue_()
        else:
            await route.abort()

    await page.route("**/*", local_only)
    await page.add_init_script("window.__FILM__ = true")
    await page.goto(url)
    await page.evaluate("document.fonts.ready")
    await page.evaluate("Promise.all([...document.images].map(img => img.decode()))")
    return page


async def audio(page, path, duration):
    encoded = await page.evaluate("window.wrappedFilm.audio()")
    pcm = base64.b64decode(encoded, validate=True)
    # Each stereo sample frame comprises two signed 16-bit little endian values.
    if len(pcm) % 4 or abs(len(pcm) // 4 - duration * SAMPLE_RATE) > 1:
        raise ValueError("The offline music duration does not match the timeline.")
    path.write_bytes(pcm)


def encoder(ffmpeg, args, video, pcm):
    command = [
        ffmpeg,
        "-hide_banner",
        "-loglevel",
        "error",
        "-nostdin",
        "-f",
        "image2pipe",
        "-framerate",
        str(args.fps),
        "-vcodec",
        "mjpeg",
        "-i",
        "pipe:0",
    ]
    if pcm:
        command += [
            "-f",
            "s16le",
            "-ar",
            str(SAMPLE_RATE),
            "-ac",
            "2",
            "-i",
            str(pcm),
            "-c:a",
            "aac",
            "-b:a",
            "192k",
        ]
    size = f"{args.width}:{args.width * 9 // 16}"
    command += [
        "-vf",
        f"scale={size}:in_range=full:out_range=tv:out_color_matrix=bt709,setsar=1",
        "-c:v",
        "libx264",
        "-crf",
        "17",
        "-preset",
        "veryfast",
        "-pix_fmt",
        "yuv420p",
        "-color_primaries",
        "bt709",
        "-color_trc",
        "bt709",
        "-colorspace",
        "bt709",
        "-movflags",
        "+faststart",
        str(video),
    ]
    return command


async def capture(page, seconds):
    await page.evaluate("t => window.wrappedFilm.seek(t)", seconds)
    return await page.screenshot(type="jpeg", quality=97, scale="device")


async def encode(pages, args, duration, command):
    """Render in parallel but feed FFmpeg one ordered stream, bounded to one frame per page."""
    count = math.ceil(duration * args.fps)
    jobs = min(len(pages), count)
    print(
        f"{duration:.2f}s · {args.fps} fps · {count} frames · {jobs} workers",
        flush=True,
    )
    proc = await asyncio.create_subprocess_exec(*command, stdin=asyncio.subprocess.PIPE)
    started = time.monotonic()
    queue = [asyncio.create_task(capture(pages[i], i / args.fps)) for i in range(jobs)]
    try:
        for i in range(count):
            index = i % jobs
            frame = await queue[index]
            if i + jobs < count:
                queue[index] = asyncio.create_task(
                    capture(pages[index], (i + jobs) / args.fps)
                )
            proc.stdin.write(frame)
            await proc.stdin.drain()
            if (i + 1) % max(1, count // 20) == 0 or i + 1 == count:
                elapsed = time.monotonic() - started
                print(f"{i + 1}/{count}  ({elapsed:.1f}s elapsed)", flush=True)
        proc.stdin.close()
        if await proc.wait() != 0:
            raise ValueError("FFmpeg could not encode the video.")
    finally:
        for task in queue:
            task.cancel()
        await asyncio.gather(*queue, return_exceptions=True)
        if proc.returncode is None:
            proc.kill()
            await proc.wait()


async def export(playwright, args, ffmpeg, root):
    data = renderer.report_data(
        args.audit, story=args.story, share=args.share, lang=args.lang
    )
    html = root / "film.html"
    renderer.save_report(html, renderer.render(data))
    video = root / "film.mp4"
    pcm = None if args.silent else root / "score.pcm"
    async with playwright() as runtime:
        browser = await runtime.chromium.launch(channel=args.channel)
        try:
            page = await open_film(browser, html, args.width)
            duration = await page.evaluate("window.wrappedFilm?.duration")
            if (
                type(duration) not in (int, float)
                or not math.isfinite(duration)
                or duration <= 0
            ):
                raise ValueError(
                    "No valid film timeline. Check the installed template."
                )
            if pcm:
                print("Rendering the score…", flush=True)
                await audio(page, pcm, duration)
            others = await asyncio.gather(
                *(open_film(browser, html, args.width) for _ in range(args.jobs - 1))
            )
            await encode(
                [page, *others], args, duration, encoder(ffmpeg, args, video, pcm)
            )
        finally:
            await browser.close()
    video.chmod(0o600)
    video.replace(args.out)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("audit", type=Path, help="token-audit/v1 aggregate JSON")
    renderer.add_language_option(parser)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--story", type=Path, help="reviewed private story JSON")
    mode.add_argument(
        "--share", action="store_true", help="use the reduced sharing edition"
    )
    parser.add_argument("--out", type=Path, required=True, help="destination .mp4")
    parser.add_argument("--channel", help="e.g. chrome for an installed Google Chrome")
    parser.add_argument("--width", type=int, choices=(1280, 1920), default=1920)
    parser.add_argument("--fps", type=int, default=24)
    parser.add_argument(
        "--jobs",
        type=int,
        choices=(1, 2, 3, 4),
        default=3,
        help="parallel pages, reduce to 1 on low-memory devices",
    )
    parser.add_argument("--silent", action="store_true", help="omit the music track")
    args = parser.parse_args()
    if args.out.suffix.lower() != ".mp4" or args.out.is_dir():
        parser.error("--out must be an MP4 file path")
    if any(args.out.resolve() == p.resolve() for p in (args.audit, args.story) if p):
        parser.error("Output must be separate from the input files")
    if not 1 <= args.fps <= 60:
        parser.error("--fps must be between 1 and 60")
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        parser.error("Install FFmpeg with libx264 and AAC to export MP4")
    try:
        from playwright.async_api import async_playwright, Error
    except ImportError:
        parser.error(
            f"Video export requires Playwright. Run {sys.executable} -m pip install playwright"
        )
    try:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        # Same filesystem as the destination for atomic replacement on success.
        with tempfile.TemporaryDirectory(dir=args.out.parent.resolve()) as temp:
            asyncio.run(export(async_playwright, args, ffmpeg, Path(temp)))
    except (Error, ValueError, OSError) as exc:
        parser.error(str(exc))
    print("Wrote MP4:", args.out)


if __name__ == "__main__":
    main()
