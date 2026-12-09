"""Daily run: Researcher -> Director/Lyricist -> Editor -> Reviewer -> approval request on Telegram.

python -m bot.daily            (normal run)
python -m bot.daily --dry      (no Telegram / no GitHub release: just make the files in out/)
"""
import argparse
import datetime as dt
import glob
import json
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "studio"))
import engine  # noqa: E402

from . import cast, episode, narrate, research, review, song, songs, stats as perf, thumbs, viral, writer  # noqa: E402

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


def write_checked(make, kind, seed, tries=4):
    for k in range(tries):
        story = make(seed + k * 101)
        problems = review.check_story(story, kind)
        if not problems:
            return story
        print("story rejected:", problems)
    return story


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
    items = [{"key": k, "title": v["title"], "url": base + v["file"], "time": times.get(k, ""),
              "kind": k if k in ("main", "weekly") else "short", "description": v["description"],
              "tags": ", ".join(v["tags"])} for k, v in meta["items"].items()]
    d["batches"] = [b for b in d["batches"] if b["id"] != batch]
    d["batches"].insert(0, {"id": batch, "date": str(today), "topic_keys": dict(topics), "status": "waiting", "thumb": base + "thumb.jpg",
                            "sheet": base + "review.png",
                            "topics": {k: topic_name(t) for k, t in topics.items()}, "items": items,
                            "formats": dict(formats or {}), "why": dict(why or {})})
    d["batches"] = d["batches"][:30]
    save(p, d)


def release_exists(batch):
    r = subprocess.run(["gh", "release", "view", f"batch-{batch}"], capture_output=True, text=True)
    return r.returncode == 0


def build_compilation(first, first_topic, history, seed, stats, today, brand, target_s, voice=None):
    """Main video = many short episodes back to back (15-30 min). Alternates stories and learning,
    each topic used once before any repeats. Returns [(topic, story), ...]."""
    from .writer import LEARN, TOPICS
    eps = [(first_topic, first)]
    used = {first_topic}
    total = sum(sc["duration"] for sc in first["scenes"])
    learn_next = first.get("format") != "learning"
    k = 0
    while total < target_s and k < 60:
        k += 1
        s = seed + 1000 + k * 37
        pool = LEARN if learn_next else TOPICS
        if all(t in used for t in pool):
            used -= set(pool)  # every topic of this kind already in: allow repeats (new seed = new scenes)
        if learn_next:
            t = research.pick_learning(history, s, exclude=tuple(used), stats=stats)
            st = write_checked(lambda x, t=t: writer.Teacher(x).learning_story(t, writer.titles(t, brand, "main")), "main", s)
        else:
            t = research.pick_story(history, s, exclude=tuple(used), stats=stats, today=today)
            st = write_checked(lambda x, t=t: writer.Writer(x).main_story(t, writer.titles(t, brand, "main")), "main", s)
        st["brand"] = brand
        if voice:
            narrate.apply(st, t, voice)
        eps.append((t, st)); used.add(t)
        total += sum(sc["duration"] for sc in st["scenes"])
        learn_next = not learn_next
    return eps


def render_compilation(eps, out, path, max_mb=280):
    """Render every episode (intro only on the first, outro only on the last) and join them.
    Returns (chapters [(start_seconds, name)], subtitle lines). Re-encodes smaller if over vidIQ's ~299 MB limit."""
    parts, chapters, subs, t = [], [], [], 0.0
    for i, (topic, st) in enumerate(eps):
        st = dict(st, intro=(i == 0), outro=(i == len(eps) - 1))
        fn = os.path.join(out, f"ep{i:02d}.mp4")
        dur = engine.render(st, fn, "long", crf=27)
        if st.get("narrated"):
            hi, ur, _ = narrate.names(topic)
            chapters.append((t, f"{hi} | {ur}"))
            subs += narrate.timed_lines(st, "long", offset=t)
        else:
            chapters.append((t, writer.info(topic)["en"]))
        t += dur
        parts.append(fn)
    lst = os.path.join(out, "concat.txt")
    open(lst, "w").write("".join(f"file '{os.path.abspath(p)}'\n" for p in parts))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst,
                    "-c", "copy", "-movflags", "+faststart", path], check=True)
    size_mb = os.path.getsize(path) / 1e6
    if size_mb > max_mb:
        kbps = int(max_mb * 8000 / t) - 160
        tmp = path + ".small.mp4"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", path, "-c:v", "libx264", "-preset", "veryfast",
                        "-b:v", f"{kbps}k", "-maxrate", f"{kbps}k", "-bufsize", f"{2*kbps}k", "-pix_fmt", "yuv420p",
                        "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", tmp], check=True)
        os.replace(tmp, path)
    for p in parts + [lst]:
        os.remove(p)
    return chapters, subs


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
                if len(miss) > n * 0.1:
                    raise RuntimeError(f"{len(miss)} of {n} frames missing")
                for i in miss:  # a few lost frames: make them here
                    render3d.render_frames(story, fmt, fd, i, i + 1, scene_range)
                return render3d.assemble(story, path, fmt, fd, scene_range, crf)
            return render3d.render(story, path, fmt, scene_range, crf=crf, budget_s=budget_s)
        except Exception as e:
            import traceback
            traceback.print_exc()
            print("3D render failed, falling back to 2D:", repr(e))
            FELL_BACK.append(f"{key or os.path.basename(path)}: 3D failed ({e!r:.120}), made in 2D")
    return engine.render(story, path, fmt, scene_range, crf=crf)


