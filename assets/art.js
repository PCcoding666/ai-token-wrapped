"use strict";

// Print a unique sleeve locally. One sampled point of the far ridge per month.
// All of the randomness is seeded by aggregate values, never by personal text.
function pressSleeve(canvas, data) {
  let seed = 2166136261;
  for (const c of [data.year, ...data.months, data.total].join("/"))
    seed = Math.imul(seed ^ c.charCodeAt(0), 16777619);
  function rand() {
    seed = (Math.imul(1664525, seed) + 1013904223) >>> 0;
    return seed / 4294967296;
  }
  const w = (canvas.width = canvas.height = 1280);
  const g = canvas.getContext("2d", { willReadFrequently: true });
  const cream = "#fff3d4",
    ink = "#101626";
  const max = Math.max(1, ...data.months);
  const levels = data.months.map((n) => Math.sqrt((n || 0) / max));
  const peak = levels.indexOf(1);
  const sunset = [
    ["#151932", "#34497d", "#879bc0", "#ffe6c5", "#ff593b"],
    ["#0b2536", "#125c73", "#7fb1bb", "#ffebc8", "#ff562f"],
    ["#201930", "#64587c", "#ce9292", "#ffdbad", "#ff4d28"],
    ["#10142d", "#263e88", "#658dc1", "#ffe3b9", "#ff5024"],
  ][Math.max(0, peak) % 4];
  const gradient = (top, bottom, ...colors) => {
    const grad = g.createLinearGradient(0, top, 0, bottom);
    colors.forEach((c, i) => grad.addColorStop(i / (colors.length - 1), c));
    return grad;
  };
  function disk(x, y, r, fill) {
    g.fillStyle = fill;
    g.beginPath();
    g.arc(x, y, r, 0, 2 * Math.PI);
    g.fill();
  }
  function trail(x, y, X, Y, color, weight = 1) {
    g.strokeStyle = color;
    g.lineWidth = weight;
    g.beginPath();
    g.moveTo(x, y);
    g.lineTo(X, Y);
    g.stroke();
  }
  function star(x, y, r) {
    g.fillStyle = cream;
    g.beginPath();
    g.moveTo(x, y - r);
    for (let i = 0; i < 4; i++) {
      const a = (i * Math.PI) / 2,
        b = Math.cos(a),
        c = Math.sin(a);
      g.quadraticCurveTo(x + (b + c) * r * 0.12, y + (c - b) * r * 0.12, x + b * r, y + c * r);
    }
    g.fill();
  }
  g.fillStyle = gradient(0, 760, ...sunset.slice(0, 4));
  g.fillRect(0, 0, w, w);
  for (let i = 0; i < 1120; i++) {
    const x = rand() * w,
      y = rand() * 670;
    g.globalAlpha = (1 - y / 700) * rand();
    disk(x, y, 0.6 + rand() ** 4 * 2.4, cream);
  }
  g.globalAlpha = 1;
  [
    [908, 138, 14],
    [760, 270, 8],
    [1120, 321, 6],
    [168, 427, 10],
    [340, 495, 5],
  ].forEach((p) => star(...p));
  for (let i = 0; i < 3; i++) {
    const x = 525 + rand() * 510,
      y = 275 + rand() * 210,
      l = 130 + rand() * 300;
    const fade = g.createLinearGradient(x, y, x + l, y - l * 0.53);
    fade.addColorStop(0, "#fff9da");
    fade.addColorStop(1, "#ffffff00");
    trail(x, y, x + l, y - l * 0.53, fade, 2.3 - i * 0.57);
    disk(x, y, 2.6, cream);
  }
  const sunX = 733 + Math.max(0, peak) * 16,
    sunY = 680,
    sunR = 235;
  const haze = g.createRadialGradient(sunX, sunY, sunR * 0.85, sunX, sunY, sunR * 2);
  haze.addColorStop(0, "#ffbb6f80");
  haze.addColorStop(1, "#ffc18a00");
  g.fillStyle = haze;
  g.fillRect(0, 0, w, w);
  disk(sunX, sunY, sunR, gradient(420, 780, "#ff4622", sunset[4], "#ff9148"));
  // Stippled, wind-swept bands of cloud.
  for (let i = 0; i < 38; i++) {
    let x = rand() * 1800 - 360,
      y = 520 + rand() * 220;
    for (let j = 0; j < 14; j++) {
      g.globalAlpha = rand() * 0.23;
      g.fillStyle = cream;
      g.fillRect(x + rand() * 110, y + rand() * 6, rand() * 285, rand() * 3.6);
    }
  }
  g.globalAlpha = 1;
  function rough(points, amount) {
    const line = new Float32Array(w + 1);
    function bridge(l, a, r, b, amp) {
      if (r - l < 2) {
        line[l] = a;
        line[r] = b;
        return;
      }
      const m = (l + r) >> 1,
        c = (a + b) * 0.5 + amp * (rand() - 0.5);
      bridge(l, a, m, c, amp * 0.6);
      bridge(m, c, r, b, amp * 0.6);
    }
    for (let i = 1; i < points.length; i++) {
      const [l, a] = points[i - 1],
        [r, b] = points[i];
      bridge(l, a, r, b, amount * ((r - l) / 200) ** 0.68);
    }
    return line;
  }
  function hills(points, top, base, roughness, light) {
    const line = rough(points, roughness);
    const color = gradient(Math.min(...line), 1130, top, base);
    g.fillStyle = color;
    for (let x = 0; x < w; x++) g.fillRect(x, Math.floor(line[x]), 1, w - line[x] + 2);
    if (light) {
      // Irregular illuminated faces along the skyline.
      const shifts = rough(
        [
          [0, 0],
          [400, 20],
          [720, -20],
          [w, 0],
        ],
        44,
      );
      for (let x = 2; x < w - 6; x++) {
        const facing = x < sunX ? 1 : -1,
          dy = (line[x + 6] - line[x - 2]) * facing;
        if (dy + rand() * 6 < 4) continue;
        const h = (rand() ** 2 * 70 + 8) * Math.min(1, dy * 0.12 + 0.25);
        g.globalAlpha = 0.2 + rand() * 0.6;
        for (let j = 0; j < h; j += 1) {
          const a = x + facing * (j * 0.75 + shifts[Math.floor(x * 0.6 + j)] * 0.3),
            y = line[x] + j + rand() * 3;
          if (y > line[Math.floor(a)]) {
            g.fillStyle = light;
            g.fillRect(a, y, 1 + rand() * 3, 2);
          }
        }
      }
      g.globalAlpha = 1;
    }
    return line;
  }
  hills(
    levels.map((n, i) => [Math.round((w * i) / 11), 813 - 163 * n]),
    "#edb99a",
    "#dc7966",
    45,
    "#ffdfb5",
  );
  hills(
    [
      [0, 657],
      [130, 579],
      [235, 697],
      [344, 665],
      [524, 785],
      [646, 742],
      [777, 808],
      [940, 780],
      [1125, 683],
      [1280, 715],
    ],
    "#756588",
    "#eda18e",
    93,
    "#ffc597",
  );
  hills(
    [
      [0, 477],
      [167, 666],
      [256, 730],
      [346, 747],
      [433, 816],
      [509, 831],
      [754, 925],
      [900, 863],
      [1100, 751],
      [1280, 640],
    ],
    "#313b67",
    "#928098",
    89,
    "#d09488",
  );
  const horizon = 916;
  g.fillStyle = gradient(horizon, 1160, "#ffd5a4", "#d38477", "#2d3760");
  g.fillRect(0, horizon, w, 364);
  for (let i = 0; i < 2300; i++) {
    let y = rand() * 250;
    g.fillStyle = rand() > 0.52 ? "#ffead075" : "#31386744";
    g.fillRect(rand() * w, horizon + y, rand() * 110, rand() * 2.5);
    if (i % 5 === 0) {
      g.fillStyle = cream;
      g.fillRect(sunX + (rand() - 0.5) * (105 + y * 0.4), horizon + y, rand() * 36, rand() * 2.8);
    }
  }
  hills(
    [
      [0, 991],
      [512, 975],
      [851, 949],
      [958, 901],
      [1054, 848],
      [1142, 830],
      [1280, 739],
    ],
    "#202948",
    "#525470",
    53,
  );
  const cliff = hills(
    [
      [0, 780],
      [150, 888],
      [268, 907],
      [339, 902],
      [406, 902],
      [478, 910],
      [531, 928],
      [551, 974],
      [642, 1011],
      [773, 1086],
      [938, 1100],
      [1094, 1146],
      [1280, 1044],
    ],
    "#151c32",
    "#0d1423",
    42,
  );
  function pine(x, y, h) {
    g.fillStyle = "#111a2d";
    g.fillRect(x, y - h, Math.max(1, h * 0.017), h + 5);
    for (let j = 1; j < 38; j++) {
      const f = j / 38,
        a = y - h + h * f,
        side = j % 2 ? 1 : -1;
      g.beginPath();
      g.moveTo(x, a - h * 0.14);
      g.lineTo(x + side * (0.055 + rand() * 0.2) * h * f, a + h * 0.05);
      g.lineTo(x, a + h * 0.04);
      g.fill();
    }
  }
  for (let i = 0; i < 600; i++) {
    const x = Math.floor(rand() * w);
    if (x < 280 || x > 560)
      pine(x, cliff[x] + 6, rand() ** 4 * (x < 280 ? (280 - x) * 0.74 : (x - 560) * 0.2) + 8);
  }
  // A figure gives scale to the view.
  g.save();
  g.translate(393, cliff[393] + 1);
  g.scale(1.32, 1.32);
  trail(0, -17, -5, 1, ink, 5);
  trail(1, -17, 6, 1, ink, 5);
  g.fillStyle = ink;
  g.fillRect(-6, -35, 13, 21);
  disk(1, -39, 5.8, ink);
  g.fillStyle = "#ff4e21";
  g.beginPath();
  g.moveTo(-6, -34);
  g.lineTo(6, -34);
  g.lineTo(11, -14);
  g.lineTo(-10, -14);
  g.fill();
  disk(-7, -26, 5, "#b83121");
  trail(4, -30, 8, -22, "#ff5f1f", 4);
  trail(-6, -32, -11, -17, ink, 4);
  g.restore();

  function label(text, x, y, size, weight = 600, font = "monospace", spacing = 0) {
    g.font = weight + " " + size + "px " + font;
    g.fillStyle = cream;
    for (const c of text) {
      g.fillText(c, x, y);
      x += g.measureText(c).width + spacing;
    }
  }
  label(String(data.year), 52, 262, 282, 700, "Arial, sans-serif", -20);
  label("THE YEAR IN TOKENS", 72, 327, 27, 600, "Arial, sans-serif", 6);
  label("TW — " + String(data.year).slice(-2) + "    /    33 ⅓ RPM", 65, 1211, 25);
  // This small printed waveform is also a miniature of the monthly totals.
  for (let i = 0; i < 72; i++) {
    const h = 5 + (levels[Math.floor(i / 6)] || 0) * rand() * 68;
    g.fillRect(909 + i * 4.2, 1197 - h / 2, 2.6, h);
  }
  // Simulated ink and paper. Bake these once for the cover and its poster.
  const pixels = g.getImageData(0, 0, w, w),
    px = pixels.data;
  for (let i = 0; i < px.length; i += 4) {
    const p = i / 4,
      x = p % w,
      y = Math.floor(p / w);
    const dot = Math.sin((x + y) * 1.31) * Math.sin((x - y) * 1.31);
    const grit = (rand() + rand() - 1) * 40 + dot * 6 + (rand() > 0.996 ? 55 : 0);
    for (let c = 0; c < 3; c++) px[i + c] += grit;
  }
  g.putImageData(pixels, 0, 0);
}

