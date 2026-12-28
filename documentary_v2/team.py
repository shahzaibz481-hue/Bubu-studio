"""The recorded report of the studio's team: a manager and eight employees who tell the owner, in everyday Roman Urdu, what really happened.

    python -m documentary_v2.team            writes data/doc_v2/team.json and puts the recording next to the videos
    python -m documentary_v2.team --out DIR  only writes both files there

Every figure comes from the studio's own files. A number that a platform does not give is said to be missing, never zero.
The words are fixed sentences chosen by plain rules; the voices are the same free ones that narrate the films.
"""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import random
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from documentary_v2 import auto_producer as P, caretaker, spoken, voice

TAG = "doc-v2-team"
FRESH = timedelta(hours=20)      # without news the meeting is held once a day
GAP = .28
# name: (voice, speed in percent, pitch in Hz)
WORKERS = {"mahesh": ("hi-IN-MadhurNeural", 2, -18), "pintu": ("ko-KR-HyunsuMultilingualNeural", 10, 22), "gulabo": ("en-US-EmmaMultilingualNeural", 6, 22), "sheru": ("hi-IN-MadhurNeural", 10, 10), "meenu": ("hi-IN-SwaraNeural", 6, 12), "rangeela": ("en-US-AndrewMultilingualNeural", 12, 38), "dakiya": ("en-AU-WilliamMultilingualNeural", 8, 6), "professor": ("en-US-BrianMultilingualNeural", -2, -22), "rani": ("en-US-AvaMultilingualNeural", 6, 14)}
STAGES = {"research": ("research", "रिसर्च"), "script": ("script", "स्क्रिप्ट"), "fact_check": ("facts ka check", "फ़ैक्ट्स का चेक"), "storyboard": ("storyboard", "स्टोरीबोर्ड"), "voice": ("awaz", "आवाज़"), "render": ("3D render", "थ्री डी रेंडर"), "assembly": ("editing", "एडिटिंग"), "hosting": ("upload", "अपलोड"), "quality_check": ("quality check", "क्वालिटी चेक"), "review": ("aakhri check", "आख़िरी चेक")}
Line = tuple[str, str, str]


def clock(t: datetime) -> tuple[str, str]:
    """A time as people say it, to the nearest half hour, in Pakistan: 20:30 is "raat sadhe 8 bajay"."""
    t = t.astimezone(timezone(timedelta(hours=5))) + timedelta(minutes=15); half = t.minute >= 30; h = t.hour; n = h % 12 or 12
    part = ("subah", "सुबह") if 4 <= h < 12 else ("dopahar", "दोपहर") if h < 16 and h >= 12 else ("shaam", "शाम") if 16 <= h < 20 else ("raat", "रात")
    if half and n in (1, 2): ro, hi = (("dedh", "डेढ़"), ("dhai", "ढाई"))[n - 1]
    else: ro, hi = f"{'sadhe ' if half else ''}{n}", f"{'साढ़े ' if half else ''}{spoken.number(n)}"
    return f"{part[0]} {ro} bajay", f"{part[1]} {hi} बजे"


def facts(data: Path, now: datetime) -> dict[str, Any]:
    """What the team can report, from the studio's files alone."""
    load = lambda name, d=None: P.load(data / name, [] if d is None else d); log = load("publish_log.json"); films = load("production_status.json"); running = next((f for f in reversed(films) if f["status"] == "running"), None); at = caretaker.at
    began = P.started_today(data, now); pack = None if running else P.next_ready_pack(data, P.day_plan(data, now + timedelta(days=1) if began else now))
    sent = [r for r in log if r["status"] == "published" and now - timedelta(hours=24) <= at(r["publish_at"]) <= now]; coming = sorted(at(r["publish_at"]) for r in log if r["status"] in ("pending", "scheduled") and at(r["publish_at"]) > now)
    seen = [r for r in load("performance.json") if r.get("views") is not None]; views = {p: sum(r["views"] for r in seen if r["platform"] == p) for p in ("youtube", "tiktok") if any(r["platform"] == p for r in seen)}; best = max(seen, key=lambda r: r["views"], default=None)
    health = load("health.json", {}); stage = next((k for k in STAGES if ((running or {}).get("stages", {}).get(k) or {}).get("status") == "running"), None)
    return {"running": running["title"].split(":")[0] if running else None, "stage": stage, "steps_done": sum(s.get("status") == "done" for s in running["stages"].values()) if running else None,
        "next_topic": pack["subject"] if pack else None, "next_is_today": not began, "scripts_ready": caretaker.scripts_ready(data), "waiting": sum(r.get("status") == "ready_for_review" and r.get("mode") != "sample" for r in load("review_queue.json")),
        "posted_24h": len(sent), "next_post": coming[0].isoformat() if coming else None, "posts_coming": len(coming), "views": views, "best": {"title": best["title"].split("|")[0].split("#")[0].strip(), "views": best["views"], "platform": best["platform"]} if best and best["views"] else None, "needs_owner": len(health.get("needs_owner") or [])}


