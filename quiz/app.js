import { planner, customPlan, amount, METRICS, FORMATS, TOPICS, THEMES } from './plan.js';
import { load, shot } from './scene.js';
import { makeSound } from './sound.js';
import { canMake, makeVideo } from './video.js';
import * as yt from './youtube.js';

const $ = id => document.getElementById(id), canvas = $('screen'), ctx = canvas.getContext('2d', { alpha: false });
const el = (tag, props = {}, ...kids) => { const e = Object.assign(document.createElement(tag), props); e.append(...kids); return e; };
const get = (k, otherwise) => { try { return JSON.parse(localStorage[k]) ?? otherwise; } catch { return otherwise; } };
const put = (k, v) => { try { localStorage[k] = JSON.stringify(v); } catch { /* storage full or off: the app still works */ } };
const [FOODS, ICONS] = await Promise.all(['foods.json', 'icons.json'].map(f => fetch(f).then(r => r.json())));
const makePlan = planner(FOODS);

let tab = 'food', theme = null, plan = null, clip = null, busy = false, week = [], drawing = 0;
const history = () => get('made', []);
const remember = p => put('made', [...history(), { signatures: p.signatures, foods: p.foods.slice(0, 2), metric: p.metric, format: p.format, theme: p.theme }].slice(-500));

// ---------- Preview ----------
let clock = performance.now(), sound = null, seen = true;
new IntersectionObserver(([e]) => { seen = e.isIntersecting; }).observe(canvas);
let lastDraw = 0;
function tick(now) {
  if (plan && !busy && !drawing && seen && now - lastDraw > 30) {
    lastDraw = now;
    let t = (now - clock) / 1000;
    if (t >= plan.duration) { stopSound(); clock = now; t = 0; }
    shot(ctx, t);
  }
  requestAnimationFrame(tick);
}
function stopSound() {
  if (sound) { sound.close(); sound = null; }
  $('play').textContent = 'Play with sound';
}
$('play').onclick = () => {
  if (sound) return stopSound();
  sound = new AudioContext();
  const s = sound.createBufferSource();
  s.buffer = makeSound(plan); s.connect(sound.destination); s.start();
  clock = performance.now();
  $('play').textContent = 'Stop sound';
};
async function present(p) { // puts a plan on the preview
  drawing++;
  try { await load(ctx, p, ICONS); plan = p; stopSound(); clock = performance.now(); } finally { drawing--; }
}

// ---------- Messages ----------
function fail(e) { const m = typeof e === 'string' ? e : e.message; $('error').textContent = m; $('error').hidden = !m; if (m) $('error').scrollIntoView({ block: 'nearest' }); }
function notice(text, bad) { $('notice').textContent = text; $('notice').className = bad ? 'bad' : ''; $('notice').hidden = !text; }
function step(text, k) { $('working').hidden = !text; $('step').textContent = text; $('bar').value = k || 0; }
function setBusy(on) {
  busy = on;
  document.querySelectorAll('main button, main input, main select, main textarea, nav button, #sign').forEach(b => { b.disabled = on; });
  if (!on) { step(''); clock = performance.now(); showRounds(); }
}
addEventListener('beforeunload', e => { if (busy) e.preventDefault(); });

// ---------- Food quiz ----------
for (const [k, v] of Object.entries(FORMATS)) $('format').append(el('option', { value: k, textContent: v }));
function topics() {
  const old = $('topic').value, list = $('format').value ? TOPICS[$('format').value] : Object.keys(METRICS);
  $('topic').replaceChildren(el('option', { value: '', textContent: 'Any topic' }), ...list.map(m => el('option', { value: m, textContent: METRICS[m][0][0] + METRICS[m][0].slice(1).toLowerCase().replace(' c', ' C') })));
  $('topic').value = list.includes(old) ? old : '';
}
const options = () => ({ history: history(), format: $('format').value, topic: $('topic').value, theme: theme ?? undefined });
async function newFood() {
  clearClip();
  const p = makePlan(crypto.randomUUID(), options());
  if (!p) return fail('You have used every question of this kind. Pick another type or topic.');
  await present(p);
}
$('format').onchange = () => { topics(); newFood(); };
$('topic').onchange = $('another').onclick = () => newFood();

