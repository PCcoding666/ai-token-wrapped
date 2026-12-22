# AI Token Wrapped

[English](README.md) · 简体中文

**今年花了这么多 Token，你和 AI 一起做成了什么？**

给你的编程助手发一段话，让它把这一年做成一张能听的唱片。每月的用量决定封面上远山的起伏，也谱成一段旋律。至于山峰背后发生了什么，就让它从你们共同的记忆里找。

[播放中文演示](https://pccoding666.github.io/ai-token-wrapped/zh.html) · [看英文预告片](https://github.com/PCcoding666/ai-token-wrapped/releases/latest/download/trailer.mp4) · [下载技能包](https://github.com/PCcoding666/ai-token-wrapped/releases/latest/download/ai-token-wrapped.zip)

[![阿澈的年度唱片《把星空装进口袋》](docs/cover-zh.png)](https://pccoding666.github.io/ai-token-wrapped/zh.html)

## 做一张自己的唱片

在你平时使用 AI 的电脑上，把下面这段话发给 **Codex、Claude Code 或其他编程助手**。助手需要有权读取本机用量记录，并且能运行 Python 3.9 或更高版本。

```text
请用 https://github.com/PCcoding666/ai-token-wrapped 帮我做一张中文年度 AI 唱片。
统计今年这台电脑上的 Token 用量，从你已有权使用的相关记忆里，
挑几件只有我才认得出来的小事。给唱片起个名字，最后给我写一封短笺。
没有把握的事就留白。把离线 HTML 私人版和精简分享版分开保存在本机，不要上传。
```

想发视频？再加一句 **「把精简分享版也导出为带音乐的 1080p MP4。」** [观看完整英文样片](https://github.com/PCcoding666/ai-token-wrapped/releases/latest/download/demo.mp4)。

## 你还记得那天吗？

在虚构的演示故事里，阿澈给爸爸做了一个观星应用。爸爸第一次试用时，一直用两根手指捏屏幕。那天晚上，角落里的两个小加减号消失了。

[![唱片的记忆章节，旁边标有当天所有工具的用量](docs/memory-zh.png)](https://pccoding666.github.io/ai-token-wrapped/zh.html)

你可以让助手参考已授权的记忆，也可以自己补充几件小事。没有素材时，仍会生成封面、配乐和用量图表。[在线演示](https://pccoding666.github.io/ai-token-wrapped/zh.html)使用虚构数据，不会读取你的文件。

## 分享前先看一眼

| 版本 | 别人能看到什么 |
| --- | --- |
| **私人版** | 可能包含署名、故事、信、设备名称、每日和分时活动及用量明细。建议只留给自己。 |
| **精简分享版** | 保留精确总量、缓存读取量、截止日期、月度用量、工具和占比。已移除私人文字、逐日和分时数据。 |
| **PNG 海报** | 封面、总量、截止日期、用量最高的工具和占比。保存前可在播放器中预览。 |

MP4 会呈现所选版本的内容。发布前请确认你愿意公开这些数字。统计和渲染脚本在本机运行，不调用模型服务。编程助手写故事时如何处理上下文，取决于你使用的客户端和模型设置。

<details>
<summary><strong>支持哪些工具，数字怎么算？</strong></summary>

支持读取 Codex、Claude Code、Qoder、Pi、Antigravity、WorkBuddy、CodeBuddy、Hermes、OpenCode 和 Grok 的本地记录。能统计到多少，取决于客户端版本和日志保留情况。默认不计入其他设备、仅在云端保留的会话、Cursor、OpenClaw 和代理导入记录。

总量含日志中可识别的缓存读取，额度单独列出。月份空白代表缺少可量化记录。回忆旁的数字涵盖当天或当月的全部工具，无法单独归到某个项目。[查看统计口径与去重规则](references/audit-method.md)。

</details>

<details>
<summary><strong>自己用 Python 生成 HTML</strong></summary>

在 macOS 或 Linux 上，从仓库根目录运行以下命令。用虚构样例试跑只需 Python 标准库，不读取个人日志。

```sh
python3 scripts/render_wrapped.py examples/demo.audit.json \
  --story examples/demo.story.json --lang zh --out demo.html
```

处理真实数据时，在仓库外新建一个私人目录。默认按本地时区统计今年 1 月 1 日至今天。往年可加 `--year 2025`，也可以用 `--through` 和 `--timezone` 指定截止日期和时区。

```sh
OUT="$(mktemp -d "$HOME/Token-Wrapped-XXXXXXXX")"
python3 scripts/audit.py --out "$OUT/audit.json"
python3 scripts/render_wrapped.py "$OUT/audit.json" --lang zh --out "$OUT/Year.html"
python3 scripts/render_wrapped.py "$OUT/audit.json" --lang zh --share --out "$OUT/Share.html"
echo "$OUT"
```

想加回忆，让助手按[写作指南](references/story.md)准备中文 `story.json`，然后给私人版渲染命令加上 `--story "$OUT/story.json"`。界面默认英文，`--lang zh` 切换为简体中文。故事原文会保留你写作时的语言。

用浏览器打开 HTML，默认静音自动播放。可以开启音乐、拖动时间轴，或点击图表暂停查看。系统启用「减少动态效果」时，点播放才开始。

</details>

<details>
<summary><strong>在本机导出视频</strong></summary>

导出视频还需要 Python Playwright、Chromium 或 Google Chrome，以及带 libx264 和 AAC 的 FFmpeg。确认终端可以运行 FFmpeg 后，在你的 Python 环境中执行以下命令。

```sh
python3 -m pip install playwright
python3 -m playwright install chromium
python3 scripts/export_video.py examples/demo.audit.json \
  --story examples/demo.story.json --lang zh --out demo.mp4
```

如果已经安装 Google Chrome，可以跳过下载 Chromium，给导出命令加上 `--channel chrome`。要导出自己的精简分享版，请使用上面创建的目录。

```sh
python3 scripts/export_video.py "$OUT/audit.json" --lang zh --share --out "$OUT/Share.mp4"
```

导出私人短片时，把 `--share` 换成 `--story "$OUT/story.json"`。默认 1080p、每秒 24 帧、立体声配乐。用 `--width 1280` 输出 720p，`--silent` 去掉配乐，`--jobs 1` 降低内存占用。

</details>

<details>
<summary><strong>更新公开演示和运行测试</strong></summary>

`docs/` 下只放虚构样例。请把自己的日志、报告、截图和视频保存在仓库外。

```sh
python3 scripts/render_wrapped.py examples/demo.audit.json \
  --story examples/demo.en.story.json --lang en --web-demo --out docs/index.html
python3 scripts/render_wrapped.py examples/demo.audit.json \
  --story examples/demo.story.json --lang zh --web-demo --out docs/zh.html
python3 -m unittest discover -s tests
```

可选的 `python3 tests/browser_smoke.py` 使用 Playwright 和 Chromium 检查播放效果。设置 `BROWSER_CHANNEL=chrome` 可改用 Google Chrome。

</details>

## 许可证

[MIT](LICENSE) · © 2026 PCcoding666