def script(f: dict[str, Any], day: int) -> list[Line]:
    """The meeting: who says what, in Roman letters for the screen and in Devanagari for the voice."""
    rng = random.Random(day); n = lambda x: f"{x:,}"; w = spoken.number; out: list[Line] = []; say = lambda who, ro, hi: out.append((who, ro, hi)); pick = rng.choice
    say("mahesh", *pick([("Assalam o alaikum Boss! Team, sab aa gaye?", "अस्सलाम ओ अलैकुम बॉस! टीम, सब आ गए?"), ("Chalo bhai, meeting shuru! Boss aa gaye hain.", "चलो भाई, मीटिंग शुरू! बॉस आ गए हैं।")]))
    say(*pick([("rangeela", "Main to kab se baitha hun!", "मैं तो कब से बैठा हूँ!"), ("pintu", "Pintu haazir, Boss!", "पिंटू हाज़िर, बॉस!"), ("dakiya", "Main urta hua pohancha hun!", "मैं उड़ता हुआ पहुँचा हूँ!"), ("meenu", "Main hun, lekin chai kahan hai?", "मैं हूँ, लेकिन चाय कहाँ है?")]))
    if f["running"]:
        ro, hi = STAGES.get(f["stage"] or "", ("kaam", "काम")); say("sheru", f"{f['running']} ki film ban rahi hai. 10 mein se {f['steps_done']} kaam ho gaye.", f"{f['running']} की फ़िल्म बन रही है। दस में से {w(f['steps_done'])} काम हो गए।"); say("sheru", f"Abhi {ro} chal raha hai.", f"अभी {hi} चल रहा है।")
    elif f["waiting"]: say("sheru", "Film tayyar hai Boss. Main ne raat bhar kaam kiya hai.", "फ़िल्म तैयार है बॉस। मैंने रात भर काम किया है।")
    else: say("sheru", "Abhi koi film nahi ban rahi. Machinein aaram kar rahi hain." if not f["next_is_today"] else "Meri machinein tayyar hain. Shaam 6 bajay film shuru karunga.", "अभी कोई फ़िल्म नहीं बन रही। मशीनें आराम कर रही हैं।" if not f["next_is_today"] else "मेरी मशीनें तैयार हैं। शाम छह बजे फ़िल्म शुरू करूँगा।")
    for x in pick([[("rangeela", "Aur thumbnail? Woh kis ne banaya? Main ne!", "और थंबनेल? वो किसने बनाया? मैंने!"), ("sheru", "Haan haan, raat bhar jaga main, taareef teri!", "हाँ हाँ, रात भर जागा मैं, तारीफ़ तेरी!")], [("rangeela", "Log pehle mera thumbnail dekhte hain, phir film!", "लोग पहले मेरा थंबनेल देखते हैं, फिर फ़िल्म!"), ("sheru", "Is ko koi chup karwao!", "इसको कोई चुप करवाओ!")], [("rangeela", "Main ne rang itne achay lagaye ke khud hairan hun!", "मैंने रंग इतने अच्छे लगाए कि ख़ुद हैरान हूँ!"), ("meenu", "Tum har cheez par hairan ho jate ho.", "तुम हर चीज़ पर हैरान हो जाते हो।")]]): say(*x)
    if f["next_topic"]: ro, hi = ("Aaj shaam ka topic", "आज शाम का टॉपिक") if f["next_is_today"] else ("Agli film ka topic", "अगली फ़िल्म का टॉपिक"); say("meenu", f"{ro}: {f['next_topic']}.", f"{hi}, {f['next_topic']}।")
    if f["scripts_ready"]: say("meenu", f"Mere paas {f['scripts_ready']} scripts tayyar hain." if f["scripts_ready"] > 1 else "Mere paas sirf 1 script tayyar hai.", f"मेरे पास {w(f['scripts_ready'])} स्क्रिप्ट्स तैयार हैं।" if f["scripts_ready"] > 1 else "मेरे पास सिर्फ़ एक स्क्रिप्ट तैयार है।")
    else: say("meenu", "Script abhi koi tayyar nahi. Main likh rahi hun.", "स्क्रिप्ट अभी कोई तैयार नहीं। मैं लिख रही हूँ।")
    say("mahesh", f"Pichle 24 ghante mein team ne {f['posted_24h']} post pohancha di." if f["posted_24h"] else "Pichle 24 ghante mein koi post nahi gayi.", f"पिछले चौबीस घंटे में टीम ने {w(f['posted_24h'])} पोस्ट पहुँचा दीं।" if f["posted_24h"] else "पिछले चौबीस घंटे में कोई पोस्ट नहीं गई।")
    if f["next_post"]: ro, hi = clock(datetime.fromisoformat(f["next_post"])); say("dakiya", f"Agli post {ro} jayegi.", f"अगली पोस्ट {hi} जाएगी।")
    v = f["views"]
    if v:
        names = {"youtube": ("YouTube", "यूट्यूब"), "tiktok": ("TikTok", "टिकटॉक")}
        for p, x in v.items(): say({"youtube": "professor", "tiktok": "pintu"}[p], f"{names[p][0]} par documentaries ke {n(x)} views hain.", f"{names[p][1]} पर डॉक्यूमेंट्रीज़ के {w(x)} व्यूज़ हैं।")
        if sum(v.values()) < 5000: say("professor", "Boss, abhi kam hain. Main jhoot nahi bolunga.", "बॉस, अभी कम हैं। मैं झूठ नहीं बोलूँगा।")
        say(*pick([("gulabo", "Professor, kabhi achi khabar bhi diya karo!", "प्रोफ़ेसर, कभी अच्छी ख़बर भी दिया करो!"), ("rani", "Professor, thora muskura bhi liya karo!", "प्रोफ़ेसर, थोड़ा मुस्कुरा भी लिया करो!")]))
        if f["best"]: say("professor", f"Achi khabar: sab se aage hai \"{f['best']['title']}\", {n(f['best']['views'])} views.", f"अच्छी ख़बर, सबसे आगे है {f['best']['title']}, {w(f['best']['views'])} व्यूज़।")
    else: say("mahesh", "Views ke number abhi mujhe mile nahi.", "व्यूज़ के नंबर अभी मुझे मिले नहीं।")
    for x in pick([[("rani", "Kisi brand ki email aaye to mujhe de dena. Jawab main likhungi.", "किसी ब्रैंड की ईमेल आए तो मुझे दे देना। जवाब मैं लिखूँगी।"), ("dakiya", "Aur paise?", "और पैसे?"), ("rani", "Pehle views lao, phir paise!", "पहले व्यूज़ लाओ, फिर पैसे!")], [("rani", "Brands ke liye mera jawab tayyar hai. Bas koi email to aaye!", "ब्रैंड्स के लिए मेरा जवाब तैयार है। बस कोई ईमेल तो आए!"), ("rangeela", "Email nahi aati, tum taj pehan kar baithi ho!", "ईमेल नहीं आती, तुम ताज पहनकर बैठी हो!")]]): say(*x)
    if f["waiting"]: say("mahesh", f"Boss, {f['waiting']} video{'s' if f['waiting'] > 1 else ''} aap ke Approve ka intezar kar rahi {'hain' if f['waiting'] > 1 else 'hai'}.", f"बॉस, {w(f['waiting'])} वीडियो{'ज़' if f['waiting'] > 1 else ''} आपके अप्रूव का इंतज़ार कर रही {'हैं' if f['waiting'] > 1 else 'है'}।")
    elif f["needs_owner"]: say("mahesh", "Boss, ek kaam aap ka hai. Production Status mein likha hai.", "बॉस, एक काम आपका है। प्रोडक्शन स्टेटस में लिखा है।")
    else: say("mahesh", "Boss, aap ka koi kaam baqi nahi. Aap chai piyen.", "बॉस, आपका कोई काम बाक़ी नहीं। आप चाय पिएँ।")
    say("mahesh", *pick([("Theek hai team, sab kaam par! Allah Hafiz Boss!", "ठीक है टीम, सब काम पर! अल्लाह हाफ़िज़ बॉस!"), ("Meeting khatam! Khuda Hafiz Boss!", "मीटिंग ख़त्म! ख़ुदा हाफ़िज़ बॉस!")])); return out


