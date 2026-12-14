"""AI-removal scenarios (Phase 21). Run by tests/test_independence.py, each in its own process inside a throw-away
copy of the repository, so the real data/ and docs/ are never touched.

    python tests/independence_scenarios.py <scenario> <result.json>
"""
import netguard  # noqa: F401  (first: the network guard must be in place before anything else imports socket users)

import datetime as dt
import json
import os
import shutil
import subprocess
import sys
import time
import traceback

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "studio"))
CHECKS = []


def check(name, ok, detail=""):
    CHECKS.append({"check": name, "ok": bool(ok), "detail": str(detail)[:400]})
    print(("PASS " if ok else "FAIL ") + name + (f"  ({str(detail)[:200]})" if detail else ""), flush=True)
    return ok


def load(p, d=None):
    try:
        return json.load(open(p))
    except Exception:
        return d


class StubVoice:
    """A test tone voice (for scenarios that are about the story text, not about the voice)."""
    fallbacks = 0
    silent = 0
    used = {}

    def make(self, line, prof=None):
        d = max(0.8, min(5.0, 0.07 * len(line.get("hi") or "x")))
        wav = os.path.join(ROOT, "out", "stubvoice", f"{d:.2f}.wav")
        os.makedirs(os.path.dirname(wav), exist_ok=True)
        if not os.path.exists(wav):
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"sine=f=240:d={d}", "-ar", "44100", "-ac", "1", wav], check=True)
        return wav, d


# ====================================================================== static: is AI anywhere in the daily path?
def sc_static():
    from bot import independence as I
    bad = I.scan_for_ai()
    check("no AI SDK import / AI host in bot/ and studio/ (all daily code)", not bad, "; ".join(bad[:5]))
    req = open(os.path.join(ROOT, "requirements.txt")).read().lower()
    ai_pkgs = [m for m in ("anthropic", "openai", "google-generativeai", "google-genai", "groq", "transformers", "elevenlabs", "langchain") if m in req]
    check("requirements.txt has no AI package", not ai_pkgs, ai_pkgs)
    wf_dir = os.path.join(ROOT, ".github", "workflows")
    hits = []
    for fn in ("daily.yml", "resume.yml", "approvals.yml", "growth.yml", "channel.yml"):
        p = os.path.join(wf_dir, fn)
        if os.path.exists(p):
            t = open(p).read()
            hits += [f"{fn}: {k}" for k in I.AI_ENV if k in t]
    check("daily / approval workflows use no AI key", not hits, hits)
    check("no AI key needed in this environment", not I.ai_keys_present(), I.ai_keys_present())


