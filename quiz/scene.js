// Draws one frame of a plan (see plan.js) at a given second. The preview and video.js both step through it.
export const W = 1080, H = 1920;
let x, P, IMG = {}, BG, RAYS, CUBE, last = 0;
const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v)), mix = (a, b, k) => a + (b - a) * k;
const out = k => 1 - Math.pow(1 - clamp(k), 3);
const back = k => { k = clamp(k); return 1 + 2.7 * Math.pow(k - 1, 3) + 1.7 * Math.pow(k - 1, 2); };
const rnd = i => { const s = Math.sin(i * 127.1 + 11.7) * 43758.5453; return s - Math.floor(s); };
const INK = '#2a1638';

function text(s, cx, cy, size, {fill = '#fff', stroke = INK, width, max = 1000, align = 'center'} = {}) {
  x.font = `${size}px L`;
  const w = x.measureText(s).width;
  if (w > max) { size *= max / w; x.font = `${size}px L`; }
  x.textAlign = align; x.textBaseline = 'middle'; x.lineJoin = 'round';
  if (width === undefined) width = size * 0.2;
  if (width) { x.strokeStyle = stroke; x.lineWidth = width; x.strokeText(s, cx, cy + size * 0.05); }
  x.fillStyle = fill; x.fillText(s, cx, cy);
}
function lines(s, size, max, most = 9) { // breaks a sentence into balanced lines
  x.font = `${size}px L`;
  const words = s.split(' '), total = x.measureText(s).width, n = Math.min(most, Math.ceil(total / max)), res = [];
  let cur = '';
  for (const w of words) {
    const t = cur ? cur + ' ' + w : w;
    if (cur && x.measureText(t).width > Math.max(total / n * 1.08, max * 0.45) && res.length < n - 1) { res.push(cur); cur = w; } else cur = t;
  }
  return [...res, cur];
}
function box(cx, cy, w, h, r, fill) {
  x.fillStyle = INK; x.beginPath(); x.roundRect(cx - w / 2 - 7, cy - h / 2 - 7, w + 14, h + 26, r + 7); x.fill();
  x.fillStyle = fill; x.beginPath(); x.roundRect(cx - w / 2, cy - h / 2, w, h, r); x.fill();
}
function icon(f, cx, cy, s, rot = 0, a = 1) {
  if (s <= 1) return;
  x.save(); x.globalAlpha *= a; x.translate(cx, cy); x.rotate(rot); x.drawImage(IMG[f.icon], -s / 2, -s / 2, s, s); x.restore();
}
function at(cx, cy, s, rot, fn) { x.save(); x.translate(cx, cy); x.rotate(rot); x.scale(s, s); fn(); x.restore(); }