// ---------- My own quiz ----------
const EXAMPLE = { question: 'Which one is taller?', lower: '', footer: 'Follow for more quizzes', rounds: [
  [{ name: 'Tokyo Tower', value: '333 m', art: '🗼' }, { name: 'Statue of Liberty', value: '93 m', art: '🗽' }],
  [{ name: 'Elephant', value: '3.3 m', art: '🐘' }, { name: 'Giraffe', value: '5.5 m', art: '🦒' }],
  [{ name: 'Mount Everest', value: '8,849 m', art: '🏔️' }, { name: 'Mount Fuji', value: '3,776 m', art: '🗻' }]] };
let own = get('own', EXAMPLE);
$('question').value = own.question; $('lower').value = own.lower; $('footer').value = own.footer;
function field(thing, key, props, label) {
  const i = el('input', { type: 'text', value: thing[key] || '', autocomplete: 'off', ...props });
  i.setAttribute('aria-label', label);
  i.oninput = () => { thing[key] = i.value; ownChanged(); };
  return i;
}
async function shrink(file) { // photos are cropped to a small square before they are kept
  const im = await createImageBitmap(file), s = Math.min(im.width, im.height), c = el('canvas', { width: 640, height: 640 });
  c.getContext('2d').drawImage(im, (im.width - s) / 2, (im.height - s) / 2, s, s, 0, 0, 640, 640);
  return c.toDataURL('image/jpeg', 0.85);
}
function showRounds() {
  $('rounds').replaceChildren(...own.rounds.map((pair, i) => el('li', {}, el('div', { className: 'top' }, `Round ${i + 1}`,
    el('button', { className: 'small', textContent: 'Remove', disabled: own.rounds.length < 2, onclick: () => { own.rounds.splice(i, 1); showRounds(); ownChanged(); } })),
  ...pair.map((thing, j) => {
    const n = `round ${i + 1}, ${j ? 'second' : 'first'} answer`, photo = thing.art.startsWith('data:');
    const file = el('input', { type: 'file', accept: 'image/*', onchange: async () => {
      if (!file.files[0]) return;
      try { thing.art = await shrink(file.files[0]); showRounds(); ownChanged(); } catch { fail('That picture could not be opened. Try a JPG or PNG.'); }
    } });
    file.setAttribute('aria-label', `Photo for ${n}`);
    return el('div', { className: 'thing' }, el('div', { className: 'art' },
      photo ? el('img', { src: thing.art, alt: '' }) : field(thing, 'art', { maxLength: 12 }, `Emoji for ${n}`),
      photo ? el('button', { className: 'small', textContent: 'Clear', onclick: () => { thing.art = '⭐'; showRounds(); ownChanged(); } }) : el('label', { className: 'photo' }, 'Photo', file)),
    field(thing, 'name', { className: 'name', maxLength: 30, placeholder: 'Name' }, `Name of ${n}`),
    field(thing, 'value', { maxLength: 12, placeholder: 'Number, like 330 m' }, `Number for ${n}`),
    field(thing, 'note', { maxLength: 24, placeholder: 'Small note' }, `Small note for ${n}`));
  }))));
  $('addRound').disabled = busy || own.rounds.length > 4;
}
$('addRound').onclick = () => { own.rounds.push([{ name: '', value: '', art: '⭐' }, { name: '', value: '', art: '🔥' }]); showRounds(); ownChanged(); };
for (const k of ['question', 'lower', 'footer']) $(k).oninput = () => { own[k] = $(k).value; ownChanged(); };
function ownProblem() {
  if (!own.question.trim()) return 'Write a question first.';
  for (const [i, pair] of own.rounds.entries()) {
    const r = `Round ${i + 1}`;
    if (pair.some(s => !s.name.trim())) return `${r} needs a name for both answers.`;
    if (pair.some(s => !s.art.trim())) return `${r} needs an emoji or a photo for both answers.`;
    if (pair.some(s => Number.isNaN(amount(s.value)))) return `${r} needs a number for both answers, such as 330 m or $20.`;
    if (amount(pair[0].value) === amount(pair[1].value)) return `${r} has the same number twice, so nobody can win.`;
  }
  return '';
}
let wait;
function ownChanged() {
  put('own', own); clearClip();
  clearTimeout(wait);
  wait = setTimeout(() => { if (tab === 'own' && !busy && !ownProblem()) present(ownPlan()); }, 500);
}
const ownPlan = () => customPlan({ ...own, theme: theme ?? 2, id: own.question });

