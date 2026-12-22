"use strict";
const $ = (s) => document.querySelector(s);
const D = JSON.parse($("#aggregate-data").textContent);
const S = D.story,
  memories = S.memories || [];
const esc = (x) =>
  String(x ?? "").replace(
    /[&<>"']/g,
    (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c],
  );
const fmt = (n) => n.toLocaleString("en-US");
const compact = (n) =>
  n >= 1e8 ? (n / 1e8).toFixed(2) + " 亿" : n >= 1e4 ? (n / 1e4).toFixed(2) + " 万" : fmt(n);
const pct = (n) =>
  !D.total ? "—" : n > 0 && n / D.total < 0.0001 ? "<0.01%" : ((n / D.total) * 100).toFixed(2) + "%";
const pad = (n) => String(n).padStart(2, "0");
const icon = (name) => `<svg aria-hidden="true"><use href="#${name}"/></svg>`;
const kicker = (title) => `<div class="eyebrow">${icon("spark")} ${esc(title)}</div>`;
const action = (label, attrs, shape = "arrow") =>
  `<button class="primary" ${attrs}>${icon(shape)} ${label}</button>`;
const days = Object.entries(D.days || {});
const peakDay = days.reduce((a, b) => (!a || a[1] < b[1] ? b : a), null);
const peakMonth = D.months.indexOf(Math.max(...D.months));
const peakHour = D.hours?.indexOf(Math.max(...D.hours));
const topTool = D.tools[0],
  known = D.months.filter((n) => n > 0).length;
const year = D.year;
const source = D.demo ? "虚构样例" : "可量化用量";
const dateLabel = (d) => `${+d.slice(5, 7)} 月` + (d.length === 10 ? ` ${+d.slice(8)} 日` : "");
const until = `截至 ${D.through.replaceAll("-", ".")}`;
const title =
  S.title || (D.title !== "AI Token Wrapped" ? D.title : D.total ? "这一年，\n我与 AI" : "还未落针");
const name = S.name ? S.name + " 的" : D.share ? "我的" : "你的";
const album = $("#sleeve");
document.title = `${year} · ${title.replace(/\s+/g, " ")} — Token Wrapped`;
pressSleeve(album, D);
const artURL = album.toDataURL("image/jpeg", 0.95);

function observation() {
  if (!D.total) return "所选时段内还没有可量化的记录。日志可能已轮转，或工具只记录了额度。";
  const length = days.length ? `${days.length} 天` : `${known} 个月`;
  return `在有记录的 ${length}里，${topTool.name} 的用量占了 ${pct(topTool.tokens)}。${peakMonth + 1} 月留下的 tokens 最多，合计 ${compact(D.months[peakMonth])}。`;
}

function cover() {
  const headingSize = title.length > 21 ? "long" : title.length > 12 ? "medium" : "";
  $("#opening").innerHTML =
    kicker(`${name} ${year} 年度 AI 唱片`) +
    `<h1 class="${headingSize}">${esc(title)}<i class="period"></i></h1>
     <p class="intro-text">${esc(S.intro || observation())}</p>
     <div class="volume">${D.total ? `<strong>${fmt(D.total)}</strong> <span>tokens</span>` : "暂无可量化用量"}</div>
     <div class="start">${action("播放唱片", 'id="start"', "play")}
       <small>${until}<br><span>${source}</span> · 含缓存读取</small>
     </div>`;
}

const views = {};
function buildMemories() {
  const section = $("#memories");
  if (!memories.length) {
    section.remove();
    return;
  }
  section.innerHTML = `<div class="index">${kicker("LINER NOTES")}
    <h2>记得那天吗<span class="red">？</span></h2>
    <div class="memory-list">${memories
      .map(
        (m, i) => `
      <button data-memory="${i}"><time>${m.date.length === 7 ? m.date.slice(5) + " 月" : m.date.slice(5).replace("-", ".")}</time>
      <span>${esc(m.title)}</span>${icon("play")}</button>`,
      )
      .join("")}</div></div>
    <article class="memory" aria-live="polite"></article>`;
  const buttons = [...section.querySelectorAll("[data-memory]")];
  function select(i) {
    const m = memories[i],
      daily = m.date.length === 10;
    const n = daily ? D.days?.[m.date] : D.months[+m.date.slice(5) - 1];
    buttons.forEach((b, j) => b.setAttribute("aria-pressed", j === i));
    const art = $(".memory");
    art.dataset.tint = i % 5;
    art.innerHTML = `<div class="print-head"><span>${m.date.replaceAll("-", " . ")}</span><span>${pad(i + 1)} / ${pad(memories.length)}</span></div>
      <div class="etching" aria-hidden="true">${landscape(i)}</div>
      <h3>${esc(m.title)}</h3><p>${esc(m.body)}</p>
      <div class="print-foot">${n ? `${daily ? "当天" : "当月"}全部工具 · ${fmt(n)} tokens` : "来自这段时间的记忆"}
      ${memories.length > 1 ? `<button id="turn">${i + 1 < memories.length ? "下一段" : "回到开头"} ${icon("arrow")}</button>` : ""}</div>`;
    if ($("#turn"))
      $("#turn").onclick = () => {
        const j = (i + 1) % memories.length;
        jumpTo("memories", j);
        buttons[j].parentElement.scrollTop = buttons[j].offsetTop - buttons[j].parentElement.offsetTop;
        $("#turn").focus({ preventScroll: true });
      };
  }
  views.memory = select;
  buttons.forEach((b, i) => (b.onclick = () => jumpTo("memories", i)));
  select(0);
}

function rhythm() {
  const section = $("#rhythm");
  const dayLabel = days.length ? [days.length, "天"] : [known, "个月"];
  const daily = peakDay
    ? `${dateLabel(peakDay[0])}是用量最高的一天，所有工具合计 ${fmt(peakDay[1])} tokens。`
    : "";
  section.innerHTML = `<div class="index">${kicker("IN THE GROOVE")}
    <h2>${D.total ? `有记录的<br><span class="red">${dayLabel[0]}</span> ${dayLabel[1]}` : "这一年，<br>尚无记录"}</h2>
    <p>${D.total ? daily + `${peakMonth + 1} 月占了全年已记录用量的 ${pct(D.months[peakMonth])}。` : observation()}</p>
    ${D.total && D.hours ? `<p class="subtle">全天各时段里，${pad(peakHour)}:00 到 ${pad(peakHour)}:59 累计的 tokens 最多。</p>` : ""}</div>
    <div class="graph">
      <div class="print-head"><span id="chart-unit"></span>${D.hours ? '<div class="switch"><button data-kind="months">月度</button><button data-kind="hours">时段</button></div>' : ""}</div>
      <div id="bars"></div>
      <div class="chart-info" aria-live="polite"></div>
      <div id="dayline"></div>
      <small>${until} · 空缺仅代表没有可量化记录</small>
    </div>`;
  function chart(kind) {
    const months = kind === "months",
      arr = D[kind],
      high = Math.max(1, ...arr);
    $("#chart-unit").textContent = months ? "TOKENS / MONTH" : "TOKENS / HOUR";
    document
      .querySelectorAll("[data-kind]")
      .forEach((b) => b.setAttribute("aria-pressed", b.dataset.kind === kind));
    const bars = $("#bars");
    bars.innerHTML = arr
      .map((v, i) => {
        const label = months ? `${i + 1} 月` : `${pad(i)}:00 – ${pad(i)}:59`;
        return `<button data-label="${label}" aria-label="${label} ${v ? fmt(v) + " tokens" : "暂无记录"}">
        <span class="bar" style="height:${((v || 0) / high) * 100}%"></span>
        <span class="tick">${months ? pad(i + 1) : i % 4 === 0 ? pad(i) : ""}</span></button>`;
      })
      .join("");
    function pick(i) {
      [...bars.children].forEach((b, j) => b.setAttribute("aria-pressed", j === i));
      const val = arr[i],
        future = months && i + 1 > +D.through.slice(5, 7);
      $(".chart-info").innerHTML = `<span>${bars.children[i].dataset.label}</span>
        <b>${val ? fmt(val) + " tokens" : future ? "未到统计期" : "暂无记录"}</b>`;
      const strip = $("#dayline");
      strip.innerHTML = "";
      if (!D.days || !months || !val) return;
      const month = `${year}-${pad(i + 1)}`;
      const d = days.filter(([k]) => k.startsWith(month));
      const count = new Date(year, i + 1, 0).getDate(),
        high = Math.max(...d.map((item) => item[1]));
      const summary = `这月有 ${d.length} 天留下记录`;
      strip.innerHTML = `<div class="strip"></div><small aria-live="polite">${summary}</small>`;
      for (let j = 1; j <= count; j++) {
        const key = month + "-" + pad(j),
          v = D.days[key],
          cell = document.createElement("button");
        cell.disabled = !v;
        const detail = `${j} 日　${v ? fmt(v) + " tokens" : "暂无记录"}`;
        cell.style.setProperty("--intensity", v ? 0.25 + (0.75 * v) / high : 0);
        cell.setAttribute("aria-label", detail);
        cell.onclick =
          cell.onfocus =
          cell.onmouseenter =
            () => {
              strip.lastElementChild.textContent = detail;
              [...strip.firstElementChild.children].forEach((el) =>
                el.classList.toggle("chosen", el === cell),
              );
            };
        strip.firstElementChild.append(cell);
      }
    }
    [...bars.children].forEach((b, j) => (b.onclick = () => pick(j)));
    pick(Math.max(0, arr.indexOf(high)));
  }
  document.querySelectorAll("[data-kind]").forEach((b) => (b.onclick = () => chart(b.dataset.kind)));
  views.chart = chart;
  chart("months");
}

function lineup() {
  const section = $("#tools");
  if (!topTool) {
    section.innerHTML = `<div class="index">${kicker("THE LINEUP")}<h2>还没有可排名的工具</h2><p>${observation()}</p></div>
      <div>${action("查看用量明细", "data-details")}</div>`;
    return;
  }
  const colors = [
    "#fa5227",
    "#284884",
    "#de9f56",
    "#528781",
    "#885267",
    "#494348",
    "#969236",
    "#a56e45",
    "#a74647",
    "#54789d",
  ];
  section.innerHTML = `<div class="turntable"><div class="disc"><div class="label"></div></div></div>
    <div class="index">${kicker("THE LINEUP")}<h2>年度搭档<span class="red">.</span></h2>
    <div class="ranks">${D.tools
      .map(
        (
          t,
          i,
        ) => `<button style="--color:${colors[i % colors.length]};--width:${(100 * t.tokens) / D.total}%">
      <small>${pad(i + 1)}</small><b>${esc(t.name)}</b><span class="meter"><i></i></span>
      <span>${pct(t.tokens)}</span></button>`,
      )
      .join("")}</div>
    <div id="tool-stat" aria-live="polite"></div></div>`;
  let sum = 0;
  const stops = D.tools.map((t, i) => {
    const from = sum;
    sum += (t.tokens / D.total) * 100;
    return `${colors[i % colors.length]} ${from}% ${sum}%`;
  });
  $(".turntable").style.background = `conic-gradient(${stops.join(",")})`;
  const ranks = [...section.querySelectorAll(".ranks button")];
  function select(i) {
    ranks.forEach((b, j) => b.setAttribute("aria-pressed", i === j));
    const t = D.tools[i],
      label = $(".turntable .label");
    label.style.backgroundColor = colors[i % colors.length];
    label.innerHTML = `<span>NO. ${pad(i + 1)}</span><b>${esc(t.name)}</b><span>${pct(t.tokens)}</span>`;
    $("#tool-stat").textContent =
      `${t.name} · ${fmt(t.tokens)} tokens${t.events == null ? "" : " · " + fmt(t.events) + " 条非零记录"}`;
  }
  views.tool = select;
  ranks.forEach((b, i) => (b.onclick = () => select(i)));
  select(0);
}

function ending() {
  const letter =
    S.letter ||
    (D.total
      ? observation() +
        `\n\n这张唱片封面上，远处山峰的高低取自你十二个月的用量。打开声音，还能听见这一年里高低起伏的旋律。`
      : "以后再回来看一看吧。只要工具保存了带时间的用量记录，就可以重新生成你的唱片。");
  $("#end").innerHTML = `<div class="jacket"><img alt="" src="${artURL}"></div>
    <div class="index">${kicker("SIDE B  /  " + year)}<h2>${S.letter ? "写给你" : "唱片背面"}<span class="red">.</span></h2>
      <p class="letter">${esc(letter)}</p>
      <div class="start">${action("保存海报", "data-poster", "export")}<button id="copy">复制总结</button>
      <button data-go="0">回到封面</button></div></div>`;
  $("#copy").onclick = async () => {
    const summary = `${year} AI Token Wrapped · ${until} · ${D.total ? fmt(D.total) + " tokens（" + source + "，含缓存读取） · 用量第一 " + topTool.name : "暂无可量化记录"}`;
    try {
      await navigator.clipboard.writeText(summary);
      notify("已复制用量摘要");
    } catch {
      window.prompt("复制用量摘要", summary);
    }
  };
}

const sheet = $("#sheet"),
  content = $("#content");
function showSheet(title, body) {
  $("#sheet-title").textContent = title;
  content.innerHTML = body;
  pauseForDialog();
  sheet.showModal();
  sheet.scrollTop = 0;
}
function details() {
  const metric = (label, n, share = "") =>
    `<li><span>${esc(label)}</span><b>${n}</b><span>${share}</span></li>`;
  const credits = D.credits.map((c) => metric(c.name, fmt(c.amount), "credits")).join("");
  const other = D.comparison;
  const estimates = D.scenarios
    .map(
      (s) => `<p><b>${esc(s.name)} · ≈ ${fmt(Math.round(s.tokens))} tokens</b><br>
    ${esc(s.method)} ${s.source ? `<a href="${esc(s.source)}" target="_blank" rel="noopener noreferrer">查看来源 ↗</a>` : ""}</p>`,
    )
    .join("");
  showSheet(
    "用量明细",
    `<p>${esc(D.demo ? "虚构样例" : D.machine || "精简分享版")} · ${year}.01.01 至 ${D.through.replaceAll("-", ".")}</p>
    <h3>${D.total ? fmt(D.total) + " tokens" : "暂无可量化用量"}</h3>
    <p>${D.total ? `其中 ${fmt(D.cache)} 来自缓存读取，占 ${pct(D.cache)}。` : ""}仅统计能从日志还原的用量。缓存字段因工具而异，不能直接换算为账单或节省的费用。</p>
    <ol>${D.tools.map((t) => metric(t.name, fmt(t.tokens), pct(t.tokens))).join("")}</ol>
    ${credits ? `<h4>单独记录的额度</h4><ol>${credits}</ol><p>额度与估算均未计入总量。</p>${estimates}` : ""}
    ${other ? `<h4>另一台设备 · 独立统计</h4><p>${esc(other.label)} · 截至 ${other.through} · ${fmt(other.total)} tokens。未做跨设备去重，不合并。</p>` : ""}
    <h4>月度记录</h4><ol>${D.months.map((v, i) => metric(`${i + 1} 月`, v ? fmt(v) : i + 1 > +D.through.slice(5, 7) ? "未到统计期" : "暂无记录", v ? pct(v) : "")).join("")}</ol>
    <p>缺失的日志、未适配的格式、云端及其他设备的用量都可能造成遗漏。无记录的月份不代表用量为零。部分工具按会话开始时间归属，时段分布无法衡量工时。</p>
    ${D.warnings?.length ? `<h4>日志检查</h4><p>${D.warnings.map(esc).join("<br>")}<br>扫描范围可能包含其他年份。无法从这些条数推算遗漏的用量。</p>` : ""}
    <h4>关于这张唱片</h4>
    <p>远山的轮廓取自月度用量，配色随峰值月份改变。打开声音可听到以每月用量决定音高的旋律。${memories.length ? "文字来自整理后的回忆，旁边的数字是同期所有工具的汇总。" : ""}</p>`,
  );
}
function poster() {
  const c = document.createElement("canvas"),
    g = c.getContext("2d");
  c.width = 1080;
  c.height = 1440;
  g.fillStyle = "#f7f3e9";
  g.fillRect(0, 0, 1080, 1440);
  function print(text, x, y, font, width = 955, ink = "#191919") {
    g.fillStyle = ink;
    g.font = font;
    g.fillText(text, x, y, width);
  }
  print("Token Wrapped", 62, 99, "bold 46px Arial");
  g.textAlign = "right";
  print(`${year}   /   ANNUAL MIX`, 1018, 96, "bold 26px monospace");
  g.textAlign = "left";
  g.drawImage(album, 62, 144, 956, 956);
  print(D.total ? fmt(D.total) : "暂无可量化记录", 52, 1238, "bold 116px Arial, sans-serif", 800);
  print("tokens", 895, 1238, "bold 35px Arial", 123, "#e2441d");
  print(`${until}   /   ${source}，含缓存读取`, 62, 1310, "30px sans-serif");
  g.fillRect(62, 1341, 956, 2);
  print("THE YEAR IN TOKENS", 62, 1395, "bold 25px monospace");
  g.textAlign = "right";
  print(
    topTool ? `NO. 01    ${topTool.name}    ${pct(topTool.tokens)}` : "—",
    1018,
    1395,
    "bold 25px monospace",
    605,
  );
  const src = c.toDataURL("image/png");
  showSheet(
    "保存海报",
    `<img class="poster-image" alt="年度用量海报预览" src="${src}">
    <p>海报仅展示用量、截止日期和用量最高的工具，不含名字和回忆。</p>
    <a class="primary" download="Token-Wrapped-${year}.png" href="${src}">${icon("export")} 下载 PNG</a>`,
  );
}
$("#details").onclick = details;
$("#poster").onclick = poster;
$("#dismiss").onclick = () => sheet.close();
sheet.addEventListener("click", (e) => {
  const r = sheet.getBoundingClientRect();
  if (
    e.target === sheet &&
    (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom)
  )
    sheet.close();
});
let timeout;
function notify(text) {
  $("#status").textContent = text;
  clearTimeout(timeout);
  timeout = setTimeout(() => ($("#status").textContent = ""), 2200);
}

cover();
buildMemories();
rhythm();
lineup();
ending();

const film = window.__FILM__ === true;
const reduced = !film && matchMedia("(prefers-reduced-motion: reduce)").matches;
document.body.classList.toggle("film", film);
if (film) {
  const letter = $(".letter");
  if (!S.letter && D.total)
    letter.textContent =
      observation() +
      "\n\n" +
      fmt(D.cache) +
      " 个 tokens 来自缓存读取，占可量化用量的 " +
      pct(D.cache) +
      "。\n\n这张唱片上，远山的起伏记录了你的十二个月。";
  letter.innerHTML = letter.textContent
    .split(/\n\s*\n/)
    .map((line) => "<span>" + esc(line) + "</span>")
    .join("");
}
const order = runningOrder(D, $(".letter").textContent);
const scenes = [...document.querySelectorAll(".scene")];
const tracks = $("#tracks"),
  seek = $("#seek");
tracks.innerHTML = scenes
  .map((s, i) => `<button data-go="${i}"><span>${pad(i + 1)}</span>${s.dataset.name}</button>`)
  .join("");
const clockLabel = (time) => `${Math.floor(time / 60)}:${pad(Math.floor(time % 60))}`;
$("#duration").textContent = clockLabel(order.duration);
seek.max = order.duration;
let active = null,
  current = 0,
  position = 0;

function changeCue(cue) {
  const prev = current;
  current = scenes.findIndex((s) => s.id === cue.section);
  const scene = scenes[current];
  scenes.forEach((s, j) => {
    s.hidden = j !== current;
    tracks.children[j].setAttribute("aria-current", j === current ? "step" : "false");
  });
  $("#prev").disabled = current === 0;
  $("#next").disabled = current === scenes.length - 1;
  if (cue.section === "memories") {
    views.memory(cue.value);
    const b = scene.querySelector('[aria-pressed="true"]');
    const list = b.parentElement;
    if (list.scrollWidth > list.clientWidth) {
      list.scrollLeft = b.offsetLeft - list.clientWidth * 0.24;
    }
    if (
      b.offsetTop < list.scrollTop ||
      b.offsetTop + b.offsetHeight > list.scrollTop + list.clientHeight
    ) {
      list.scrollTop = b.offsetTop - list.clientHeight * 0.45;
    }
  }
  if (cue.section === "rhythm") views.chart(cue.value);
  if (cue.section === "tools") views.tool?.(cue.value);
  if (!film && prev !== current) {
    window.scrollTo(0, 0);
    if ($("#story").contains(document.activeElement)) $("#story").focus({ preventScroll: true });
  }
  if (film) {
    document.body.dataset.cue = cue.section;
    $("#app").dataset.track =
      `${pad(current + 1)}   /   ${pad(scenes.length)}     ${scene.dataset.name}`;
    // Keep extended letters and user-provided titles inside the film frame.
    scene.style.zoom = 1;
    if (scene.offsetHeight > 660) scene.style.zoom = String(660 / scene.offsetHeight);
  }
  active = cue;
}

function renderAt(time, force = false) {
  position = limit(time, 0, order.duration);
  const cue =
    order.cues.find((c) => position < c.start + c.length) || order.cues[order.cues.length - 1];
  if (force || cue !== active) changeCue(cue);
  if (!reduced) animateCue(scenes[current], cue, position, film, !running || dragging);
  if (film) return;
  const on = position / order.duration;
  seek.value = position;
  seek.style.setProperty("--played", 100 * on + "%");
  const label = clockLabel(position);
  if ($("#elapsed").textContent !== label) $("#elapsed").textContent = label;
  seek.setAttribute("aria-valuetext", label + " / " + clockLabel(order.duration));
}

let context = null,
  music = null,
  sound = false,
  running = false,
  frame = 0,
  anchor = 0;
let dialogResume = false,
  tabResume = false,
  dragging = false;

function syncMusic() {
  music?.stop();
  music = null;
  if (context && running && sound && !dragging) {
    music = createScore(context, D.months, order.duration, position);
  }
}
function controls() {
  const end = position >= order.duration;
  const shape = running ? "pause" : end ? "restart" : "play";
  $("#toggle").innerHTML = icon(shape);
  $("#toggle").setAttribute("aria-label", running ? "暂停" : end ? "重新播放" : "播放");
  $("#start").innerHTML = !sound
    ? icon("play") + " 有声播放"
    : running
      ? icon("arrow") + " 下一章"
      : icon("play") + " 继续播放";
  $("#audio").setAttribute("aria-pressed", sound);
  $("#sound-text").textContent = sound ? "声音开" : "声音关";
  document.body.classList.toggle("playing", sound && running);
  document.body.classList.toggle("running", running);
}
function tick(now) {
  if (!running) return;
  renderAt((now - anchor) / 1000);
  if (position >= order.duration) {
    setRunning(false);
    return;
  }
  frame = requestAnimationFrame(tick);
}
function setRunning(value) {
  cancelAnimationFrame(frame);
  if (value && position >= order.duration) renderAt(0);
  running = value;
  if (!running && !reduced) animateCue(scenes[current], active, position, false, true);
  anchor = performance.now() - 1000 * position;
  controls();
  syncMusic();
  if (running) frame = requestAnimationFrame(tick);
}
function jump(time) {
  renderAt(time, true);
  setRunning(running && position < order.duration);
}
function jumpTo(section, value) {
  const cue = order.cues.find((c) => c.section === section && (value == null || c.value === value));
  if (cue) jump(cue.start);
}
function go(i) {
  if (scenes[i]) jumpTo(scenes[i].id);
}
function pauseForDialog() {
  dialogResume = running;
  setRunning(false);
}
function pauseForInspection() {
  if (running) setRunning(false);
}
async function changeSound(on) {
  try {
    if (on) {
      if (!context) context = new AudioContext();
      if (context.state !== "running") await context.resume();
    }
    sound = on;
    controls();
    syncMusic();
  } catch {
    sound = false;
    controls();
    notify("此浏览器暂时无法播放音乐");
  }
}

renderAt(0);
if (film) {
  window.wrappedFilm = {
    duration: order.duration,
    seek: (t) => renderAt(t),
    audio: () => offlineScore(D, order.duration),
  };
} else {
  $("#audio").onclick = () => changeSound(!sound);
  $("#start").onclick = async () => {
    if (sound && running) {
      go(1);
      return;
    }
    if (!sound) await changeSound(true);
    if (!running) setRunning(true);
  };
  $("#toggle").onclick = () => setRunning(!running);
  $("#prev").onclick = () => go(current - 1);
  $("#next").onclick = () => go(current + 1);
  document.querySelectorAll("[data-go]").forEach((b) => (b.onclick = () => go(+b.dataset.go)));
  document.querySelectorAll("[data-details]").forEach((b) => (b.onclick = details));
  document.querySelectorAll("[data-poster]").forEach((b) => (b.onclick = poster));
  sheet.addEventListener("close", () => {
    if (dialogResume && !document.hidden) setRunning(true);
    dialogResume = false;
  });
  // Data inspection holds both the image and score, even on short mobile screens.
  $("#story").addEventListener(
    "click",
    (e) => {
      if (e.target.closest(".graph button,.ranks button")) pauseForInspection();
    },
    true,
  );
  seek.addEventListener("pointerdown", () => {
    dragging = true;
    cancelAnimationFrame(frame);
    syncMusic();
  });
  seek.addEventListener("input", () => {
    renderAt(+seek.value);
    if (!dragging) setRunning(running && position < order.duration);
  });
  const release = () => {
    if (!dragging) return;
    dragging = false;
    setRunning(running && position < order.duration);
  };
  window.addEventListener("pointerup", release);
  window.addEventListener("pointercancel", release);
  window.addEventListener("blur", release);
  document.addEventListener("visibilitychange", () => {
    if (document.hidden) {
      tabResume = running;
      setRunning(false);
    } else if (tabResume && !sheet.open) {
      tabResume = false;
      setRunning(true);
    }
  });
  document.addEventListener("keydown", (e) => {
    if (sheet.open || e.altKey || e.metaKey || e.ctrlKey) return;
    if (e.code === "Space" && !e.target.closest("button,a")) {
      e.preventDefault();
      if (!e.repeat) setRunning(!running);
      return;
    }
    if (e.target === seek) return;
    if (e.key === "ArrowRight" || e.key === "ArrowLeft") {
      e.preventDefault();
      go(current + (e.key === "ArrowRight" ? 1 : -1));
    }
  });
  let touch;
  $("#story").addEventListener(
    "touchstart",
    (e) => {
      touch = !e.target.closest(".memory-list") && e.touches.length === 1 ? e.touches[0] : null;
    },
    { passive: true },
  );
  $("#story").addEventListener(
    "touchend",
    (e) => {
      if (!touch || sheet.open) return;
      const dx = e.changedTouches[0].clientX - touch.clientX,
        dy = e.changedTouches[0].clientY - touch.clientY;
      if (Math.abs(dx) > 64 && Math.abs(dx) > 2 * Math.abs(dy)) go(current + (dx > 0 ? -1 : 1));
      touch = null;
    },
    { passive: true },
  );
  setRunning(!reduced && !document.hidden);
  tabResume = !reduced && document.hidden;
}