function background(t) {
  x.drawImage(BG, 0, 0);
  x.save(); x.translate(W / 2, 900); x.rotate(t * 0.12); x.globalAlpha = 0.16; x.drawImage(RAYS, -1200, -1200, 2400, 2400); x.restore();
  for (let i = 0; i < 9; i++) {
    const y = (rnd(i) * 2100 - t * (30 + 40 * rnd(i + 50)) % 2100 + 4200) % 2100 - 90;
    icon({icon: P.icons[i % P.icons.length]}, rnd(i + 20) * W, y, 90 + 70 * rnd(i + 9), Math.sin(t + i) * 0.4, 0.16);
  }
}
function header(t, first) {
  const parts = P.header, k = first ? 1 : back((t + 0.05) / 0.4), pulse = 1 + 0.02 * Math.sin(t * 6);
  let y = parts.length > 1 ? 200 : 250;
  for (const p of parts) {
    at(W / 2, y, k * pulse, -0.02, () => text(p, 0, 0, 112, {fill: (P.custom ? parts.length > 1 && p === parts[1] : p.includes(P.word)) ? P.colors[4] : '#fff', max: 960, width: 26}));
    y += 118;
  }
}
function clock(r, t, cx, cy, from) { // countdown ring until the reveal
  const n = Math.ceil(r.think - t), k = back((t - from) / 0.3);
  if (t < from || t > r.think) return false;
  at(cx, cy, k * (1 + 0.14 * Math.pow(1 - ((r.think - t) % 1 || 1), 1) * 0.6), 0, () => {
    x.fillStyle = INK; x.beginPath(); x.arc(0, 0, 104, 0, 7); x.fill();
    x.strokeStyle = P.colors[4]; x.lineWidth = 20; x.lineCap = 'round';
    x.beginPath(); x.arc(0, 0, 84, -Math.PI / 2, -Math.PI / 2 + 2 * Math.PI * clamp((r.think - t) / (r.think - from))); x.stroke();
    text(String(n), 0, 4, 112, {width: 0});
  });
  return true;
}
function number(f, k) { // counts up to the exact text on the plan
  if (k >= 1) return f.text;
  const m = f.text.match(/\d[\d.,]*/);
  if (!m || f.value < 0) return f.text;
  const d = m[0].includes('.') ? 1 : 0, v = (f.value * out(k)).toFixed(d);
  return f.text.slice(0, m.index) + (m[0].includes(',') ? v.replace(/\B(?=(\d{3})+(?!\d))/g, ',') : v) + f.text.slice(m.index + m[0].length);
}
function confetti(t) {
  if (t < 0 || t > 1.8) return;
  const col = ['#ffd21f', '#ff4d6d', '#3fd0ff', '#5ee07a', '#fff'];
  for (let i = 0; i < 70; i++) {
    const a = rnd(i) * 6.283, v = 500 + 900 * rnd(i + 100), px = W / 2 + Math.cos(a) * v * t, py = 860 + Math.sin(a) * v * t - 420 * t + 1100 * t * t;
    x.save(); x.translate(px, py); x.rotate(i + t * 9 * (rnd(i + 5) - 0.5)); x.globalAlpha = clamp((1.8 - t) * 2);
    x.fillStyle = col[i % 5]; x.fillRect(-13, -8, 26, 16 * Math.abs(Math.cos(t * 8 + i))); x.restore();
  }
}
const GREEN = '#3ddc6a', RED = '#ff5a5a';
function badge(cx, cy, good, k) {
  at(cx, cy, back(k), 0, () => {
    x.fillStyle = INK; x.beginPath(); x.arc(0, 0, 56, 0, 7); x.fill();
    x.fillStyle = good ? GREEN : RED; x.beginPath(); x.arc(0, 0, 46, 0, 7); x.fill();
    x.strokeStyle = '#fff'; x.lineWidth = 15; x.lineCap = 'round'; x.lineJoin = 'round'; x.beginPath();
    if (good) { x.moveTo(-20, 2); x.lineTo(-6, 17); x.lineTo(22, -15); } else { x.moveTo(-16, -16); x.lineTo(16, 16); x.moveTo(16, -16); x.lineTo(-16, 16); }
    x.stroke();
  });
}
function nameLines(f, cx, cy, size, max, col = INK) {
  const l = lines(f.name.toUpperCase(), size, max);
  l.forEach((s, i) => text(s, cx, cy + (i - (l.length - 1) / 2) * size * 1.02, size, {fill: col, width: 0, max}));
  return l.length;
}