// ---------- Colours and tabs ----------
THEMES.forEach((t, i) => {
  const b = el('button', { onclick: () => {
    theme = theme === i ? null : i; paintThemes(); clearClip();
    if (tab === 'own') { if (!ownProblem()) present(ownPlan()); } else if (plan && theme !== null) present({ ...plan, theme, colors: THEMES[theme] });
  } });
  b.style.background = `linear-gradient(135deg, ${t[0]}, ${t[1]}) border-box`;
  b.setAttribute('aria-label', ['Orange', 'Blue', 'Purple', 'Green', 'Pink', 'Yellow', 'Teal'][i]);
  $('themes').append(b);
});
const paintThemes = () => [...$('themes').children].forEach((b, i) => b.setAttribute('aria-pressed', i === theme));
paintThemes();
const TABS = ['food', 'own', 'week'];
async function open(name) {
  tab = name; clearClip();
  for (const t of TABS) { $(t).hidden = t !== name; $('tab-' + t).setAttribute('aria-selected', t === name); $('tab-' + t).tabIndex = t === name ? 0 : -1; }
  $('look').hidden = $('make').hidden = name === 'week';
  if (name === 'food') await newFood();
  if (name === 'own') { const why = ownProblem(); if (why) fail(why); else await present(ownPlan()); }
  if (name === 'week') await newWeek();
}
for (const t of TABS) {
  $('tab-' + t).onclick = () => open(t);
  $('tab-' + t).onkeydown = e => {
    const list = TABS.filter(x => !$('tab-' + x).hidden), move = { ArrowRight: 1, ArrowLeft: -1 }[e.key];
    if (move) { const to = list[(list.indexOf(t) + move + list.length) % list.length]; $('tab-' + to).focus(); open(to); }
  };
}

// ---------- Make, save, share ----------
function clearClip() { clip = null; $('done').hidden = true; fail(''); }
async function render(p, label) {
  await present(p);
  return makeVideo(canvas, p, k => step(`${label} ${Math.round(k * 100)}%`, k));
}
const fileName = p => p.title.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '').slice(0, 50) + '.mp4';
$('make').onclick = async () => {
  clearClip();
  const why = tab === 'own' && ownProblem();
  if (why) return fail(why);
  const p = tab === 'own' ? ownPlan() : plan;
  stopSound(); setBusy(true);
  try {
    const blob = await render(p, 'Making your video. Keep this page open.');
    if (!p.custom) remember(p);
    showClip({ plan: p, blob });
    if (yt.enabled) await keep();
  } catch (e) { console.error(e); fail(`The video could not be made. ${e.message}`); }
  setBusy(false);
  if (clip) $('done').scrollIntoView({ behavior: 'smooth' });
};
function showClip(c) {
  clip = c;
  clip.file = new File([c.blob], fileName(c.plan), { type: 'video/mp4' });
  $('title').value = c.title ?? c.plan.title; $('description').value = c.description ?? c.plan.description;
  $('share').hidden = !navigator.canShare?.({ files: [clip.file] });
  $('manual').textContent = $('share').hidden ? 'To post it, save it, then upload it in the YouTube app.' : 'To post it, tap Share and pick YouTube, or save it and upload it in the YouTube app.';
  $('done').hidden = false; paintSign();
}
$('save').onclick = () => { const a = el('a', { href: URL.createObjectURL(clip.blob), download: clip.file.name }); a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 60e3); };
$('share').onclick = () => navigator.share({ files: [clip.file], title: $('title').value }).catch(e => { if (e.name !== 'AbortError') fail('Your phone could not share it. Save it instead.'); });

