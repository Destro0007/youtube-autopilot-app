import { seal } from "./seal.js";

const $ = (id) => document.getElementById(id);
const LS = localStorage, SS = sessionStorage;
const REDIRECT = location.origin + location.pathname.replace(/index\.html$/, "");
const PROJECT = "my-youtube-bot";
const VERSION_FILE = ".autopilot-version";
const PRESETS = {
  "Food and travel": [["food", "drink", "coffee", "restaurant", "recipe", "hotel", "travel", "airport"], ["food trend", "travel trend"]],
  "Science": [["science", "space", "physics", "animal", "ocean", "planet", "brain", "experiment"], ["science discovery", "space news"]],
  "History": [["history", "ancient", "empire", "war", "king", "museum", "civilization", "archaeology"], ["archaeology discovery", "history"]],
  "Technology": [["tech", "phone", "ai", "gadget", "app", "robot", "computer", "internet"], ["technology trend", "new gadget"]],
  "Sports": [["sport", "cricket", "football", "match", "player", "olympic", "record", "team"], ["cricket", "football"]],
  "Money basics": [["money", "saving", "budget", "business", "bank", "price", "income", "economy"], ["personal finance", "small business"]],
  "Nature": [["nature", "animal", "forest", "wildlife", "bird", "ocean", "plant", "mountain"], ["wildlife", "nature discovery"]],
  "Film and TV": [["movie", "film", "series", "actor", "cinema", "show", "bollywood", "hollywood"], ["new movie", "box office"]],
};