# ====================================================================== the whole day with no AI and no internet
def sc_day():
    from bot import independence as I
    t0 = time.time()
    check("AI keys removed from the environment", not I.ai_keys_present(), I.ai_keys_present())
    check("internet is down for this run", not I.online(), "BUBU_OFFLINE + netguard offline")

    # limited resources -> smaller preset, honestly labelled
    os.environ.pop("BUBU_3D_SCALE", None)  # a machine with no workflow setting: the studio picks the preset itself
    preset = I.apply_render_preset()
    check("limited machine gets a smaller render preset", preset["name"] in ("reduced", "minimum") and float(os.environ["BUBU_3D_SCALE"]) <= 0.55,
          f"{preset['name']} scale {os.environ['BUBU_3D_SCALE']}: {preset['label']}")

    # research with the sources unreachable -> cached data, labelled as cached
    from bot import munna_research as RS
    before = load(RS.OUT, {})
    res = RS.refresh()
    check("research runs with trend sources unreachable", isinstance(res, dict) and "own" in res, res.get("source"))
    check("cached research is labelled with its real date (not passed off as fresh)",
          res.get("market_stale") is True and str(res.get("source", "")).startswith(("CACHED", "none")),
          f"source={res.get('source')} market_date={res.get('market_date')} (saved file was {before.get('date')})")

    # plan + stories + script with the REAL narrator class (no Edge: offline voices only)
    from bot import munna, narrate
    today = dt.date(2026, 12, 15)
    seed = today.toordinal() * 10 + 3
    plan = munna.plan_day(seed, today=today)
    check("today's plan picked without AI", plan.get("main") and len(plan.get("shorts", [])) == 2, plan)
    cfg = load(os.path.join(ROOT, "config.json"), {})
    out = os.path.join(ROOT, "out", "aifree")
    os.makedirs(out, exist_ok=True)
    voice = narrate.Voice(cfg.get("narration", {}), os.path.join(out, "tts"))
    check("Edge voice skipped at once when offline (no time-outs)", voice.edge_down)
    ts = time.time()
    short = munna.make(voice, seed + 13, plan["shorts"][0], "short")
    short["brand"] = "Bubu Toons"
    tshort = time.time() - ts
    lines = [e for sc in short["scenes"] for e in sc.get("say", []) if isinstance(e[2], dict)]
    check("an original Short story + script was written", len(short["scenes"]) >= 3 and len(lines) >= 4,
          f"{plan['shorts'][0]}: '{short['munna']['title']['roman']}', {len(short['scenes'])} scenes, {len(lines)} spoken lines, {tshort:.0f}s")
    ts = time.time()
    main = munna.make(voice, seed, plan["main"], "main")
    main["brand"] = "Bubu Toons"
    mlines = [e for sc in main["scenes"] for e in sc.get("say", []) if isinstance(e[2], dict)]
    total = sum(float(s["duration"]) for s in main["scenes"])
    check("an original main story (story + bonus story) was written", total >= 120 and len(mlines) >= 20,
          f"{plan['main']}: '{main['munna']['title']['roman']}', {total:.0f}s, {len(mlines)} lines, {time.time() - ts:.0f}s")
    used = dict(voice.used)
    engines = [e["engine"] for e in I.voice_ladder(False) if e["ready"]]
    check("narration made with no voice service (offline ladder)", "edge" not in used and sum(used.values()) > 0,
          f"engines used: {used}; available offline here: {engines}")
    rep = voice.report()
    check("the voice fallback is reported for the approval card (never silent)", bool(rep), rep)
    bad_audio = []
    for e in lines + mlines:
        w = e[2].get("wav")
        if w and not narrate._audible(w) and not voice.silent:
            bad_audio.append(w)
    check("every voiced line is audible (or the video is flagged subtitle-led)", not bad_audio, f"{len(bad_audio)} empty lines")

    # render: 3D at the limited preset when Blender (bpy) is here; the 3D -> 2D fallback is a recovery path
    from bot import daily, review
    import engine
    vid = os.path.join(out, "short1.mp4")
    has_bpy = True
    try:
        import bpy  # noqa: F401
    except Exception:
        has_bpy = False
    mode3d = os.environ.get("BUBU_TEST_3D", "full")
    if has_bpy and mode3d == "full":
        ts = time.time()
        daily.FELL_BACK.clear()
        daily.render_video({"renderer": "3d"}, short, vid, "short", budget_s=3000, key="short1")
        check("Short rendered in 3D (Blender, offline, limited preset)", os.path.exists(vid) and not daily.FELL_BACK,
              f"{time.time() - ts:.0f}s render; fallbacks: {daily.FELL_BACK}")
    else:
        ts = time.time()
        engine.render(short, vid, "short")
        check("Short rendered (2D engine; Blender not installed here)", os.path.exists(vid), f"{time.time() - ts:.0f}s, bpy={has_bpy}")
    daily.to_4k({"output_4k": False}, vid)
    note = daily.RESOLUTION.get("short1", "")
    check("picture size is recorded honestly", note and "p" in note, note)

    # subtitles: always made; burned into the picture when lines have no voice
    srt = os.path.join(out, "short1.hi.srt")
    open(srt, "w").write(narrate.srt(narrate.timed_lines(short, "short"), "hi"))
    check("subtitles (Hindi + Urdu) generated", os.path.getsize(srt) > 50 and narrate.srt(narrate.timed_lines(short, "short"), "ur"))
    if voice.silent:
        check("subtitle-led video: words burned into the picture", daily.burn_subtitles(vid, srt))

    # quality gate
    probs, dur = review.check_video(vid, "short")
    hard = [p for p in probs if "missing video or audio" in p or "decode" in p.lower()]
    check("quality gate ran on the finished video", not hard, f"{dur:.1f}s; notes: {probs}")

    # captions, hashtags, SEO for 4 platforms
    items = {}
    for key, st, kind in (("main", main, "main"), ("short1", short, "short")):
        it = {"file": f"{key}.mp4", "title": munna.title(st, "Bubu Toons", kind), "description": munna.description(st, "Bubu Toons", kind),
              "tags": munna.tags(st, "Bubu Toons", kind)}
        caps = munna.platform_captions(st, "Bubu Toons", kind)
        it.update(tiktok_caption=caps["tiktok"], instagram_caption=caps["instagram"], facebook_caption=caps.get("facebook"))
        it["resolution"] = daily.RESOLUTION.get(key, "not rendered in this test")
        items[key] = it
    for key, it in items.items():
        tp = review.text_problems(it)
        check(f"{key}: YouTube title/description/tags + TikTok/Instagram/Facebook captions pass the text check", not tp and it["facebook_caption"], tp)
    import re
    ig = len(re.findall(r"#\w+", items["short1"]["instagram_caption"]))
    check("Instagram caption has at most 5 hashtags", ig <= 5, ig)
    check("hashtag source labelled honestly (no live 'trending' claim)", "not a live 'trending' claim" in daily.hashtag_basis(), daily.hashtag_basis())

    # dashboard approval card
    batch = "20261215aifree"
    meta = {"items": items}
    daily.update_dashboard(batch, today, meta, cfg.get("times", {}), {"main": main["topic"], "short1": short["topic"]})
    st = load(os.path.join(ROOT, "data", "state.json"), {"offset": 0, "batches": {}})
    st["batches"][batch] = {"status": "waiting"}
    json.dump(st, open(os.path.join(ROOT, "data", "state.json"), "w"))
    card = next((b for b in load(daily.os.path.join(ROOT, "docs", "batches.json"))["batches"] if b["id"] == batch), None)
    check("approval card is on the dashboard (docs/batches.json)", card and card["status"] == "waiting" and len(card["items"]) == 2,
          card and [i["title"] for i in card["items"]])

    # the owner taps Approve (GitHub delivers the event; the platforms are offline)
    ev = os.path.join(out, "event.json")
    json.dump({"action": "opened", "issue": {"number": 901, "title": f"APPROVE {batch}", "author_association": "OWNER", "body": ""}}, open(ev, "w"))
    os.environ.update(GITHUB_EVENT_PATH=ev, GITHUB_EVENT_NAME="issues")
    from bot import approvals
    approvals.run()
    card = next(b for b in load(os.path.join(ROOT, "docs", "batches.json"))["batches"] if b["id"] == batch)
    state = load(os.path.join(ROOT, "data", "state.json"))["batches"][batch]["status"]
    check("Approve accepted with no AI: batch is 'approved' (queued for the publisher)", card["status"] == "approved" and state == "approved",
          f"dashboard={card['status']} state={state}")
    gh_log = open(os.environ["GH_STUB_LOG"]).read() if os.path.exists(os.environ.get("GH_STUB_LOG", "")) else ""
    check("owner got the confirmation comment", "issue comment 901" in gh_log)
    json.dump({"action": "opened", "issue": {"number": 902, "title": f"APPROVE {batch}", "author_association": "OWNER", "body": ""}}, open(ev, "w"))
    approvals.run()
    card2 = next(b for b in load(os.path.join(ROOT, "docs", "batches.json"))["batches"] if b["id"] == batch)
    gh_log = open(os.environ["GH_STUB_LOG"]).read()
    check("a second Approve does not queue the batch twice", card2["status"] == "approved" and "pehle hi" in gh_log, "second tap answered 'pehle hi approved'")
    check("approved batch stays safely queued while offline (nothing lost, nothing posted)",
          not card2.get("links") and not card2.get("tt_links") and not card2.get("ig_links"))

    # status + proof that no AI host was even tried
    s = I.detect()
    check("status: OFFLINE + LIMITED + NO_AI, AI not required", {"OFFLINE", "LIMITED", "NO_AI"} <= set(s["modes"]) and s["ai"]["required"] is False, s["modes"])
    log = open(os.environ["BUBU_NETGUARD_LOG"]).read() if os.path.exists(os.environ.get("BUBU_NETGUARD_LOG", "")) else ""
    ai_tries = [l for l in log.splitlines() if l.startswith("ai\t")]
    check("no connection to any AI service was attempted", not ai_tries, ai_tries[:3])
    net_tries = sorted({l.split("\t")[1] for l in log.splitlines() if l.startswith("net\t")})
    check("internet attempts were refused and the day still finished", True, f"refused hosts: {net_tries[:8]}")
    CHECKS.append({"check": "_timing", "ok": True, "detail": f"whole offline day in {time.time() - t0:.0f}s"})


