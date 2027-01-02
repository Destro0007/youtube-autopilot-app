// Drives a test build of the app on a virtual phone: node test.cjs <folder for screenshots>. Nothing real is signed in.
const { _android } = require("playwright"), assert = require("assert"), path = require("path");
const PKG = "io.github.destro0007.autopilot", out = process.argv[2];
(async () => {
  const [d] = await _android.devices(); d.setDefaultTimeout(60000);
  const sh = async (c) => (await d.shell(c)).toString(), shot = (n) => d.screenshot({ path: path.join(out, n + ".png") });
  const front = async () => (await sh("dumpsys activity activities | grep -E 'topResumedActivity|mResumedActivity' | head -1")).trim();
  const wait = async (what, test) => { for (let i = 0; i < 40; i++) { if (await test()) return; await new Promise((r) => setTimeout(r, 1000)); } await shot("failed"); throw new Error("Waited too long for: " + what + " | " + await front()); };
  // The slow virtual phone's own home screen can stop answering. Its warning takes the focus, and without focus Android refuses the clipboard.
  await sh("settings put global hide_error_dialogs 1"); await sh("am broadcast -a android.intent.action.CLOSE_SYSTEM_DIALOGS");
  await sh(`am start -n ${PKG}/.MainActivity`);
  await wait("the app in focus", async () => (await sh("dumpsys window | grep mCurrentFocus")).includes(PKG));
  const clicks = async (p, css) => p.evaluate((c) => { const b = document.querySelector(c); if (!b || !b.offsetParent) throw new Error(c + " isn't on the screen"); setTimeout(() => b.click()); }, css); // the slow virtual phone sometimes stops drawing, which Playwright's own click waits for
  const page = async () => (await d.webView({ pkg: PKG })).page();
  let p = await page();
  await p.getByText("What should this channel make?").waitFor(); await shot("1-welcome");
  assert.equal(await p.evaluate(() => location.href), "https://destro0007.github.io/youtube-autopilot-app/");
  for (const f of ["bot.json", "animals.json"]) assert.equal(await p.evaluate((u) => fetch(u).then((r) => r.json()).then((j) => j.kind), f), "youtube-autopilot-bot");
  assert.equal(await p.evaluate(() => fetch("https://api.github.com/zen").then((r) => r.ok || r.status === 403)), true); // the page may talk to GitHub
  await p.evaluate(() => AutopilotApp.copy("github_pat_test"));
  await wait("copy and paste", () => p.evaluate(() => AutopilotApp.paste() === "github_pat_test"));
  await p.selectOption("#w_kind", "animals"); await clicks(p, "#begin"); await p.getByText("Get a free GitHub account").waitFor(); await shot("2-account");
  await clicks(p, "#haveAccount"); await p.getByText("The project is public").waitFor(); await shot("3-key");
  await sh("input keyevent 4"); await p.getByText("Get a free GitHub account").waitFor(); // the phone's back button goes one step back
  await clicks(p, "#haveAccount"); await clicks(p, "[data-paste=ghToken]"); await p.getByText("GitHub didn't accept the key").waitFor(); // pasted, and GitHub answered
  await p.evaluate(() => setTimeout(() => document.getElementById("newToken").click())); await wait("GitHub in the browser", async () => !(await front()).includes(PKG)); await shot("4-browser");
  await sh(`am start -n ${PKG}/.MainActivity`); await wait("the app again", async () => (await front()).includes(PKG));
  // Google's sign-in opens in the browser, and the answer comes back into the app
  await p.evaluate(() => { localStorage.gClientId = "1.apps.googleusercontent.com"; localStorage.gClientSecret = "s"; setTimeout(() => document.getElementById("gConnect").click()); });
  await wait("Google in the browser", async () => !(await front()).includes(PKG)); await new Promise((r) => setTimeout(r, 6000)); await shot("5-google");
  p = await page(); const state = await p.evaluate(() => localStorage.gState); assert.match(state, /^app\./);
  await p.evaluate(() => { localStorage.ghToken = "x"; localStorage.repo = "friend/x"; });
  await sh(`am start -a android.intent.action.VIEW -c android.intent.category.BROWSABLE -d 'ytautopilot://back?code=abc\\&state=${state}'`);
  await wait("the app after the sign-in", async () => (await front()).includes(PKG));
  p = await page(); await p.getByText("GitHub didn't accept the key").waitFor(); // the pretend key is refused, so it asks for the key again
  await p.getByText("Let the app set up your bot").waitFor(); assert.equal(await p.evaluate(() => location.search), ""); await shot("6-back");
  await d.close(); console.log("Android test passed");
})().catch(async (e) => { console.error(e); try { const [d] = await _android.devices(); await d.screenshot({ path: path.join(out, "failed.png") }); console.error((await d.shell("dumpsys window | grep mCurrentFocus")).toString()); } catch { /* no phone left */ } process.exit(1); });
