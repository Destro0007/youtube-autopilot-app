// Decides what a food quiz asks. Plain rules and dice over foods.json (USDA numbers): no AI, no server.
// A plan is an object that scene.js draws and sound.js scores.

// word on screen, unit, "more is healthier", smallest amount worth asking about
export const METRICS = {
  sugar: ['SUGAR', 'g', false, 6], kcal: ['CALORIES', '', false, 60], protein: ['PROTEIN', 'g', true, 4],
  sodium: ['SODIUM', 'mg', false, 150], fiber: ['FIBER', 'g', true, 2], vitc: ['VITAMIN C', 'mg', true, 15],
  potassium: ['POTASSIUM', 'mg', true, 200], fat: ['FAT', 'g', false, 6],
};
export const THEMES = [ // background centre, background edge, card A, card B, highlight
  ['#ff8a3d', '#c22a2a', '#fff3df', '#ffe0c2', '#ffd21f'], ['#3fb6ff', '#1c3fb0', '#eaf6ff', '#d3e9ff', '#ffe14a'],
  ['#8f6bff', '#4417a0', '#f2ecff', '#e2d6ff', '#ffd84a'], ['#2fd08a', '#07705a', '#e9fff4', '#cff7e3', '#ffe14a'],
  ['#ff6fa5', '#a5195f', '#fff0f6', '#ffd9e8', '#ffe14a'], ['#ffc12e', '#d8620b', '#fffbe8', '#ffefbd', '#fff04a'],
  ['#25c7cf', '#0b4f7a', '#e8fdff', '#cbf3f6', '#ffd84a'],
];
export const FORMATS = { versus: 'This or that', oddone: 'Find the one', rank: 'Rank five', cubes: 'Sugar cubes', equals: 'How many equal' };
export const TOPICS = { // which questions each format can ask
  versus: Object.keys(METRICS), oddone: ['sugar', 'kcal', 'protein', 'sodium', 'fiber', 'potassium'],
  rank: ['sugar', 'kcal', 'protein', 'sodium', 'potassium', 'fiber', 'fat'], cubes: ['sugar'],
  equals: ['sugar', 'kcal', 'protein', 'sodium', 'vitc', 'potassium', 'fiber'],
};
const OUTRO = 1.9;

