"use strict";

// Only public demos link to the repository or another language.
function setupDemo() {
  if (!D.webDemo || !D.demo || window.__FILM__) return;
  document.body.classList.add("web-demo");
  const repo = "https://github.com/PCcoding666/ai-token-wrapped";
  const prompt = tr(
    `Use the skill at ${repo} to turn this year’s AI usage on this computer into a playable offline HTML record in English. Use only memories I’ve authorized. Include a few moments I’ll recognize and a short letter. If memories are missing, use the numbers alone. Save a separate share edition. Keep the files local.`,
    `请使用 ${repo} 里的 Skill，按今年这台电脑的 AI 用量做一张可以离线播放的中文年度唱片。只参考我授权的记忆，挑几件我能认出来的小事，最后写一封短笺。没有回忆就只讲数据。另存一份精简分享版，文件只留在本机。`,
  );
  const actions = $(".actions");
  actions.insertAdjacentHTML(
    "beforeend",
    `<a class="lang-switch" lang="${tr("zh-CN", "en")}" href="${tr("zh.html", "index.html")}">${tr("中文", "EN")}</a>
    <button class="make" id="make">${labels.make} <svg aria-hidden="true"><use href="#arrow"/></svg></button>`,
  );
  $("#make").onclick = () => {
    showSheet(
      tr("Make your record", "生成你的年度唱片"),
      `
      <p>${tr("Paste this into a coding agent like Claude Code or Codex on the computer you used this year.", "在你平时用 AI 的电脑上，把下面这段话发给 Codex、Claude Code 等本机 Agent。")}</p>
      <textarea id="prompt" spellcheck="false" readonly aria-label="${labels.copyPrompt}">${esc(prompt)}</textarea>
      <div class="make-actions"><button id="copy-prompt" class="primary">${labels.copyPrompt}</button>
      <a href="${repo}" target="_blank" rel="noopener noreferrer">GitHub ↗</a></div>
      <p>${tr("This demo uses made-up data. It never reads your files. Your agent needs local file access and Python 3.9 or later.", "本演示只使用虚构数据，不会读取你的文件。生成自己的唱片需要 Agent 可以访问本地文件，并能运行 Python 3.9 或更高版本。")}</p>`,
    );
    $("#copy-prompt").onclick = async () => {
      try {
        await navigator.clipboard.writeText(prompt);
        $("#copy-prompt").textContent = tr("Copied ✓", "已复制 ✓");
      } catch {
        $("#prompt").focus();
        $("#prompt").select();
        $("#copy-prompt").textContent = tr("Select and copy", "请手动复制");
      }
    };
  };
}