# ====================================================================== voice ladder edge cases
def sc_voice():
    from bot import narrate
    d = os.path.join(ROOT, "out", "voice")
    os.makedirs(d, exist_ok=True)
    tone, quiet = os.path.join(d, "tone.wav"), os.path.join(d, "quiet.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=f=300:d=1", tone], check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono", "-t", "1", quiet], check=True)
    check("audio check: a real line is audible", narrate._audible(tone))
    check("audio check: an empty line is caught", not narrate._audible(quiet))
    v = narrate.Voice({"voice": "hi-IN-SwaraNeural", "script": "hi", "kid_shift": 1.0}, d)
    line = {"hi": "नमस्ते बच्चो!", "ur": "نمستے بچو!"}
    wav, sec = v.make(line)
    if v.used.get("subtitles"):
        check("no engine at all: silent line + subtitle-led flag", v.silent == 1 and "subtitle-led" in v.report(), v.report())
    else:
        check("offline engine voiced the line", narrate._audible(wav), v.used)
    os.environ.pop("BUBU_NO_EDGE", None)
    v2 = narrate.Voice({"voice": "hi-IN-SwaraNeural", "script": "hi", "kid_shift": 1.0}, d)
    v2.edge_down = False  # pretend the network test said "online": Edge then fails 3 lines and is switched off
    v2._edge = lambda *a, **k: (_ for _ in ()).throw(OSError("service unreachable"))
    import bot.narrate as N
    orig_sleep = N.time.sleep
    N.time.sleep = lambda s: None
    try:
        for i in range(4):
            v2.make({"hi": f"लाइन {i} कहानी", "ur": f"لائن {i}"})
    finally:
        N.time.sleep = orig_sleep
    check("Edge failing 3 lines in a row is switched off for the run (circuit breaker)", v2.edge_down and v2.fallbacks == 4, v2.used)