// A quiet, opt-in generative loop. One chord per month, one note per beat.
function soundtrack(data) {
  let context,
    timer,
    beat = 0;
  const levels = data.months.map((v) => (v || 0) / Math.max(1, ...data.months));
  const notes = [48, 55, 60, 62, 64, 67, 69, 72, 76, 79];
  function play() {
    const month = Math.floor(beat / 4) % 12,
      level = levels[month];
    if (level || beat % 4 === 0) {
      const base = Math.round(level * 4);
      const idx = beat % 4 ? base + [0, 3, 2, 5][beat % 4] : base;
      const osc = context.createOscillator(),
        gain = context.createGain(),
        t = context.currentTime;
      osc.frequency.value = 440 * Math.pow(2, (notes[idx] - 69) / 12);
      gain.gain.setValueAtTime(0, t);
      gain.gain.linearRampToValueAtTime(0.034 + level * 0.025, t + 0.065);
      gain.gain.exponentialRampToValueAtTime(0.0001, t + 2.6);
      osc.connect(gain).connect(context.destination);
      osc.start(t);
      osc.stop(t + 2.7);
    }
    beat++;
  }
  return async function toggle(on) {
    if (!on) {
      clearInterval(timer);
      if (context) await context.close();
      context = null;
      return;
    }
    context = new AudioContext();
    await context.resume();
    play();
    timer = setInterval(play, 520);
  };
}
