"""Optional Playwright smoke test. Only opens the two synthetic demos offline."""

import os
from pathlib import Path
import struct
import tempfile
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
REPO = "https://github.com/PCcoding666/ai-token-wrapped"
DEMOS = {
    "en": {
        "file": "index.html",
        "play": "Play",
        "pause": "Pause",
        "replay": "Replay",
        "demo": "Fictional demo",
        "make": "Make yours",
        "copy": "Copy prompt",
        "copied": "Copied ✓",
        "language": "English",
        "switch": "中文",
        "memories": [
            "One white dot",
            "Dad tried to pinch",
            "No signal on the mountain",
            "A six-second voice note",
        ],
    },
    "zh-CN": {
        "file": "zh.html",
        "play": "播放",
        "pause": "暂停",
        "replay": "重新播放",
        "demo": "虚构样例",
        "make": "生成我的",
        "copy": "复制指令",
        "copied": "已复制 ✓",
        "language": "中文",
        "switch": "EN",
        "memories": [
            "窗框里的那颗星",
            "爸爸没找到放大键",
            "山上没有信号",
            "一条六秒的语音",
        ],
    },
}


def open_demo(page, lang):
    errors = []
    page.set_default_timeout(5000)
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    page.on(
        "request",
        lambda req: errors.append(req.url) if req.url.startswith("http") else None,
    )
    # Verify the copy action without touching the host clipboard.
    page.add_init_script("""Object.defineProperty(navigator, "clipboard", {
      value: {writeText: async text => {window.testClipboard = text;}}
    });""")
    page.goto((ROOT / "docs" / DEMOS[lang]["file"]).as_uri())
    expect(page.locator("html")).to_have_attribute("lang", lang)
    return errors


def check_public_actions(page, lang):
    ui = DEMOS[lang]
    expect(page.locator("#make")).to_have_text(ui["make"])
    page.locator("#make").click()
    expect(page.locator("#prompt")).to_be_visible()
    prompt = page.locator("#prompt").input_value()
    assert REPO in prompt and ui["language"] in prompt
    expect(page.locator(".make-actions a")).to_have_attribute("href", REPO)
    expect(page.locator("#copy-prompt")).to_have_text(ui["copy"])
    page.locator("#copy-prompt").click()
    expect(page.locator("#copy-prompt")).to_have_text(ui["copied"])
    assert page.evaluate("window.testClipboard") == prompt
    page.keyboard.press("Escape")
    expect(page.locator("#sheet")).not_to_be_visible()
    other = "zh-CN" if lang == "en" else "en"
    switch = page.locator(".lang-switch")
    expect(switch).to_have_text(ui["switch"])
    switch.click()
    expect(page).to_have_url((ROOT / "docs" / DEMOS[other]["file"]).as_uri())
    expect(page.locator("html")).to_have_attribute("lang", other)
    expect(page.locator("#make")).to_have_text(DEMOS[other]["make"])
    expect(page.locator("#intro")).to_contain_text(DEMOS[other]["demo"])


def smoke(browser, lang, width, height):
    ui = DEMOS[lang]
    page = browser.new_page(
        viewport={"width": width, "height": height},
        reduced_motion="reduce",
        offline=True,
    )
    errors = open_demo(page, lang)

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
    # Reduced motion holds the first frame until explicit playback.
    expect(page.locator("#toggle")).to_have_attribute("aria-label", ui["play"])
    page.locator("#intro .primary").click()
    expect(page.locator("#toggle")).to_have_attribute("aria-label", ui["pause"])
    expect(page.locator("#audio")).to_have_attribute("aria-pressed", "true")
    page.locator("#intro .primary").click()
    check_scene("#memories")
    page.locator("#turn").click()
    expect(page.locator(".memory h3")).to_have_text(ui["memories"][1])
    for index in (2, 3):
        page.locator(f"[data-memory='{index}']").click()
        expect(page.locator(".memory h3")).to_have_text(ui["memories"][index])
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
    expect(page.locator("#toggle")).to_have_attribute("aria-label", ui["play"])
    page.locator("#details").click()
    expect(page.locator("#sheet")).to_contain_text(ui["demo"])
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
    check_public_actions(page, lang)
    assert not errors, errors
    page.close()
    print(f"PASS {lang} {width} × {height}, copy prompt and switch language")


def playback(browser, lang):
    ui = DEMOS[lang]
    page = browser.new_page(offline=True, reduced_motion="no-preference")
    errors = open_demo(page, lang)
    expect(page.locator("#toggle")).to_have_attribute("aria-label", ui["pause"])
    expect(page.locator("#audio")).to_have_attribute("aria-pressed", "false")
    expect(page.locator("#elapsed")).not_to_have_text("0:00")
    page.locator("#details").click()
    t = page.locator("#seek").input_value()
    page.wait_for_timeout(200)
    assert page.locator("#seek").input_value() == t
    page.keyboard.press("Escape")
    expect(page.locator("#toggle")).to_have_attribute("aria-label", ui["pause"])
    page.locator("#toggle").click()
    slider = page.locator("#seek")
    box = slider.bounding_box()
    y = box["y"] + box["height"] / 2
    page.mouse.move(box["x"] + 2, y)
    page.mouse.down()
    page.mouse.move(box["x"] + box["width"] * 0.32, y, steps=8)
    page.mouse.up()
    assert (
        abs(float(slider.input_value()) / float(slider.get_attribute("max")) - 0.32)
        < 0.04
    )
    expect(page.locator("#memories")).to_be_visible()
    assert page.locator(".memory p").evaluate("el=>getComputedStyle(el).opacity") == "1"
    page.locator("#toggle").click()
    page.wait_for_timeout(200)
    # Seek to the tail of a memory and let the real clock advance it.
    page.evaluate(
        "() => {const s=document.getElementById('seek'); s.value=order.cues[2].start-.55;s.dispatchEvent(new Event('input'))}"
    )
    expect(page.locator(".memory h3")).to_have_text(ui["memories"][0])
    expect(page.locator(".memory h3")).to_have_text(ui["memories"][1])
    page.evaluate(
        "() => {const s=document.getElementById('seek'); s.value=Number(s.max)-.3;s.dispatchEvent(new Event('input'))}"
    )
    expect(page.locator("#toggle")).to_have_attribute("aria-label", ui["replay"])
    page.locator("#toggle").click()
    expect(page.locator("#intro")).to_be_visible()
    assert not errors, errors
    page.close()
    print(f"PASS {lang} automatic playback, pause, scrub, resume and replay")


if __name__ == "__main__":
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel=os.getenv("BROWSER_CHANNEL"))
        for lang in DEMOS:
            for viewport in ((1440, 900), (390, 844), (320, 640)):
                smoke(browser, lang, *viewport)
            playback(browser, lang)
        browser.close()
