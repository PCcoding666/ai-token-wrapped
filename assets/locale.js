"use strict";

// Keep the report language independent of the browser's locale. A saved
// edition must still read the same way on another device.
const english = document.documentElement.lang === "en";
const tr = (en, zh) => (english ? en : zh);
const monthNames =
  "January February March April May June July August September October November December".split(" ");
const monthName = (i) => tr(monthNames[i], `${i + 1} 月`);
function shortDate(value) {
  const [_, month, day] = value.split("-");
  return tr(
    monthNames[+month - 1].slice(0, 3) + (day ? " " + Number(day) : ""),
    day ? month + "." + day : month + " 月",
  );
}
function fullDate(value) {
  return tr(shortDate(value) + ", " + value.slice(0, 4), value.replaceAll("-", "."));
}
const units = (n, word) => n + " " + word + (n === 1 ? "" : "s");
const labels = {
  cover: tr("Token Wrapped cover", "Token Wrapped 封面"),
  stats: tr("Usage", "用量明细"),
  poster: tr("Save poster", "保存海报"),
  listen: tr("Play with sound", "有声播放"),
  play: tr("Play", "播放"),
  replay: tr("Replay", "重新播放"),
  pause: tr("Pause", "暂停"),
  resume: tr("Resume", "继续播放"),
  previous: tr("Previous chapter", "上一章"),
  next: tr("Next chapter", "下一章"),
  volume: tr("Sound on", "声音开"),
  muted: tr("Sound off", "声音关"),
  soundHint: tr("Hear a melody based on your monthly usage", "用十二个月的用量谱成一段旋律"),
  seek: tr("Playback position", "播放进度"),
  chapters: tr("Chapters", "曲目"),
  close: tr("Close", "关闭"),
  artwork: tr(
    "A sunset over mountains shaped by monthly token usage",
    "由十二个月的 Token 用量生成的日落山景唱片封套",
  ),
  demo: tr("Fictional demo", "虚构样例"),
  observed: tr("Recorded usage", "可量化用量"),
  cache: tr("includes cache reads", "含缓存读取"),
  noData: tr("No usage recorded", "暂无可量化用量"),
  missing: tr("No records", "暂无记录"),
  future: tr("After cutoff", "未到统计期"),
  empty: tr(
    "No token counts were found for this period. Older logs may have expired, or the tool may only report credits.",
    "所选时段内还没有可量化的记录。日志可能已轮转，或工具只记录了额度。",
  ),
  memoryTitle: tr("Remember when", "记得那天吗"),
  lineup: tr("Your top tools", "年度搭档"),
  letters: tr("A note for you", "写给你"),
  side: tr("The B-side", "唱片背面"),
  paste: tr("Copy summary", "复制总结"),
  home: tr("Back to cover", "回到封面"),
  series: tr("Monthly usage", "月度记录"),
  details: tr("Usage breakdown", "用量明细"),
  method: tr(
    "Only recorded usage counts. Cache reporting varies by tool. These figures can’t tell you how much you paid or saved.",
    "仅统计能从日志还原的用量。缓存字段因工具而异，不能直接换算为账单或节省的费用。",
  ),
  gaps: tr(
    "Cloud sessions, other devices and missing or unsupported logs can leave gaps. A blank month means no count was available. Some tools use session start times. Hourly volume cannot tell you how long you worked.",
    "缺失的日志、未适配的格式、云端及其他设备的用量都可能造成遗漏。无记录的月份不代表用量为零。部分工具按会话开始时间归属，时段分布无法衡量工时。",
  ),
  artNote: tr(
    "Monthly usage shapes the mountain ridge and the notes you hear. Your peak month sets the palette.",
    "远山的轮廓取自月度用量，配色随峰值月份改变。打开声音可听到以每月用量决定音高的旋律。",
  ),
  memoryNote: tr(
    " Each memory shows usage across all tools for that day or month. The number covers more than the story beside it.",
    "文字来自整理后的回忆，旁边的数字是同期所有工具的汇总。",
  ),
  make: tr("Make yours", "生成我的"),
  copyPrompt: tr("Copy prompt", "复制指令"),
};
function localizeShell() {
  const el = (s) => document.querySelector(s);
  for (const [selector, key] of Object.entries({
    ".brand": "cover",
    "#audio": "soundHint",
    "#details": "stats",
    "#poster": "poster",
    "#sleeve": "artwork",
    "#toggle": "play",
    "#seek": "seek",
    "#tracks": "chapters",
    "#prev": "previous",
    "#next": "next",
    "#dismiss": "close",
  }))
    el(selector).setAttribute("aria-label", labels[key]);
  el("#audio").title = labels.soundHint;
  el("#details span").textContent = labels.stats;
  el("#poster span").textContent = labels.poster;
  el("#sound-text").textContent = labels.muted;
  const chapters = tr(
    ["Intro", "Memories", "Rhythm", "Tools", "Outro"],
    ["序曲", "记忆", "节奏", "搭档", "尾声"],
  );
  document.querySelectorAll(".scene").forEach((node, i) => (node.dataset.name = chapters[i]));
}
