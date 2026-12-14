"""Daily run: Researcher -> Director/Lyricist -> Editor -> Reviewer -> approval request on Telegram.

python -m bot.daily            (normal run)
python -m bot.daily --dry      (no Telegram / no GitHub release: just make the files in out/)
"""
import argparse
import datetime as dt
import json
import re
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "studio"))
import engine  # noqa: E402

from . import narrate, review, song, songs, writer  # noqa: E402

PKT = dt.timezone(dt.timedelta(hours=5))
CONFIG = os.path.join(ROOT, "config.json")
HISTORY = os.path.join(ROOT, "data", "history.json")
STATE = os.path.join(ROOT, "data", "state.json")


def load(path, default):
    return json.load(open(path)) if os.path.exists(path) else default


def save(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    json.dump(obj, open(path, "w"), indent=1, ensure_ascii=False)


def topic_name(t):
    """English name of a topic key (our special songs like "bus" are not in the writer's tables)."""
    if t in songs.SPECIAL_SONGS:
        return song.names(t)[2]
    try:
        return writer.info(t)["en"]
    except KeyError:  # Munna & Mama story keys ("munna-race-kite-590") are not in the old writer's tables
        return t.replace("munna-", "").rsplit("-", 1)[0].replace("-", " ").title()


def update_dashboard(batch, today, meta, times, topics, formats=None, why=None):
    """docs/batches.json feeds the GitHub Pages dashboard (docs/index.html)."""
    repo = os.environ.get("GITHUB_REPOSITORY", "")
    base = f"https://github.com/{repo}/releases/download/batch-{batch}/"
    p = os.path.join(ROOT, "docs", "batches.json")
    d = load(p, {"repo": repo, "batches": []})
    d["repo"] = repo
    cfg = load(CONFIG, {})
    d["brand"] = cfg.get("brand", "Bubu Toons")
    d["links"] = cfg.get("links", {})
    d["youtube_upload"] = cfg.get("youtube_upload", "api")
    d["settings"] = {k: cfg.get(k) for k in ("times", "next_topic", "fixed_cast", "story_engine")}
    tt_times = {**times, **cfg.get("tiktok_times", {})}
    items = [{"key": k, "title": v["title"], "url": base + v["file"], "time": times.get(k, ""),
              "kind": k if k in ("main", "weekly") else ("tiktok" if k.startswith("tiktok") else "short"), "description": v["description"],
              "tags": ", ".join(v["tags"]),
              # Phase 21: every platform's own text and time on the approval card; the publishers post exactly these
              "platforms": platforms_of(k, v, cfg), "tt_time": tt_times.get(k, times.get(k, "")),
              **{f: v[f] for f in ("tiktok_caption", "instagram_caption", "facebook_caption", "resolution", "subtitle_led") if v.get(f)}}
             for k, v in meta["items"].items()]
    d["batches"] = [b for b in d["batches"] if b["id"] != batch]
    d["batches"].insert(0, {"id": batch, "date": str(today), "topic_keys": dict(topics), "status": "waiting", "thumb": base + "thumb.jpg",
                            "sheet": base + "review.png",
                            "topics": {k: topic_name(t) for k, t in topics.items()}, "items": items,
                            "formats": dict(formats or {}), "why": dict(why or {})})
    d["batches"] = d["batches"][:30]
    save(p, d)


def platforms_of(key, item, cfg):
    """Where a video goes after Approve: TikTok-only Shorts to TikTok; the others to YouTube + TikTok + Facebook, and
    main / short1-3 to Instagram (the weekly video is too long for a Reel)."""
    if item.get("platforms"):
        return list(item["platforms"])
    out = ["youtube", "tiktok"]
    if key in ("main", "short1", "short2", "short3"):
        out.append("instagram")
    if "facebook" in cfg.get("platforms", []):
        out.append("facebook")
    return out


def own_story_spec(issue):
    """The dashboard's "MY STORY" issue: its JSON block {title, story, kind: short|long, minutes, moral}."""
    body = subprocess.run(["gh", "issue", "view", str(issue), "--json", "body,author", "-q", ".body"], capture_output=True, text=True, check=True).stdout
    m = re.search(r"```json\s*(\{.*?\})\s*```", body, re.S) or re.search(r"(\{.*\})", body, re.S)
    if not m:
        raise SystemExit("MY STORY issue has no story in it")
    return json.loads(m.group(1))


def release_exists(batch):
    r = subprocess.run(["gh", "release", "view", f"batch-{batch}"], capture_output=True, text=True)
    return r.returncode == 0


PHASE = os.environ.get("BUBU_PHASE", "")  # "" = all in one job; "plan" / "finish" = 3D rendered by parallel jobs
PLAN = os.path.join(ROOT, "out", "plan.json")
FRAMES = os.path.join(ROOT, "frames")


FELL_BACK = []  # videos the 3D renderer could not make (reported to the owner, never hidden)


def render_video(cfg, story, path, fmt, scene_range=None, crf=21, budget_s=None, key=None):
    """3D (Blender, studio/render3d.py) when config.json says "renderer": "3d"; the 2D engine if 3D fails,
    so a day's batch is never lost. In the "finish" job the 3D frames were already made by the parallel jobs."""
    if cfg.get("renderer") == "3d":
        try:
            import render3d
            if PHASE == "finish" and key:
                fd = os.path.join(FRAMES, key)
                n = render3d.n_frames(story, fmt, scene_range)
                miss = render3d.missing_frames(fd, n)
                print(f"3d {key}: {n - len(miss)}/{n} frames from the parallel jobs")
                if len(miss) > n * float(os.environ.get("BUBU_MAX_MISSING", "0.1")):  # resume.yml allows more
                    raise RuntimeError(f"{len(miss)} of {n} frames missing")
                if miss:  # lost frames (e.g. a render machine dropped out): made here in ONE pass. Dec 14: one
                    # render_frames() call per frame rebuilt the whole 3D stage every frame and timed the job out
                    render3d.render_frames(story, fmt, fd, scene_range=scene_range, frames=miss,
                                           budget_s=float(os.environ.get("BUBU_MISSING_BUDGET_S", "3600")))
                return render3d.assemble(story, path, fmt, fd, scene_range, crf)
            return render3d.render(story, path, fmt, scene_range, crf=crf, budget_s=budget_s)
        except Exception as e:
            import traceback
            traceback.print_exc()
            print("3D render failed, falling back to 2D:", repr(e))
            FELL_BACK.append(f"{key or os.path.basename(path)}: 3D failed ({e!r:.120}), made in 2D")
    return engine.render(story, path, fmt, scene_range, crf=crf)


MAX_UPLOAD_MB = 280  # vidIQ takes videos up to 299 MB
RESOLUTION = {}  # key -> honest picture size ("2160p, upscaled from 1080p ..."), written into meta.json
RENDER_PRESET = {}  # bot/independence.py: the render preset this machine could carry


def _size_note(path):
    try:
        w, h = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", path],
                              capture_output=True, text=True, check=True).stdout.strip().split(",")[:2]
        s = f"{min(int(w), int(h))}p"
    except Exception:
        return "unknown"
    k = os.environ.get("BUBU_3D_SCALE")
    if load(CONFIG, {}).get("renderer") == "3d" and k and float(k) < 1:
        s += f" (3D drawn at {float(k):.0%} of that size, then scaled up)"
    return s