// ---------- YouTube ----------
// Signing in leaves the page for a moment, so the finished video waits in the browser's own storage.
const keep = async () => { try { const c = await caches.open('clip'); await c.put('clip', new Response(clip.blob)); put('clip', { ...clip.plan }); } catch { /* it can be made again */ } };
const forget = async () => { delete localStorage.clip; await caches.delete('clip').catch(() => {}); };
async function restore() {
  const p = get('clip'), hit = p && await caches.match('clip').catch(() => null);
  if (!hit) return false;
  await present(p);
  showClip({ plan: p, blob: await hit.blob(), title: get('clipTitle'), description: get('clipText') });
  await forget();
  return true;
}
function paintSign() {
  const on = yt.signedIn();
  $('sign').hidden = !yt.enabled;
  $('sign').textContent = on ? 'Sign out' : 'Sign in with Google';
  $('tab-week').hidden = $('post').hidden = !yt.enabled;
  $('manual').hidden = yt.enabled;
  $('upload').textContent = on ? 'Post to YouTube' : 'Sign in to post to YouTube';
  $('schedule').textContent = on ? 'Make and schedule them' : 'Sign in to schedule them';
}
async function signIn() {
  put('back', tab); put('week', tab === 'week' ? week.map(w => w.plan) : null);
  if (clip) { put('clipTitle', $('title').value); put('clipText', $('description').value); await keep(); } else await forget();
  yt.signIn();
}
$('sign').onclick = () => { if (yt.signedIn()) { yt.signOut(); paintSign(); notice('You are signed out.'); } else signIn(); };
const local = d => new Date(d - d.getTimezoneOffset() * 60e3).toISOString().slice(0, 16);
const day = d => new Date(d).toLocaleString([], { weekday: 'short', day: 'numeric', month: 'short', hour: 'numeric', minute: '2-digit' });
$('visibility').onchange = () => {
  $('whenBox').hidden = $('visibility').value !== 'later';
  if (!$('when').value) { const d = new Date(); d.setDate(d.getDate() + 1); d.setHours(18, 0, 0, 0); $('when').value = local(d); }
};
function posted(answer, title, when) { put('posts', [{ id: answer.id, title, when: when && +when }, ...get('posts', [])].slice(0, 100)); showPosts(); }
function showPosts() {
  const list = get('posts', []);
  $('posted').hidden = !list.length;
  $('posts').replaceChildren(...list.slice(0, 14).map(p => el('li', {}, el('a', { href: `https://youtu.be/${p.id}`, textContent: p.title }), el('p', { className: 'hint', textContent: p.when > Date.now() ? `Goes public ${day(p.when)}` : 'On YouTube' }))));
}
$('upload').onclick = async () => {
  if (!yt.signedIn()) return signIn();
  fail('');
  let visibility = $('visibility').value;
  if (visibility === 'later') { visibility = new Date($('when').value); if (!(visibility > Date.now() + 5 * 60e3)) return fail('Pick a time at least five minutes from now.'); }
  const title = $('title').value.trim();
  if (!title) return fail('Give the video a title first.');
  setBusy(true);
  try {
    const answer = await yt.upload(clip.blob, { title, description: $('description').value, tags: clip.plan.tags, category: clip.plan.custom ? '24' : '27', kids: $('kids').checked, visibility },
      k => step(`Sending to YouTube ${Math.round(k * 100)}%`, k));
    posted(answer, title, visibility instanceof Date ? visibility : null);
    await forget(); clearClip();
    notice(`Posted${answer.snippet?.channelTitle ? ' to ' + answer.snippet.channelTitle : ''}. YouTube may take a few minutes to finish processing it.`);
    scrollTo({ top: 0, behavior: 'smooth' });
  } catch (e) { fail(e); }
  setBusy(false); paintSign();
};