def speak(who: str, text: str, wav: Path) -> None:
    name, rate, pitch = WORKERS[who]; raw = wav.with_suffix(".src"); error: Exception | None = None
    for attempt, v in enumerate((name, name, name, "hi-IN-SwaraNeural" if who in ("meenu", "rani") else "hi-IN-MadhurNeural")):
        try:
            asyncio.run(voice._edge(spoken.words(text), raw, v, rate, pitch))
            if raw.stat().st_size > 800: break
        except Exception as exc: error = exc; P.time.sleep(2 * 2 ** attempt)
    else: raise RuntimeError(f"no voice for {who}: {error!r}")
    trim = "silenceremove=start_periods=1:start_threshold=-48dB:start_silence=0.03"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(raw), "-af", f"{trim},areverse,{trim},areverse,loudnorm=I=-15:TP=-1.5:LRA=7", "-ar", "24000", "-ac", "1", str(wav)], check=True)


def record(lines: list[Line], folder: Path) -> tuple[Path, list[dict[str, Any]]]:
    """One MP3 of the whole meeting and the time of every line in it."""
    at, shown, parts = 0.0, [], []; quiet = folder / "gap.wav"; subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono", "-t", str(GAP), str(quiet)], check=True)
    with ThreadPoolExecutor(4) as pool: list(pool.map(lambda x: speak(x[1][0], x[1][2], folder / f"{x[0]:02d}.wav"), enumerate(lines)))
    for k, (who, ro, _) in enumerate(lines): wav = folder / f"{k:02d}.wav"; long = voice.wav_seconds(wav); shown.append({"who": who, "text": ro, "start": round(at, 2), "end": round(at + long, 2)}); at += long + voice.wav_seconds(quiet); parts += [wav, quiet]
    (folder / "list.txt").write_text("".join(f"file '{p.resolve()}'\n" for p in parts)); out = folder / f"meeting-{hashlib.sha1(repr(lines).encode()).hexdigest()[:10]}.mp3"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(folder / "list.txt"), "-c:a", "libmp3lame", "-b:a", "64k", str(out)], check=True); return out, shown