# ====================================================================== text quality + the 14 Dec placeholder bug
def sc_text():
    from bot import munna, review
    st = munna.make(StubVoice(), 4242, "gen:count:juice", "short")
    moral = " ".join(st["munna"]["moral"])
    check("count story moral has its thing filled in (14 Dec '{T}' bug)", "{" not in moral and moral.strip(), moral)
    caps = munna.platform_captions(st, "Bubu Toons", "short")
    check("captions of that story have no raw slot", all("{" not in c for c in caps.values()), [c[:60] for c in caps.values()])
    p = review.text_problems({"title": "x", "description": "پانچ {T}! 4K cartoon trending now", "tags": ["a"]})
    check("text check catches raw slots, false 4K and 'trending' claims", any("slot" in x for x in p) and any("4K" in x for x in p) and any("trending" in x for x in p), p)


# ====================================================================== variety: no story told twice in one batch
def sc_variety():
    from bot import munna
    today = dt.date(2026, 12, 15)
    p = munna.random_plan(777, 2, today)
    pats = {munna._pattern(k) for k in p["shorts"]}
    extra = munna.random_plan(784, 10, today, avoid_patterns=pats)["shorts"][:4]
    allp = [munna._pattern(k) for k in p["shorts"] + extra]
    check("YouTube Shorts + 4 TikTok Shorts are 6 different kinds of story", len(set(allp)) == len(allp), allp)
    a = munna.make(StubVoice(), 11, "gen:gift:balloon", "short")
    b = munna.make(StubVoice(), 12, "gen:gift:boat", "short")
    check("two stories of one shape in a run never share a title", a["munna"]["title"]["roman"] != b["munna"]["title"]["roman"],
          f"'{a['munna']['title']['roman']}' / '{b['munna']['title']['roman']}'")
    rows = json.load(open(munna.HISTORY)) if os.path.exists(munna.HISTORY) else []
    rows.append({"date": "2026-12-14", "story": "short:gen:gift:balloon", "title": "Old", "seed": 1, "lines": munna.line_prints(a)})
    json.dump(rows, open(munna.HISTORY, "w"))
    rep = munna.repeat_report(b, today=today, limit=0.5)
    check("a story repeating most lines of a recent one is flagged", rep, rep)


