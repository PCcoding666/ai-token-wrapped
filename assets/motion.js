"use strict";

// Small animated prints for the sleeve notes. The same scene is framed as a
// panorama on the interactive card and as a square in the widescreen edition.
function landscape(index) {
  const variation = index % 5;
  const cx = [355, 206, 398, 275, 390][variation];
  let seed = 51841 + index * 100;
  const rand = () => (seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0) / 4294967296;
  const many = (n, fn) => Array.from({ length: n }, (_, i) => fn(i)).join("");
  const stars = many(
    96,
    () =>
      `<circle cx="${~~(rand() * 600)}" cy="${~~(rand() * 320)}" r="${(rand() * 1.4 + 0.35).toFixed(1)}" opacity="${(0.18 + rand() * 0.7).toFixed(2)}"/>`,
  );
  const glints = many(
    5,
    (i) =>
      `<path transform="translate(${i * 115 + 30} ${70 + ~~(rand() * 190)})" d="M0 -10 Q1 0 9 0 Q1 1 0 10 Q-1 1 -9 0 Q-1 0 0 -10"/>`,
  );
  // Thin lines follow different mountain profiles. Each crest drifts independently.
  function ridge(layer) {
    const a = variation + layer * 1.73;
    const row = many(41, (i) => {
      const x = i * 20 - 95;
      const y =
        338 +
        layer * 42 +
        (31 * Math.sin(x * 0.01 + a) +
          17 * Math.cos(x * 0.021 + a) +
          12 * Math.cos(x * 0.005 + layer)) *
          (layer === 2 ? 0.6 : 1);
      return `${i ? "L" : "M"}${x} ${y.toFixed(1)}`;
    });
    return `<g class="ridge"><path d="${row}V720H-95Z" fill="var(--print)"/>
    <g stroke="currentColor" stroke-width="1.1" opacity="${0.55 + layer * 0.16}" fill="none">
    ${many(layer === 2 ? 31 : 15, (n) => `<path transform="translate(0 ${n * 7})" d="${row}"/>`)}</g></g>`;
  }
  const satellite =
    variation % 2
      ? `<g transform="rotate(-20 ${cx} 265)"><ellipse rx="168" ry="22" cx="${cx}" cy="265" stroke="currentColor" stroke-width="1.7" fill="none"/></g>`
      : "";
  return `<svg viewBox="0 0 600 600" preserveAspectRatio="xMidYMid slice" fill="currentColor" stroke="none" aria-hidden="true">
    <g class="sky">${stars}${glints}</g>
    <g class="sun">
      <circle cx="${cx}" cy="283" r="${variation === 4 ? 132 : 99}" fill="var(--sun)"/>
      ${variation === 2 ? `<circle cx="${cx - 39}" cy="248" r="85" fill="var(--print)"/>` : ""}
      ${satellite}
    </g>
    <path class="comet" d="M0 0l115 -54L2 2Z" fill="currentColor"/>
    ${ridge(0)}${ridge(1)}${ridge(2)}
  </svg>`;
}

