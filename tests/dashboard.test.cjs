/* Uses the dashboard in a real browser.
   node tests/dashboard.test.cjs            local page with a fixed test queue
   LIVE=https://... node tests/dashboard.test.cjs   the live page with the real queue (no decision is sent) */
const fs = require("fs"), path = require("path"), assert = require("assert"), { spawnSync } = require("child_process");
const { chromium, devices } = require(process.env.NODE_PATH && process.env.LIVE ? "playwright-core" : "playwright");
const LIVE = process.env.LIVE, ROOT = path.join(__dirname, ".."), OUT = "/tmp/dash", BASE = LIVE || "https://studio.test/studio-v2/";
const HASH = "872823bdba34049ce52c8bc68e5b03addddf2e965a0c62a900ff15721429b9e0";
fs.mkdirSync(OUT, { recursive: true });
const item = (id, mode, status, extra = {}) => ({ production_id: id, mode, status, title: `Title ${id}`, title_ur: "موہن جو دڑو", category: mode === "main" ? "History & Civilizations" : "Science & Universe", language: "Urdu", duration_seconds: mode === "main" ? 210 : 40, size_mb: 50, output_resolution: mode === "main" ? "1920x1080" : "1080x1920", render_engine: "blender_3d", video_url: "https://media.test/v.mp4", thumbnail_url: "https://media.test/t.png", subtitle_urls: { en_vtt: "https://raw.githubusercontent.com/x.vtt" }, qc_passed: true, qc: { qc_passed: true, cinematic_3d_verified: true, data_graphics_present: true, checks: [{ name: "a_check", passed: true, severity: "error", detail: "fine" }] }, sources: [{ title: "S1", url: "https://a.test" }, { title: "S2", url: "https://b.test" }], facts: [{ claim: "<img src=x onerror=window.hacked=1>", status: "estimate" }], seo: { youtube: { title: "T", description: "D #tag" } }, submitted_at: "2026-12-25T10:00:00Z", decision_history: [], ...extra });
let queue = [item("m1", "main", "ready_for_review"), item("s1", "short", "ready_for_review"), item("m2", "main", "ready_for_review", { duration_seconds: 241 }), item("m3", "main", "approved"), item("s2", "short", "rejected"), item("m4", "main", "revision_requested"), item("m5", "main", "qc_failed", { qc_passed: false }), item("c1", "clip", "ready_for_review", { main_production_id: "m1", part: 1, parts: 6 }), item("m6", "main", "approved", { approved_at: "2026-12-26T05:00:00Z" })];
const prod = [{ production_id: "p", title: "Being made", status: "running", started_at: "2026-12-25T10:00:00Z", updated_at: "2026-12-25T10:00:00Z", stages: { research: { status: "done" }, render: { status: "running" } } }];
const posts = [{ production_id: "m6", mode: "main", title: "Title m6", platform: "youtube", status: "scheduled", publish_at: "2099-01-01T13:00:00Z", url: "https://youtu.be/abcdefghijk", error: "" }, { production_id: "m6", platform: "facebook", status: "failed", publish_at: "2026-12-26T13:00:00Z", url: "javascript:alert(1)", error: "<b>refused</b>" }], accounts = { youtube: { name: "BUBU TOONS", connected: true }, facebook: { name: "Page", connected: false } };
const testVideos = [{ id: "test-p", production_id: "p", title: "Half film", title_ur: "موہن جو دڑو", parts_done: 8, parts_total: 18, duration_seconds: 88, video_url: "https://media.test/t.mp4", thumbnail_url: "https://media.test/t.png", created_at: "2026-12-25T17:00:00Z" }];
const accountData = { batches: { batches: [{ id: "b1", date: "2026-12-20", items: [{ key: "main", title: "Cartoon one" }], links: { main: "https://youtu.be/cartoon0001" }, tt_links: { main: "https://www.tiktok.com/@bubutoonss/video/7721749378217626900" } }] },
  channel: { subs: 37, views: 900, videos: 2, updated: "2026-12-25T17:00Z" }, channel_audit: { videos: [{ id: "cartoon0001", title: "Cartoon one", published: "2026-12-20T07:00:00Z", privacy: "public", duration: "PT3M20S", views: 100, likes: 9, comments: 1 }] },
  history: { days: { "2026-12-24": { youtube: { available: true, followers: 35, views_total: 850 } }, "2026-12-25": { youtube: { available: true, followers: 37, views_total: 900 } } } } };