def burn_subtitles(path, srt):
    """Phase 21: a subtitle-led video (no voice engine worked): the narrator's words are drawn into the picture."""
    if not (os.path.exists(path) and os.path.exists(srt)):
        return False
    tmp = path[:-4] + ".sub.mp4"
    style = "FontName=Noto Sans Devanagari,FontSize=16,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,BorderStyle=1,Outline=2,MarginV=40"
    esc = srt.replace("\\", "/").replace(":", "\\:").replace("'", "\\'")
    r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", path, "-vf", f"subtitles='{esc}':force_style='{style}'",
                        "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p", "-c:a", "copy",
                        "-movflags", "+faststart", tmp], capture_output=True, text=True)
    if r.returncode or not os.path.exists(tmp):
        print("subtitle burn-in failed:", r.stderr[-300:])
        return False
    os.replace(tmp, path)
    return True


def run_state(batch, stage, dry=False, note=""):
    """Phase 21 recovery: where the day's run got to (data/run_state.json; RECOVERY on the dashboard when a run
    stopped part-way; .github/workflows/resume.yml finishes a stopped run from its saved plan and frames)."""
    if dry:
        return
    save(os.path.join(ROOT, "data", "run_state.json"), {"batch": batch, "stage": stage, "note": note,
                                                        "run_id": os.environ.get("GITHUB_RUN_ID"),
                                                        "time": dt.datetime.now(PKT).isoformat(timespec="minutes")})