def weekly_compilation(out, max_min=30):
    """Sunday: the week's main episodes back to back (up to ~30 min) for long watch time. -> (file, chapters, seconds)"""
    d = load(os.path.join(ROOT, "docs", "batches.json"), {})
    done = [b for b in d.get("batches", []) if b.get("status") in ("published", "approved") and b.get("items")]
    parts, chapters, t = [], [], 0.0
    for b in done[:8]:
        tmp = os.path.join(out, "wk", b["id"])
        os.makedirs(tmp, exist_ok=True)
        url = next((it["url"] for it in b["items"] if it.get("key") == "main"), None)
        f = os.path.join(tmp, "main.mp4")
        r = subprocess.run(["curl", "-sfL", "--retry", "3", "-o", f, url], capture_output=True, text=True) if url else None
        if not r or r.returncode or not os.path.exists(f) or os.path.getsize(f) < 100000:
            print("weekly: skip", b["id"]); continue
        dur = probe_minutes(f) * 60
        if parts and t + dur > max_min * 60:
            break
        chapters.append((t, (b.get("topics") or {}).get("main", "Bubu Toons")))
        parts.append(f); t += dur
    if len(parts) < 3:
        print("weekly: only", len(parts), "episodes, skipped")
        return None
    lst = os.path.join(out, "wk", "list.txt")
    open(lst, "w").write("".join(f"file '{p}'\n" for p in parts))
    dst = os.path.join(out, "weekly.mp4")
    r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", dst])
    if r.returncode:  # different encodings: join by re-encoding
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c:v", "libx264", "-preset", "veryfast",
                        "-crf", "24", "-c:a", "aac", "-b:a", "128k", dst], check=True)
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


def short1_range(story, max_len=30):
    total, n = 0.0, 0
    for sc in story["scenes"]:
        if total + sc["duration"] > max_len:
            break
        total += sc["duration"]; n += 1
    return (1, max(n, 3))


