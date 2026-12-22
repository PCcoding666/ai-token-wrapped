# AI Token Wrapped

**让你的 AI 把这一年，做成一张可以听的唱片。**

年初，你想知道阳台上最亮的那颗星叫什么。到了冬天，爸爸已经会用你写的小程序，自己找木星了。

这是演示里的一年。你的那张唱片，会从你和 AI 共同记得的一件小事开始。

[在线体验](https://pccoding666.github.io/ai-token-wrapped/) · [下载演示 MP4](https://github.com/PCcoding666/ai-token-wrapped/releases/latest/download/demo.mp4) · [下载 Skill ZIP](https://github.com/PCcoding666/ai-token-wrapped/releases/latest/download/ai-token-wrapped.zip) · [查看统计口径](references/audit-method.md)

[![年度唱片封面，阿澈的《把星空装进口袋》](docs/cover.png)](https://pccoding666.github.io/ai-token-wrapped/)

## 复制这段话，发给你的 Agent

```text
请使用 https://github.com/PCcoding666/ai-token-wrapped 里的 Skill，
根据今年这台电脑上的 AI 用量，做一份可以离线打开的中文年度唱片。
你可以参考已经有权使用的相关记忆，挑几件只有我才认得出来的小事，
给这一年起个名字，最后写一封短笺。没有证据的事就留白。
请把私人 HTML 和精简分享版分开保存到本机，不要上传。
```

适合能读本机文件、运行 Python 3.9+ 的 Agent。也可以把 [ZIP](https://github.com/PCcoding666/ai-token-wrapped/releases/latest/download/ai-token-wrapped.zip) 直接交给它，解压后从 [SKILL.md](SKILL.md) 开始。聊天窗口如果无法访问电脑，就无法直接统计这台电脑的用量。

只想看效果？打开[在线演示](https://pccoding666.github.io/ai-token-wrapped/)，点「有声播放」。演示里的用量、人物和故事都是虚构的，网页不会扫描你的设备。

## 两种看法

**交互 HTML** 会静音自动播放，按每段回忆的字数安排阅读时间。你可以用底部的播放键暂停、拖动进度条、用左右键切章。点图表会暂停，打开用量明细或切到后台时也会暂时停下。系统启用「减少动态效果」时，点播放才开始。

**MP4 短片** 没有按钮或菜单。唱片从封套滑出，回忆一段段展开，最后是一封带配乐的信。想要视频，只需给上面的提示再加一句「再把私人版导出为带音乐的 1080p MP4」。

## 为什么每张唱片都不同

- **封面与旋律**　远山的起伏取自十二个月的用量，峰值月份影响配色。打开声音，每个月会变成一小节音乐。
- **记忆与来信**　Agent 从你授权的记忆里找细节，写下你改过的主意，或者终于做成的小事。没有材料时，页面只讲数据。
- **节奏与搭档**　点月份查看每一天，切换到时段分布，或点唱片旁的工具名查看精确用量。用左右方向键或手机左右滑动切换章节。

![记忆章节，选中一段故事可看到同期所有工具的汇总](docs/memory.png)

回忆页的数字涵盖当天或当月的**全部工具**，无法单独归到故事里的项目。时段分布也无法推断你的工作时长。

## 哪些东西可以分享

| 文件 | 包含内容 |
| --- | --- |
| 私人 HTML | 署名、回忆、信、逐日和分时数据、设备标签、用量明细，以及可选的估算或对比 |
| 精简 HTML | 总量、缓存、截止日期、月份、工具和占比。自定义工具名合并为「其他工具」 |
| MP4 短片 | 默认含所选版本的故事和数据。希望省去回忆时，单独导出精简版 |
| PNG 海报 | 唱片封面、总量、截止日期、用量最高的工具和占比。保存前可以预览 |

私人 HTML 的文字可以直接从文件里读到。分享前看一眼海报或精简版，确认你愿意公开这些数字。生成脚本使用 Python 标准库，在本机读日志、汇总、渲染。它不会向模型发送请求。负责写回忆的 Agent 如何处理上下文，取决于你选择的客户端和模型。

## 想自己跑一次

解压后进入 `ai-token-wrapped` 目录。下面的命令适用于 macOS 和 Linux。先用样例生成 HTML，无需读取个人日志。

```sh
python3 scripts/render_wrapped.py examples/demo.audit.json \
  --story examples/demo.story.json --out demo.html
```

统计本机今年的记录，默认按系统本地时间截至今天。往年可加 `--year 2025`，也可以指定 `--through` 和 `--timezone`。

```sh
OUT="$(mktemp -d "$HOME/Token-Wrapped-XXXXXXXX")"
python3 scripts/audit.py --out "$OUT/audit.json"
python3 scripts/render_wrapped.py "$OUT/audit.json" --out "$OUT/Year.html"
python3 scripts/render_wrapped.py "$OUT/audit.json" --share --out "$OUT/Share.html"
echo "$OUT"
```

想加故事，让 Agent 按[写作指南](references/story.md)准备 `story.json`，再给私人版渲染命令加上 `--story "$OUT/story.json"`。个人文件请放到仓库之外。

### 可选的本地视频导出

视频需要 Python Playwright、Chromium 或本机 Chrome，以及带 libx264 和 AAC 的 FFmpeg。生成 HTML 不需要这些依赖。先在当前 Python 环境中准备 Playwright，再选一种浏览器。

```sh
python3 -m pip install playwright
python3 -m playwright install chromium
python3 scripts/export_video.py examples/demo.audit.json \
  --story examples/demo.story.json --out demo.mp4
```

已经安装 Chrome 时，可以跳过下载 Chromium，给导出命令加上 `--channel chrome`。导出上面的私人版或精简版时，使用同一份汇总文件。

```sh
python3 scripts/export_video.py "$OUT/audit.json" \
  --story "$OUT/story.json" --out "$OUT/Year.mp4"
python3 scripts/export_video.py "$OUT/audit.json" \
  --share --out "$OUT/Share.mp4"
```

默认 1920 × 1080、24 fps、立体声配乐。可以用 `--width 1280` 输出 720p，用 `--silent` 去掉配乐，或用 `--jobs 1` 降低同时运行的浏览器页面数量。未准备回忆时可省略 `--story`。

## 数据从哪里来

目前有 Codex、Claude Code、Qoder、Pi、Antigravity、WorkBuddy、CodeBuddy、Hermes、OpenCode 和 Grok 的本地解析器。客户端版本和日志保留情况会影响结果。Cursor、OpenClaw、代理导入记录和其他设备默认不计入。

总量含可识别的缓存读取。只有 credits 的记录会另列。月份空白代表缺少可量化记录。完整的路径、去重规则、时区、缓存和设备对比见[统计口径](references/audit-method.md)。

## 开发与验证

```sh
python3 -m unittest discover -s tests
python3 scripts/render_wrapped.py examples/demo.audit.json \
  --story examples/demo.story.json --out docs/index.html
```

可选的 `python3 tests/browser_smoke.py` 需要 Python Playwright 和 Chromium。已安装 Chrome 时可设置 `BROWSER_CHANNEL=chrome`。测试只使用合成数据。提交前确认 `docs/` 下仍是虚构样例，勿提交自己的 HTML、JSON、海报或截图。