// ---------- small helpers ----------
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
const b64 = (s) => { let o = ""; for (const b of new TextEncoder().encode(s)) o += String.fromCharCode(b); return btoa(o); };
const unb64 = (s) => new TextDecoder().decode(Uint8Array.from(atob(s.replace(/\s/g, "")), (c) => c.charCodeAt(0)));
const say = (id, text, cls = "dim") => { $(id).className = "msg " + cls; $(id).textContent = text; };
const web = (u) => (/^https:\/\//.test(u || "") ? u : "");
const when = (t) => { const d = new Date(t); return isNaN(d) ? String(t || "") : d.toLocaleString([], { weekday: "short", day: "numeric", month: "short", hour: "numeric", minute: "2-digit" }); };
const pause = (ms) => new Promise((r) => setTimeout(r, ms));
const list = (id) => $(id).value.split(",").map((s) => s.trim()).filter(Boolean);
const link = (url, text) => web(url) ? `<a href="${esc(url)}" target="_blank" rel="noopener">${esc(text)}</a>` : esc(text);

/** Runs a button's work once at a time and shows a readable error next to it. */
function onClick(id, msg, work) {
  $(id).onclick = async () => {
    $(id).disabled = true;
    try { await work(); }
    catch (e) { say(msg, e instanceof TypeError ? "No connection. Check your internet and try again." : e.message, "err"); console.error(e); }
    finally { $(id).disabled = false; }
  };
}

// ---------- GitHub ----------
async function gh(path, { method = "GET", body, missing = false } = {}) {
  const r = await fetch("https://api.github.com" + path, {
    method, cache: "no-store", body: body && JSON.stringify(body),
    headers: { Authorization: "Bearer " + LS.ghToken, Accept: "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28" },
  });
  if (r.status === 404 && missing) return null;
  if (!r.ok) {
    const text = (await r.json().catch(() => ({}))).message || "";
    const known = r.status === 401 ? "GitHub didn't accept the key. It may have expired. Make a new one and paste it in Settings, under GitHub."
      : /rate limit/i.test(text) ? "GitHub is asking us to slow down. Wait a few minutes and try again."
      : r.status === 403 || r.status === 404 ? "Your GitHub key can't do this. Make a new key with the link in this app, and choose All repositories."
      : `GitHub said: ${text || r.status}`;
    throw Object.assign(new Error(known), { status: r.status });
  }
  return r.status === 204 ? {} : r.json().catch(() => ({}));
}
const R = (p = "") => `/repos/${LS.repo}${p}`;
async function readFile(path) {
  const f = await gh(R(`/contents/${path}`), { missing: true });
  return f && f.content !== undefined ? { text: unb64(f.content), sha: f.sha } : null;
}
async function writeFile(path, text, message) {
  const old = await gh(R(`/contents/${path}`), { missing: true });
  return gh(R(`/contents/${path}`), { method: "PUT", body: { message, content: b64(text), ...(old ? { sha: old.sha } : {}) } });
}
async function putSecrets(values) {
  const key = await gh(R("/actions/secrets/public-key"));
  for (const [name, value] of Object.entries(values))
    await gh(R(`/actions/secrets/${name}`), { method: "PUT", body: { encrypted_value: seal(value, key.key), key_id: key.key_id } });
}
async function runBot(reply = "") {
  const { default_branch: ref } = await gh(R());
  for (let i = 0; ; i++) {
    try { return await gh(R("/actions/workflows/bot.yml/dispatches"), { method: "POST", body: { ref, inputs: { reply } } }); }
    catch (e) { if (i >= 5 || ![404, 422].includes(e.status)) throw e; await pause(3000); } // GitHub needs a moment to notice a new workflow
  }
}

// ---------- installing and updating the bot ----------
let opening = null; // the invite being opened
let bundle = null; // the bot, once it has been opened. Its code is private, so this app doesn't contain it.
function checkBundle(text) {
  let b;
  try { b = JSON.parse(text); } catch { /* handled below */ }
  if (b?.kind !== "youtube-autopilot-bot" || !b.files?.["bot.py"] || !b.config || !b.version) throw new Error("That isn't the bot file. Ask your friend to send it again as a document.");
  return b;
}
const inviteIn = (text) => (/invite=([\w-]{43})(?![\w-])/.exec(text) || [])[1];
/** Opens the locked copy of the bot next to this page. The key is only in the invite link, after the #, so it never reaches the web server. */
async function openInvite(code) {
  const r = await fetch("bot.enc", { cache: "no-store" });
  if (!r.ok) throw new Error("This invite link doesn't work right now. Ask your friend for the bot file.");
  const data = await r.arrayBuffer(), raw = Uint8Array.from(atob(code.replace(/-/g, "+").replace(/_/g, "/")), (c) => c.charCodeAt(0));
  let text;
  try {
    const key = await crypto.subtle.importKey("raw", raw, "AES-GCM", false, ["decrypt"]);
    text = new TextDecoder().decode(await crypto.subtle.decrypt({ name: "AES-GCM", iv: data.slice(0, 12) }, key, data.slice(12)));
  } catch { throw new Error("This invite link is incomplete or too old. Ask your friend for a new one."); }
  return checkBundle(text);
}
async function readBundle(input) {
  const file = $(input).files[0];
  if (!file) throw new Error("Choose the bot file first.");
  return checkBundle(await file.text());
}
/** New projects take GitHub a few seconds to get ready. */
async function patient(work) {
  for (let i = 0; ; i++) {
    try { return await work(); } catch (e) { if (i >= 4 || ![404, 409, 422].includes(e.status)) throw e; await pause(2000); }
  }
}
/** All files as one commit on top of what the project already has. */
async function commit(files, message) {
  const { default_branch: branch } = await gh(R());
  const head = (await gh(R(`/git/ref/heads/${branch}`))).object.sha;
  const base = (await gh(R(`/git/commits/${head}`))).tree.sha;
  const tree = Object.entries(files).map(([path, content]) => ({ path, mode: "100644", type: "blob", content }));
  const made = await gh(R("/git/trees"), { method: "POST", body: { base_tree: base, tree } });
  const c = await gh(R("/git/commits"), { method: "POST", body: { message, tree: made.sha, parents: [head] } });
  await gh(R(`/git/refs/heads/${branch}`), { method: "PATCH", body: { sha: c.sha } });
}
async function install(b) {
  const found = await gh(R("/contents/"), { missing: true }) || [];
  if (found.some((f) => !/^(readme|license|\.gitignore)/i.test(f.name)))
    throw new Error(`${LS.repo} already has other files in it. Create a new, empty project for the bot.`);
  const cfg = structuredClone(b.config);
  cfg.timezone = Intl.DateTimeFormat().resolvedOptions().timeZone || "UTC";
  cfg.region = (new Intl.Locale(navigator.language).region || "US").slice(0, 2);
  const themes = cfg.stickman.themes; // another order for everyone, so friends don't get the same stories
  for (let i = themes.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [themes[i], themes[j]] = [themes[j], themes[i]]; }
  if (!found.length) await patient(() => writeFile("README.md", b.readme, "Start the project")); // an empty project can't take a commit of many files
  await patient(() => commit({ ...b.files, "README.md": b.readme, "config.json": JSON.stringify(cfg, null, 2) + "\n", [VERSION_FILE]: b.version + "\n" }, "Install the YouTube bot"));
}

// ---------- where am I ----------
let cfg = null, state = {}, secrets = new Set(), step = "";
const SCREENS = ["bot", "account", "key", "channel", "gemini", "pixabay", "client", "api", "signin", "alerts"];
const storiesOnly = (c) => { const s = c.stickman || {}; return !!s.enabled && !s.daily && Number(s.every) === 1 && !(c.long_form_weekdays || []).length; };
const isUpAndRunning = () => LS.started === LS.repo || !!state.last_run;

async function loadRepo() {
  const [c, s, sec] = await Promise.all([readFile("config.json"), readFile("state.json"), gh(R("/actions/secrets?per_page=100"))]);
  cfg = c && JSON.parse(c.text); state = s ? JSON.parse(s.text) : {};
  secrets = new Set((sec.secrets || []).map((x) => x.name));
}
/** The first unfinished setup step, worked out from the project itself, so setup can continue on any phone. */
function nextStep() {
  if (!cfg) return bundle ? "account" : "bot";
  if (!cfg.niche) return "channel";
  if (!secrets.has("GEMINI_API_KEY")) return "gemini";
  if (needsPixabay() && !secrets.has("PIXABAY_API_KEY") && !secrets.has("PEXELS_API_KEY")) return "pixabay";
  if (!secrets.has("YT_REFRESH_TOKEN")) return !LS.gClientId || !LS.gClientSecret ? "client" : LS.apiOn ? "signin" : "api";
  return isUpAndRunning() ? "" : "alerts";
}
const needsPixabay = () => !cfg || !storiesOnly(cfg);
/** The screens this person goes through. */
const path = () => SCREENS.filter((s) => s === "bot" ? !LS.invite : s === "pixabay" ? needsPixabay() : true);
function show(view) {
  for (const v of ["welcome", "setup", "home", "ideas", "settings"]) $("v-" + v).hidden = v !== view;
  $("nav").hidden = !["home", "ideas", "settings"].includes(view);
  for (const b of $("nav").children) b.toggleAttribute("aria-current", b.dataset.view === view), b.dataset.view === view && b.setAttribute("aria-current", "page");
  if (view === "settings") { placeForm("formSettings"); fillConnections(); checkUpdate(); }
  scrollTo(0, 0);
}
function showStep(name) {
  step = name;
  show("setup");
  for (const s of document.querySelectorAll("[data-screen]")) s.hidden = s.dataset.screen !== name;
  const all = path(), at = Math.max(0, all.indexOf(name));
  $("stepNo").textContent = setupDone() ? "" : `Step ${at + 1} of ${all.length}`;
  $("bar").hidden = setupDone();
  $("bar").innerHTML = all.map((_, i) => `<i class="${i <= at ? "on" : ""}"></i>`).join("");
  $("back").textContent = setupDone() ? "Close" : "Back";
  if (name === "channel") placeForm("formSetup");
  if (name === "api") $("enableApi").href = "https://console.cloud.google.com/apis/library/youtube.googleapis.com?" + new URLSearchParams({ project: LS.gProject || (LS.gClientId || "").split("-")[0] });
}
const setupDone = () => !!cfg && nextStep() === "";
function goOn() { const n = nextStep(); if (n) showStep(n); else { show("home"); fillHome(); } }
$("back").onclick = () => { const all = path(), i = all.indexOf(step); if (setupDone()) show("settings"); else if (i > 0) showStep(all[i - 1]); else show("welcome"); };
$("begin").onclick = async () => { await opening; goOn(); };
$("haveBot").onclick = $("haveAccount").onclick = () => showStep("key");
for (const b of $("nav").children) b.onclick = () => { show(b.dataset.view); if (b.dataset.view !== "settings") refreshHome(); };
for (const b of document.querySelectorAll("[data-step]")) b.onclick = () => showStep(b.dataset.step);

// ---------- pasting: one tap fills the box and moves on ----------
for (const b of document.querySelectorAll("[data-paste]")) {
  const box = $(b.dataset.paste), next = () => b.closest("[data-screen]").querySelector("button.main").click();
  b.onclick = async () => {
    let text = "";
    try { text = (await navigator.clipboard.readText()).trim(); } catch { /* not allowed, so they paste by hand */ }
    if (!text) { box.focus(); return say("m-" + b.closest("[data-screen]").dataset.screen, "Press and hold the box, then choose Paste."); }
    box.value = text; next();
  };
  box.addEventListener("paste", () => setTimeout(next));
}

// ---------- setup: the bot itself ----------
$("botFile").onchange = () => $("addBot").click();
onClick("addBot", "m-bot", async () => {
  const typed = $("invite").value.trim(), code = inviteIn(typed);
  if ($("botFile").files[0]) bundle = await readBundle("botFile");
  else if (code) { say("m-bot", "Opening..."); bundle = await openInvite(code); LS.invite = code; }
  else throw new Error(typed ? "That isn't a full invite link. Copy the whole link and try again." : "Paste your invite link or choose the bot file.");
  say("m-bot", ""); showStep("account");
});

// ---------- setup: GitHub ----------
const KEY = { name: "YouTube Autopilot app", description: "Lets the YouTube Autopilot app set up and run my bot", expires_in: "366", contents: "write", actions: "write", secrets: "write", workflows: "write" };
const keyPage = (p) => "https://github.com/settings/personal-access-tokens/new?" + new URLSearchParams(p);
$("newToken").href = keyPage({ ...KEY, administration: "write" }); // administration is what lets the app create the project
$("newTokenNarrow").href = keyPage(KEY);
$("newRepo").href = "https://github.com/new?" + new URLSearchParams({ name: PROJECT, visibility: "private", description: "My YouTube bot" });
/** Finds the bot's project, or creates it. */
async function findProject() {
  if (!$("repoBox").hidden && $("repo").value) return $("repo").value;
  if (LS.repo && await gh(R(), { missing: true })) return LS.repo;
  const me = await gh("/user");
  const mine = await gh(`/repos/${me.login}/${PROJECT}`, { missing: true });
  if (mine) return mine.full_name;
  if (bundle) try {
    say("m-key", "Creating your private project...");
    return (await gh("/user/repos", { method: "POST", body: { name: PROJECT, private: true, description: "My YouTube bot" } })).full_name;
  } catch (e) {
    if (e.status === 422) throw new Error(`You already have a project called ${PROJECT}, but this key can't open it. Make a new key and choose All repositories.`);
    if (![403, 404].includes(e.status)) throw e;
  }
  const all = (await gh("/user/repos?per_page=100&sort=created&affiliation=owner")).filter((r) => r.permissions?.push);
  $("repo").innerHTML = all.map((r) => `<option>${esc(r.full_name)}</option>`).join("");
  $("repoBox").hidden = !all.length;
  throw new Error("This key can't create your project. Make a new key and choose All repositories." + (all.length ? " If you made the project yourself, choose it above and press the button again." : ""));
}
onClick("ghConnect", "m-key", async () => {
  const token = $("ghToken").value.trim();
  if (token) LS.ghToken = token;
  if (!LS.ghToken) throw new Error("Paste your GitHub key first.");
  say("m-key", "Connecting...");
  const repo = await findProject();
  $("ghToken").value = "";
  $("ghToken").placeholder = "Saved on this phone";
  if (!await gh(`/repos/${repo}/contents/.github/workflows/bot.yml`, { missing: true })) {
    if (!bundle) { say("m-key", ""); showStep("bot"); return say("m-bot", "Your project is empty, so add the bot first.", "err"); }
    if ((await gh(`/repos/${repo}`)).private === false) throw new Error(`${repo} is public, so anyone could see your bot. Make it private in its GitHub settings, then try again.`);
    say("m-key", "Installing the bot...");
    LS.repo = repo;
    try { await install(bundle); } catch (e) { delete LS.repo; throw e; }
  }
  LS.repo = repo;
  await patient(loadRepo);
  $("repoBox").hidden = true;
  say("m-key", "");
  goOn();
});

// ---------- setup and settings: the channel form ----------
$("presets").innerHTML = Object.keys(PRESETS).map((p) => `<button type="button" aria-pressed="false">${esc(p)}</button>`).join("");
for (const b of $("presets").children) b.onclick = () => {
  const [words, news] = PRESETS[b.textContent];
  $("c_niche").value = b.textContent; $("c_keywords").value = words.join(", "); $("c_news_queries").value = news.join(", ");
  markPreset();
};
const markPreset = () => { for (const b of $("presets").children) b.setAttribute("aria-pressed", b.textContent === $("c_niche").value.trim()); };
$("c_niche").oninput = markPreset;
const isDaily = () => $("c_kind").value === "both" && $("c_mode").value !== "0";
function formHints() {
  $("timeBox").hidden = !isDaily();
  $("longBox").hidden = $("c_kind").value === "stories";
  $("modeHint").textContent = isDaily() ? "You get two videos a day: one facts video and one story episode. Both go public without asking you."
    : $("c_mode").value === "0" ? "You get one draft a day. Nothing goes public until you approve it." : "You get one video a day. You can still skip it before it goes public.";
}
$("c_kind").onchange = $("c_mode").onchange = formHints;

const p2 = (n) => String(n).padStart(2, "0");
function toLocalTime(utc) { const [h, m] = (utc || "01:00").split(":"); const d = new Date(); d.setUTCHours(h, m, 0, 0); return `${p2(d.getHours())}:${p2(d.getMinutes())}`; }
function toUtcTime(local) { const [h, m] = (local || "06:30").split(":"); const d = new Date(); d.setHours(h, m, 0, 0); return `${p2(d.getUTCHours())}:${p2(d.getUTCMinutes())}`; }
function pick(id, value) { // keeps a value that isn't in the list, for example one typed into config.json by hand
  if (![...$(id).options].some((o) => o.value === value)) $(id).add(new Option(value, value));
  $(id).value = value;
}
function placeForm(where) {
  const moved = $("form").parentElement.id !== where;
  $(where).append($("form")); $("form").hidden = false;
  if (!cfg || !moved && $("c_niche").value) return;
  const sm = cfg.stickman || {};
  $("c_niche").value = cfg.niche || "";
  $("c_kind").value = !sm.enabled ? "facts" : storiesOnly(cfg) ? "stories" : "both";
  pick("c_mode", String(cfg.auto_publish_hours || 0));
  $("c_time").value = toLocalTime(sm.publish_time_utc);
  $("c_region").value = cfg.region || "US";
  pick("c_voice", cfg.voice || "en-US-AndrewNeural");
  $("c_keywords").value = (cfg.keywords || []).join(", ");
  $("c_news_queries").value = (cfg.news_queries || []).join(", ");
  pick("c_long", (cfg.long_form_weekdays || []).join(","));
  $("c_minutes").value = cfg.long_form_minutes || 6;
  $("c_disclose").checked = cfg.disclose_synthetic_media !== false;
  markPreset(); formHints();
}
async function saveForm() {
  const niche = $("c_niche").value.trim();
  if (!niche) throw new Error("Choose a topic or type your own.");
  const fresh = await readFile("config.json");
  const old = fresh ? JSON.parse(fresh.text) : cfg;
  let keywords = list("c_keywords").map((s) => s.toLowerCase()), news = list("c_news_queries");
  if (niche !== old.niche && !PRESETS[niche] && keywords.join() === (old.keywords || []).join()) { // a topic in their own words
    keywords = [...new Set(niche.toLowerCase().split(/[^\p{L}\p{N}]+/u).filter((w) => w.length > 2 && !["and", "the", "for", "about", "with", "from"].includes(w)))];
    if (!keywords.length) keywords = [niche.toLowerCase()];
    news = [niche];
  }
  const kind = $("c_kind").value, hours = Number($("c_mode").value), voice = $("c_voice").value;
  const sm = { ...(old.stickman || {}), enabled: kind !== "facts" };
  if (kind === "stories") Object.assign(sm, { daily: false, every: 1 });
  if (kind === "both") Object.assign(sm, { daily: hours > 0, every: Math.max(2, Number(sm.every) || 2) });
  if (kind === "both" && hours > 0) sm.publish_time_utc = toUtcTime($("c_time").value);
  if (voice !== old.voice) sm.voice = voice;
  cfg = { ...old, niche, keywords: keywords.length ? keywords : [niche.toLowerCase()], news_queries: news.length ? news : [niche],
    region: $("c_region").value.trim().toUpperCase() || "US", voice, auto_publish_hours: hours,
    long_form_weekdays: kind === "stories" || !$("c_long").value ? [] : $("c_long").value.split(",").map(Number),
    long_form_minutes: Math.min(15, Math.max(2, Number($("c_minutes").value) || 6)),
    disclose_synthetic_media: $("c_disclose").checked, stickman: sm };
  await writeFile("config.json", JSON.stringify(cfg, null, 2) + "\n", "Change channel settings from the app");
  $("c_keywords").value = cfg.keywords.join(", "); $("c_news_queries").value = cfg.news_queries.join(", ");
}
onClick("saveChannel", "m-channel", async () => { say("m-channel", "Saving..."); await saveForm(); say("m-channel", ""); goOn(); });
onClick("saveCfg", "mCfg", async () => {
  say("mCfg", "Saving..."); await saveForm();
  if (nextStep() === "pixabay") { showStep("pixabay"); say("m-pixabay", "Facts videos also need a Pixabay key."); }
  say("mCfg", "Saved. The next run uses these settings.", "ok");
});

// ---------- setup: keys ----------
/** True if the service accepts the key, false if it says no. An unreachable service doesn't block setup. */
async function works(url, headers) {
  try { const r = await fetch(url, { headers }); return r.ok || r.status === 429 || r.status >= 500; } catch { return true; }
}
function keyScreen(button, msg, name, from, check) {
  onClick(button, msg, async () => {
    const key = $(name).value.trim();
    if (!key && !secrets.has(name)) throw new Error(`Paste your ${from} key first.`);
    if (key) {
      say(msg, "Checking the key...");
      if (!await check(key)) throw new Error(`${from} didn't accept the key. Copy the whole key and try again.`);
      await putSecrets({ [name]: key });
      secrets.add(name); $(name).value = "";
    }
    say(msg, ""); goOn();
  });
}
keyScreen("saveGemini", "m-gemini", "GEMINI_API_KEY", "Gemini", (k) => works("https://generativelanguage.googleapis.com/v1beta/models?pageSize=1", { "x-goog-api-key": k }));
keyScreen("savePixabay", "m-pixabay", "PIXABAY_API_KEY", "Pixabay", (k) => works("https://pixabay.com/api/?per_page=3&q=food&key=" + encodeURIComponent(k)));

// ---------- setup: YouTube ----------
$("redirectUri").textContent = REDIRECT;
/** Google's downloaded file has the ID, the secret and the address, so the usual mistakes can be caught here. */
function readClient(text) {
  let f;
  try { f = JSON.parse(text); } catch { /* handled below */ }
  if (f?.installed) throw new Error("This pass is for a desktop app. Make a new one and keep Web application chosen.");
  if (!f?.web?.client_id || !f.web.client_secret) throw new Error("That isn't the file from Google. Choose the one called client_secret...json in your downloads.");
  if (!(f.web.redirect_uris || []).includes(REDIRECT)) throw new Error("The address from step 1 is missing or different in this pass. Make a new pass and paste the address under Authorized redirect URIs.");
  return { id: f.web.client_id, secret: f.web.client_secret, project: f.web.project_id || "" };
}
$("gFile").onchange = () => $("saveClient").click();
onClick("saveClient", "m-client", async () => {
  const file = $("gFile").files[0];
  let c = { id: $("gClientId").value.trim(), secret: $("gClientSecret").value.trim(), project: "" };
  if (file) { $("gFile").value = ""; c = readClient(await file.text()); }
  if (!c.id && !c.secret) throw new Error("Choose the file you downloaded from Google.");
  if (!/\.apps\.googleusercontent\.com$/.test(c.id)) throw new Error("The Client ID should end in .apps.googleusercontent.com.");
  if (!c.secret) throw new Error("Paste the Client secret too.");
  // Google shows the secret only once, so it stays on this phone until the sign-in is finished
  LS.gClientId = c.id; LS.gClientSecret = c.secret; LS.gProject = c.project; delete LS.apiOn;
  $("gClientId").value = $("gClientSecret").value = "";
  say("m-client", ""); showStep("api");
});
let waiting = null; // a finished sign-in that only needs YouTube to be turned on
onClick("apiOn", "m-api", async () => {
  if (waiting) { say("m-api", "Checking..."); return completeGoogle(waiting); }
  LS.apiOn = "1"; showStep("signin");
});
$("gConnect").onclick = () => {
  if (!LS.gClientId || !LS.gClientSecret) return showStep("client");
  SS.gState = crypto.randomUUID();
  location.href = "https://accounts.google.com/o/oauth2/v2/auth?" + new URLSearchParams({ client_id: LS.gClientId, redirect_uri: REDIRECT,
    response_type: "code", access_type: "offline", prompt: "consent select_account", state: SS.gState,
    scope: "https://www.googleapis.com/auth/youtube.force-ssl" });
};
/** Back from Google: swaps the one-time code for a lasting sign-in. */
async function finishGoogle(p) {
  showStep("signin");
  if (p.get("error")) return say("m-signin", "The Google sign-in was cancelled. Try again when you're ready.", "err");
  if (!SS.gState || p.get("state") !== SS.gState) return say("m-signin", "The sign-in check failed. Please sign in again.", "err");
  delete SS.gState;
  try {
    say("m-signin", "Finishing the sign-in...");
    const r = await fetch("https://oauth2.googleapis.com/token", { method: "POST", body: new URLSearchParams({ code: p.get("code"),
      client_id: LS.gClientId, client_secret: LS.gClientSecret || "", redirect_uri: REDIRECT, grant_type: "authorization_code" }) });
    const t = await r.json();
    if (t.error === "invalid_client") { showStep("client"); return say("m-client", "Google didn't accept the Client secret. Choose the file again, or make a new pass.", "err"); }
    if (!t.refresh_token) throw new Error(t.error_description || "Google didn't finish the sign-in. Please try again.");
    if (!(t.scope || "").includes("youtube.force-ssl")) throw new Error("The YouTube box wasn't ticked. Sign in again and tick every box.");
    await completeGoogle(t);
  } catch (e) { say("m-signin", e instanceof TypeError ? "No connection. Please sign in again." : e.message, "err"); console.error(e); }
}
/** Checks the channel and stores the sign-in in the person's own project. */
async function completeGoogle(t) {
  const c = await fetch("https://www.googleapis.com/youtube/v3/channels?part=snippet&mine=true", { headers: { Authorization: "Bearer " + t.access_token } });
  const ch = await c.json();
  if (!c.ok && /has not been used|disabled/i.test(ch.error?.message || "")) {
    waiting = t; delete LS.apiOn; showStep("api");
    return say("m-api", "You're signed in, but YouTube isn't on yet. Press Turn on YouTube, press Enable, wait a minute, then press the red button.", "err");
  }
  if (!c.ok) { waiting = null; throw new Error(ch.error?.message || "YouTube didn't answer. Try again."); }
  const name = ch.items?.[0]?.snippet?.title;
  if (!name) throw new Error("This Google account has no YouTube channel yet. Create one in the YouTube app, then sign in again.");
  await putSecrets({ YT_CLIENT_ID: LS.gClientId, YT_CLIENT_SECRET: LS.gClientSecret, YT_REFRESH_TOKEN: t.refresh_token });
  for (const k of ["gClientSecret", "gProject", "apiOn"]) delete LS[k];
  waiting = null; secrets.add("YT_REFRESH_TOKEN"); LS.channel = name;
  goOn();
  if (step === "alerts" && !$("v-setup").hidden) say("m-alerts", `Connected to ${name}.`, "ok");
}

// ---------- setup: alerts and start ----------
const topic = () => LS.ntfy ||= "yt-" + crypto.randomUUID().replace(/-/g, "").slice(0, 20);
$("topicText").textContent = topic();
$("ntfyLink").href = `ntfy://ntfy.sh/${topic()}?display=YouTube%20bot`;
for (const [b, t] of [["copyUri", "redirectUri"], ["copyTopic", "topicText"]])
  $(b).onclick = async () => {
    try { await navigator.clipboard.writeText($(t).textContent); $(b).textContent = "Copied"; } catch { getSelection().selectAllChildren($(t)); }
    setTimeout(() => { $(b).textContent = "Copy"; }, 2000);
  };
onClick("testAlert", "m-alerts", async () => {
  const r = await fetch("https://ntfy.sh/" + topic(), { method: "POST", body: "Alerts from your YouTube bot work." });
  if (!r.ok) throw new Error("ntfy didn't answer. Try again in a minute.");
  say("m-alerts", "Sent. It should be on your phone now.", "ok");
});
onClick("startBot", "m-alerts", async () => {
  say("m-alerts", "Starting...");
  await putSecrets({ NTFY_TOPIC: topic() });
  await runBot();
  LS.started = LS.repo;
  say("m-alerts", ""); show("home"); fillHome();
  say("mHome", cfg.auto_publish_hours ? "Started. Your first video takes about 10 minutes." : "Started. Your first draft takes a few minutes. You'll get an alert.", "ok");
  loadRuns().catch(console.error);
});

// ---------- home ----------
function fillHome() {
  const p = state.pending;
  $("homeTitle").textContent = LS.channel || "Your bot";
  $("draftCard").hidden = !p;
  if (p) {
    $("draftKind").textContent = p.publish_at ? `Goes public ${when(p.publish_at)}` : p.video ? "Ready. Watch it, then publish or skip." : "New draft";
    $("draftTitle").textContent = p.title; $("draftScript").textContent = p.script;
    $("draftCheck").innerHTML = (p.check || []).length ? `<h3>Check these first</h3><ul style="padding-left:20px;margin:0">${p.check.map((c) => `<li>${esc(c)}</li>`).join("")}</ul>` : "";
    $("draftVideo").hidden = !p.video; if (p.video) $("draftVideo").href = "https://youtu.be/" + encodeURIComponent(p.video);
    $("replyBox").hidden = !!p.video; $("approve").hidden = !p.video;
  }
  const q = state.story_queue || [];
  $("queueBox").hidden = !q.length;
  $("queue").innerHTML = q.map((x) => `<div>${link("https://youtu.be/" + x.id, x.title)}<div class="dim">${esc(when(x.publish_at))}</div></div>`).join("");
  $("videos").innerHTML = (state.published || []).slice(-8).reverse().map((x) => `<div>${link("https://youtu.be/" + x.id, x.title)}<div class="dim">${esc(x.date)}${x.locked ? ' <span class="err">Still private</span>' : ""}</div></div>`).join("") || '<div class="dim">Your published videos will show here.</div>';
  $("log").innerHTML = (state.log || []).slice(-12).reverse().map((l) => `<div><div class="dim">${esc(when(l.at))}</div><div style="white-space:pre-wrap">${esc(l.text)}</div></div>`).join("") || '<div class="dim">No messages yet.</div>';
}
const DOING = { "Find trending ideas": ": finding ideas", "Draft, render and post": ": writing and making your video" };
let watching;
/** While the bot works, the home screen follows along and shows the result when it's done. */
async function watch() {
  if (document.hidden || $("v-home").hidden) { watching = setTimeout(watch, 15000); return; }
  await refreshHome();
}
async function loadRuns() {
  const runs = (await gh(R("/actions/workflows/bot.yml/runs?per_page=6"), { missing: true }))?.workflow_runs || [];
  $("runs").innerHTML = runs.map((r) => `<div>${link(r.html_url, when(r.created_at))}<div class="${r.conclusion === "success" ? "ok" : r.conclusion ? "err" : "dim"}">${r.conclusion === "success" ? "Worked" : r.conclusion ? "Failed" : "Running now"}</div></div>`).join("") || '<div class="dim">No runs yet.</div>';
  const last = runs[0], h = $("health");
  const msg = (state.log || []).at(-1)?.text || "";
  let text = "The bot hasn't run yet. Press Run now.", cls = "dim";
  clearTimeout(watching);
  if (last && !last.conclusion) {
    const now = ((await gh(R(`/actions/runs/${last.id}/jobs`), { missing: true }))?.jobs?.[0]?.steps || []).find((s) => s.status === "in_progress")?.name;
    text = `The bot is working now${DOING[now] || ""}. This can take up to 15 minutes, and you can close the app.`; cls = "";
    watching = setTimeout(watch, 15000);
  }
  else if (last?.conclusion === "success") {
    const missing = /^Setup not finished/.test(msg);
    text = missing ? msg : `Working. Last run ${when(last.created_at)}.`; cls = missing ? "err" : "ok";
  } else if (last) {
    const jobs = (await gh(R(`/actions/runs/${last.id}/jobs`), { missing: true }))?.jobs || [];
    const refused = jobs.length && jobs.every((j) => !(j.steps || []).length);
    text = refused ? "GitHub refused to start the bot. This is usually a payment or spending limit problem on the GitHub account. Check github.com/settings/billing."
      : /^Bot error/.test(msg) ? msg : "The last run failed. The bot tries again by itself. Open Recent runs for details.";
    cls = "err";
  }
  h.className = "card " + cls; h.textContent = text;
}
async function refreshHome() {
  try { await loadRepo(); fillHome(); await Promise.all([loadRuns(), loadIdeas()]); }
  catch (e) { say("mHome", e instanceof TypeError ? "No connection. Showing what was loaded before." : e.message, "err"); console.error(e); }
}
async function loadIdeas() {
  const f = await readFile("ideas.json");
  const ideas = f ? JSON.parse(f.text).filter((i) => !i.used).sort((a, b) => !!b.niche - !!a.niche || b.score - a.score).slice(0, 25) : [];
  $("ideas").innerHTML = ideas.map((i) => `<div>${link(i.url, i.topic)}${i.niche ? ' <span class="ok" aria-label="fits your topic">✓</span>' : ""}<div class="dim">${esc(i.source)}</div></div>`).join("") || '<div class="dim">Ideas show up after the first run.</div>';
}
const send = (id, text, done) => onClick(id, "mHome", async () => {
  await runBot(text()); say("mHome", done, "ok"); setTimeout(() => loadRuns().catch(console.error), 4000);
});
$("refresh").onclick = async () => { say("mHome", "Refreshing..."); await refreshHome(); if ($("mHome").textContent === "Refreshing...") say("mHome", ""); };
send("runNow", () => "", "Started. Refresh in a few minutes.");
send("approve", () => "yes", "Publishing. It takes a minute or two.");
send("skip", () => "skip", "Skipping it.");
send("sendReply", () => {
  const t = $("reply").value.trim();
  if (t.split(/\s+/).length < 5) throw new Error("Write at least 5 words of your own.");
  $("reply").value = "";
  return t;
}, "Making the video. You'll get an alert in about 10 minutes.");

// ---------- settings ----------
function fillConnections() {
  $("connText").textContent = `Project: ${LS.repo}. YouTube: ${LS.channel || (secrets.has("YT_REFRESH_TOKEN") ? "connected" : "not connected")}. Alerts: ${secrets.has("NTFY_TOPIC") ? "on" : "off"}.`;
}
async function checkUpdate() {
  $("updateCard").hidden = true;
  const byLink = !!LS.invite;
  $("updatePick").hidden = byLink;
  $("updateText").textContent = "If your friend sends you a newer bot file, choose it here. Your settings and videos stay as they are.";
  $("shareText").textContent = byLink ? "Send your friends your invite link. It is all they need." : "Send your friends this link and the bot file.";
  try {
    const mine = await readFile(VERSION_FILE); // only projects this app installed have it
    if (!mine) return;
    if (byLink) {
      if ((await openInvite(LS.invite)).version === mine.text.trim()) return;
      $("updateText").textContent = "A new version is ready. Your settings and videos stay as they are.";
    }
    $("updateCard").hidden = false;
  } catch (e) { console.error(e); }
}
onClick("update", "mUp", async () => {
  const b = LS.invite ? await openInvite(LS.invite) : await readBundle("updateFile");
  if ((await readFile(VERSION_FILE))?.text.trim() === b.version) return say("mUp", "You already have this version.", "ok");
  say("mUp", "Updating...");
  await commit({ ...b.files, [VERSION_FILE]: b.version + "\n" }, "Update the YouTube bot");
  $("updateFile").value = ""; say("mUp", "The bot is up to date.", "ok");
});
onClick("saveTg", "mTg", async () => {
  const a = $("TELEGRAM_TOKEN").value.trim(), c = $("TELEGRAM_CHAT_ID").value.trim();
  if (!a || !c) throw new Error("Fill in both fields.");
  await putSecrets({ TELEGRAM_TOKEN: a, TELEGRAM_CHAT_ID: c }); $("TELEGRAM_TOKEN").value = ""; say("mTg", "Saved.", "ok");
});
$("share").onclick = async () => {
  const url = REDIRECT + (LS.invite ? "#invite=" + LS.invite : "");
  const data = { title: "YouTube Autopilot", text: "Set up your own free YouTube bot from your phone." + (LS.invite ? "" : " I'll send you the bot file too:"), url };
  try { if (navigator.share) await navigator.share(data); else { await navigator.clipboard.writeText(url); $("share").textContent = "Link copied"; } } catch { /* closed the share sheet */ }
};
$("signOut").onclick = () => { delete LS.ghToken; delete LS.gClientSecret; location.replace(REDIRECT); };

// ---------- install to the home screen ----------
let prompt;
addEventListener("beforeinstallprompt", (e) => { e.preventDefault(); prompt = e; $("installApp").hidden = false; });
$("installApp").onclick = async () => { await prompt?.prompt(); $("installApp").hidden = true; };

// ---------- start ----------
async function start() {
  const p = new URLSearchParams(location.search);
  if (p.has("code") || p.has("error")) history.replaceState(null, "", REDIRECT); // keep the one-time code out of the history
  const code = inviteIn(location.hash);
  if (code) { LS.invite = code; history.replaceState(null, "", REDIRECT + location.search); }
  if (!LS.ghToken || !LS.repo) {
    show("welcome");
    if (LS.invite) opening = openInvite(LS.invite).then((b) => { bundle = b; $("needInvite").hidden = true; })
      .catch((e) => { delete LS.invite; say("m-bot", e instanceof TypeError ? "No connection. Open your invite link again when you're online." : e.message, "err"); });
    return;
  }
  $("ghToken").placeholder = "Saved on this phone";
  try { await loadRepo(); }
  catch (e) {
    if (e instanceof TypeError) { show("home"); fillHome(); return say("mHome", "No connection. Open the app again when you're online.", "err"); }
    showStep("key"); return say("m-key", e.message, "err");
  }
  if (p.has("code") || p.has("error")) return finishGoogle(p);
  if (!cfg && LS.invite) bundle = await openInvite(LS.invite).catch(() => null);
  goOn();
  if (setupDone()) { loadRuns().catch(console.error); loadIdeas().catch(console.error); }
}
start();