let passed = 0; const ok = (name, v) => { assert(v, name); passed++; console.log("ok -", name); };

async function session(browser, opts) {
  const ctx = await browser.newContext(opts), page = await ctx.newPage(); page.setDefaultTimeout(LIVE ? 30000 : 6000); const errors = [], opened = []; page.on("pageerror", e => errors.push(e.message));
  if (!LIVE) await ctx.route("**/*", r => { const u = r.request().url();
    const shared = /studio\.test\/shared\/([\w.]+)/.exec(u); if (shared) return r.fulfill({ contentType: shared[1].endsWith("js") ? "text/javascript" : "application/json", body: fs.readFileSync(path.join(ROOT, "docs/shared", shared[1])) });
    const site = /studio\.test\/(\w+)\.json/.exec(u); if (site) return r.fulfill({ json: accountData[site[1]] || {} });
    if (u.includes("/data/stats/history.json")) return r.fulfill({ json: accountData.history, headers: { "access-control-allow-origin": "*" } });
    if (u.startsWith("https://studio.test")) return r.fulfill({ contentType: "text/html", body: fs.readFileSync(path.join(ROOT, "docs/studio-v2/index.html")) });
    if (u.includes("review_queue.json")) return r.fulfill({ json: queue, headers: { "access-control-allow-origin": "*" } });
    if (u.includes("test_videos.json")) return r.fulfill({ json: testVideos, headers: { "access-control-allow-origin": "*" } });
    if (u.includes("publish_log.json")) return r.fulfill({ json: posts, headers: { "access-control-allow-origin": "*" } });
    if (u.includes("accounts.json")) return r.fulfill({ json: accounts, headers: { "access-control-allow-origin": "*" } });
    if (u.includes("production_status.json")) return r.fulfill({ json: prod, headers: { "access-control-allow-origin": "*" } });
    if (u.includes("api.github.com")) return r.fulfill({ body: "a".repeat(40), headers: { "access-control-allow-origin": "*" } });
    if (u.endsWith(".mp4")) return r.fulfill({ path: `${OUT}/v.webm`, contentType: "video/webm" });
    if (u.endsWith(".vtt")) return r.fulfill({ body: "WEBVTT\n\n00:00.000 --> 00:01.000\nHi\n", headers: { "access-control-allow-origin": "*" } });
    if (u.startsWith("https://github.com")) { opened.push(u); return r.fulfill({ contentType: "text/html", body: "github" }); }
    return r.abort(); });
  return { ctx, page, errors, opened };
}
const plays = async (page, card) => { await card.locator("[data-play]").click(); const v = card.locator("video"); await v.waitFor(); await page.waitForFunction(() => { const v = document.querySelector("video"); return v && v.currentTime > .3 && v.videoWidth > 0; }, null, { timeout: 45000 }); return v.evaluate(x => [x.videoWidth, x.videoHeight]); };
const tab = (page, k) => page.click(`#tb [data-go=${k}]`), ids = page => page.$$eval("[data-card]", x => x.map(e => e.dataset.card));
const fits = page => page.evaluate(() => document.documentElement.scrollWidth <= innerWidth);