def hashtag_basis():
    """Where the hashtags come from, honestly: researched phrases with their date, or stored evergreen ones."""
    kw = load(os.path.join(ROOT, "data", "keywords.json"), {})
    when = kw.get("updated") or kw.get("date")
    if when:
        return f"researched search phrases from {str(when)[:10]} (YouTube suggestions) + evergreen story tags; not a live 'trending' claim"
    return "evergreen stored keywords (no fresh research available); not a live 'trending' claim"


def to_4k(cfg, path):
    """Owner (10 Dec 2026): 4K. The free machines cannot render 3D at 4K, so the finished 1080p video is upscaled to
    2160p (lanczos), lightly sharpened, with a soft cinematic vignette. YouTube streams 4K uploads at a much higher
    bitrate (VP9/AV1), so the picture looks sharper on every screen. Kept only if it worked and stays under the
    upload limit; otherwise the 1080p file stays."""
    if os.path.exists(path):  # Phase 21: the honest size is recorded whatever happens below
        RESOLUTION[os.path.basename(path)[:-4]] = _size_note(path)
    if not cfg.get("output_4k", True) or not os.path.exists(path):
        return path
    tmp = path[:-4] + ".4k.mp4"
    try:
        w, h = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", path],
                              capture_output=True, text=True, check=True).stdout.strip().split(",")[:2]
        w, h = int(w), int(h)
        if max(w, h) >= 3840:
            return path
        W, H = (3840, 2160) if w >= h else (2160, 3840)
        vf = f"scale={W}:{H}:flags=lanczos,unsharp=5:5:0.6:5:5:0.0,vignette=angle=PI/10:mode=forward"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", path, "-vf", vf, "-c:v", "libx264", "-preset", "veryfast", "-crf", "22",
                        "-maxrate", "11M", "-bufsize", "22M", "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart", tmp],
                       check=True, timeout=2400)
        mb = os.path.getsize(tmp) / 1e6
        if mb > MAX_UPLOAD_MB:
            print(f"4k {os.path.basename(path)}: {mb:.0f} MB is over the upload limit, keeping 1080p")
            os.remove(tmp)
            return path
        os.replace(tmp, path)
        RESOLUTION[os.path.basename(path)[:-4]] = f"{min(W, H)}p, upscaled from {min(w, h)}p (not rendered at {min(W, H)}p)"
        print(f"4k {os.path.basename(path)}: {W}x{H}, {mb:.0f} MB")
    except Exception as e:  # never lose a video over the upscale
        print("4k skipped:", repr(e)[:200])
        if os.path.exists(tmp):
            os.remove(tmp)
    return path


def weekly_compilation(out, max_min=40, oldest_first=False):
    """Wednesday and Sunday (owner, 13 Dec 2026: watch hours for monetization): our main episodes back to back,
    30-40 min. Sunday starts with the newest, Wednesday with the oldest, so the two differ. -> (file, chapters, seconds)"""
    d = load(os.path.join(ROOT, "docs", "batches.json"), {})
    done = [b for b in d.get("batches", []) if b.get("status") in ("published", "approved", "manual") and b.get("items")
            and any(it.get("key") == "main" for it in b["items"]) and str((b.get("topic_keys") or {}).get("main", "")).startswith("munna-")]
    if oldest_first:
        done = done[::-1]
    parts, chapters, t = [], [], 0.0
    for b in done[:24]:
        tmp = os.path.join(out, "wk", b["id"])
        os.makedirs(tmp, exist_ok=True)
        url = next((it["url"] for it in b["items"] if it.get("key") == "main"), None)
        f = os.path.join(tmp, "main.mp4")
        r = subprocess.run(["curl", "-sfL", "--retry", "3", "-o", f, url], capture_output=True, text=True) if url else None
        if not r or r.returncode or not os.path.exists(f) or os.path.getsize(f) < 100000:
            print("weekly: skip", b["id"]); continue
        dur = probe_minutes(f) * 60
        if dur < 30:  # a cut-off download: leave it out rather than break the whole compilation
            print("weekly: skip", b["id"], f"(only {dur:.0f} s)"); continue
        if parts and t + dur > max_min * 60:
            break
        # Dec 13: every episode is first made the same (1080p, 30 fps, 48 kHz stereo AAC) on its own, then the parts are
        # joined without re-encoding. Joining the mixed 4K/1080p episodes in one ffmpeg concat failed on Sunday 13 Dec
        # (the audio decoder got invalid data at a file boundary) and the whole weekly video was lost; now a bad
        # episode is only skipped.
        norm = os.path.join(tmp, "norm.mp4")
        r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", f, "-map", "0:v:0", "-map", "0:a:0",
                            "-vf", "scale=1920:1080:flags=lanczos,setsar=1,fps=30", "-c:v", "libx264", "-preset", "veryfast", "-crf", "24",
                            "-pix_fmt", "yuv420p", "-af", "aresample=48000:async=1", "-ac", "2", "-c:a", "aac", "-b:a", "128k",
                            "-movflags", "+faststart", norm], capture_output=True, text=True)
        if r.returncode or not os.path.exists(norm) or probe_minutes(norm) * 60 < dur - 2:
            print("weekly: skip", b["id"], "(could not prepare it)", (r.stderr or "")[-200:]); continue
        ttl = next((it.get("title", "") for it in b["items"] if it.get("key") == "main"), "").split(" | ")[0].strip()
        chapters.append((t, ttl or (b.get("topics") or {}).get("main", "Bubu Toons")))  # the episode's own title, not "Wishes Kite"
        parts.append(norm); t += probe_minutes(norm) * 60
    if len(parts) < 3:
        print("weekly: only", len(parts), "episodes, skipped")
        return None
    lst = os.path.join(out, "wk", "list.txt")
    open(lst, "w").write("".join(f"file '{p}'\n" for p in parts))
    dst = os.path.join(out, "weekly.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", "-movflags", "+faststart", dst], check=True)
    return "weekly.mp4", chapters, t