const DRAW = {
  versus(r, t, first) {
    const R = r.reveal - r.t, ys = [640, 1200];
    r.foods.forEach((f, i) => {
      const k = first ? 1 : back((t - i * 0.08) / 0.4), win = i === r.win, on = clamp((t - R) / 0.3), s = win ? 1 + 0.035 * back(on) : 1 - 0.05 * on;
      at(W / 2 + (1 - k) * (i ? 1100 : -1100), ys[i], s, 0, () => {
        box(0, 0, 960, 500, 54, t > R + 0.55 ? (win ? '#c9ffd6' : '#e3dce6') : P.colors[2 + i]);
        x.globalAlpha = t > R + 0.55 && !win ? 0.6 : 1;
        icon(f, i ? 250 : -250, 0, 390 + 16 * Math.sin(t * 4 + i * 2), 0.07 * Math.sin(t * 3 + i * 3));
        const cx = i ? -215 : 215, up = out((t - R) / 0.25);
        nameLines(f, cx, mix(-30, -120, up), 84, 430);
        text(f.serving, cx, mix(110, 5, up), 42, {fill: '#7a6686', width: 0, max: 420});
        if (t > R) text(number(f, (t - R) / 0.55), cx, 120, 128, {fill: win ? '#17a84a' : '#e23d4d', width: 0, max: 430});
        x.globalAlpha = 1;
      });
      if (t > R + 0.55) badge(i ? 130 : 950, ys[i] - 235, win, (t - R - 0.55) / 0.3);
    });
    if (!clock({think: R}, t, W / 2, 922, 0.6) && t < 0.6) at(W / 2, 922, 1, -0.1, () => text('VS', 0, 0, 150, {fill: P.colors[4]}));
    confetti(t - R - 0.55);
  },
  oddone(r, t, first) {
    const R = r.reveal - r.t, k = first ? 1 : back(t / 0.4);
    at(W / 2, 545, k, 0, () => {
      box(0, 0, 900, 250, 48, P.colors[4]);
      icon(r.target, -310, 0, 210, 0.08 * Math.sin(t * 3));
      nameLines(r.target, 100, -48, 72, 600);
      text(`${r.target.serving}: ${r.target.text}`, 100, 72, 50, {fill: INK, width: 0, max: 600});
    });
    r.foods.forEach((f, i) => {
      const cx = i % 2 ? 790 : 290, cy = i < 2 ? 910 : 1350, fl = r.flip[i] - r.t, open = t > fl, win = i === r.win, on = clamp((t - fl) / 0.25);
      const kk = first ? 1 : back((t - 0.1 - i * 0.07) / 0.35), sx = open ? Math.abs(Math.cos(Math.PI * on)) || 0.01 : 1;
      const s = kk * (open && win ? 1 + 0.05 * back((t - fl) / 0.4) : 1);
      x.save(); x.translate(cx, cy); x.scale(s * Math.max(0.05, sx), s);
      box(0, 0, 450, 400, 46, open ? (win ? '#c9ffd6' : '#eadfe6') : P.colors[2 + (i === 1 || i === 2 ? 1 : 0)]);
      icon(f, 0, -62, 220, open ? 0 : 0.07 * Math.sin(t * 3 + i * 2));
      if (open) {
        text(f.name.toUpperCase(), 0, 76, 46, {fill: INK, width: 0, max: 410});
        text(f.text, 0, 144, 86, {fill: win ? '#17a84a' : '#e23d4d', width: 0, max: 410});
      } else {
        const n = nameLines(f, 0, 90, 52, 400);
        text(f.serving, 0, n > 1 ? 168 : 146, 34, {fill: '#7a6686', width: 0, max: 400});
      }
      x.restore();
      if (open) badge(cx + 195, cy - 180, win, (t - fl - 0.1) / 0.25);
    });
    clock({think: 4.8}, t, W / 2, 1130, 0.8);
    confetti(t - R);
  },
  rank(r, t) {
    const row = i => 480 + i * 218;
    const gather = 4.6;
    r.foods.forEach((f, i) => {
      const fl = r.flip[i], open = t > fl, k = back((t - fl) / 0.45), top = r.place[i] === 0;
      // unopened foods stay in the queue on the left, opened ones land in their place
      const y = open ? mix(f._y === undefined ? row(i) : f._y, row(r.place[i]), out((t - fl) / 0.45)) : row(i);
      f._d = {y, open, k, top, fl};
    });
    const order = r.foods.map((f, i) => i).sort((a, b) => r.foods[a]._d.open - r.foods[b]._d.open || r.foods[a]._d.fl - r.foods[b]._d.fl);
    if (t > gather) { // squeeze the waiting foods into the free rows
      const free = [0, 1, 2, 3, 4].filter(p => !r.foods.some((f, i) => f._d.open && r.place[i] === p));
      r.foods.map((f, i) => i).filter(i => !r.foods[i]._d.open).forEach((i, n) => {
        const f = r.foods[i], prev = f._y === undefined ? row(i) : f._y;
        f._d.y = f._y = mix(prev, row(free[n]), 0.22);
      });
    }
    for (const i of order) {
      const f = r.foods[i], d = f._d, s = d.open ? 1 + 0.06 * Math.sin(Math.PI * clamp((t - d.fl) / 0.45)) : 1;
      at(W / 2, d.y, s * (d.top && d.open ? 1.04 : 1), 0, () => {
        box(0, 0, 940, 186, 44, d.open ? (d.top ? P.colors[4] : '#ffffff') : P.colors[2 + i % 2]);
        icon(f, -300, 0, 158, 0.07 * Math.sin(t * 3 + i));
        if (d.open) {
          text(String(r.place[i] + 1), -420, 0, 100, {fill: INK, width: 0});
          text(f.name.toUpperCase(), -200, -4, 60, {fill: INK, width: 0, max: 390, align: 'left'});
          text(number(f, (t - d.fl) / 0.4), 440, 0, 88, {fill: d.top ? '#c22a2a' : '#17a84a', width: 0, max: 235, align: 'right'});
        } else {
          text('?', -420, 0, 100, {fill: '#b7a5c0', width: 0});
          text(f.name.toUpperCase(), -200, -28, 64, {fill: INK, width: 0, max: 620, align: 'left'});
          text(f.serving, -200, 40, 42, {fill: '#7a6686', width: 0, max: 620, align: 'left'});
        }
      });
    }
    clock({think: 4.9}, t, 930, 1540, 0.6);
    confetti(t - r.reveal);
  },
  cubes(r, t, first) {
    const f = r.foods[0], k = first ? 1 : back(t / 0.4), R = r.reveal - r.t, n = r.drops.length;
    at(W / 2, 665, k, 0, () => {
      box(0, 0, 920, 500, 54, P.colors[2]);
      icon(f, -215, 0, 420 + 16 * Math.sin(t * 4), 0.07 * Math.sin(t * 3));
      nameLines(f, 215, -70, 84, 420);
      text(f.serving, 215, 70, 46, {fill: '#7a6686', width: 0, max: 400});
      if (t > R) at(215, 170, back((t - R) / 0.3), 0, () => text(f.text, 0, 0, 104, {fill: '#e23d4d', width: 0, max: 400}));
    });
    const cols = n > 8 ? 4 : n > 4 ? 3 : n, size = n > 8 ? 150 : n > 4 ? 180 : 200, base = 1510 - size / 2;
    x.fillStyle = 'rgba(42,22,56,.35)'; x.beginPath(); x.ellipse(430, 1520, 380, 40, 0, 0, 7); x.fill();
    r.drops.forEach((d, i) => {
      const q = (t - (d - r.t)) / 0.24;
      if (q <= 0) return;
      const row = Math.floor(i / cols), inRow = Math.min(cols, n - row * cols), px = (n > 8 ? 390 : 440) + (i % cols - (inRow - 1) / 2) * size * 1.02;
      const py = base - row * size * 0.86, y = q < 1 ? mix(-200, py, q * q) : py - 16 * Math.sin(Math.PI * clamp((q - 1) / 0.8));
      x.drawImage(CUBE, px - size / 2, y - size / 2, size * 1.12, size * 1.12);
    });
    if (t < r.drops[0] - r.t) {
      at(430, 1220, 1 + 0.06 * Math.sin(t * 7), 0, () => text('?', 0, 0, 380, {fill: P.colors[4]}));
      clock({think: r.drops[0] - r.t}, t, 900, 1450, 0.6);
    } else {
      const done = r.drops.filter(d => t > d - r.t + 0.2).length;
      at(890, 1330, 1 + 0.3 * Math.pow(1 - clamp((t - R) / 0.4), 2) * (t > R), 0, () => text('x' + done, 0, 0, 190, {fill: P.colors[4], max: 260}));
    }
    confetti(t - R);
  },
  equals(r, t, first) {
    const k = first ? 1 : back(t / 0.4), T = r.drops[0] - r.t - 0.1, R = r.reveal - r.t, small = r.small.plural;
    at(W / 2, 560, k, 0, () => {
      box(0, 0, 940, 330, 50, P.colors[2]);
      icon(r.big, -290, 0, 290, 0.06 * Math.sin(t * 3));
      nameLines(r.big, 145, -62, 80, 580);
      text(r.big.serving, 145, 48, 44, {fill: '#7a6686', width: 0, max: 560});
      text(r.big.text + ' ' + P.word.toLowerCase().replace(' c', ' C').replace('calories', ''), 145, 112, 54, {fill: '#e23d4d', width: 0, max: 560});
    });
    at(W / 2, 800, 1 + 0.02 * Math.sin(t * 6), 0, () => text(t > R ? `= ABOUT ${r.n} ${small.toUpperCase()}` : `= HOW MANY ${small.toUpperCase()}?`, 0, 0, 84, {fill: P.colors[4], max: 980}));
    if (t < T) {
      icon(r.small, W / 2 - 40, 1050, 330 * (first ? 1 : back((t - 0.1) / 0.4)), 0.1 * Math.sin(t * 5));
      text(`1 = ${r.small.serving}`, W / 2 - 40, 1240, 46, {max: 700});
      r.options.forEach((o, i) => at(230 + i * 310, 1400, first ? 1 : back((t - 0.25 - i * 0.12) / 0.35), 0, () => {
        box(0, 0, 270, 170, 42, P.colors[3]); text(String(o), 0, 2, 120, {fill: INK, width: 0, max: 240});
      }));
      clock({think: T}, t, 900, 1090, 0.7);
    } else {
      const n = r.n, cols = n <= 4 ? 2 : n <= 9 ? 3 : 4, rows = Math.ceil(n / cols), size = Math.min(660 / rows, 860 / cols, 300);
      r.drops.forEach((d, i) => {
        const q = (t - (d - r.t)) / 0.25; if (q <= 0) return;
        const row = Math.floor(i / cols), inRow = Math.min(cols, n - row * cols);
        icon(r.small, W / 2 - 20 + (i % cols - (inRow - 1) / 2) * size * 1.05, 1210 + (row - (rows - 1) / 2) * size, size * 0.94 * back(q), 0.12 * Math.sin(t * 4 + i));
      });
    }
    confetti(t - R);
  },
};
function outro(t) {
  const l = lines(P.outro, 130, 900);
  l.forEach((s, i) => at(W / 2, 640 + i * 140, back((t - i * 0.06) / 0.35), -0.03, () => text(s, 0, 0, 130, {fill: i % 2 ? P.colors[4] : '#fff', max: 960})));
  at(W / 2, 1090, back((t - 0.25) / 0.4), 0.02, () => { box(0, 0, 820, 170, 50, P.colors[4]); text('COMMENT YOUR SCORE', 0, 4, 78, {fill: INK, width: 0, max: 760}); });
  at(W / 2, 1300, back((t - 0.45) / 0.4), 0, () => text(P.footer, 0, 0, 58, {max: 900}));
  P.icons.slice(0, 5).forEach((ic, i) => icon({icon: ic}, 190 + i * 175, 380 + 22 * Math.sin(t * 5 + i), 170 * back((t - i * 0.05) / 0.4)));
}
export function shot(ctx, t) {
  x = ctx;
  if (t < last) for (const r of P.rounds) for (const f of r.foods || []) delete f._y; // the ranking remembers where its rows were
  last = t;
  background(t);
  if (t >= P.end) outro(t - P.end);
  else {
    const i = P.rounds.findIndex(r => t < r.end), r = P.rounds[i];
    header(t, true);
    DRAW[P.format](r, t - r.t, i === 0);
    if (P.rounds.length > 1) P.rounds.forEach((_, j) => {
      x.fillStyle = INK; x.beginPath(); x.arc(W / 2 + (j - (P.rounds.length - 1) / 2) * 52, 108, 19, 0, 7); x.fill();
      x.fillStyle = j < i ? GREEN : j === i ? P.colors[4] : '#fff8'; x.beginPath(); x.arc(W / 2 + (j - (P.rounds.length - 1) / 2) * 52, 108, 12, 0, 7); x.fill();
    });
  }
  x.fillStyle = INK; x.fillRect(0, 0, W, 12); x.fillStyle = P.colors[4]; x.fillRect(0, 0, W * t / P.duration, 12);
}
const svg = body => URL.createObjectURL(new Blob([`<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="640" height="640" viewBox="0 0 32 32">${body}</svg>`], {type: 'image/svg+xml'}));
async function picture(url, crop) {
  const im = new Image(), o = new OffscreenCanvas(640, 640), g = o.getContext('2d');
  im.src = url;
  await im.decode();
  if (url.startsWith('blob:')) URL.revokeObjectURL(url);
  if (crop) { // a photo becomes a rounded square with an ink border
    const s = Math.min(im.width, im.height);
    g.beginPath(); g.roundRect(20, 20, 600, 600, 90); g.save(); g.clip();
    g.drawImage(im, (im.width - s) / 2, (im.height - s) / 2, s, s, 20, 20, 600, 600);
    g.restore(); g.strokeStyle = INK; g.lineWidth = 20; g.stroke();
  } else g.drawImage(im, 0, 0, 640, 640);
  return o;
}
async function own(art) { // an emoji or a photo the person chose
  if (/^(data|blob):/.test(art)) return picture(art, true);
  const o = new OffscreenCanvas(640, 640), g = o.getContext('2d');
  g.textAlign = 'center'; g.textBaseline = 'middle';
  let size = 500; g.font = `${size}px sans-serif`;
  size *= Math.min(1, 620 / g.measureText(art).width); g.font = `${size}px sans-serif`;
  g.fillStyle = INK; g.fillText(art, 320, 350);
  return o;
}
export async function load(ctx, plan, icons) {
  const img = {};
  x = ctx;
  await document.fonts.load('20px L');
  const names = [...new Set(plan.rounds.flatMap(r => [r.target, ...(r.foods || []), r.small, r.big].filter(Boolean).map(f => f.icon)))];
  await Promise.all(names.map(async k => { img[k] = plan.art ? await own(plan.art[k]) : await picture(svg(icons[k])); }));
  P = {...plan, icons: names}; IMG = img; last = 0;
  P.header = lines(P.question, 112, 960, 2);
  BG = new OffscreenCanvas(W, H); let g = BG.getContext('2d'), gr = g.createRadialGradient(W / 2, 860, 60, W / 2, 900, 1250);
  gr.addColorStop(0, P.colors[0]); gr.addColorStop(1, P.colors[1]); g.fillStyle = gr; g.fillRect(0, 0, W, H);
  RAYS = new OffscreenCanvas(1200, 1200); g = RAYS.getContext('2d'); g.translate(600, 600); g.fillStyle = '#fff';
  for (let i = 0; i < 14; i++) { g.beginPath(); g.moveTo(0, 0); g.arc(0, 0, 600, i * Math.PI / 7, i * Math.PI / 7 + Math.PI / 14); g.fill(); }
  CUBE = new OffscreenCanvas(224, 224); g = CUBE.getContext('2d');
  const face = (pts, col) => { g.fillStyle = col; g.strokeStyle = INK; g.lineWidth = 7; g.lineJoin = 'round'; g.beginPath(); pts.forEach((p, i) => i ? g.lineTo(...p) : g.moveTo(...p)); g.closePath(); g.fill(); g.stroke(); };
  face([[10, 56], [156, 56], [156, 206], [10, 206]], '#ffffff'); face([[10, 56], [58, 12], [204, 12], [156, 56]], '#f4f1ff'); face([[156, 56], [204, 12], [204, 160], [156, 206]], '#d5cdea');
  g.fillStyle = '#e6e0f3'; for (let i = 0; i < 26; i++) g.fillRect(24 + rnd(i) * 118, 70 + rnd(i + 40) * 122, 6, 6);
}