def news(f: dict[str, Any]) -> str: return hashlib.sha1(json.dumps({k: f[k] for k in ("running", "waiting", "next_topic", "needs_owner")}, sort_keys=True).encode()).hexdigest()[:12]      # views and posts change all day and wait for the next meeting


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(); ap.add_argument("--out"); ap.add_argument("--force", action="store_true"); a = ap.parse_args(argv); now = datetime.now(timezone.utc); f = facts(P.DATA, now); old = P.load(P.DATA / "team.json", {})
    if not a.out and not a.force and old.get("news") == news(f) and now - caretaker.at(old["made_at"]) < FRESH: print("[team] nothing new to report"); return 0
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(a.out or tmp); folder.mkdir(parents=True, exist_ok=True); sound, lines = record(script(f, now.toordinal() * 24 + now.hour), folder)
        team = {"made_at": now.isoformat(timespec="seconds"), "news": news(f), "audio": f"https://github.com/{P.S.REPO}/releases/download/{TAG}/{sound.name}", "seconds": lines[-1]["end"], "lines": lines, "facts": f}
        if a.out: (folder / "team.json").write_text(json.dumps(team, ensure_ascii=False, indent=1)); print(f"[team] {len(lines)} lines, {team['seconds']:.0f} s"); return 0
        P.ensure_release(TAG, "Team meeting", "The newest recordings of the Documentary Studio's team meeting."); P.upload(TAG, sound); P.with_state(lambda: P.atomic_write_json(P.DATA / "team.json", team), "doc-v2: team meeting")
    for name in sorted(x for x in P.assets(TAG) if x.endswith(".mp3") and x not in (sound.name, str(old.get("audio", "")).rsplit("/", 1)[-1])): P.gh("release", "delete-asset", TAG, name, "--repo", P.S.REPO, "--yes", check=False)
    return 0


if __name__ == "__main__":
    sys.exit(main())
