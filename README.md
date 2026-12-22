# AI Token Wrapped

**让你的 AI 把这一年，做成一张可以听的唱片。**

年初，你想知道阳台上最亮的那颗星叫什么。到了冬天，爸爸已经会用你写的小程序，自己找木星了。

这是演示里的一年。你的那张唱片，会从你和 AI 共同记得的一件小事开始。

[试听虚构样例](https://pccoding666.github.io/ai-token-wrapped/) · [下载 Skill ZIP](https://github.com/PCcoding666/ai-token-wrapped/releases/latest/download/ai-token-wrapped.zip) · [查看统计口径](references/audit-method.md)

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

只想看效果？浏览器打开[演示](https://pccoding666.github.io/ai-token-wrapped/)，点击右上角的声波图标。演示里的用量、人物和故事都是虚构的，网页不会扫描你的设备。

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
