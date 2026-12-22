"""Optional Playwright smoke test. Only opens the offline synthetic demo."""

import os
from pathlib import Path
import struct
import tempfile
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]


def smoke(browser, width, height):
    page = browser.new_page(
        viewport={"width": width, "height": height},
        reduced_motion="reduce",
        offline=True,
    )
    page.set_default_timeout(5000)
    errors = []
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    page.on(
        "request",
        lambda req: errors.append(req.url) if req.url.startswith("http") else None,
    )
    page.goto((ROOT / "docs/index.html").as_uri())

    def check_scene(selector):
        expect(page.locator(selector)).to_be_visible()
        assert page.evaluate(
            "document.documentElement.scrollWidth <= window.innerWidth"
        )
        assert not errors, errors

    check_scene("#intro")
    expect(page.locator(".volume")).to_contain_text("618,704,700")
    page.locator("#audio").click()
    expect(page.locator("#audio")).to_have_attribute("aria-pressed", "true")
    page.locator("#audio").click()
    expect(page.locator("#audio")).to_have_attribute("aria-pressed", "false")
    page.locator("#intro .primary").click()
    check_scene("#memories")
    page.locator("#turn").click()
    expect(page.locator(".memory h3")).to_have_text("爸爸没找到放大键")
    page.locator("[data-memory='3']").click()
    expect(page.locator(".memory h3")).to_have_text("一条六秒的语音")
    page.keyboard.press("ArrowRight")
    check_scene("#rhythm")
    page.locator("#bars button").nth(7).click()
    expect(page.locator(".chart-info")).to_contain_text("112,739,975")
    page.locator(".strip button").nth(16).click()
    expect(page.locator("#dayline small")).to_contain_text("9,696,650")
    page.locator("[data-kind=hours]").click()
    expect(page.locator("#bars button")).to_have_count(24)
    page.locator("#tracks button").nth(3).click()
    check_scene("#tools")
    page.locator(".ranks button").nth(1).click()
    expect(page.locator("#tool-stat")).to_contain_text("Claude Code")
    page.locator("#details").click()
    expect(page.locator("#sheet")).to_contain_text("虚构样例")
    page.keyboard.press("Escape")
    page.locator("#tracks button").last.click()
    check_scene("#end")
    page.locator("[data-poster]").click()
    with page.expect_download() as info:
        page.locator("a[download]").click()
    with tempfile.TemporaryDirectory() as tmp:
        dest = Path(tmp) / "poster.png"
        info.value.save_as(dest)
        png = dest.read_bytes()
        assert png.startswith(b"\x89PNG")
        assert struct.unpack(">II", png[16:24]) == (1080, 1440)
    page.locator("#dismiss").click()
    page.locator("#end [data-go]").click()
    check_scene("#intro")
    page.close()
    print(f"PASS {width} × {height}")


if __name__ == "__main__":
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel=os.getenv("BROWSER_CHANNEL"))
        for viewport in ((1440, 900), (390, 844), (320, 640)):
            smoke(browser, *viewport)
        browser.close()