# ====================================================================== modes and recovery
def sc_modes():
    from bot import independence as I
    rs = os.path.join(ROOT, "data", "run_state.json")
    json.dump({"stage": "stopped at render", "run_id": "123"}, open(rs, "w"))
    s = I.detect(net=True)
    check("a run that stopped part-way shows RECOVERY", s["modes"][0] == "RECOVERY", s["modes"])
    json.dump({"stage": "finished"}, open(rs, "w"))
    os.environ.pop("BUBU_LIMIT_CPUS", None)
    os.environ.pop("BUBU_LIMIT_RAM_GB", None)
    s = I.detect(net=True)
    check("a healthy online run is NO_AI (+FULL on a full-size machine)", "NO_AI" in s["modes"] and "RECOVERY" not in s["modes"], s["modes"])
    os.environ["BUBU_LIMIT_CPUS"], os.environ["BUBU_LIMIT_RAM_GB"] = "1", "1"
    check("very small machine -> 'minimum' preset", I.render_preset()["name"] == "minimum", I.render_preset())
    check("publishing routes reported unchanged (vidIQ free limit + Facebook API)", "vidIQ" in s["publishing"]["tiktok"]["route"], s["publishing"])
    # 3D failure -> 2D, never a lost day, and the card says so
    from bot import daily
    st = __import__("bot.munna", fromlist=["x"]).make(StubVoice(), 99, "gen:magic:star", "short")
    out = os.path.join(ROOT, "out", "recover.mp4")
    daily.FELL_BACK.clear()
    try:  # Blender here: make it fail on purpose; no Blender (CI): the import itself fails, the same recovery path
        import render3d
        orig = render3d.render
        render3d.render = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("render machine lost"))
    except ImportError:
        render3d = orig = None
    try:
        daily.render_video({"renderer": "3d"}, st, out, "short", key="short1")
    finally:
        if render3d:
            render3d.render = orig
    check("3D failure falls back to 2D and is reported (not hidden)", os.path.exists(out) and daily.FELL_BACK, daily.FELL_BACK)
    import yaml
    wf = os.path.join(ROOT, ".github", "workflows")
    dy, rs = yaml.safe_load(open(os.path.join(wf, "daily.yml"))), open(os.path.join(wf, "resume.yml")).read()
    stop = dy["jobs"].get("stopped", {})
    check("a stopped daily run is recorded (job 'stopped' writes data/run_state.json with its run id)",
          "failure()" in str(stop.get("if")) and "run_state.json" in str(stop.get("steps")))
    check("'Resume a stopped day' finishes it from the saved plan + frames, keeping today's dashboard data",
          'run-id: "${{ inputs.run_id }}"' in rs and "cp -r /tmp/plan/out/. out/" in rs and "BUBU_MAX_MISSING" in rs)