def make_batch(seed_bump=0, dry=False):
    cfg = load(CONFIG, {})
    brand = cfg.get("brand", "Bubu Toons")
    os.environ["STUDIO_BRAND"] = brand
    if not os.environ.get("BUBU_TOPIC") and cfg.get("next_topic"):  # topic the owner picked on the dashboard
        os.environ["BUBU_TOPIC"] = cfg["next_topic"]
        if not dry:
            cfg["next_topic"] = ""
            save(CONFIG, cfg)
    today = dt.datetime.now(PKT).date()
    batch = today.strftime("%Y%m%d") + (f"r{seed_bump}" if seed_bump else "")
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
    episodes = bool(voice) and cfg.get("main_mode", "episode") == "episode"
    lo_min, hi_min = cfg.get("main_minutes", [4, 6])
    if cfg.get("story_engine") == "munna" and voice:  # Dec 9 2026: Munna & Mama, the only two characters (bot/munna.py)
        return make_munna_batch(cfg, brand, today, batch, seed, seed_bump, history, out, voice, dry)
    if cfg.get("story_engine") == "saga" and voice:  # Dec 2026: every video is a family story (bot/saga.py)
        return make_saga_batch(cfg, brand, today, batch, seed, seed_bump, history, out, voice, dry)

    # 1. Researcher
    queue = sorted(glob.glob(os.path.join(ROOT, "stories", "queue", "*.json")))
    main_topic, short_topics, report = research.pick_topics(history, os.environ.get("YT_API_KEY"), seed=seed, today=today)
    print("research:", json.dumps(report))

    # 2. Director + Lyricist
    stats = perf.update() if not dry else perf.load()  # views & likes of everything posted so far
    rep = viral.run(stats) if not dry else viral.load()  # what is going viral: our channel + the market
    learning_day = research.learning_day(today, stats)
    learn_main = research.pick_learning(history, seed, stats=stats)
    learn_short = research.pick_learning(history, seed + 1, exclude=(learn_main,), stats=stats)
    story_main = research.pick_story(history, seed, stats=stats, today=today)
    story_short = research.pick_story(history, seed + 1, exclude=(story_main,), stats=stats, today=today)
    plan = load(os.path.join(ROOT, "data", "calendar.json"), {}).get("days", {}).get(str(today))
    if plan and not seed_bump:  # the 5-month calendar decides the day (a "redo" set picks fresh topics)
        learning_day = plan["kind"] == "learning"
        if learning_day:
            learn_main = plan["main"]
        else:
            story_main = plan["main"]
        learn_short = plan.get("learn_short", learn_short)
        story_short = plan.get("story_short", story_short)
        print("calendar:", plan)
    # viral research, step 1: a topic that clearly wins on OUR channel takes the main slot
    why = {}
    own_topics = rep.get("own_topics") or {}
    recent_mains = [h.get("main") for h in history[-4:]]
    if len(own_topics) >= 3 and not seed_bump and not os.environ.get("BUBU_TOPIC"):
        vals = sorted(own_topics.values())
        best = max(own_topics, key=own_topics.get)
        if own_topics[best] >= 2 * max(vals[len(vals) // 2], 0.5) and best not in recent_mains:
            if best in writer.LEARN:
                learning_day, learn_main = True, best
            elif best in writer.TOPICS:
                learning_day, story_main = False, best
            if best in writer.LEARN or best in writer.TOPICS:
                why["main"] = f"{topic_name(best)} gets the most views per day on our channel"
                print("viral main:", best, own_topics[best])
    # trend engine: a brand-new story about something that is trending right now (bot/trend_engine.py)
    trend_short = None
    if not seed_bump and not os.environ.get("BUBU_TOPIC") and not dry:
        try:
            from . import trend_engine
            hot_new = [k for k in trend_engine.fresh(history) if k in writer.TOPICS and k != story_main]
            spare = [k for k in trend_engine.unused(history) if k in writer.TOPICS and k != story_main]
            if hot_new and not learning_day and "main" not in why:
                story_main = hot_new[0]
                why["main"] = f"new story: {topic_name(story_main)} is trending"
            elif learning_day and (hot_new or spare):  # on learning days the story Short is the 3rd upload
                story_short = trend_short = (hot_new or spare)[0]
                why["short2"] = f"new story: {topic_name(story_short)}" + (" is trending" if hot_new else "")
            print("trend engine:", {"hot_new": hot_new[:3], "spare": spare[:3], "main": story_main, "short": story_short})
        except Exception as e:  # never stop the day for this
            print("trend engine step skipped:", e)
    main_topic, short_topics = story_main, [story_short, story_short]
    day = today.toordinal() + seed_bump
    main_pair = cast.pair_for(day, 0)  # a different pair of friends in every video
    print("cast main:", [f["key"] for f in main_pair])
    if queue:  # a hand-written (or Claude-written) story waits in the queue: use it first
        main = json.load(open(queue[0]))
        main_topic = main.get("topic", main_topic)
        shutil.move(queue[0], queue[0] + ".used")
    elif episodes:  # one full 4-6 min episode about one topic
        force = os.environ.get("BUBU_TOPIC", "").strip()  # owner can ask for a topic (workflow input)
        if force in writer.LEARN:
            learning_day, learn_main = True, force
        elif force in writer.TOPICS:
            learning_day, main_topic = False, force
        if learning_day:
            main_topic = learn_main
            main = episode.learning_episode(main_topic, voice, seed, lo_min * 60, hi_min * 60, friends=main_pair)
        else:
            main = episode.story_episode(main_topic, voice, seed, lo_min * 60, hi_min * 60, friends=main_pair)
    elif learning_day:
        main_topic = learn_main
        main = write_checked(lambda s: writer.Teacher(s).learning_story(main_topic, writer.titles(main_topic, brand, "main")), "main", seed)
    else:
        main = write_checked(lambda s: writer.Writer(s).main_story(main_topic, writer.titles(main_topic, brand, "main")), "main", seed)
    # shorts mix both kinds: one of the other format, then one more
    if learning_day:
        short_topics = [short_topics[0], learn_short]
        makers = [lambda s, t: writer.Writer(s).short_story(t, writer.titles(t, brand, "short")),
                  lambda s, t: writer.Teacher(s).learning_story(t, writer.titles(t, brand, "short"), short=True)]
    else:
        short_topics = [learn_short, short_topics[0]]
        makers = [lambda s, t: writer.Teacher(s).learning_story(t, writer.titles(t, brand, "short"), short=True),
                  lambda s, t: writer.Writer(s).short_story(t, writer.titles(t, brand, "short"))]
    # viral research, step 2: the third upload (short2) is a song or a short, about what is hot now
    short2_fmt = (plan or {}).get("short2") or "short"
    if short2_fmt == "short" and today.weekday() != 6 and viral.songs_hot(rep):
        short2_fmt = "song"; why["format"] = "songs are getting the most views right now"
    elif short2_fmt == "song" and viral.songs_cold(rep):
        short2_fmt = "short"; why["format"] = "on our channel songs get fewer views than shorts"
    if short2_fmt == "song" and not voice:
        short2_fmt = "short"  # songs need the narrator voice
    if short2_fmt == "song":
        allowed = [k for k in list(writer.LEARN) + list(writer.TOPICS) + list(songs.SPECIAL_SONGS) if song.has_song(k)]
        t2 = (plan or {}).get("song") or short_topics[0]
    else:
        allowed = list(writer.TOPICS if learning_day else writer.LEARN)  # must match makers[0]
        t2 = short_topics[0]
    recent = recent_mains + [x for h in history[-3:] for x in h.get("shorts", []) if x]
    recent += [x for h in history[-7:] for x in h.get("shorts", []) if x in songs.SPECIAL_SONGS]  # a special song at most once a week
    hot = viral.hot_topics(rep, allowed, exclude=recent + [main_topic])
    if hot and t2 not in hot and t2 not in songs.SPECIAL_SONGS and t2 != trend_short:
        why["short2"] = f"{topic_name(hot[0])} is trending ({'song' if short2_fmt == 'song' else 'short'})"
        t2 = hot[0]
    short_topics = [t2] + short_topics[1:]
    print("short2:", short2_fmt, t2, why)
    shorts = []
    for i, (t, m) in enumerate(zip(short_topics, makers)):
        if i == 0 and short2_fmt == "song":
            shorts.append(song.make_song(t, voice, seed + 13, friends=cast.pair_for(today.toordinal() + seed_bump, 1), short=True))
        else:
            shorts.append(write_checked(lambda s, t=t, m=m: m(s, t), "short", seed + 13 * (i + 1)))
    formats = {"main": "learning" if main.get("format") == "learning" else "story"}
    formats["short1"] = formats["main"]
    formats["short2"] = "song" if short2_fmt == "song" else ("story" if learning_day else "learning")  # = makers[0]
    formats["short3"] = "learning" if learning_day else "story"
    for st in [main] + shorts:
        st["brand"] = brand
    cast.apply(main, main_pair)
    short_pairs = [cast.pair_for(day, i + 1) for i in range(len(shorts))]
    for st, pr in zip(shorts, short_pairs):
        cast.apply(st, pr)
    pair_of = {"main": main_pair, "short1": main_pair, **{f"short{i+2}": pr for i, pr in enumerate(short_pairs)}}

    if voice:  # Hindi/Urdu storyteller on every scene
        cast.use(main_pair)
        narrate.apply(main, main_topic, voice)
        for st, t, pr in zip(shorts, short_topics, short_pairs):
            cast.use(pr)
            narrate.apply(st, t, voice)
    save(os.path.join(out, "main.json"), main)
    for i, st in enumerate(shorts):
        save(os.path.join(out, f"short{i+2}.json"), st)

    # 3. Editor
    files = {}
    if episodes:
        engine.render(main, os.path.join(out, "main.mp4"), "long", crf=24)
        chapters, subs = [], narrate.timed_lines(main, "long")
        print("episode:", main_topic, len(main["scenes"]), "scenes")
    else:
        lo, hi = cfg.get("main_minutes", [5, 15])
        target = float(cfg.get("main_target_minutes", lo + 0.5)) * 60
        eps = build_compilation(main, main_topic, history, seed, stats, today, brand, target_s=target, voice=voice)
        print("compilation:", len(eps), "episodes", [t for t, _ in eps])
        chapters, subs = render_compilation(eps, out, os.path.join(out, "main.mp4"))
    srts = {}
    if voice:
        srts["main"] = subs
        srts["short1"] = narrate.timed_lines(main, "short", short1_range(main))
        for i, st in enumerate(shorts):
            srts[f"short{i+2}"] = narrate.timed_lines(st, "short")
    files["main"] = "main.mp4"
    engine.render(main, os.path.join(out, "short1.mp4"), "short", short1_range(main))
    files["short1"] = "short1.mp4"
    wk = None
    if today.weekday() == 6 and cfg.get("weekly", True) and (not dry or os.environ.get("BUBU_WEEKLY_TEST")):
        try:
            wk = weekly_compilation(out)
        except Exception as e:  # the normal set still goes out
            print("weekly failed:", e)
    for i, st in enumerate(shorts):
        if len(files) >= int(cfg.get("items_per_day", 4)) - (1 if wk else 0):
            break
        engine.render(st, os.path.join(out, f"short{i+2}.mp4"), "short")
        files[f"short{i+2}"] = f"short{i+2}.mp4"
    # thumbnail from the celebration scene of the main story (+3s intro)
    k = len(main["scenes"]) - (2 if main.get("format") == "learning" else 1)  # learning: the recap with every item
    t_thumb = 3.0 + sum(s["duration"] for s in main["scenes"][:k]) + (4.0 if main.get("format") == "learning" else 2.0)
    if main.get("episode"):  # a bright teaching scene a little way in
        items = [i for i, s in enumerate(main["scenes"]) if s.get("_beat") == "item"]
        k = items[min(2, len(items) - 1)] if items else 1
        t_thumb = 3.0 + sum(s["duration"] for s in main["scenes"][:k]) + 2.5
    word = writer.THUMB_WORDS.get(main_topic, writer.info(main_topic)["en"].upper() + "!")
    try:  # the two friends big + the topic's object + 1-2 words
        thumbs.make(main, main_topic, os.path.join(out, "thumb.jpg"), word)
    except Exception as e:  # never lose a batch over a thumbnail: fall back to a frame of the video
        print("thumb fallback:", e)
        png = os.path.join(out, "thumb.png")
        engine.still(main, t_thumb, png, "long", size=(1280, 720), title=word)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", png, "-q:v", "3", os.path.join(out, "thumb.jpg")], check=True)
    sheet = dict(main, scenes=main["scenes"][::max(1, len(main["scenes"]) // 12)][:12]) if main.get("episode") else main
    engine.contact_sheet(sheet, os.path.join(out, "review.png"), "long")

    # 4. Reviewer (video checks)
    problems = {}
    if voice and voice.fallbacks:
        problems["narrator"] = f"{voice.fallbacks} lines used the backup robot voice (Edge TTS not reachable)"
    for key, fn in files.items():
        p, dur = review.check_video(os.path.join(out, fn), "short" if key.startswith("short") else "main")
        if p:
            problems[key] = p
    if wk:  # Sunday: the week's episodes in one long video take the third upload
        files["weekly"] = wk[0]
    topics = {"main": main_topic, "short1": main_topic, "short2": short_topics[0], "short3": short_topics[1], "weekly": main_topic}
    topics = {k: v for k, v in topics.items() if k in files}
    formats = {k: v for k, v in formats.items() if k in files}
    if wk:
        formats["weekly"] = "weekly"
    meta = {"batch": batch, "brand": brand, "topics": topics, "formats": formats, "viral": why, "research": report,
            "problems": problems, "items": {},
            # studio-v2: say honestly how the picture was made (3D render size vs. the size of the file)
            "render": {"engine": "Blender Cycles (3D)" if cfg.get("renderer") == "3d" else "2D",
                       "scale": float(os.environ.get("BUBU_3D_SCALE", "0.66")), "fps": int(os.environ.get("BUBU_3D_FPS", "30")),
                       "note": "3D frames rendered at 66% of 1080p (1268x712 / 712x1268) and upscaled to a 1080p file; not native 1080p or 4K"}}
    for key in files:
        kind = "main" if key == "main" else "short"
        if formats.get(key) == "song":
            meta["items"][key] = {"file": files[key], "title": song.title(topics[key], brand, kind),
                                  "description": song.description(topics[key], brand, kind), "tags": song.tags(topics[key], brand, kind)}
            continue
        meta["items"][key] = {"file": files[key], "title": writer.titles(topics[key], brand, kind),
                              "description": writer.description(topics[key], brand, kind), "tags": writer.tags(topics[key], brand, kind)}
    if voice:  # Hindi + Urdu posting text, subtitles in both scripts
        mins = int(probe_minutes(os.path.join(out, "main.mp4")))
        for key in files:
            kind = "main" if key == "main" else "short"
            it = meta["items"][key]
            cast.use(pair_of.get(key, main_pair))
            it["cast"] = [f["names"][2] for f in pair_of.get(key, main_pair)]
            if formats.get(key) == "song":
                it["title"], it["description"], it["tags"] = (song.title(topics[key], brand, kind), song.description(topics[key], brand, kind),
                                                              song.tags(topics[key], brand, kind))
            else:
                it["title"] = narrate.title(topics[key], brand, kind, mins if kind == "main" and len(chapters) > 1 else None)
                it["description"] = narrate.description(topics[key], brand, kind, chapter_text(chapters) if kind == "main" and len(chapters) >= 3 else "")
                it["tags"] = narrate.tags(topics[key], brand, kind)
            for sc in ("hi", "ur"):
                fn = f"{key}.{sc}.srt"
                open(os.path.join(out, fn), "w").write(narrate.srt(srts.get(key, []), sc))
                it.setdefault("subtitles", {})[sc] = fn
    elif len(chapters) >= 3:  # YouTube chapters + "N min" in the title for the long compilation
        mi = meta["items"]["main"]
        mi["description"] = mi["description"].replace("\n\n", "\n\n" + chapter_text(chapters) + "\n\n", 1)
        mins = int(probe_minutes(os.path.join(out, "main.mp4")))
        mi["title"] = (mi["title"].split(" | ")[0] + f" + More | {mins} Min | {brand}")[:100]
    if "short1" in meta["items"] and not voice:
        meta["items"]["short1"]["title"] = (writer.info(main_topic)["en"] + "! (part 1) #shorts #kids #toddlers")[:100]
    if wk:
        names = [n for _, n in wk[1]]
        mins = int(wk[2] // 60)
        w = meta["items"]["weekly"]
        for n in (3, 2, 1, 0):  # as many episode names as fit in 100 characters
            w["title"] = f"Bubu Toons Weekly | {mins} Min Kids Cartoon | " + (", ".join(names[:n]) + " + More | " if n else "") + "Urdu Hindi"
            if len(w["title"]) <= 100:
                break
        w["description"] = (f"🌈 इस हफ़्ते की सारी वीडियो एक साथ! | اس ہفتے کی ساری ویڈیوز ایک ساتھ!\n\n{chapter_text(wk[1])}\n\n"
                            f"{mins} minutes of songs, stories and learning for kids in Urdu and Hindi.\n\n"
                            f"🔔 {brand} को सब्सक्राइब करें | سبسکرائب کریں!\n\n#urducartoon #hindicartoon #kidscartoon #{brand.replace(' ', '').lower()}")
        w["tags"] = ["kids cartoon compilation", "urdu cartoon", "hindi cartoon", "nursery rhymes compilation", "kids songs",
                     "abc song", "colors song", "bachon ki kahani", brand]
        w.pop("subtitles", None)
    save(os.path.join(out, "meta.json"), meta)
    print("batch ready:", out, "problems:", problems)

    if dry:
        return out, meta

    # 5. store the batch as a GitHub release so the publisher can fetch it later
    assets = [os.path.join(out, f) for f in list(files.values()) + ["thumb.jpg", "meta.json", "review.png"]]
    assets += [os.path.join(out, f) for it in meta["items"].values() for f in it.get("subtitles", {}).values()]
    subprocess.run(["gh", "release", "create", f"batch-{batch}", *assets, "--title", f"Batch {batch}",
                    "--notes", f"Topics: {topics}", "--prerelease"], check=True)

    # 6. ask the owner: GitHub Issue (default) or Telegram (if its secrets are set)
    times = cfg.get("times", {})
    topics_line = (f"main topic **{topic_name(main_topic)}**, shorts: "
                   + ", ".join(("🎵 " if i == 0 and formats.get("short2") == "song" else "") + topic_name(t) for i, t in enumerate(short_topics)))
    if why:
        topics_line += "\n\n🔥 Viral research: " + "; ".join(why.values())
    if os.environ.get("TELEGRAM_BOT_TOKEN") and os.environ.get("TELEGRAM_CHAT_ID"):
        from . import telegram as tg
        lines = [f"<b>🎬 {brand}: aaj ki videos tayyar hain ({today})</b>", "", "🔎 " + topics_line.replace("**", ""), ""]
        for key in files:
            lines.append(f"• <b>{key}</b> ({times.get(key, '')} PKT): {meta['items'][key]['title']}")
        if problems:
            lines += ["", f"⚠️ Reviewer notes: {problems}"]
        lines += ["", "Videos dekh kar ✅ dabayen to YouTube + Facebook par schedule ho jayengi."]
        tg.send_photo(os.path.join(out, "thumb.jpg"), "Thumbnail")
        for key in files:
            tg.send_video(os.path.join(out, files[key]), f"{key}: {meta['items'][key]['title']}")
        tg.send_text("\n".join(lines), tg.approval_buttons(batch))
    else:  # every mode asks for approval (manual mode: Approve posts Facebook, YouTube is uploaded by hand)
        from . import gh_approval
        print("approval issue:", gh_approval.open_issue(batch, meta, times, topics_line))

    update_dashboard(batch, today, meta, times, topics, formats, why)
    state = load(STATE, {"offset": 0, "batches": {}})
    state["batches"][batch] = {"status": "waiting", "created": dt.datetime.now(PKT).isoformat()}
    save(STATE, state)
    history.append({"date": str(today), "batch": batch, "main": main_topic, "shorts": short_topics, "formats": formats,
                    "viral": why, "status": "waiting"})
    save(HISTORY, history)
    return out, meta


def make_saga_batch(cfg, brand, today, batch, seed, seed_bump, history, out, voice, dry=False):
    """Bunty & Pari family stories: 1 main story (3-5 min) + 2 Shorts (each a complete little story),
    and on Sundays the week's stories in one long video. Topics come from the trends (bot/saga.py)."""
    from . import saga
    if PHASE == "finish":  # the stories, voices and research were made by the plan job
        P = load(PLAN, {})
        plan = P["plan"]
        main, *shorts = [load(f, None) for f in P["stories"]]
        voice.fallbacks = P.get("fallbacks", 0)
        g, t, guest, bg = plan["main"]
    else:
        stats = perf.update() if not dry else perf.load()
        rep = viral.run(stats) if not dry else viral.load()
        force = os.environ.get("BUBU_TOPIC", "").strip()
        plan = saga.plan_day(history, seed, research=rep, stats=stats, force=force or None)
        print("saga plan:", plan)
        g, t, guest, bg = plan["main"]
        main = saga.make_main(voice, seed, g, t, guest, bg)
        shorts = [saga.make_short(voice, seed + 13 * (i + 1), sg, st) for i, (sg, st) in enumerate(plan["shorts"])]
        for st in [main] + shorts:
            st["brand"] = brand
            saga.register(st)
            save(os.path.join(out, st["topic"] + ".json"), st)
        if PHASE == "plan":  # stop here: parallel jobs render the 3D frames, then the finish job goes on
            save(PLAN, {"batch": batch, "seed_bump": seed_bump, "today": str(today), "plan": plan, "fallbacks": voice.fallbacks,
                        "stories": [os.path.join(out, st["topic"] + ".json") for st in [main] + shorts]})
            print("plan ready:", PLAN)
            return out, None
    why = {"main": plan["why"]}

    # Editor
    files = {}
    render_video(cfg, main, os.path.join(out, "main.mp4"), "long", crf=24, budget_s=float(cfg.get("budget_main_s", 9000)), key="main")
    files["main"] = "main.mp4"
    srts = {"main": narrate.timed_lines(main, "long")}
    wk = None
    if today.weekday() == 6 and cfg.get("weekly", True) and (not dry or os.environ.get("BUBU_WEEKLY_TEST")):
        try:
            wk = weekly_compilation(out)
        except Exception as e:  # the normal set still goes out
            print("weekly failed:", e)
    story_of = {"main": main}
    for i, st in enumerate(shorts):
        if len(files) >= int(cfg.get("items_per_day", 3)) - (1 if wk else 0):
            break
        key = f"short{i + 1}"
        render_video(cfg, st, os.path.join(out, key + ".mp4"), "short", budget_s=float(cfg.get("budget_short_s", 1500)), key=key)
        files[key] = key + ".mp4"
        srts[key] = narrate.timed_lines(st, "short")
        story_of[key] = st
    try:
        saga.thumb(main, os.path.join(out, "thumb.jpg"), three_d=cfg.get("renderer") == "3d")
    except Exception as e:  # never lose a batch over a thumbnail
        print("thumb fallback:", e)
        png = os.path.join(out, "thumb.png")
        engine.still(main, 8.0, png, "long", size=(1280, 720), title=main["saga"]["title"]["thumb"])
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", png, "-q:v", "3", os.path.join(out, "thumb.jpg")], check=True)
    try:  # the review picture shows the real 3D frames when there are some
        import render3d
        fd = os.path.join(FRAMES, "main")
        render3d.sheet(fd, render3d.n_frames(main, "long"), os.path.join(out, "review.png"))
    except Exception:
        engine.contact_sheet(dict(main, scenes=main["scenes"][::max(1, len(main["scenes"]) // 12)][:12]), os.path.join(out, "review.png"), "long")

    # Reviewer
    problems = {}
    if FELL_BACK:
        problems["renderer"] = FELL_BACK
    if voice.fallbacks:
        problems["narrator"] = f"{voice.fallbacks} lines used the backup robot voice (Edge TTS not reachable)"
    for key, fn in files.items():
        p, dur = review.check_video(os.path.join(out, fn), "short" if key.startswith("short") else "main")
        if p:
            problems[key] = p
    if wk:
        files["weekly"] = wk[0]
    topics = {k: st["topic"] for k, st in story_of.items() if k in files}
    formats = {k: "story" for k in topics}
    if wk:
        topics["weekly"], formats["weekly"] = main["topic"], "weekly"
    meta = {"batch": batch, "brand": brand, "topics": topics, "formats": formats, "viral": why, "research": {"saga": plan},
            "problems": problems, "items": {},
            # studio-v2: say honestly how the picture was made (3D render size vs. the size of the file)
            "render": {"engine": "Blender Cycles (3D)" if cfg.get("renderer") == "3d" else "2D",
                       "scale": float(os.environ.get("BUBU_3D_SCALE", "0.66")), "fps": int(os.environ.get("BUBU_3D_FPS", "30")),
                       "note": "3D frames rendered at 66% of 1080p (1268x712 / 712x1268) and upscaled to a 1080p file; not native 1080p or 4K"}}
    for key, st in story_of.items():
        if key not in files:
            continue
        kind = "main" if key == "main" else "short"
        it = {"file": files[key], "title": saga.title(st, brand, kind), "description": saga.description(st, brand, kind),
              "tags": saga.tags(st, brand, kind), "cast": ["Bunty", "Pari", "Dadi", "Ammi", "Abbu", "Mano"]}
        for sc in ("hi", "ur"):
            fn = f"{key}.{sc}.srt"
            open(os.path.join(out, fn), "w").write(narrate.srt(srts.get(key, []), sc))
            it.setdefault("subtitles", {})[sc] = fn
        meta["items"][key] = it
    if wk:
        names = [n for _, n in wk[1]]
        mins = int(wk[2] // 60)
        for n in (3, 2, 1, 0):
            title = f"Bunty Pari Weekly | {mins} Min Family Cartoon | " + (", ".join(names[:n]) + " + More | " if n else "") + "Urdu Hindi"
            if len(title) <= 100:
                break
        meta["items"]["weekly"] = {"file": wk[0], "title": title,
                                   "description": (f"🌈 इस हफ़्ते की सारी कहानियाँ एक साथ! | اس ہفتے کی ساری کہانیاں ایک ساتھ!\n\n{chapter_text(wk[1])}\n\n"
                                                   f"{mins} minutes of Bunty, Pari, Dadi, Ammi, Abbu and Mano: family cartoon stories in Urdu and Hindi.\n\n"
                                                   f"🔔 {brand} को सब्सक्राइब करें | سبسکرائب کریں!\n\n#urducartoon #hindicartoon #familycartoon #{brand.replace(' ', '').lower()}"),
                                   "tags": ["family cartoon compilation", "urdu cartoon", "hindi cartoon", "bachon ki kahani", "hindi kahaniya",
                                            "urdu kahani", "moral stories for kids", "bunty pari cartoon", brand]}
    save(os.path.join(out, "meta.json"), meta)
    print("batch ready:", out, "problems:", problems)
    if dry:
        return out, meta

    assets = [os.path.join(out, f) for f in list(files.values()) + ["thumb.jpg", "meta.json", "review.png"]]
    assets += [os.path.join(out, f) for it in meta["items"].values() for f in it.get("subtitles", {}).values()]
    subprocess.run(["gh", "release", "create", f"batch-{batch}", *assets, "--title", f"Batch {batch}",
                    "--notes", f"Topics: {topics}", "--prerelease"], check=True)
    times = cfg.get("times", {})
    topics_line = (f"main story **{main['saga']['title']['roman']}** ({g}, {thing_name(t)}), shorts: "
                   + ", ".join(st["saga"]["title"]["roman"] for st in shorts) + f"\n\n🔥 Trend: {plan['why']}")
    if os.environ.get("TELEGRAM_BOT_TOKEN") and os.environ.get("TELEGRAM_CHAT_ID"):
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
        saga.write_dashboard(plan=plan, main=main)
    except Exception as e:
        print("saga dashboard skipped:", e)
    state = load(STATE, {"offset": 0, "batches": {}})
    state["batches"][batch] = {"status": "waiting", "created": dt.datetime.now(PKT).isoformat()}
    save(STATE, state)
    history.append({"date": str(today), "batch": batch, "main": main["topic"], "shorts": [st["topic"] for st in shorts], "formats": formats,
                    "viral": why, "status": "waiting", "saga": {"genre": g, "thing": t, "shorts": [sg for sg, _ in plan["shorts"]]}})
    save(HISTORY, history)
    return out, meta


def make_munna_batch(cfg, brand, today, batch, seed, seed_bump, history, out, voice, dry=False):
    """Munna & Mama: 1 main story (2-3 min) + 2 Shorts (15-25 s, each a complete little story). Only these two
    characters, always the same 3D models (studio/cast3d). Nothing posts without the owner's Approve."""
    from . import munna as saga  # same shape as the saga batch below, Munna & Mama content
    if PHASE == "finish":  # the stories, voices and research were made by the plan job
        P = load(PLAN, {})
        plan = P["plan"]
        main, *shorts = [load(f, None) for f in P["stories"]]
        voice.fallbacks = P.get("fallbacks", 0)
    else:
        plan = saga.plan_day(seed, today=today)
        force = os.environ.get("BUBU_TOPIC", "").strip()
        if force in saga.MAINS:
            plan["main"] = force
        print("munna plan:", plan)
        main = saga.make(voice, seed, plan["main"], "main")
        shorts = [saga.make(voice, seed + 13 * (i + 1), k, "short") for i, k in enumerate(plan["shorts"])]
        for st in [main] + shorts:
            st["brand"] = brand
            if not dry:
                saga.register(st, today)
            save(os.path.join(out, st["topic"] + ".json"), st)
        if PHASE == "plan":  # stop here: parallel jobs render the 3D frames, then the finish job goes on
            save(PLAN, {"batch": batch, "seed_bump": seed_bump, "today": str(today), "plan": plan, "fallbacks": voice.fallbacks,
                        "stories": [os.path.join(out, st["topic"] + ".json") for st in [main] + shorts]})
            print("plan ready:", PLAN)
            return out, None
    why = {"main": "Munna & Mama: " + main["munna"]["category"]}

    # Editor
    files = {}
    render_video(cfg, main, os.path.join(out, "main.mp4"), "long", crf=24, budget_s=float(cfg.get("budget_main_s", 9000)), key="main")
    files["main"] = "main.mp4"
    srts = {"main": narrate.timed_lines(main, "long")}
    wk = None
    if today.weekday() == 6 and cfg.get("weekly", True) and (not dry or os.environ.get("BUBU_WEEKLY_TEST")):
        try:
            wk = weekly_compilation(out)
        except Exception as e:  # the normal set still goes out
            print("weekly failed:", e)
    story_of = {"main": main}
    for i, st in enumerate(shorts):
        if len(files) >= int(cfg.get("items_per_day", 3)) - (1 if wk else 0):
            break
        key = f"short{i + 1}"
        render_video(cfg, st, os.path.join(out, key + ".mp4"), "short", budget_s=float(cfg.get("budget_short_s", 1500)), key=key)
        files[key] = key + ".mp4"
        srts[key] = narrate.timed_lines(st, "short")
        story_of[key] = st
    try:
        saga.thumb(main, os.path.join(out, "thumb.jpg"))  # the official Munna & Mama picture + this story's title
    except Exception as e:  # never lose a batch over a thumbnail
        print("thumb fallback:", e)
        png = os.path.join(out, "thumb.png")
        engine.still(main, 8.0, png, "long", size=(1280, 720), title=main["munna"]["title"]["thumb"])
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", png, "-q:v", "3", os.path.join(out, "thumb.jpg")], check=True)
    try:  # the review picture shows the real 3D frames when there are some
        import render3d
        fd = os.path.join(FRAMES, "main")
        render3d.sheet(fd, render3d.n_frames(main, "long"), os.path.join(out, "review.png"))
    except Exception:
        engine.contact_sheet(dict(main, scenes=main["scenes"][::max(1, len(main["scenes"]) // 12)][:12]), os.path.join(out, "review.png"), "long")

    # Reviewer
    problems = {}
    if FELL_BACK:
        problems["renderer"] = FELL_BACK
    if voice.fallbacks:
        problems["narrator"] = f"{voice.fallbacks} lines used the backup robot voice (Edge TTS not reachable)"
    for key, fn in files.items():
        p, dur = review.check_video(os.path.join(out, fn), "short" if key.startswith("short") else "main")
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
              "tags": saga.tags(st, brand, kind), "cast": ["Munna", "Mama"]}
        for sc in ("hi", "ur"):
            fn = f"{key}.{sc}.srt"
            open(os.path.join(out, fn), "w").write(narrate.srt(srts.get(key, []), sc))
            it.setdefault("subtitles", {})[sc] = fn
        meta["items"][key] = it
    if wk:
        names = [n for _, n in wk[1]]
        mins = int(wk[2] // 60)
        for n in (3, 2, 1, 0):
            title = f"Munna Aur Mama Weekly | {mins} Min 3D Cartoon | " + (", ".join(names[:n]) + " + More | " if n else "") + "Urdu Hindi"
            if len(title) <= 100:
                break
        meta["items"]["weekly"] = {"file": wk[0], "title": title,
                                   "description": (f"🌈 इस हफ़्ते की सारी कहानियाँ एक साथ! | اس ہفتے کی ساری کہانیاں ایک ساتھ!\n\n{chapter_text(wk[1])}\n\n"
                                                   f"{mins} minutes of Munna and her best friend Mama: 3D cartoon stories in Urdu and Hindi.\n\n"
                                                   f"🔔 {brand} को सब्सक्राइब करें | سبسکرائب کریں!\n\n#urducartoon #hindicartoon #familycartoon #{brand.replace(' ', '').lower()}"),
                                   "tags": ["family cartoon compilation", "urdu cartoon", "hindi cartoon", "bachon ki kahani", "hindi kahaniya",
                                            "urdu kahani", "moral stories for kids", "munna aur mama", brand]}
    save(os.path.join(out, "meta.json"), meta)
    print("batch ready:", out, "problems:", problems)
    if dry:
        return out, meta

    assets = [os.path.join(out, f) for f in list(files.values()) + ["thumb.jpg", "meta.json", "review.png"]]
    assets += [os.path.join(out, f) for it in meta["items"].values() for f in it.get("subtitles", {}).values()]
    subprocess.run(["gh", "release", "create", f"batch-{batch}", *assets, "--title", f"Batch {batch}",
                    "--notes", f"Topics: {topics}", "--prerelease"], check=True)
    times = cfg.get("times", {})
    topics_line = (f"Munna & Mama: main story **{main['munna']['title']['roman']}** ({main['munna']['category']}), shorts: "
                   + ", ".join(st["munna"]["title"]["roman"] for st in shorts))
    if os.environ.get("TELEGRAM_BOT_TOKEN") and os.environ.get("TELEGRAM_CHAT_ID"):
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
    state = load(STATE, {"offset": 0, "batches": {}})
    state["batches"][batch] = {"status": "waiting", "created": dt.datetime.now(PKT).isoformat()}
    save(STATE, state)
    history.append({"date": str(today), "batch": batch, "main": main["topic"], "shorts": [st["topic"] for st in shorts], "formats": formats,
                    "viral": why, "status": "waiting", "munna": plan})
    save(HISTORY, history)
    return out, meta


def thing_name(t):
    from .saga import thing_info
    return thing_info(t)["en"]


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--bump", type=int, default=0)
    a = ap.parse_args()
    make_batch(a.bump, a.dry)
