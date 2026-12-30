// Music and sound effects, calculated from scratch, so there is nothing to license.
import { Dice } from './plan.js';
const SR = 44100;
const SCALES = [[0, 2, 4, 7, 9], [0, 2, 4, 7, 11]], CHORDS = [[0, 9, 5, 7], [0, 5, 9, 7], [9, 5, 0, 7], [0, 7, 9, 5], [0, 4, 5, 7]];
const note = n => 440 * 2 ** ((n - 69) / 12);
const make = (dur, fn) => Float32Array.from({ length: Math.floor(SR * dur) }, (_, i) => fn(i / SR, i));
const tone = (freq, dur, decay, shape = [1], attack = 0.004) => make(dur, t => {
  let s = 0;
  shape.forEach((a, i) => { if (a) s += a * Math.sin(2 * Math.PI * freq * (i + 1) * t) * Math.exp(-t * decay * (1 + 0.6 * i)); });
  return s * Math.min(1, t / attack) * Math.min(1, (dur - t) / 0.01);
});
function add(track, s, at, gain = 1) {
  const i = Math.floor(at * SR), n = Math.min(s.length, track.length - i);
  for (let k = 0; k < n; k++) track[i + k] += s[k] * gain;
}

export function makeSound(plan) {
  const r = new Dice(plan.seed + '/music'), gauss = () => Math.sqrt(-2 * Math.log(1 - r.next())) * Math.cos(2 * Math.PI * r.next());
  const hiss = (dur, decay) => { let old = 0; return make(dur, t => { const v = gauss(), d = v - old; old = v; return d * Math.exp(-t * decay); }); };
  const dur = plan.duration, step = 60 / r.pick([104, 110, 116, 122, 128]) / 4, root = r.pick([55, 57, 60, 62]), chords = r.pick(CHORDS), scale = r.pick(SCALES);
  const rhythm = Array.from({ length: 16 }, () => r.next() < 0.72), tune = rhythm.map(() => r.pick(scale) + 12 * r.pick([0, 0, 1]));
  const shape = r.pick([[1, 0.5, 0.25], [1, 0, 0.35, 0, 0.12], [1, 0.15]]), music = new Float32Array(Math.floor(SR * dur)), fx = new Float32Array(music.length);
  const kick = make(0.28, t => Math.sin(2 * Math.PI * (48 * t + 9 * (1 - Math.exp(-t * 28)))) * Math.exp(-t * 13)), hat = hiss(0.05, 90), clap = hiss(0.16, 26);
  const memo = {}, voice = (...a) => memo[JSON.stringify(a)] ||= tone(...a);
  for (let i = 0; i * step < dur; i++) {
    const t = i * step, chord = chords[Math.floor(i / 16) % 4], q = i % 16;
    if (i % 4 === 0) add(music, kick, t, 0.55);
    if (i % 4 === 2) add(music, hat, t, 0.055);
    if (i % 8 === 4) add(music, clap, t, 0.075);
    if ([0, 3, 6].includes(i % 8)) add(music, voice(note(root - 24 + chord), step * 2.6, 5, [1, 0.45, 0.2]), t, 0.34);
    if (q === 0) for (const n of [0, [0, 5, 7].includes(chord) ? 4 : 3, 7]) add(music, voice(note(root + chord + n), step * 16, 1.1, [1, 0.3], 0.05), t, 0.05);
    if (rhythm[q] && i % 2 === 0 || q === 3 || q === 11) add(music, voice(note(root + 12 + tune[q]), 0.4, 9, shape), t, 0.15);
  }
  const win = new Float32Array(SR), tick = tone(1250, 0.07, 60, [1, 0.5]).map(v => v * 0.42), raw = Array.from({ length: SR * 0.4 }, gauss);
  [76, 79, 84, 88].forEach((n, i) => add(win, tone(note(n), 0.6, 7, [1, 0.4, 0.2]), i * 0.065, 0.42));
  add(tick, tone(620, 0.07, 45), 0, 0.3);
  let sum = 0;
  const whoosh = Float32Array.from(raw, (v, i) => { sum += v - (raw[i - 24] || 0); return sum / 24 * Math.sin(Math.PI * i / raw.length) ** 2 * 1.2; });
  const sfx = { whoosh, tick, win, pop: tone(520, 0.09, 34, [1, 0.3]).map(v => v * 0.6) };
  for (const [t, name] of plan.events) add(fx, sfx[name], t, 0.8);
  let peak = 0;
  const mix = music.map((m, i) => { const v = Math.tanh((m * 0.62 + fx[i]) * Math.min(1, Math.max(0, (dur - i / SR) / 0.35)) * 1.5); peak = Math.max(peak, Math.abs(v)); return v; });
  const buffer = new AudioBuffer({ length: mix.length, sampleRate: SR, numberOfChannels: 1 });
  buffer.copyToChannel(mix.map(v => v * 0.89 / peak), 0);
  return buffer;
}