export class Dice {
  constructor(seed) { let h = 1779033703; for (const c of String(seed)) h = Math.imul(h ^ c.charCodeAt(0), 3432918353), h = h << 13 | h >>> 19; this.s = h >>> 0; }
  next() { let t = this.s += 0x6D2B79F5; t = Math.imul(t ^ t >>> 15, t | 1); t ^= t + Math.imul(t ^ t >>> 7, t | 61); return ((t ^ t >>> 14) >>> 0) / 4294967296; }
  pick(a) { return a[Math.floor(this.next() * a.length)]; }
  shuffle(a) { a = [...a]; for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(this.next() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; }
  sample(a, n) { return this.shuffle(a).slice(0, n); }
}

const same = (a, b) => a.length === b.length && a.every((v, i) => v === b[i]);
const nice = metric => METRICS[metric][0].toLowerCase().replace(/(^| )\w/g, c => c.toUpperCase());
const signature = (fmt, metric, foods) => `${fmt}:${metric}:${[...foods].sort().join('+')}`;
export function show(metric, v) {
  const unit = METRICS[metric][1];
  const n = unit === 'g' && v < 10 ? String(+v.toFixed(1)) : Math.round(v).toLocaleString('en-US');
  return n + (metric === 'kcal' ? ' cal' : unit);
}

export function planner(FOODS) {
  const has = m => Object.keys(FOODS).filter(k => FOODS[k][m] != null);
  const val = (k, m) => FOODS[k][m];
  // Above 0 when the food that wins is the one people don't expect.
  const surprise = (m, win, lose) => (METRICS[m][2] ? -1 : 1) * (FOODS[win].halo - FOODS[lose].halo);
  const food = (key, m) => { const f = FOODS[key]; return { key, icon: f.icon, name: f.name, plural: f.plural, serving: f.serving, value: f[m], text: show(m, f[m]) }; };
  const beats = (a, b) => `${a.name} (${a.text}) beats ${b.name} (${b.text})`;

  class Picker {
    constructor(seed, history, topic) {
      this.r = new Dice(seed); this.topic = topic; this.signatures = [];
      this.used = new Set(history.flatMap(h => h.signatures || []));
      this.recent = new Set(history.slice(-5).flatMap(h => (h.foods || []).slice(0, 2)));
      this.lastMetrics = history.slice(-2).map(h => h.metric);
      this.lastFormats = history.slice(-3).map(h => h.format);
    }
    metric(fmt) {
      if (this.topic) return this.topic;
      const fresh = TOPICS[fmt].filter(m => !this.lastMetrics.includes(m));
      return this.r.pick(fresh.length ? fresh : TOPICS[fmt]);
    }
    fresh(fmt, m, foods) { return !this.used.has(signature(fmt, m, foods)); }
    take(fmt, m, foods) { const s = signature(fmt, m, foods); this.used.add(s); this.signatures.push(s); }
    pair(m, avoid, wantSurprise) {
      const ok = [], low = METRICS[m][3], names = has(m).filter(k => !avoid.has(k));
      for (const a of names) for (const b of names) {
        const va = val(a, m), vb = val(b, m), q = va / vb;
        if (va < low || vb <= 0 || q < 1.25 || q > 12 || !this.fresh('versus', m, [a, b])) continue;
        const s = surprise(m, a, b);
        if (wantSurprise ? s >= 4 : Math.abs(s) <= 6) ok.push([a, b]);
      }
      if (!ok.length) return null;
      const best = ok.filter(p => !p.some(k => this.recent.has(k)));
      const p = this.r.pick(best.length ? best : ok);
      this.take('versus', m, p);
      return p;
    }
  }

  const MAKERS = {
    versus(p) {
      const metric = p.metric('versus'), word = METRICS[metric][0], W = nice(metric), avoid = new Set(), rounds = [];
      for (let i = 0; i < 3; i++) {
        const pair = p.pair(metric, avoid, i !== 1) || p.pair(metric, avoid, false);
        if (!pair) return null;
        pair.forEach(k => avoid.add(k));
        const order = p.r.shuffle(pair);
        rounds.push({ win: order.indexOf(pair[0]), foods: order.map(k => food(k, metric)) });
      }
      const [a, b] = rounds[0].foods.map(f => f.name);
      return { metric, question: `WHICH HAS MORE ${word}?`, ...versusTimes(rounds), outro: 'DID YOU GET 3 OUT OF 3?',
        titles: [`${a} vs ${b}: Which Has More ${W}?`, `Which Has More ${W}: ${a} or ${b}?`, `Can You Get 3/3? ${a} vs ${b}`],
        answers: rounds.map(x => beats(x.foods[x.win], x.foods[1 - x.win])) };
    },
    oddone(p) {
      const metric = p.metric('oddone'), [word, , good, low] = METRICS[metric], W = nice(metric), avoid = new Set(), rounds = [], ev = [];
      let t = 0;
      for (let i = 0; i < 2; i++) {
        const free = has(metric).filter(k => !avoid.has(k)), cand = [];
        for (const target of free) {
          const v = val(target, metric);
          if (v < low * 1.4 || (good ? FOODS[target].halo < 7 : FOODS[target].halo > 3)) continue;
          const below = free.filter(k => k !== target && val(k, metric) >= v * 0.12 && val(k, metric) <= v * 0.88);
          if (below.length < 3) continue;
          for (const w of free) if (val(w, metric) >= v * 1.12 && surprise(metric, w, target) >= 3 && p.fresh('oddone', metric, [target, w])) cand.push([target, w, below]);
        }
        if (!cand.length) return null;
        const [target, w, below] = p.r.pick(cand), others = p.r.sample(below, 3);
        p.take('oddone', metric, [target, w]);
        [target, w, ...others].forEach(k => avoid.add(k));
        const four = p.r.shuffle([w, ...others]), flips = [0, 1, 2, 3].map(k => t + 4.8 + 0.55 * k);
        const order = [...others.sort((a, b) => val(a, metric) - val(b, metric)), w].map(k => four.indexOf(k)); // the winner opens last
        const flip = []; order.forEach((n, k) => flip[n] = flips[k]);
        rounds.push({ t, end: t + 9.2, target: food(target, metric), foods: four.map(k => food(k, metric)), win: four.indexOf(w), flip, reveal: flips[3] });
        ev.push([t, 'whoosh'], ...[0, 1, 2, 3].map(k => [t + 1 + k, 'tick']), ...flips.slice(0, 3).map(f => [f, 'pop']), [flips[3], 'win']);
        t += 9.2;
      }
      const tn = rounds[0].target.name;
      return { metric, question: `ONLY ONE HAS MORE ${word} THAN THIS`, rounds, end: t, events: ev, outro: 'DID YOU SPOT BOTH?',
        titles: [`Only 1 of These 4 Beats ${tn} on ${W}`, `Which One Has More ${W} Than ${tn}?`, `${tn} Loses to One of These on ${W}`],
        answers: rounds.map(r => beats(r.foods[r.win], r.target)) };
    },
    rank(p) {
      const metric = p.metric('rank'), [word, , , low] = METRICS[metric], W = nice(metric), names = has(metric).filter(k => val(k, metric) >= low * 0.5);
      let five;
      for (let n = 0; n < 4000 && !five; n++) {
        const f = p.r.sample(names, 5).sort((a, b) => val(b, metric) - val(a, metric)), v = f.map(k => val(k, metric));
        if (v[0] < low * 2 || v.some((a, i) => i && v[i - 1] / a < 1.12)) continue;
        let best = -99;
        for (let i = 0; i < 2; i++) for (let j = i + 1; j < 5; j++) best = Math.max(best, surprise(metric, f[i], f[j]));
        if (best >= 5 && p.fresh('rank', metric, f) && !f.slice(0, 2).some(k => p.recent.has(k))) five = f;
      }
      if (!five) return null;
      p.take('rank', metric, five);
      let start = five;
      while (same(start, five)) start = p.r.shuffle(five);
      const flips = [0, 1, 2, 3, 4].map(k => 5 + 1.35 * k), end = flips[4] + 3, n = start.map(k => FOODS[k].name); // last place opens first
      return { metric, question: `RANK THESE BY ${word}`, end, outro: 'WAS YOUR #1 RIGHT?',
        rounds: [{ t: 0, end, foods: start.map(k => food(k, metric)), place: start.map(k => five.indexOf(k)), flip: start.map(k => flips[4 - five.indexOf(k)]), reveal: flips[4] }],
        events: [[0, 'whoosh'], ...[0, 1, 2, 3].map(k => [0.8 + k, 'tick']), ...flips.slice(0, 4).map(f => [f, 'pop']), [flips[4], 'win']],
        titles: [`Rank These 5 Foods by ${W} (Can You Get #1?)`, `What Has the Most ${W}? ${n[0]}, ${n[1]}, ${n[2]}...`, `${n[0]}, ${n[1]} or ${n[2]}: Who Wins on ${W}?`],
        answers: five.map((k, i) => `${i + 1}. ${FOODS[k].name} (${show(metric, val(k, metric))})`) };
    },
    cubes(p) { // sugar cubes, 4 g each
      const names = has('sugar').filter(k => FOODS[k].sugar >= 5.5), count = k => Math.round(FOODS[k].sugar / 4);
      let three;
      for (let i = 0; i < 2000 && !three; i++) {
        const c = p.r.sample(names, 3).sort((a, b) => FOODS[a].sugar - FOODS[b].sugar), n = c.map(count);
        if (n[0] < n[1] && n[1] < n[2] && n[2] >= 5 && p.fresh('cubes', 'sugar', c) && !p.recent.has(c[2])) three = c;
      }
      if (!three) return null;
      p.take('cubes', 'sugar', three);
      three = [three[1], three[0], three[2]]; // the biggest one last
      const rounds = [], ev = [];
      let t = 0;
      for (const k of three) {
        const n = count(k), step = Math.min(0.22, 1.7 / n), t0 = t, drops = Array.from({ length: n }, (_, i) => t0 + 2.9 + step * i), last = drops[n - 1];
        rounds.push({ t, reveal: last + 0.25, end: t + 6.6, foods: [food(k, 'sugar')], drops });
        ev.push([t, 'whoosh'], [t + 0.7, 'tick'], [t + 1.6, 'tick'], [t + 2.4, 'tick'], ...drops.map(d => [d + 0.2, 'pop']), [last + 0.35, 'win']);
        t += 6.6;
      }
      const [a, b, c] = three.map(k => FOODS[k].name);
      return { metric: 'sugar', question: 'HOW MANY SUGAR CUBES?', rounds, end: t, events: ev, outro: 'WHICH ONE SHOCKED YOU?',
        titles: [`How Many Sugar Cubes Are in ${a}?`, `Guess the Sugar: ${a}, ${b}, ${c}`, `Sugar Cubes in ${c} vs ${a}`],
        answers: three.map(k => `${FOODS[k].name}: ${show('sugar', FOODS[k].sugar)} of sugar, about ${count(k)} cube${count(k) > 1 ? 's' : ''}`) };
    },
    equals(p) {
      const metric = p.metric('equals'), [word, , , low] = METRICS[metric], W = nice(metric), avoid = new Set(), rounds = [], ev = [];
      let t = 0;
      for (let i = 0; i < 2; i++) {
        let cand = [];
        for (const small of has(metric)) for (const big of has(metric)) {
          const a = val(small, metric), b = val(big, metric), n = b / a;
          if (!FOODS[small].single || small === big || b < low || a < low * 0.25 || avoid.has(small) || avoid.has(big)) continue;
          // only pairs that come out close to a whole number
          if (n >= 2.6 && n <= 18 && Math.abs(n - Math.round(n)) / n <= 0.05 && p.fresh('equals', metric, [small, big])) cand.push([small, big, Math.round(n)]);
        }
        const notRecent = cand.filter(c => !p.recent.has(c[0]) && !p.recent.has(c[1]));
        if (notRecent.length) cand = notRecent;
        if (!cand.length) return null;
        const [small, big, n] = p.r.pick(cand), up = (a, b) => a - b;
        avoid.add(small).add(big);
        p.take('equals', metric, [small, big]);
        let half = Math.max(1, Math.round(n * 0.5));
        if (half === n) half = n - 1;
        let options = [n, half, Math.max(n + 2, Math.round(n * 1.7))].sort(up);
        if (p.r.next() < 0.5) { // so the answer isn't always the middle one
          options = (p.r.next() < 0.5 || n < 5 ? [n, n + Math.max(2, Math.round(n * 0.6)), n + Math.max(4, Math.round(n * 1.3))]
            : [n, Math.max(1, Math.round(n * 0.4)), Math.max(2, Math.round(n * 0.7))]).sort(up);
        }
        const step = Math.min(0.2, 1.8 / n), t0 = t, drops = Array.from({ length: n }, (_, k) => t0 + 4.6 + step * k), last = drops[n - 1];
        rounds.push({ t, reveal: last + 0.3, end: t + 9.2, small: food(small, metric), big: food(big, metric), n, options, drops });
        ev.push([t, 'whoosh'], ...[0, 1, 2, 3].map(k => [t0 + 0.8 + k, 'tick']), ...drops.map(d => [d + 0.15, 'pop']), [last + 0.35, 'win']);
        t += 9.2;
      }
      const { small: s, big: b } = rounds[0];
      return { metric, question: `SAME ${word}?`, rounds, end: t, events: ev, outro: 'DID YOU GET BOTH?',
        titles: [`How Many ${s.plural} Match the ${W} in ${b.name}?`, `${b.name} = ? ${s.plural} (${W})`, `Guess How Many ${s.plural} Equal This`],
        answers: rounds.map(r => `About ${r.n} ${r.small.plural.toLowerCase()} have the same ${metric === 'vitc' ? 'vitamin C' : word.toLowerCase()} as ${r.big.name.toLowerCase()} (${r.big.text})`) };
    },
  };

  // Returns a plan, or null when this format and topic have no unused question left.
  return function makePlan(seed, { history = [], format, topic, theme } = {}) {
    const usable = Object.keys(FORMATS).filter(f => (!format || f === format) && (!topic || TOPICS[f].includes(topic)));
    if (!usable.length) return null;
    let plan, p, f;
    for (let attempt = 0; attempt < 60 && !plan; attempt++) {
      p = new Picker(`${seed}/${attempt}`, history.slice(attempt * 5), topic); // older questions may come back in the end
      const fresh = usable.filter(x => !p.lastFormats.includes(x));
      f = p.r.pick(fresh.length ? fresh : usable);
      plan = MAKERS[f](p);
    }
    if (!plan) return null;
    const { titles, ...rest } = plan, last = history.length ? history[history.length - 1].theme : -1;
    const themeId = theme ?? p.r.pick(THEMES.map((_, i) => i).filter(i => i !== last));
    const keys = [...new Set(plan.rounds.flatMap(x => [x.target, ...(x.foods || []), x.small, x.big]).filter(Boolean).map(x => x.key))];
    const fits = titles.filter(s => s.length <= 90);
    return finish({ ...rest, format: f, theme: themeId, word: METRICS[plan.metric][0], foods: keys, signatures: p.signatures, seed: String(seed),
      footer: 'FOLLOW FOR MORE FOOD QUIZZES', title: p.r.pick(fits.length ? fits : ['Can You Beat This Food Quiz?']),
      description: `${p.r.pick(['How many did you get right?', 'Tell me your score in the comments.', 'Which answer surprised you most?'])}\n\nAnswers:\n${plan.answers.join('\n')}\n\n`
        + `Servings compared:\n${keys.map(k => `- ${FOODS[k].name}: ${FOODS[k].serving} (${FOODS[k].grams} g)`).join('\n')}\n\n`
        + 'Numbers: USDA National Nutrient Database for Standard Reference, Release 28. Real food varies by brand, size and recipe. This is a quiz, not nutrition advice.\n\n#Shorts #food #quiz',
      tags: ['food quiz', 'food facts', 'guess the food', 'nutrition facts', ...keys.slice(0, 6).map(k => FOODS[k].name.toLowerCase())] });
  };
}

function versusTimes(rounds) {
  const events = [];
  rounds.forEach((r, i) => {
    const t = i * 6;
    Object.assign(r, { t, reveal: t + 3.6, end: t + 6 });
    events.push([t, 'whoosh'], ...[0, 1, 2].map(k => [t + 0.6 + k, 'tick']), [t + 3.6, 'win']);
  });
  return { rounds, events, end: rounds.length * 6 };
}
function finish(plan) {
  return { ...plan, colors: THEMES[plan.theme], duration: plan.end + OUTRO, events: [...plan.events, [plan.end, 'whoosh']].sort((a, b) => a[0] - b[0]) };
}

// "1,200 km" -> 1200. NaN when the text doesn't start with a number (a currency sign in front is fine).
export const amount = s => { const m = String(s).trim().replace(/^[^\d-]{1,3}/, '').match(/^-?[\d,]*\.?\d+/); return m ? parseFloat(m[0].replace(/,/g, '')) : NaN; };

// A quiz the person typed in: rounds of two things, each {name, value, art, note}. The bigger or the smaller number wins.
export function customPlan({ question, rounds, lower, theme = 2, footer, id }) {
  const list = rounds.map((pair, i) => {
    const v = pair.map(s => amount(s.value));
    return { win: (lower ? v[0] < v[1] : v[0] > v[1]) ? 0 : 1,
      foods: pair.map((s, j) => ({ icon: `own${i}${j}`, name: s.name.trim(), serving: (s.note || '').trim(), value: v[j], text: s.value.trim() })) };
  });
  const q = question.trim().toUpperCase(), n = list.length, [a, b] = list[0].foods.map(f => f.name);
  const nameIt = question.trim().replace(/\?*$/, '?');
  return finish({ format: 'versus', theme, ...versusTimes(list), question: q, custom: true, seed: String(id),
    art: Object.fromEntries(rounds.flatMap((pair, i) => pair.map((s, j) => [`own${i}${j}`, s.art]))),
    outro: n > 1 ? `DID YOU GET ${n} OUT OF ${n}?` : 'DID YOU GET IT RIGHT?', footer: (footer || 'FOLLOW FOR MORE QUIZZES').toUpperCase(),
    title: `${a} vs ${b}: ${nameIt}`.slice(0, 90), tags: ['quiz', 'this or that', ...list.flatMap(r => r.foods.map(f => f.name.toLowerCase())).slice(0, 8)],
    description: `How many did you get right?\n\nAnswers:\n${list.map(r => { const w = r.foods[r.win], l = r.foods[1 - r.win]; return `${w.name} (${w.text}), not ${l.name} (${l.text})`; }).join('\n')}\n\n#Shorts #quiz` });
}
