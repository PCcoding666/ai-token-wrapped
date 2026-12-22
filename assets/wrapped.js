"use strict";
const $ = (s) => document.querySelector(s);
const D = JSON.parse($("#aggregate-data").textContent);
localizeShell();
const S = D.story,
  memories = S.memories || [];
const esc = (x) =>
  String(x ?? "").replace(
    /[&<>"']/g,
    (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c],
  );
const fmt = (n) => n.toLocaleString("en-US");
const compact = (n) =>
  english
    ? new Intl.NumberFormat("en-US", { notation: "compact", maximumFractionDigits: 2 }).format(n)
    : n >= 1e8
      ? (n / 1e8).toFixed(2) + " 亿"
      : n >= 1e4
        ? (n / 1e4).toFixed(2) + " 万"
        : fmt(n);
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
const source = D.demo ? labels.demo : labels.observed;
const until = tr(`Through ${fullDate(D.through)}`, `截至 ${fullDate(D.through)}`);
const title =
  S.title ||
  (D.title !== "AI Token Wrapped"
    ? D.title
    : D.total
      ? tr("My year\nwith AI", "这一年，\n我与 AI")
      : tr("Before the\nfirst note", "还未落针"));
const edition = tr(
  `${S.name ? S.name + "’s" : D.share ? "My" : "Your"} ${year} in AI`,
  `${S.name ? S.name + " 的" : D.share ? "我的" : "你的"} ${year} 年度 AI 唱片`,
);
const album = $("#sleeve");
document.title = `${year} · ${title.replace(/\s+/g, " ")} — Token Wrapped`;
pressSleeve(album, D);
const artURL = album.toDataURL("image/jpeg", 0.95);

function observation() {
  if (!D.total) return labels.empty;
  if (english) {
    const span = days.length ? units(days.length, "day") : units(known, "month");
    return `Across ${span} with recorded usage, ${topTool.name} accounted for ${pct(topTool.tokens)} of your tokens. ${monthName(peakMonth)} was your biggest month, with ${compact(D.months[peakMonth])} tokens.`;
  }
  const length = days.length ? `${days.length} 天` : `${known} 个月`;
  return `在有记录的 ${length}里，${topTool.name} 的用量占了 ${pct(topTool.tokens)}。${peakMonth + 1} 月留下的 tokens 最多，合计 ${compact(D.months[peakMonth])}。`;
}

function cover() {
  const headingSize = title.length > (english ? 26 : 21) ? "long" : title.length > 12 ? "medium" : "";
  $("#opening").innerHTML =
    kicker(edition) +
    `<h1 class="${headingSize}">${esc(title)}<i class="period"></i></h1>
     <p class="intro-text">${esc(S.intro || observation())}</p>
     <div class="volume">${D.total ? `<strong>${fmt(D.total)}</strong> <span>tokens</span>` : labels.noData}</div>
     <div class="start">${action(labels.play, 'id="start"', "play")}
       <small>${until}<br><span>${source}</span> · ${labels.cache}</small>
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
    <h2>${labels.memoryTitle}<span class="red">${tr("?", "？")}</span></h2>
    <div class="memory-list">${memories
      .map(
        (m, i) => `
      <button data-memory="${i}"><time>${shortDate(m.date)}</time>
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
    art.innerHTML = `<div class="print-head"><span>${english ? (shortDate(m.date) + " " + year).toUpperCase() : m.date.replaceAll("-", " . ")}</span><span>${pad(i + 1)} / ${pad(memories.length)}</span></div>
      <div class="etching" aria-hidden="true">${landscape(i)}</div>
      <h3>${esc(m.title)}</h3><p>${esc(m.body)}</p>
      <div class="print-foot">${n ? `${tr(daily ? "Day total" : "Month total", daily ? "当天全部工具" : "当月全部工具")} · ${fmt(n)} tokens` : tr("From your notes", "来自这段时间的记忆")}
      ${memories.length > 1 ? `<button id="turn">${i + 1 < memories.length ? tr("Next", "下一段") : tr("First", "回到开头")} ${icon("arrow")}</button>` : ""}</div>`;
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
  const count = days.length || known;
  const unit = days.length
    ? tr(count === 1 ? "day" : "days", "天")
    : tr(count === 1 ? "month" : "months", "个月");
  const amount = `<span class="red">${count}</span> ${unit}`;
  const headline = D.total
    ? tr(`${amount}<br> on record`, `有记录的<br>${amount}`)
    : tr("No usage on record", "这一年，<br>尚无记录");
  const daily = peakDay
    ? tr(
        `Your busiest day was ${shortDate(peakDay[0])}, with ${fmt(peakDay[1])} tokens across all tools. `,
        `${+peakDay[0].slice(5, 7)} 月 ${+peakDay[0].slice(8)} 日是用量最高的一天，所有工具合计 ${fmt(peakDay[1])} tokens。`,
      )
    : "";
  const monthPeak = D.total
    ? tr(
        `${monthName(peakMonth)} accounted for ${pct(D.months[peakMonth])} of your recorded tokens.`,
        `${monthName(peakMonth)}占了全年已记录用量的 ${pct(D.months[peakMonth])}。`,
      )
    : "";
  const hourPeak =
    D.total && D.hours
      ? tr(
          `The most tokens came through between ${pad(peakHour)}:00 and ${pad(peakHour)}:59.`,
          `全天各时段里，${pad(peakHour)}:00 到 ${pad(peakHour)}:59 累计的 tokens 最多。`,
        )
      : "";
  section.innerHTML = `<div class="index">${kicker("IN THE GROOVE")}
    <h2>${headline}</h2>
    <p>${D.total ? daily + monthPeak : labels.empty}</p>
    ${hourPeak ? `<p class="subtle">${hourPeak}</p>` : ""}</div>
    <div class="graph">
      <div class="print-head"><span id="chart-unit"></span>${D.hours ? `<div class="switch"><button data-kind="months">${tr("Months", "月度")}</button><button data-kind="hours">${tr("Hours", "时段")}</button></div>` : ""}</div>
      <div id="bars"></div>
      <div class="chart-info" aria-live="polite"></div>
      <div id="dayline"></div>
      <small>${until} · ${tr("Gaps indicate missing records", "空缺仅代表没有可量化记录")}</small>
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
        const label = months ? monthName(i) : `${pad(i)}:00 – ${pad(i)}:59`;
        return `<button data-label="${label}" aria-label="${label} ${v ? fmt(v) + " tokens" : labels.missing}">
        <span class="bar" style="height:${((v || 0) / high) * 100}%"></span>
        <span class="tick">${months ? pad(i + 1) : i % 4 === 0 ? pad(i) : ""}</span></button>`;
      })
      .join("");
    function pick(i) {
      [...bars.children].forEach((b, j) => b.setAttribute("aria-pressed", j === i));
      const val = arr[i],
        future = months && i + 1 > +D.through.slice(5, 7);
      $(".chart-info").innerHTML = `<span>${bars.children[i].dataset.label}</span>
        <b>${val ? fmt(val) + " tokens" : future ? labels.future : labels.missing}</b>`;
      const strip = $("#dayline");
      strip.innerHTML = "";
      if (!D.days || !months || !val) return;
      const month = `${year}-${pad(i + 1)}`;
      const d = days.filter(([k]) => k.startsWith(month));
      const count = new Date(year, i + 1, 0).getDate(),
        high = Math.max(...d.map((item) => item[1]));
      const summary = tr(
        units(d.length, "day") + " with usage this month",
        `这月有 ${d.length} 天留下记录`,
      );
      strip.innerHTML = `<div class="strip"></div><small aria-live="polite">${summary}</small>`;
      for (let j = 1; j <= count; j++) {
        const key = month + "-" + pad(j),
          v = D.days[key],
          cell = document.createElement("button");
        cell.disabled = !v;
        const detail = `${tr(shortDate(key), j + " 日")} · ${v ? fmt(v) + " tokens" : labels.missing}`;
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
    section.innerHTML = `<div class="index">${kicker("THE LINEUP")}<h2>${tr("No tools to rank yet", "还没有可排名的工具")}</h2><p>${observation()}</p></div>
      <div>${action(labels.details, "data-details")}</div>`;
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
    <div class="index">${kicker("THE LINEUP")}<h2>${labels.lineup}<span class="red">.</span></h2>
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
      `${t.name} · ${fmt(t.tokens)} tokens${t.events == null ? "" : " · " + fmt(t.events) + tr(" usage records", " 条非零记录")}`;
  }
  views.tool = select;
  ranks.forEach((b, i) => (b.onclick = () => select(i)));
  select(0);
}

function ending() {
  const letter =
    S.letter ||
    (D.total
      ? observation() + "\n\n" + labels.artNote
      : tr(
          "Come back when you have logs with timestamps and token counts. You can make a new record whenever you like.",
          "以后再回来看一看吧。只要工具保存了带时间的用量记录，就可以重新生成你的唱片。",
        ));
  $("#end").innerHTML = `<div class="jacket"><img alt="" src="${artURL}"></div>
    <div class="index">${kicker("SIDE B  /  " + year)}<h2>${S.letter ? labels.letters : labels.side}<span class="red">.</span></h2>
      <p class="letter">${esc(letter)}</p>
      <div class="start">${action(labels.poster, "data-poster", "export")}<button id="copy">${labels.paste}</button>
      <button data-go="0">${labels.home}</button></div></div>`;
  $("#copy").onclick = async () => {
    const result = D.total
      ? `${fmt(D.total)} tokens · ${source} · ${labels.cache} · ${tr("Top tool", "用量第一")} ${topTool.name}`
      : labels.noData;
    const summary = `${year} AI Token Wrapped · ${until} · ${result}`;
    try {
      await navigator.clipboard.writeText(summary);
      notify(tr("Summary copied", "已复制用量摘要"));
    } catch {
      window.prompt(labels.paste, summary);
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
    ${esc(s.method)} ${s.source ? `<a href="${esc(s.source)}" target="_blank" rel="noopener noreferrer">${tr("Source", "查看来源")} ↗</a>` : ""}</p>`,
    )
    .join("");
  showSheet(
    labels.details,
    `<p>${esc(D.demo ? labels.demo : D.machine || tr("Share edition", "精简分享版"))} · ${fullDate(year + "-01-01")} – ${fullDate(D.through)}</p>
    <h3>${D.total ? fmt(D.total) + " tokens" : labels.noData}</h3>
    <p>${D.total ? tr(`Cache reads account for ${fmt(D.cache)} tokens (${pct(D.cache)}). `, `其中 ${fmt(D.cache)} 来自缓存读取，占 ${pct(D.cache)}。`) : ""}${labels.method}</p>
    <ol>${D.tools.map((tool) => metric(tool.name, fmt(tool.tokens), pct(tool.tokens))).join("")}</ol>
    ${credits ? `<h4>${tr("Credits", "单独记录的额度")}</h4><ol>${credits}</ol><p>${tr("Credits and estimates are excluded from the total.", "额度与估算均未计入总量。")}</p>${estimates}` : ""}
    ${other ? `<h4>${tr("Separate device", "另一台设备 · 独立统计")}</h4><p>${esc(other.label)} · ${fullDate(other.through)} · ${fmt(other.total)} tokens. ${tr("Device totals may overlap and are shown separately.", "未做跨设备去重，不合并。")}</p>` : ""}
    <h4>${labels.series}</h4><ol>${D.months.map((v, i) => metric(monthName(i), v ? fmt(v) : i + 1 > +D.through.slice(5, 7) ? labels.future : labels.missing, v ? pct(v) : "")).join("")}</ol>
    <p>${labels.gaps}</p>
    ${D.warnings?.length ? `<h4>${tr("Log checks", "日志检查")}</h4><p>${D.warnings.map(esc).join("<br>")}<br>${tr("These counts can span multiple years. They cannot tell us how many tokens are missing.", "扫描范围可能包含其他年份。无法从这些条数推算遗漏的用量。")}</p>` : ""}
    <h4>${tr("About the record", "关于这张唱片")}</h4>
    <p>${labels.artNote}${memories.length ? labels.memoryNote : ""}</p>`,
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
  print(D.total ? fmt(D.total) : labels.noData, 52, 1238, "bold 116px Arial, sans-serif", 800);
  print("tokens", 895, 1238, "bold 35px Arial", 123, "#e2441d");
  print(`${until}   /   ${source} · ${labels.cache}`, 62, 1310, "30px sans-serif");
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
    labels.poster,
    `<img class="poster-image" alt="${tr("Poster preview", "年度用量海报预览")}" src="${src}">
    <p>${tr("This poster includes your total, cutoff date and top tool. Your name and stories stay off the poster.", "海报仅展示用量、截止日期和用量最高的工具，不含名字和回忆。")}</p>
    <a class="primary" download="Token-Wrapped-${year}.png" href="${src}">${icon("export")} ${tr("Download PNG", "下载 PNG")}</a>`,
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
      tr(
        `Cache reads made up ${pct(D.cache)} of your total, or ${fmt(D.cache)} tokens.\n\nYour twelve months drew the mountains on this record.`,
        `${fmt(D.cache)} 个 tokens 来自缓存读取，占可量化用量的 ${pct(D.cache)}。\n\n这张唱片上，远山的起伏记录了你的十二个月。`,
      );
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
  $("#toggle").setAttribute("aria-label", running ? labels.pause : end ? labels.replay : labels.play);
  $("#start").innerHTML = !sound
    ? icon("play") + " " + labels.listen
    : running
      ? icon("arrow") + " " + labels.next
      : icon("play") + " " + labels.resume;
  $("#audio").setAttribute("aria-pressed", sound);
  $("#sound-text").textContent = sound ? labels.volume : labels.muted;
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
    notify(tr("Audio is unavailable in this browser", "此浏览器暂时无法播放音乐"));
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
  if (D.webDemo) setupDemo();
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