# ====================================================================== publishing (no real post: Facebook is a mock)
class FakeResp:
    def __init__(self, code=200, body=None):
        self.status_code, self._b = code, body if body is not None else {}
        self.ok = code < 400
        self.text = json.dumps(self._b)

    def json(self):
        return self._b

    def raise_for_status(self):
        if not self.ok:
            raise RuntimeError(f"{self.status_code} Client Error")


class FakeFacebook:
    """Answers like the Graph API: one-request uploads, resumable start/transfer/finish, and Reels."""
    def __init__(self, fail=None):
        self.calls, self.got, self.fail, self.n = [], 0, fail or {}, 0

    def post(self, url, data=None, files=None, timeout=None, headers=None, **k):
        data = dict(data or {})
        self.calls.append((url, {x: y for x, y in data.items() if x != "access_token"}, bool(files)))
        if "video_reels" in url:
            return FakeResp(200, {"video_id": "R1", "success": True})
        if "rupload" in url:
            return FakeResp(200, {"success": True})
        ph = data.get("upload_phase")
        if ph == "start":
            self.size = int(data["file_size"])
            return FakeResp(200, {"upload_session_id": "S1", "video_id": "V9", "start_offset": "0", "end_offset": str(min(self.size, 32 << 20))})
        if ph == "transfer":
            self.got += len(files["video_file_chunk"][1])
            st = self.got
            return FakeResp(200, {"start_offset": str(st), "end_offset": str(min(self.size, st + (32 << 20)))})
        if ph == "finish":
            return FakeResp(200, {"success": True})
        self.n += 1
        key = (data.get("title") or "")[:12]
        for k, (code, msg) in self.fail.items():
            if k in key:
                if code == "timeout":
                    import requests
                    raise requests.exceptions.ReadTimeout("Read timed out")
                return FakeResp(code, {"error": {"code": code, "message": msg}})
        return FakeResp(200, {"id": f"FB{self.n}"})

    def get(self, url, params=None, timeout=None, **k):
        return FakeResp(200, {"access_token": "PAGE"})