function runningOrder(data, letter) {
  const cues = [];
  let duration = 0;
  function add(section, value, seconds) {
    const length = Math.ceil(seconds);
    cues.push({ section, value, start: duration, length });
    duration += length;
  }
  // Approximate reading time. English words and long numbers occupy less time
  // than the same number of CJK characters.
  const length = (text) => {
    const words = text.match(/[A-Za-z0-9]+(?:[’'-][a-zA-Z]+)*/g) || [];
    const cjk =
      text.match(/[\p{Script=Han}\p{Script=Hangul}\p{Script=Katakana}\p{Script=Hiragana}]/gu) || [];
    return Math.max(words.length * 2.45 + cjk.length, text.replace(/\s/g, "").length * 0.4);
  };
  add("intro", 0, Math.max(8, 2 + length(data.story.intro || "") / 7));
  (data.story.memories || []).forEach((m, i) =>
    add("memories", i, Math.max(7, 1.7 + length(m.body) / 7)),
  );
  add("rhythm", "months", data.total ? 7 : 4);
  if (data.total && data.hours) add("rhythm", "hours", 5);
  for (let i = 0; i < Math.max(1, Math.min(3, data.tools.length)); i++) {
    add("tools", i, i === 0 ? 5 : 3);
  }
  add("end", 0, Math.max(10, length(letter) / 7 + 3));
  return { cues, duration };
}

const limit = (n, min = 0, max = 1) => Math.min(max, Math.max(min, n));
const ease = (n) => 1 - (1 - limit(n)) ** 3;

function movePrint(parent, progress) {
  const shift = (selector, dx, dy) => {
    parent
      .querySelector(selector)
      .setAttribute("transform", `translate(${dx.toFixed(2)} ${dy.toFixed(2)})`);
  };
  shift(".sun", 0, 18 - progress * 47);
  shift(".sky", -progress * 21, 0);
  const comet = limit((progress - 0.14) * 2);
  shift(".comet", 610 - comet * 756, 85 + comet * 345);
  parent.querySelectorAll(".ridge").forEach((node, i) => {
    const offset = (i === 1 ? 1 : -1) * (progress - 0.5) * (25 + i * 34);
    node.setAttribute("transform", `translate(${offset.toFixed(2)} 0)`);
  });
}

// Seeks are absolute. They do not depend on wall time, CSS animation timing or
// frames captured before this one.
function animateCue(section, cue, time, film, stationary) {
  const t = limit(time - cue.start, 0, cue.length);
  const p = t / cue.length;
  const one = (s) => section.querySelector(s);
  const entrance = (node, delay = 0.05, dist = 25) => {
    if (!node) return;
    const a = stationary && !film ? 1 : ease((t - delay) / 0.9);
    node.style.opacity = a;
    node.style.translate = `0 ${dist * (1 - a)}px`;
  };
  if (film) {
    const sameSeries = cue.section === "tools" || cue.section === "rhythm";
    const idx = order.cues.indexOf(cue);
    const a =
      cue.start === 0 || (sameSeries && order.cues[idx - 1]?.section === cue.section)
        ? 1
        : ease(t / 0.5);
    const z =
      cue.section === "end" || (sameSeries && order.cues[idx + 1]?.section === cue.section)
        ? 1
        : ease((cue.length - t) / 0.48);
    section.style.opacity = a * z;
    section.style.translate = `0 ${(1 - a) * 16 - (1 - z) * 15}px`;
    document.body.style.setProperty(
      "--black",
      cue.section === "end" ? limit(1 - (cue.length - t) / 1.25) : 0,
    );
  }
  if (cue.section === "intro") {
    one(".album .disc").style.transform =
      `translateX(${-33 + 36 * ease(t / 1.75)}%) rotate(${t * 20}deg)`;
    one(".album").style.transform = `scale(${0.96 + p * 0.055})`;
    if (film) {
      entrance(one("h1"), 0.08);
      entrance(one(".intro-text"), 0.44);
      entrance(one(".volume"), 0.78);
      if (one(".volume strong"))
        one(".volume strong").textContent = fmt(Math.round(D.total * ease((t - 0.8) / 2)));
    }
  } else if (cue.section === "memories") {
    movePrint(section, p);
    const art = one(".memory");
    art.style.setProperty("--read", p);
    entrance(one("h3"), 0, 13);
    entrance(one(".memory p"), 0.16, 16);
    if (film) entrance(one(".print-foot"), 0.5, 12);
  } else if (cue.section === "rhythm") {
    section.querySelectorAll(".bar").forEach((node, i) => {
      node.style.transform = `scaleY(${stationary && !film ? 1 : ease((t - i * 0.052) / 0.9)})`;
    });
    if (film) entrance(one(".chart-info"), 0.75);
  } else if (cue.section === "tools" && one(".turntable")) {
    const t0 = time - order.cues.find((c) => c.section === "tools").start;
    one(".turntable .disc").style.transform = `rotate(${t0 * 15}deg)`;
    one(".turntable .label").style.transform = `rotate(${-t0 * 15}deg)`;
    section.querySelectorAll(".meter i").forEach((node, i) => {
      node.style.transform = `scaleX(${stationary && !film ? 1 : ease((t0 - i * 0.06) / 1.25)})`;
    });
    if (film) entrance(one("#tool-stat"), 0.1);
  } else if (cue.section === "end") {
    one(".jacket img").style.transform = `rotate(${-7 + 5 * p}deg) scale(${0.97 + p * 0.06})`;
    if (film) {
      entrance(one("h2"));
      let delay = 0.42;
      const total = one(".letter").textContent.length || 1;
      section.querySelectorAll(".letter span").forEach((node) => {
        entrance(node, delay, 16);
        delay += (node.textContent.length / total) * (cue.length - 3);
      });
    }
  }
}

async function offlineScore(data, total) {
  const rate = 44100;
  const ctx = new OfflineAudioContext(2, rate * total, rate);
  createScore(ctx, data.months, total, 0);
  const buffer = await ctx.startRendering();
  const left = buffer.getChannelData(0),
    right = buffer.getChannelData(1);
  const raw = new Uint8Array(buffer.length * 4);
  const pcm = new DataView(raw.buffer);
  for (let i = 0; i < buffer.length; i++) {
    pcm.setInt16(i * 4, Math.round(limit(left[i], -1, 1) * 32767), true);
    pcm.setInt16(i * 4 + 2, Math.round(limit(right[i], -1, 1) * 32767), true);
  }
  const chunks = [];
  for (let i = 0; i < raw.length; i += 24576) {
    chunks.push(btoa(String.fromCharCode(...raw.subarray(i, i + 24576))));
  }
  return chunks.join("");
}
