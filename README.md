# AI Token Wrapped

English · [简体中文](README.zh-CN.md)

**What did you build with all those tokens?**

Ask your coding agent to turn your year into a record you can play. Your monthly token counts shape the mountains on the cover and the melody you hear. Your agent writes the stories behind the numbers.

[Play the demo](https://pccoding666.github.io/ai-token-wrapped/) · [Watch the trailer](https://github.com/PCcoding666/ai-token-wrapped/releases/latest/download/trailer.mp4) · [Download the skill](https://github.com/PCcoding666/ai-token-wrapped/releases/latest/download/ai-token-wrapped.zip)

[![A pocket full of stars, Mia’s year in AI on a vinyl record](docs/cover.png)](https://pccoding666.github.io/ai-token-wrapped/)

## Make yours

Paste this into **Codex, Claude Code, or another coding agent** on the computer where you use AI. It needs access to your local usage logs and Python 3.9+.

```text
Use https://github.com/PCcoding666/ai-token-wrapped to make my AI year in review.
Count this year’s tokens on this computer. Use only memories I’ve authorized.
Pick a few moments I’d recognize immediately.
Give my album a title and write me a short letter. Leave out anything uncertain.
Save two offline HTML files in English, one private and one for sharing
without my name or stories. Keep both on this computer.
```

Want a movie too? Add **“Export the version for sharing as a 1080p MP4 with music.”** [Watch the full sample film](https://github.com/PCcoding666/ai-token-wrapped/releases/latest/download/demo.mp4).

## A moment worth keeping

In the fictional demo, Mia builds a stargazing app for her dad. He puts two fingers on the sky and spreads them apart. Nothing happens. By morning, the app supports pinch to zoom.

[![A dated memory from Mia’s album alongside token usage for the same day](docs/memory.png)](https://pccoding666.github.io/ai-token-wrapped/)

Your agent can draw on memories you authorize or notes you give it. With no stories to draw on, you still get the cover, music and usage charts. The [demo](https://pccoding666.github.io/ai-token-wrapped/) uses fictional data and never reads your files.

## Before you post

| Edition | What people can see |
| --- | --- |
| **Private** | Your stories, letter, display name, device label, daily and hourly activity, and usage details when available. Keep this file to yourself. |
| **Share** | Exact totals, cache reads, cutoff date, monthly activity, tools and their shares. Personal text and daily and hourly details are removed. |
| **PNG poster** | Cover, total, cutoff date, top tool and its share. Preview it in the player before saving. |

An MP4 includes the content of the edition you export. Check the numbers before posting. The scripts count and render locally without calling an AI service. Your agent’s own settings determine how it processes the context it uses to write your stories.

<details>
<summary><strong>Supported tools and what the numbers mean</strong></summary>

The scanner understands local records from Codex, Claude Code, Qoder, Pi, Antigravity, WorkBuddy, CodeBuddy, Hermes, OpenCode and Grok. Coverage depends on client versions and retained logs. Other devices, cloud-only sessions, Cursor, OpenClaw and imported proxy records are excluded by default.

Totals include recorded cache reads. Credits stay separate. A blank month means no measurable records were found. The number next to a memory covers all tools for that day or month. It cannot tell you how much a particular project used. [How counting and deduplication work](references/audit-method.md).

</details>

<details>
<summary><strong>Run it yourself with Python</strong></summary>

From the repository root on macOS or Linux, try the sample without reading any personal logs. HTML generation uses only the Python standard library.

```sh
python3 scripts/render_wrapped.py examples/demo.audit.json \
  --story examples/demo.en.story.json --lang en --out demo.html
```

For your own data, create a private folder outside the repository. The default period runs from January 1 through today in your local time zone. Use `--year 2025` for a past year or set `--through` and `--timezone`.

```sh
OUT="$(mktemp -d "$HOME/Token-Wrapped-XXXXXXXX")"
python3 scripts/audit.py --out "$OUT/audit.json"
python3 scripts/render_wrapped.py "$OUT/audit.json" --lang en --out "$OUT/Year.html"
python3 scripts/render_wrapped.py "$OUT/audit.json" --lang en --share --out "$OUT/Share.html"
echo "$OUT"
```

To add memories, have your agent write `story.json` using the [story guide](references/story.md). Add `--story "$OUT/story.json"` to the private render command. Write the story in your preferred language. The interface defaults to English. Use `--lang zh` for Simplified Chinese.

Open the HTML in a browser. Playback starts muted unless you have reduced motion enabled. Turn on sound, drag the timeline, or pick a chart to pause and explore.

</details>

<details>
<summary><strong>Export a video locally</strong></summary>

Video export needs Python Playwright, Chromium or Google Chrome, and FFmpeg with libx264 and AAC. With FFmpeg on your path, run the following in your Python environment.

```sh
python3 -m pip install playwright
python3 -m playwright install chromium
python3 scripts/export_video.py examples/demo.audit.json \
  --story examples/demo.en.story.json --lang en --out demo.mp4
```

If you already have Google Chrome, skip the Chromium download and add `--channel chrome` to the export command. To export your version for sharing, use the folder created above.

```sh
python3 scripts/export_video.py "$OUT/audit.json" --lang en --share --out "$OUT/Share.mp4"
```

For a private film, replace `--share` with `--story "$OUT/story.json"`. The default is 1080p at 24 fps with stereo music. Use `--width 1280` for 720p, `--silent` to omit music, or `--jobs 1` to reduce memory use.

</details>

<details>
<summary><strong>Refresh the public demo and run tests</strong></summary>

Publish only fictional examples in `docs/`. Keep personal logs, reports, screenshots and videos outside the repository.

```sh
python3 scripts/render_wrapped.py examples/demo.audit.json \
  --story examples/demo.en.story.json --lang en --web-demo --out docs/index.html
python3 scripts/render_wrapped.py examples/demo.audit.json \
  --story examples/demo.story.json --lang zh --web-demo --out docs/zh.html
python3 -m unittest discover -s tests
```

The optional `python3 tests/browser_smoke.py` checks playback using Playwright and Chromium. Set `BROWSER_CHANNEL=chrome` to use Google Chrome.

</details>

## License

[MIT](LICENSE) · © 2026 PCcoding666