(async () => {
  if (!LIVE) assert.equal(spawnSync("ffmpeg", ["-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=s=320x180:d=3", "-c:v", "libvpx", `${OUT}/v.webm`]).status, 0);
  const browser = await chromium.launch(LIVE || process.env.BROWSER_CHANNEL ? { channel: "chrome", args: ["--autoplay-policy=no-user-gesture-required"] } : {});
  { // login
    const { ctx, page, errors } = await session(browser, { viewport: { width: 1280, height: 900 } }); await page.goto(BASE);
    ok("signed-out visitors see only the login", await page.isVisible("#lv") && !(await page.isVisible("#av")));
    await page.fill("#pw", "wrong"); await page.click("#lb"); await page.waitForFunction(() => document.getElementById("le").textContent); ok("a wrong passphrase is refused", !(await page.isVisible("#av")));
    await page.fill("#pw", "bubu-preview"); await page.click("#lb"); await page.waitForSelector("#av:not([hidden])"); ok("the studio passphrase still works", true);
    await page.click("#lo"); ok("signing out returns to the login", await page.isVisible("#lv")); ok("no script errors at login", !errors.length); await ctx.close(); }
  for (const [name, opts] of [["desktop", { viewport: { width: 1280, height: 900 } }], ["android", devices["Pixel 7"]]]) {
    const { ctx, page, errors, opened } = await session(browser, opts); await ctx.addInitScript(h => localStorage.setItem("bt-auth", h), HASH); await page.goto(BASE);
    await page.waitForSelector(".nums").catch(async e => { throw Error(`${name}: list did not load: ${(await page.innerText("body")).slice(0, 300)}`); }); ok(`${name}: the main studio login opens the dashboard`, await page.isVisible("#av"));
    ok(`${name}: all ten sections`, (await page.$$eval("#tb .tab", x => x.length)) === 10); ok(`${name}: overview fits the screen`, await fits(page)); await page.screenshot({ path: `${OUT}/${name}-overview.png` });
    if (LIVE) {
      const live = await page.evaluate(() => Q.length); ok(`${name}: the real queue loads (${live} records)`, live > 0); await tab(page, "status"); ok(`${name}: production status shows`, (await page.$$(".steps")).length > 0);
      for (const k of ["pending", "main", "shorts"]) { await tab(page, k); await page.screenshot({ path: `${OUT}/${name}-${k}.png` }); const c = page.locator("[data-card]").first(); if (await c.count()) { const [w, h] = await plays(page, c); ok(`${name}: a real ${k} video plays (${w}x${h})`, k === "shorts" ? w === 1080 && h === 1920 : k === "main" ? w === 1920 && h === 1080 : w >= 1080); ok(`${name}: ${k} subtitles load`, await page.waitForFunction(() => document.querySelectorAll("video track").length === 2, null, { timeout: 15000 }).then(() => true)); } else if (process.env.REQUIRE_VIDEOS) assert.fail(`no ${k} video`); }
      await tab(page, "tests"); const t = page.locator("[data-card^=test-]").first(); if (await t.count()) { await page.screenshot({ path: `${OUT}/${name}-tests.png` }); const [w, h] = await plays(page, t); ok(`${name}: the test video plays (${w}x${h})`, w === 1920 && h === 1080); ok(`${name}: a test video has no decision buttons`, !(await t.locator("[data-act]").count())); } else if (process.env.REQUIRE_VIDEOS) assert.fail("no test video");
      await page.reload(); await page.waitForSelector("[data-go]"); ok(`${name}: refresh keeps working`, await page.isVisible("#av"));
    } else {
      for (const [k, want] of Object.entries({ main: "m1,m2,m3,m4,m6", shorts: "s1,s2", parts: "c1", pending: "c1,m1,m2,s1", approved: "m3,m6", rejected: "s2", revision: "m4" })) { await tab(page, k); assert.equal((await ids(page)).sort().join(), want, k); } ok(`${name}: every section shows the right videos`, true);
      await tab(page, "approved"); const sent = await page.locator("[data-card=m6]").innerText(); ok(`${name}: an approved video shows where it was posted`, /YouTube: Scheduled/.test(sent) && /Facebook: Not posted/.test(sent) && !(await page.$$("a[href^=javascript]")).length && !/Posting/.test(await page.locator("[data-card=m3]").innerText()));
      await tab(page, "overview"); const o = await page.innerText("#pn"); ok(`${name}: overview shows linked accounts, today and weekly topics`, /YouTube: BUBU TOONS Linked/.test(o) && /Facebook: Page Needs to be linked again/.test(o) && /of 6/.test(o) && /Monday: History/.test(o));
      await tab(page, "tests"); ok(`${name}: Test Videos shows the unfinished film without decision buttons`, (await ids(page)).join() === "test-p" && !(await page.$$("[data-act]")).length && await fits(page)); await page.screenshot({ path: `${OUT}/${name}-tests.png`, fullPage: true }); await plays(page, page.locator("[data-card=test-p]")); ok(`${name}: a test video plays`, true);
      await tab(page, "pending"); ok(`${name}: review cards fit the screen`, await fits(page)); await page.screenshot({ path: `${OUT}/${name}-pending.png`, fullPage: true });
      await page.fill("#fq", "s1"); ok(`${name}: search filters`, (await ids(page)).join() === "s1"); await page.fill("#fq", ""); await page.selectOption("#fc", "Science & Universe"); ok(`${name}: category filters`, (await ids(page)).sort().join() === "c1,s1"); await page.selectOption("#fc", "");
      const card = id => page.locator(`[data-card=${id}]`); await plays(page, card("m1")); ok(`${name}: preview plays`, true);
      ok(`${name}: a 241 second video cannot be approved`, await card("m2").locator("[data-act=approve]").isDisabled() && /Length/.test(await card("m2").innerText())); ok(`${name}: text from data is never run as code`, !(await page.evaluate(() => window.hacked)));
      for (const [id, act, note] of [["m1", "approve", ""], ["s1", "revision", "Slower voice"]]) {
        await card(id).locator(`[data-act=${act}]`).click(); ok(`${name}: ${act} asks for confirmation`, await page.isVisible("#dg")); if (act === "approve") ok(`${name}: approving says that it posts, parts included`, /posted on YouTube, Facebook/.test(await page.innerText("#dx")) && /6 parts/.test(await page.innerText("#dx"))); if (act === "revision") { await page.click("#dy"); ok(`${name}: a revision needs a note`, await page.isVisible("#dg")); await page.fill("#dn", note); }
        const [pop] = await Promise.all([ctx.waitForEvent("page"), page.click("#dy")]); await pop.waitForLoadState(); const u = new URL(opened.at(-1)), d = JSON.parse(u.searchParams.get("value")); await pop.close();
        ok(`${name}: ${act} opens the right confirmation`, u.pathname.endsWith("/new/documentary-studio-v2/data/doc_v2/decisions/inbox") && d.video === id && d.decision === act && d.note === note && /^[\w.-]+\.json$/.test(u.searchParams.get("filename"))); ok(`${name}: ${act} shows as waiting`, /Waiting for your confirmation/.test(await card(id).innerText())); }
      await page.click("#ac [data-go=youtube]"); await page.waitForSelector("#acc h4"); let acc = await page.innerText("#acc"); ok(`${name}: YouTube tab lists only documentary posts first`, /37\s*Subscribers/.test(acc) && /Coming up/.test(acc) && /m6|Title/.test(await page.innerText("#acc ul")) && !/Cartoon one/.test(acc) && await fits(page));
      await page.selectOption("#acc [data-ba=who]", "cartoon"); acc = await page.innerText("#acc"); ok(`${name}: the same tab shows cartoon posts with views, likes, engagement and daily history`, /Cartoon one/.test(acc) && /100 views/.test(acc) && /9 likes/.test(acc) && /10\.0%/.test(acc) && /\(\+2\)/.test(acc)); await page.screenshot({ path: `${OUT}/${name}-youtube.png`, fullPage: true });
      await page.click("#ac [data-go=tiktok]"); await page.waitForSelector("#acc a[href*='tiktok.html']"); await page.selectOption("#acc [data-ba=who]", "all"); acc = await page.innerText("#acc"); ok(`${name}: numbers TikTok does not give are shown as missing, not zero`, /–\s*Views/.test(acc) && /Cartoon one/.test(acc));
      const say = async t => { await page.fill("#sc-in", t); await page.press("#sc-in", "Enter"); }; await page.click("#sc-open"); await say("youtube ke views"); await page.waitForFunction(() => /37 subscribers/.test(document.querySelector("#sc .lg").innerText)); ok(`${name}: the assistant answers with the real numbers`, true);
      await say("kal ka topic: Taj Mahal"); await page.locator("#sc .go", { hasText: "Haan, karo" }).waitFor(); const n = opened.length; const [cp] = await Promise.all([ctx.waitForEvent("page"), page.locator("#sc .btns .go").click()]); await cp.waitForLoadState(); const cu = JSON.parse(new URL(opened.at(-1)).searchParams.get("value")); await cp.close(); ok(`${name}: a command opens the owner's confirmation`, opened.length === n + 1 && cu.command === "topic" && cu.topic === "Taj Mahal" && !!cu.day);
      await page.click("#sc-x"); ok(`${name}: the assistant closes`, !(await page.isVisible("#sc")));
      const before = queue; queue = queue.map(i => i.production_id === "m1" ? { ...i, status: "approved", decision_history: [{ action: "approve", timestamp: "2026-12-25T11:00:00Z" }] } : i); await page.evaluate(() => load()); await tab(page, "approved"); ok(`${name}: the recorded decision moves the video to Approved`, (await ids(page)).includes("m1"));
      await page.reload(); await page.waitForSelector("[data-card]"); ok(`${name}: the decision is still there after a refresh`, (await ids(page)).includes("m1")); queue = before; await tab(page, "status"); await page.screenshot({ path: `${OUT}/${name}-status.png` });
    }
    ok(`${name}: no script errors`, !errors.length || !console.log(errors)); await ctx.close(); }
  await browser.close(); console.log(`${passed} dashboard checks passed`);
})().catch(e => { console.error("FAILED:", e.message); process.exit(1); });