def chapter_text(chapters):
    def ts(x):
        x = int(x)
        return f"{x // 3600}:{x % 3600 // 60:02d}:{x % 60:02d}" if x >= 3600 else f"{x // 60}:{x % 60:02d}"
    return "⏱️ Chapters\n" + "\n".join(f"{ts(a)} {n}" for a, n in chapters)


def probe_minutes(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                       capture_output=True, text=True)
    return float(r.stdout.strip() or 0) / 60


def make_batch(seed_bump=0, dry=False):
    cfg = load(CONFIG, {})
    try:  # Phase 21: a small machine gets a smaller render preset instead of failing (never claimed as bigger)
        from . import independence
        RENDER_PRESET.update(independence.apply_render_preset())
        print("render preset:", RENDER_PRESET)
    except Exception as e:
        print("render preset check skipped:", e)
    brand = cfg.get("brand", "Bubu Toons")
    os.environ["STUDIO_BRAND"] = brand
    if not os.environ.get("BUBU_TOPIC") and cfg.get("next_topic"):  # topic the owner picked on the dashboard
        os.environ["BUBU_TOPIC"] = cfg["next_topic"]
        if not dry:
            cfg["next_topic"] = ""
            save(CONFIG, cfg)
    today = dt.datetime.now(PKT).date()
    batch = today.strftime("%Y%m%d") + (f"r{seed_bump}" if seed_bump else "") + ("tt" if os.environ.get("BUBU_ONLY_TIKTOK") == "1" else "") + ("own" if os.environ.get("BUBU_OWN_STORY") else "")
    P = load(PLAN, None) if PHASE == "finish" else None
    if P:  # 3D in parallel: the plan job chose the batch; this job finishes it
        batch, seed_bump, today = P["batch"], P["seed_bump"], dt.date.fromisoformat(P["today"])
    elif not dry and release_exists(batch):  # a second set on the same day gets its own id
        batch += dt.datetime.now(PKT).strftime("t%H%M")
        seed_bump = seed_bump or int(dt.datetime.now(PKT).strftime("%H%M"))
    seed = today.toordinal() * 10 + seed_bump
    history = load(HISTORY, [])
    out = os.path.join(ROOT, "out", batch)
    os.makedirs(out, exist_ok=True)
    ncfg = cfg.get("narration", {})
    voice = narrate.Voice(ncfg, os.path.join(out, "tts")) if ncfg.get("enabled") else None
    # 9 Dec 2026: Munna & Mama are the only characters of Bubu Toons; the old casts (Ali/Sara..., Bunty/Pari family)
    # and their story engines were removed on the owner's request.
    if not voice:
        raise SystemExit("narration is off in config.json: Munna & Mama videos need their voices")
    return make_munna_batch(cfg, brand, today, batch, seed, seed_bump, history, out, voice, dry)



