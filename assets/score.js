"use strict";

// Twelve bars in D-flat. Each month's volume picks the top note and density.
// Both offline and live playback use the audio clock. Seeking keeps the tails of
// notes that straddle the cut, including those that began in the preceding bar.
function createScore(ctx, months, duration, offset = 0) {
  const start = ctx.currentTime;
  const remaining = duration - offset;
  if (!(remaining > 0)) return { stop() {} };
  const bus = ctx.createGain();
  bus.connect(ctx.destination);
  const volume = bus.gain;
  const master = 1.7;
  volume.setValueAtTime(0, start);
  volume.linearRampToValueAtTime(master, start + Math.min(0.14, remaining / 4));
  volume.setValueAtTime(master, start + remaining - Math.min(3.2, remaining / 2));
  volume.linearRampToValueAtTime(0, start + remaining);

  // Synthesize a small sampler once per context. The seed makes the brushes
  // identical on every replay. Compact mono samples also work on mobile.
  let seed = 197;
  function sample(seconds, fn) {
    const rate = 24000;
    const buffer = ctx.createBuffer(1, Math.ceil(rate * seconds), rate);
    const data = buffer.getChannelData(0);
    for (let i = 0; i < data.length; ++i) {
      const t = i / rate;
      data[i] = fn(t) * Math.min(1, t * 360, (seconds - t) * 24);
    }
    return buffer;
  }
  const { sin, exp, PI } = Math;
  const key = sample(3.5, (t) => {
    const x = t * 2 * PI * 261.626;
    return (
      (1 - exp(-195 * t)) *
      (exp(-1.72 * t) * (0.72 * sin(x) + 0.28 * sin(1.002 * x)) +
        exp(-3.6 * t) * (0.29 * sin(2.002 * x) + 0.15 * sin(3.005 * x)) +
        exp(-11 * t) * 0.11 * sin(5.014 * x))
    );
  });
  const pad = sample(4.5, (t) => {
    const x = t * 2 * PI * 261.626;
    return (
      (1 - exp(-2.8 * t)) *
      exp(-0.83 * t) *
      Math.min(1, 4.5 - t) *
      (sin(x) + 0.38 * sin(1.005 * x) + 0.29 * sin(2.002 * x) + 0.11 * sin(2.991 * x))
    );
  });
  const bass = sample(2.6, (t) => {
    const x = t * 2 * PI * 65.406;
    return (1 - exp(-47 * t)) * exp(-1.7 * t) * (sin(x) + 0.36 * sin(2 * x) + 0.11 * sin(3 * x));
  });
  const kick = sample(0.36, (t) => sin(2 * PI * (51 * t + 2.2 * (1 - exp(-35 * t)))) * exp(-15 * t));
  let previous = 0;
  const brush = sample(0.25, (t) => {
    seed = (Math.imul(1664525, seed) + 1013904223) >>> 0;
    const n = seed / 2147483648 - 1,
      v = n - previous;
    previous = n;
    return v * exp(-31 * t);
  });

  const sources = [];
  const lanes = [-0.6, -0.3, 0, 0.28, 0.55].map((pan) => {
    const lane = ctx.createStereoPanner();
    lane.pan.value = pan;
    lane.connect(bus);
    return lane;
  });
  function play(buffer, time, shift, gain, lane = 2) {
    const rate = 2 ** (shift / 12);
    const skip = Math.max(0, offset - time) * rate;
    if (time >= duration || skip >= buffer.duration) return;
    const note = ctx.createBufferSource(),
      amp = ctx.createGain();
    note.buffer = buffer;
    note.playbackRate.value = rate;
    amp.gain.value = gain;
    note.connect(amp).connect(lanes[lane]);
    note.start(start + Math.max(0, time - offset), skip);
    note.stop(start + remaining);
    sources.push(note);
  }

  const chords = [
    [37, 53, 56, 60, 63],
    [32, 51, 56, 60, 65],
    [34, 53, 56, 61, 65],
    [30, 53, 58, 61, 68],
    [37, 53, 56, 60, 65],
    [36, 51, 56, 60, 63],
    [34, 53, 56, 61, 65],
    [30, 53, 58, 61, 68],
    [39, 54, 58, 61, 65],
    [34, 53, 56, 61, 65],
    [32, 51, 56, 61, 63],
    [37, 53, 56, 61, 65],
  ];
  const beat = 0.72,
    bar = beat * 4;
  const peak = Math.max(1, ...months);
  const count = Math.ceil((duration - Math.min(1.2, duration / 2)) / bar);
  for (let i = Math.max(0, Math.floor((offset - 8) / bar)); i < count; i++) {
    const month = i % 12,
      level = Math.sqrt((months[month] || 0) / peak);
    const last = i === count - 1;
    const [root, ...chord] = chords[last ? 11 : month];
    const t = i * bar;
    const accent = Math.round(level * 3);
    const phrase = i % 4;
    const open = i >= 2 && !last;
    play(bass, t, root - 36, 0.165);
    for (let j = 0; j < 3; j++) {
      play(pad, t + j * 0.032, chord[j] - 60, 0.072, [0, 4, 2][j]);
      play(key, t + j * 0.029, chord[j] - 60, 0.052, [1, 2, 3][j]);
    }
    function pluck(at, midi, weight) {
      play(key, t + at * beat, midi - 60, weight, 3);
      play(key, t + (at + 0.75) * beat, midi - 60, weight * 0.19, 0);
      play(key, t + (at + 1.5) * beat, midi - 60, weight * 0.072, 4);
    }
    pluck(0.1, last ? 73 : chord[accent] + 12, 0.144);
    if (last) continue;
    if (level) {
      pluck(phrase === 2 ? 0.83 : 1.54, chord[(accent + 2) % 4] + (accent < 2 ? 0 : 12), 0.089);
      if (phrase !== 3) pluck(2.55, chord[1] + 12, 0.107);
      if (level > 0.52 && phrase % 2 === 0) pluck(3.54, chord[2] + 12, 0.069);
    }
    if (open) {
      play(kick, t, 0, 0.082);
      play(brush, t + beat, -9, 0.021, 1);
      play(brush, t + beat * 3, -9, 0.028, 1);
      if (phrase !== 3) play(kick, t + beat * 2.54, 0, 0.049);
      if (i >= 4) for (let j = 0; j < 4; j++) play(brush, t + (j + 0.54) * beat, 1, 0.009, 4);
    }
  }
  let stopped = false;
  return {
    stop() {
      if (stopped) return;
      stopped = true;
      const now = ctx.currentTime;
      if (now >= start + remaining) return;
      if (volume.cancelAndHoldAtTime) volume.cancelAndHoldAtTime(now);
      else {
        const value = volume.value;
        volume.cancelScheduledValues(now);
        volume.setValueAtTime(value, now);
      }
      volume.linearRampToValueAtTime(0, now + 0.035);
      for (const note of sources) note.stop(now + 0.04);
    },
  };
}