// ---------- Plan a week ----------
function slots() { // the next days that have no scheduled video yet
  const [h, m] = ($('hour').value || '18:00').split(':').map(Number), taken = new Set(get('posts', []).filter(p => p.when).map(p => new Date(p.when).toDateString())), list = [];
  for (let i = 0; list.length < Number($('days').value); i++) {
    const d = new Date(); d.setDate(d.getDate() + i); d.setHours(h, m, 0, 0);
    if (d > Date.now() + 3600e3 && !taken.has(d.toDateString())) list.push(d);
  }
  return list;
}
const past = skip => [...history(), ...week.filter((w, i) => i !== skip).map(w => w.plan)];
async function newWeek() {
  week = [];
  const kept = get('week') || []; // the list chosen before signing in
  put('week', null);
  if (kept.length) $('days').value = kept.length;
  for (const [i, when] of slots().entries()) week.push({ when, plan: kept[i] || makePlan(crypto.randomUUID(), { history: past() }) });
  showWeek(); await present(week[0].plan);
}
function showWeek() {
  $('plans').replaceChildren(...week.map((w, i) => {
    w.row = el('p', { className: 'state hint', hidden: !w.state, textContent: w.state || '' });
    return el('li', {}, el('div', {}, el('p', { className: 'hint', textContent: day(w.when) }), el('p', { textContent: w.plan.title })),
      el('button', { className: 'small', textContent: 'Swap', disabled: busy, hidden: !!w.state, onclick: async () => { w.plan = makePlan(crypto.randomUUID(), { history: past(i) }); showWeek(); await present(w.plan); } }), w.row);
  }));
}
const reslot = () => { const s = slots(); if (s.length === week.length) { week.forEach((w, i) => { w.when = s[i]; }); showWeek(); } else newWeek(); };
$('days').onchange = $('hour').onchange = reslot;
$('schedule').onclick = async () => {
  if (!yt.signedIn()) return signIn();
  if (week.every(w => w.state)) return newWeek();
  fail(''); stopSound(); reslotLate(); setBusy(true);
  const say = (w, text) => { w.state = text; w.row.textContent = text; w.row.hidden = false; };
  const todo = week.filter(w => !w.state);
  try {
    for (const [i, w] of todo.entries()) {
      if (!yt.signedIn()) throw new Error('Your Google sign-in ran out. Sign in again to schedule the rest.');
      const n = `Video ${i + 1} of ${todo.length}:`;
      const blob = await render(w.plan, `${n} making it`);
      const answer = await yt.upload(blob, { title: w.plan.title + ' #Shorts', description: w.plan.description, tags: w.plan.tags, category: '27', kids: false, visibility: w.when }, k => step(`${n} sending it to YouTube ${Math.round(k * 100)}%`, k));
      remember(w.plan); posted(answer, w.plan.title, w.when); say(w, 'Scheduled');
    }
    notice(`All done. ${todo.length} videos are scheduled on your channel.`);
    scrollTo({ top: 0, behavior: 'smooth' });
  } catch (e) { fail(e); }
  setBusy(false); showWeek(); paintSign();
};
function reslotLate() { const s = slots(), todo = week.filter(w => !w.state); if (todo.some(w => w.when < Date.now() + 3600e3)) { todo.forEach((w, i) => { w.when = s[i]; }); showWeek(); } }

// ---------- Start ----------
topics(); showRounds(); showPosts();
const answer = yt.finishSignIn();
if (answer) notice(answer === 'ok' ? 'You are signed in. You can post to YouTube for the next hour.' : answer, answer !== 'ok');
paintSign();
if (!await canMake()) { $('make').disabled = $('schedule').disabled = true; notice('This browser cannot make videos. Open this page in an up-to-date Chrome on Android or a computer.', true); }
if (!answer || !await restore()) await open(answer && yt.enabled ? get('back', 'food') : 'food');
requestAnimationFrame(tick);
document.body.dataset.ready = '1';