def make_munna_batch(cfg, brand, today, batch, seed, seed_bump, history, out, voice, dry=False):
    """Munna & Mama: 1 main story (2-3 min) + 2 Shorts (15-25 s, each a complete little story), plus
    config "tiktok_extra_shorts" more Shorts that go to TikTok only (owner, 13 Dec 2026: 3 + 4 = 7 TikToks a day,
    all in the same approval). BUBU_ONLY_TIKTOK=1 makes a set of only those TikTok Shorts. Only these two
    characters, always the same 3D models (studio/cast3d). Nothing posts without the owner's Approve."""
    from . import munna as saga  # (named saga for history: the old Bunty & Pari engine had the same shape)
    only_tt = os.environ.get("BUBU_ONLY_TIKTOK") == "1"
    n_tt = int(cfg.get("tiktok_extra_shorts", 0))
    if PHASE == "finish":  # the stories, voices and research were made by the plan job
        P = load(PLAN, {})
        plan = P["plan"]
        if P.get("videos"):
            videos = [(k, f, load(sp, None)) for k, f, sp in P["videos"]]
        else:  # a plan from before 13 Dec 2026
            videos = [(k, f, load(sp, None)) for (k, f), sp in zip((("main", "long"), ("short1", "short"), ("short2", "short")), P["stories"])]
        voice.fallbacks = P.get("fallbacks", 0)
        voice.silent, voice.used = P.get("silent", 0), P.get("voice_used", {})
    else:
        own = os.environ.get("BUBU_OWN_STORY", "").strip()
        if own:  # the owner's own story from the dashboard (issue "MY STORY"): one video, nothing else
            from . import own_story
            spec = own_story_spec(own)
            kind = "short" if spec.get("kind") == "short" else "main"
            st = own_story.make(voice, seed, kind, spec.get("title") or "Meri Kahani", spec.get("story", ""), spec.get("minutes"), spec.get("moral", ""))
            plan = {"main": None, "shorts": [], "tiktok": [], "own": own, "kind": kind}
            videos = [("main" if kind == "main" else "short1", "long" if kind == "main" else "short", st)]
        else:
            plan = saga.plan_day(seed, today=today)
            force = os.environ.get("BUBU_TOPIC", "").strip()
            if force in saga.MAINS:
                plan["main"] = force
            if only_tt:
                plan["main"], plan["shorts"] = None, []
            taken = set(plan["shorts"])
            # Phase 21: the TikTok-only Shorts are other kinds of story than the day's YouTube Shorts (14 Dec had
            # gift:balloon on YouTube and gift:boat on TikTok: one story told twice)
            pats = {saga._pattern(k) for k in plan["shorts"]} if hasattr(saga, "_pattern") else set()
            extra = [k for k in saga.random_plan(seed + 7, n_tt + 6, today, avoid_patterns=pats)["shorts"] if k not in taken][:n_tt] if n_tt else []
            plan["tiktok"] = extra
            print("munna plan:", plan)
            videos = []
            if plan["main"]:
                videos.append(("main", "long", saga.make(voice, seed, plan["main"], "main")))
            videos += [(f"short{i + 1}", "short", saga.make(voice, seed + 13 * (i + 1), k, "short")) for i, k in enumerate(plan["shorts"])]
            videos += [(f"tiktok{i + 1}", "short", saga.make(voice, seed + 101 * (i + 1), k, "short")) for i, k in enumerate(extra)]
        for key, _, st in videos:
            st["brand"] = brand
            if not dry:
                saga.register(st, today)
            save(os.path.join(out, key + "_" + st["topic"] + ".json"), st)
        if PHASE == "plan":  # stop here: parallel jobs render the 3D frames, then the finish job goes on
            run_state(batch, "planned", dry)
            vs = [[k, f, os.path.join(out, k + "_" + st["topic"] + ".json")] for k, f, st in videos]
            save(PLAN, {"batch": batch, "seed_bump": seed_bump, "today": str(today), "plan": plan, "fallbacks": voice.fallbacks,
                        "silent": voice.silent, "voice_used": voice.used,
                        "videos": vs, "stories": [v[2] for v in vs]})
            print("plan ready:", PLAN)
            return out, None
    main = next((st for k, _, st in videos if k == "main"), None)
    shorts = [st for k, _, st in videos if k != "main"]
    why = {"main": "Munna & Mama: " + main["munna"]["category"]} if main else {"tiktok": "TikTok Shorts"}
    if plan.get("own"):
        why = {"own": "Owner's own story (dashboard)"}

    # Editor
    files = {}
    srts = {}
    story_of = {}
    if main:
        render_video(cfg, main, os.path.join(out, "main.mp4"), "long", crf=24, budget_s=float(cfg.get("budget_main_s", 9000)), key="main")
        to_4k(cfg, os.path.join(out, "main.mp4"))
        files["main"] = "main.mp4"
        srts["main"] = narrate.timed_lines(main, "long")
        story_of["main"] = main
    wk = None
    if main and not plan.get("own") and today.weekday() in (2, 6) and cfg.get("weekly", True) and (not dry or os.environ.get("BUBU_WEEKLY_TEST")):
        try:
            wk = weekly_compilation(out, max_min=int(cfg.get("compilation_max_min", 40)), oldest_first=today.weekday() == 2)
        except Exception as e:  # the normal set still goes out
            print("weekly failed:", e)
    for key, fmt, st in videos:
        if key == "main":
            continue
        if key.startswith("short") and len([k for k in files if not k.startswith("tiktok")]) >= int(cfg.get("items_per_day", 3)) - (1 if wk else 0):
            continue
        render_video(cfg, st, os.path.join(out, key + ".mp4"), "short", budget_s=float(cfg.get("budget_short_s", 1500)), key=key)
        to_4k(cfg, os.path.join(out, key + ".mp4"))
        files[key] = key + ".mp4"
        srts[key] = narrate.timed_lines(st, "short")
        story_of[key] = st
    first = "main" if main else next(iter(files))
    try:
        if not main:
            raise RuntimeError("no main video: thumbnail from the first Short")
        saga.thumb(main, os.path.join(out, "thumb.jpg"), video=os.path.join(out, "main.mp4"))  # this story's scene + the two + title
    except Exception as e:  # never lose a batch over a thumbnail
        print("thumb fallback:", e)
        if main:
            png = os.path.join(out, "thumb.png")
            engine.still(main, 8.0, png, "long", size=(1280, 720), title=main["munna"]["title"]["thumb"])
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", png, "-q:v", "3", os.path.join(out, "thumb.jpg")], check=True)
        else:
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "2", "-i", os.path.join(out, files[first]), "-frames:v", "1",
                            "-vf", "scale=720:-2", "-q:v", "3", os.path.join(out, "thumb.jpg")], check=True)
    try:  # the review picture shows the real 3D frames when there are some
        import render3d
        fmt0 = "long" if main else "short"
        render3d.sheet(os.path.join(FRAMES, first), render3d.n_frames(story_of[first], fmt0), os.path.join(out, "review.png"))
    except Exception:
        st0 = story_of[first]
        engine.contact_sheet(dict(st0, scenes=st0["scenes"][::max(1, len(st0["scenes"]) // 12)][:12]), os.path.join(out, "review.png"),
                             "long" if main else "short")

    # Reviewer
    problems = {}
    if FELL_BACK:
        problems["renderer"] = FELL_BACK
    if voice.fallbacks:
        problems["narrator"] = voice.report() if hasattr(voice, "report") else f"{voice.fallbacks} lines used a backup voice"
    for key, st in story_of.items():  # Phase 21: a story that repeats most of a recent one's lines is flagged
        try:
            rep = saga.repeat_report(st, today=today) if hasattr(saga, "repeat_report") else None
            if rep:
                problems[key + "_repeat"] = rep
        except Exception as e:
            print("repeat check skipped:", e)
    for key, fn in files.items():
        p, dur = review.check_video(os.path.join(out, fn), "main" if key == "main" else "short")
        if p:
            problems[key] = p
    if wk:
        files["weekly"] = wk[0]
    topics = {k: st["topic"] for k, st in story_of.items() if k in files}
    formats = {k: "story" for k in topics}
    if wk:
        topics["weekly"], formats["weekly"] = main["topic"], "weekly"
    meta = {"batch": batch, "brand": brand, "topics": topics, "formats": formats, "viral": why, "research": {"munna": plan},
            "problems": problems, "items": {}}
    for key, st in story_of.items():
        if key not in files:
            continue
        kind = "main" if key == "main" else "short"
        it = {"file": files[key], "title": saga.title(st, brand, kind), "description": saga.description(st, brand, kind),
              "tags": saga.tags(st, brand, kind), "cast": [saga.rename("Munna"), saga.rename("Mama")]}
        if hasattr(saga, "platform_captions"):  # Dec 13: TikTok and Instagram get their own text (same story)
            caps = saga.platform_captions(st, brand, kind)
            it["tiktok_caption"], it["instagram_caption"] = caps["tiktok"], caps["instagram"]
            if caps.get("facebook"):
                it["facebook_caption"] = caps["facebook"]
        if key.startswith("tiktok"):
            it["platforms"] = ["tiktok"]
        for sc in ("hi", "ur"):
            fn = f"{key}.{sc}.srt"
            open(os.path.join(out, fn), "w").write(narrate.srt(srts.get(key, []), sc))
            it.setdefault("subtitles", {})[sc] = fn
        meta["items"][key] = it
    if getattr(voice, "silent", 0):  # Phase 21: no voice engine worked for some lines: the words go into the picture
        sc = cfg.get("narration", {}).get("script", "hi")
        for key, fn in files.items():
            if key in meta["items"] and burn_subtitles(os.path.join(out, fn), os.path.join(out, f"{key}.{sc}.srt")):
                meta["items"][key]["subtitle_led"] = True
    for key, it in meta["items"].items():
        bad = review.text_problems(it)  # e.g. a raw "{T}" slot in a caption (14 Dec 2026)
        if bad:
            problems[key + "_text"] = bad
        it["resolution"] = RESOLUTION.get(key) or "unknown"
        it["hashtag_basis"] = hashtag_basis()
    meta["system"] = {"ai_used": False, "voice": dict(getattr(voice, "used", {})), "render_preset": RENDER_PRESET}
    save(os.path.join(out, "meta.json"), meta)
    print("batch ready:", out, "problems:", problems)
    if dry:
        return out, meta

    assets = [os.path.join(out, f) for f in list(files.values()) + ["thumb.jpg", "meta.json", "review.png"]]
    assets += [os.path.join(out, f) for it in meta["items"].values() for f in it.get("subtitles", {}).values()]
    subprocess.run(["gh", "release", "create", f"batch-{batch}", *assets, "--title", f"Batch {batch}",
                    "--notes", f"Topics: {topics}", "--prerelease"], check=True)
    times = cfg.get("times", {})
    topics_line = ((f"Munna & Mama: main story **{main['munna']['title']['roman']}** ({main['munna']['category']}), " if main else "TikTok set: ")
                   + "shorts: " + ", ".join(st["munna"]["title"]["roman"] for st in shorts))
    if os.environ.get("TELEGRAM_BOT_TOKEN") and os.environ.get("TELEGRAM_CHAT_ID") and main:
        from . import telegram as tg
        lines = [f"<b>🎬 {brand}: aaj ki kahaniyan tayyar hain ({today})</b>", "", "🔎 " + topics_line.replace("**", ""), ""]
        for key in files:
            lines.append(f"• <b>{key}</b> ({times.get(key, '')} PKT): {meta['items'][key]['title']}")
        if problems:
            lines += ["", f"⚠️ Reviewer notes: {problems}"]
        lines += ["", "Videos dekh kar ✅ dabayen to YouTube + Facebook par schedule ho jayengi."]
        tg.send_photo(os.path.join(out, "thumb.jpg"), "Thumbnail")
        for key in files:
            tg.send_video(os.path.join(out, files[key]), f"{key}: {meta['items'][key]['title']}")
        tg.send_text("\n".join(lines), tg.approval_buttons(batch))
    else:
        from . import gh_approval
        print("approval issue:", gh_approval.open_issue(batch, meta, times, topics_line))
    update_dashboard(batch, today, meta, times, topics, formats, why)
    try:
        saga.write_dashboard(plan=plan, main=main)  # the "Kahani tool" card (saga here is bot/munna.py)
    except Exception as e:
        print("kahani dashboard skipped:", e)
    state = load(STATE, {"offset": 0, "batches": {}})
    state["batches"][batch] = {"status": "waiting", "created": dt.datetime.now(PKT).isoformat()}
    save(STATE, state)
    run_state(batch, "finished", dry)
    history.append({"date": str(today), "batch": batch, "main": main["topic"] if main else None, "shorts": [st["topic"] for st in shorts], "formats": formats,
                    "viral": why, "status": "waiting", "munna": plan})
    save(HISTORY, history)
    return out, meta


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--bump", type=int, default=0)
    a = ap.parse_args()
    make_batch(a.bump, a.dry)