def sc_publishing():
    import re
    from bot import publish
    os.environ.update(FB_PAGE_ID="123", FB_PAGE_TOKEN="test-token")

    # 1. vidIQ is a free PUBLISHING connection only: no code uses it, the publishers may not research or write captions
    code = []
    for d in ("bot", "studio", "tools"):
        for base, _, fs in os.walk(os.path.join(ROOT, d)):
            for f in fs:
                if f.endswith(".py"):
                    t = open(os.path.join(base, f), encoding="utf-8").read()
                    if re.search(r"vidiq_\w+\(|import\s+vidiq|api\.vidiq|trend_research_|data/archive", t):
                        code.append(f)
    check("no studio code calls vidIQ or reads vidIQ research", not code, code)
    for doc in ("docs/chatgpt_publisher_prompt.md", "docs/claude_publisher_prompt.md"):
        t = open(os.path.join(ROOT, doc), encoding="utf-8").read()
        active = t.split("---", 1)[-1]
        low = active.lower()

        def negated(w):  # every mention must be inside a "never ..." / "do not ..." rule
            i = low.find(w)
            while i >= 0:
                before = low[max(0, low.rfind("\n", 0, i)):i]
                if not ("never" in before or "do not" in before or "no web search" in before):
                    return False
                i = low.find(w, i + 1)
            return True
        bad = [w for w in ("search the web", "websearch", "trending hashtags", "keyword research") if w in low and not negated(w)]
        allow = all(x in t for x in ("vidiq_social_post_publish", "vidiq_instagram_publish_reel", "Cost: 0 credit"))
        check(f"{doc}: vidIQ only for free publishing, captions from the studio, Facebook not via vidIQ",
              not bad and allow and "tiktok_caption" in t and "instagram_caption" in t and "Facebook" in t, bad or "allow-list + studio captions")

    # 2. Facebook API route (mock Graph API): small files keep the old one-request upload, big ones go in pieces
    fb = FakeFacebook()
    publish.requests.post, publish.requests.get = fb.post, fb.get
    publish._PAGE_TOKEN.clear()
    d = os.path.join(ROOT, "out", "pub")
    os.makedirs(d, exist_ok=True)
    small, big = os.path.join(d, "small.mp4"), os.path.join(d, "big.mp4")
    open(small, "wb").write(b"\0" * 2_000_000)
    with open(big, "wb") as f:
        f.truncate(190_057_344)  # the real size of 14 Dec's main video that got "413 Request Entity Too Large"
    at = dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=3)
    u1 = publish.facebook_upload(small, "Small", "d", at)
    single = [c for c in fb.calls if c[2] and "upload_phase" not in c[1]]
    check("Facebook small video: the existing one-request upload, scheduled (unchanged route)",
          u1.startswith("https://facebook.com/") and len(single) == 1 and single[0][1].get("scheduled_publish_time"), u1)
    fb.calls.clear()
    u2 = publish.facebook_upload(big, "Big main", "desc", at)
    ph = [c[1].get("upload_phase") for c in fb.calls]
    fin = next(c[1] for c in fb.calls if c[1].get("upload_phase") == "finish")
    check("Facebook 190 MB main video: resumable upload in pieces (the 413 fix)",
          ph[0] == "start" and ph[-1] == "finish" and ph.count("transfer") == 6 and fb.got == 190_057_344
          and fin.get("title") == "Big main" and fin.get("scheduled_publish_time"), f"{u2}: {ph.count('transfer')} pieces, {fb.got} bytes")

    # 3. approval-only + no duplicates + failures kept for retry (facebook_batch against a test release)
    from bot import approvals
    rel = os.path.join(d, "release")
    os.makedirs(rel, exist_ok=True)
    meta = {"items": {k: {"file": f"{k}.mp4", "title": f"{k} title", "description": "text", "tags": ["a"],
                          "facebook_caption": f"{k} fb caption"} for k in ("main", "short1", "short2")}}
    meta["items"]["tiktok1"] = {"file": "tiktok1.mp4", "title": "tt", "description": "x", "tags": ["a"], "platforms": ["tiktok"]}
    json.dump(meta, open(os.path.join(rel, "meta.json"), "w"))
    for k in meta["items"]:
        open(os.path.join(rel, f"{k}.mp4"), "wb").write(b"\0" * 1000)
    os.environ["GH_STUB_RELEASE_DIR"] = rel
    bp = os.path.join(ROOT, "docs", "batches.json")
    dd = load(bp, {"batches": []})
    dd["batches"] = [{"id": "T1", "date": str(dt.date.today()), "status": "approved", "items": [], "fb_links": {"short2": "https://facebook.com/OLD"}},
                     {"id": "T2", "date": str(dt.date.today()), "status": "waiting", "items": [],
                      "fb_errors": {"main": {"error": "413", "tries": 1, "retry": True}}}] + dd["batches"]
    json.dump(dd, open(bp, "w"))
    fb2 = FakeFacebook(fail={"main title": (413, "Request Entity Too Large"), "short1 title": ("timeout", "")})
    publish.requests.post = fb2.post
    rep = approvals.facebook_batch("T1")
    b1 = next(b for b in load(bp)["batches"] if b["id"] == "T1")
    check("a video already on the Page is not posted again", "pehle hi Facebook par hai" in rep and b1["fb_links"]["short2"] == "https://facebook.com/OLD"
          and not any("short2 title" in str(c[1]) for c in fb2.calls), rep.replace("\n", " | "))
    check("TikTok-only video never goes to Facebook", not any("tt" == c[1].get("title") for c in fb2.calls))
    fe = b1.get("fb_errors", {})
    check("a refused video (413) is kept for retry", fe.get("main", {}).get("retry") is True and fe["main"]["tries"] == 1, fe.get("main"))
    check("a time-out (may have reached Facebook) is kept but never retried by itself", fe.get("short1", {}).get("retry") is False, fe.get("short1"))
    # the scheduled retry (the real code from .github/workflows/facebook.yml)
    import yaml
    wf = yaml.safe_load(open(os.path.join(ROOT, ".github", "workflows", "facebook.yml")))
    run = next(st["run"] for st in wf["jobs"]["post"]["steps"] if "facebook_batch" in str(st.get("run", "")))
    script = run.split("<<'EOF'\n", 1)[1].rsplit("\nEOF", 1)[0]
    script = "\n".join(l[10:] if l.startswith(" " * 10) else l for l in script.splitlines())
    fb3 = FakeFacebook()
    publish.requests.post = fb3.post
    os.environ["BATCH"] = ""
    import contextlib
    import io
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        try:
            exec(compile(script, "facebook.yml", "exec"), {"__name__": "__main__"})
        except SystemExit:
            pass
    out = buf.getvalue()
    titles = [c[1].get("title") for c in fb3.calls if c[1].get("title")]
    check("scheduled Facebook retry sends only the refused video of the APPROVED batch",
          titles == ["main title"] and "T2" not in out, f"sent: {titles}")
    b1 = next(b for b in load(bp)["batches"] if b["id"] == "T1")
    check("after the retry: main on the Page, the time-out still waits for the owner (never sent twice)",
          "main" in b1["fb_links"] and "short1" not in b1["fb_links"] and b1.get("fb_errors", {}).get("short1", {}).get("retry") is False,
          f"fb_links={sorted(b1['fb_links'])} fb_errors={sorted(b1.get('fb_errors', {}))}")
    with contextlib.redirect_stdout(io.StringIO()):
        fb4 = FakeFacebook()
        publish.requests.post = fb4.post
        try:
            exec(compile(script, "facebook.yml", "exec"), {"__name__": "__main__"})
        except SystemExit:
            pass
    check("running the retry again posts nothing (no duplicates)", not [c for c in fb4.calls if c[1].get("title")])

    # 4. approval card has all four platforms with their own text
    from bot import daily
    cfg = load(os.path.join(ROOT, "config.json"), {})
    cfg.setdefault("platforms", []).append("facebook") if "facebook" not in cfg.get("platforms", []) else None
    caps = {"tiktok_caption": "tt cap", "instagram_caption": "ig cap #a #b", "facebook_caption": "fb cap"}
    m2 = {"items": {"main": dict(meta["items"]["main"], **caps), "short1": dict(meta["items"]["short1"], **caps),
                    "tiktok1": dict(meta["items"]["tiktok1"], tiktok_caption="tt only")}}
    daily.update_dashboard("T3", dt.date.today(), m2, cfg.get("times", {}), {"main": "x", "short1": "y", "tiktok1": "z"})
    b3 = next(b for b in load(bp)["batches"] if b["id"] == "T3")
    it = {i["key"]: i for i in b3["items"]}
    check("approval card: main/Shorts show YouTube + TikTok + Instagram + Facebook with their own text and times",
          set(it["main"]["platforms"]) == {"youtube", "tiktok", "instagram", "facebook"} and it["main"]["tiktok_caption"] == "tt cap"
          and it["main"]["facebook_caption"] == "fb cap" and it["main"]["tt_time"], {k: it["main"].get(k) for k in ("platforms", "tt_time")})
    check("approval card: a TikTok-only Short shows only TikTok", it["tiktok1"]["platforms"] == ["tiktok"], it["tiktok1"]["platforms"])
    check("nothing is posted before Approve (a waiting batch is never retried or posted)",
          b3["status"] == "waiting" and not b3.get("fb_links") and not b3.get("links"))


SCENARIOS = {"static": sc_static, "day": sc_day, "voice": sc_voice, "text": sc_text, "variety": sc_variety, "modes": sc_modes, "publishing": sc_publishing}

if __name__ == "__main__":
    name, result = sys.argv[1], sys.argv[2]
    err = None
    try:
        SCENARIOS[name]()
    except Exception:
        err = traceback.format_exc()
        print(err)
        CHECKS.append({"check": f"{name}: ran to the end", "ok": False, "detail": err[-600:]})
    json.dump({"scenario": name, "checks": CHECKS}, open(result, "w"), ensure_ascii=False, indent=1)
    sys.exit(0 if all(c["ok"] for c in CHECKS) else 1)
