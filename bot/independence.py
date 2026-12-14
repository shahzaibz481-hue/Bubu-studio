"""Bubu Studio independence core (owner, 14 Dec 2026, "Phase 21"): the studio must run every day with no AI chatbot,
no AI subscription, no AI credits and no AI API. This module is the single place that answers "what can run right now?".

    python -m bot.independence            -> prints the status and writes docs/system.json (dashboard card)
    python -m bot.independence --scan     -> fails if any essential file imports an AI SDK or calls an AI host

Operating modes (more than one can be true; the first one listed is the headline):
  RECOVERY      the last daily run stopped part-way (data/run_state.json): the next run starts clean and the
                dashboard says what happened
  OFFLINE       no internet: stories, voices (offline engines), render and approval still work; posting waits
  LIMITED       few CPUs / little memory / disk: a smaller render preset is used, and the video says so honestly
  NO_AI         the normal state: every essential stage is local or a plain (non-AI) platform API
  FULL          NO_AI + internet + every free source reachable

Posting is NOT part of this (owner, 14 Dec 2026): it stays on vidIQ's free limit (+ Facebook's API) as before.
AI is never required for making the videos. Nothing here calls an AI. A configured AI helper (config.json "optional_ai") is reported but
never used for an essential stage: if it is missing the studio simply goes on.
"""
import datetime as dt
import json
import os
import re
import shutil
import socket
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG = os.path.join(ROOT, "config.json")
STATUS = os.path.join(ROOT, "docs", "system.json")
RUN_STATE = os.path.join(ROOT, "data", "run_state.json")
PKT = dt.timezone(dt.timedelta(hours=5))

# Anything that would make a daily stage depend on an AI service. Removed from the environment in the AI-removal test.
AI_ENV = ("ANTHROPIC_API_KEY", "CLAUDE_API_KEY", "OPENAI_API_KEY", "OPENAI_ORG_ID", "GEMINI_API_KEY", "GOOGLE_API_KEY",
          "GOOGLE_GENAI_API_KEY", "GROQ_API_KEY", "MISTRAL_API_KEY", "COHERE_API_KEY", "REPLICATE_API_TOKEN",
          "HF_TOKEN", "HUGGINGFACEHUB_API_TOKEN", "ELEVENLABS_API_KEY", "DEEPSEEK_API_KEY", "XAI_API_KEY",
          "PERPLEXITY_API_KEY", "TOGETHER_API_KEY", "VIDIQ_API_KEY")
AI_HOSTS = ("api.anthropic.com", "claude.ai", "api.openai.com", "chatgpt.com", "chat.openai.com",
            "generativelanguage.googleapis.com", "aiplatform.googleapis.com", "api.groq.com", "api.mistral.ai",
            "api.cohere.ai", "api.replicate.com", "api-inference.huggingface.co", "router.huggingface.co",
            "api.elevenlabs.io", "api.deepseek.com", "api.x.ai", "api.perplexity.ai", "api.together.xyz", "vidiq.com")
AI_MODULES = ("anthropic", "openai", "google.generativeai", "google.genai", "groq", "mistralai", "cohere", "replicate",
              "elevenlabs", "transformers", "parler_tts", "huggingface_hub", "langchain", "llama_cpp", "vertexai")
# Essential code: everything the daily run, approval and publishing import. tools/ holds optional, owner-run
# experiments (e.g. tools/parler_samples.py, voice samples from an AI TTS model): never part of the daily run.
ESSENTIAL_DIRS = ("bot", "studio")


# ------------------------------------------------------------------ AI-free scan (a test, not a promise)
def scan_for_ai(root=ROOT):
    """-> list of "file:line: what" for every essential file that imports an AI SDK or names an AI host."""
    bad = []
    mod_re = re.compile(r"^\s*(?:import|from)\s+(" + "|".join(re.escape(m) for m in AI_MODULES) + r")\b")
    host_re = re.compile("|".join(re.escape(h) for h in AI_HOSTS))
    for d in ESSENTIAL_DIRS:
        for base, _, files in os.walk(os.path.join(root, d)):
            if "__pycache__" in base:
                continue
            for fn in files:
                if not fn.endswith(".py") or fn == "independence.py":  # this file lists the hosts on purpose
                    continue
                p = os.path.join(base, fn)
                for i, line in enumerate(open(p, encoding="utf-8", errors="replace"), 1):
                    code = line.split("#", 1)[0]
                    if mod_re.search(code):
                        bad.append(f"{os.path.relpath(p, root)}:{i}: imports {mod_re.search(code).group(1)}")
                    elif host_re.search(code):
                        bad.append(f"{os.path.relpath(p, root)}:{i}: calls {host_re.search(code).group(0)}")
    return bad


def ai_keys_present(env=None):
    env = os.environ if env is None else env
    return [k for k in AI_ENV if env.get(k)]


# ------------------------------------------------------------------ network
def online(hosts=(("github.com", 443), ("www.googleapis.com", 443)), timeout=4.0):
    """True when at least one of the hosts answers. BUBU_OFFLINE=1 forces False (tests, or the owner's own switch)."""
    if os.environ.get("BUBU_OFFLINE") == "1":
        return False
    for h, port in hosts:
        try:
            with socket.create_connection((h, port), timeout=timeout):
                return True
        except OSError:
            continue
    return False


# ------------------------------------------------------------------ voices
def piper_model():
    """The offline neural voice (Piper, MIT licence, runs on CPU, no account): an .onnx model kept in data/voices/
    (downloaded once by .github/workflows/offline-voice.yml into the owner's own GitHub release, then cached)."""
    p = os.environ.get("BUBU_PIPER_MODEL")
    if p and os.path.exists(p):
        return p
    d = os.path.join(ROOT, "data", "voices")
    if os.path.isdir(d):
        for fn in sorted(os.listdir(d)):
            if fn.endswith(".onnx") and os.path.exists(os.path.join(d, fn + ".json")):
                return os.path.join(d, fn)
    return None


def piper_available():
    if not piper_model():
        return False
    try:
        import piper  # noqa: F401  (pip piper-tts)
        return True
    except Exception:
        return bool(shutil.which("piper"))


def voice_ladder(net=None):
    """The narrator engines in the order they are tried (bot/narrate.py), each with whether it can run now."""
    net = online() if net is None else net
    return [
        {"engine": "edge", "what": "Microsoft Edge neural voice (free web service, not an AI chatbot)", "ready": bool(net) and _has("edge_tts")},
        {"engine": "piper", "what": "Piper offline neural voice (local model, no internet)", "ready": piper_available()},
        {"engine": "espeak", "what": "eSpeak NG offline voice (robotic, always installed by the workflows)", "ready": bool(shutil.which("espeak-ng") or shutil.which("espeak"))},
        {"engine": "subtitles", "what": "no voice: the video is subtitle-led and flagged for approval", "ready": True},
    ]


def _has(mod):
    try:
        __import__(mod)
        return True
    except Exception:
        return False


# ------------------------------------------------------------------ resources and render presets
PRESETS = [  # (name, min cpus, min RAM GB, 3D scale, label shown to the owner)
    ("standard", 4, 12, 0.75, "3D at 75% of 1080p, finished at 1080p (then upscaled to 2160p when it fits)"),
    ("reduced", 2, 6, 0.55, "3D at 55% of 1080p (reduced: few CPUs / little memory), finished at 1080p"),
    ("minimum", 1, 0, 0.40, "3D at 40% of 1080p (minimum: very limited machine), finished at 1080p"),
]


def resources():
    cpus = os.cpu_count() or 1
    try:
        cpus = len(os.sched_getaffinity(0))
    except Exception:
        pass
    ram = 0.0
    try:
        for line in open("/proc/meminfo"):
            if line.startswith("MemAvailable:"):
                ram = int(line.split()[1]) / 1024 / 1024
                break
    except Exception:
        pass
    disk = shutil.disk_usage(ROOT).free / 1e9
    # BUBU_LIMIT_CPUS / BUBU_LIMIT_RAM_GB: pretend to be a smaller machine (the limited-resource test, or a weak PC)
    cpus = min(cpus, int(os.environ.get("BUBU_LIMIT_CPUS", cpus)))
    ram = min(ram, float(os.environ.get("BUBU_LIMIT_RAM_GB", ram or 999)))
    return {"cpus": cpus, "ram_gb": round(ram, 1), "disk_free_gb": round(disk, 1)}


def render_preset(res=None):
    """The biggest preset the machine can carry. Disk under 3 GB also drops to "minimum" (frames need room)."""
    res = res or resources()
    for name, c, r, scale, label in PRESETS:
        if res["cpus"] >= c and res["ram_gb"] >= r and (res["disk_free_gb"] >= 3 or name == "minimum"):
            return {"name": name, "scale": scale, "label": label}
    n, _, _, s, l = PRESETS[-1]
    return {"name": n, "scale": s, "label": l}


def apply_render_preset():
    """Called at the start of a run. When no workflow set BUBU_3D_SCALE (a laptop, a small server), the preset this
    machine can carry is used. A scale the workflow set (daily.yml: 0.75 on GitHub's free machines) is never
    changed: the 20 render machines and the finish job must draw frames of the same size. -> the preset used."""
    p = render_preset()
    cur = os.environ.get("BUBU_3D_SCALE")
    if cur is None:
        os.environ["BUBU_3D_SCALE"] = str(p["scale"])
        p["set_by"] = "this machine's resources"
    else:
        p["set_by"] = "the workflow (BUBU_3D_SCALE)"
        if float(cur) > p["scale"]:
            p["warning"] = f"BUBU_3D_SCALE={cur} is more than this machine's '{p['name']}' preset ({p['scale']}): it may run slow"
    p["scale_used"] = float(os.environ["BUBU_3D_SCALE"])
    return p


def resolution_note(path, upscaled_from=None):
    """The honest picture size of a finished file: "2160p (upscaled from 1080p)" never just "4K"."""
    import subprocess
    try:
        w, h = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                               "-of", "csv=p=0", path], capture_output=True, text=True, check=True).stdout.strip().split(",")[:2]
        short = min(int(w), int(h))
    except Exception:
        return "unknown"
    s = f"{short}p"
    if upscaled_from:
        s += f" (upscaled from {upscaled_from}, not rendered at {short}p)"
    return s


# ------------------------------------------------------------------ publishing (reported only, never changed here)
def publish_routes(cfg=None):
    """Owner's decision (14 Dec 2026): posting stays as it is. YouTube, TikTok and Instagram go through vidIQ's free
    posting limit (no vidIQ credits are ever spent), Facebook straight from GitHub with the Graph API. This only
    REPORTS the routes for the dashboard; it changes nothing about posting."""
    cfg = cfg if cfg is not None else _load(CONFIG, {})
    yt = cfg.get("youtube_upload", "vidiq")
    fb = all(os.environ.get(k) for k in ("FB_PAGE_ID", "FB_PAGE_TOKEN"))
    return {
        "youtube": {"route": {"vidiq": "vidIQ (free limit)", "api": "YouTube API from GitHub", "manual": "by hand"}.get(yt, yt)},
        "tiktok": {"route": "vidIQ (free limit)"},
        "instagram": {"route": "vidIQ (free limit)"},
        "facebook": {"route": "Facebook Graph API from GitHub" if fb or "facebook" in cfg.get("platforms", []) else "off"},
        "note": "Posting is the owner's chosen setup and is not part of the AI-free core. Approved videos stay in "
                "docs/batches.json (status approved) until a publisher posts them, so nothing approved is ever lost.",
    }


# ------------------------------------------------------------------ the status
def _load(p, d):
    try:
        return json.load(open(p))
    except Exception:
        return d


def detect(net=None):
    cfg = _load(CONFIG, {})
    net = online() if net is None else net
    res = resources()
    preset = render_preset(res)
    voices = voice_ladder(net)
    routes = publish_routes(cfg)
    modes = []
    last = _load(RUN_STATE, {})
    if last.get("stage") and last.get("stage") != "finished":
        modes.append("RECOVERY")  # the last daily run stopped part-way (data/run_state.json says where)
    if not net:
        modes.append("OFFLINE")
    if preset["name"] != "standard":
        modes.append("LIMITED")
    modes.append("NO_AI")
    if net and not modes[:-1]:
        modes.append("FULL")
    research = _load(os.path.join(ROOT, "data", "munna_research.json"), {})
    st = {
        "checked": dt.datetime.now(PKT).isoformat(timespec="minutes"),
        "mode": modes[0], "modes": modes, "online": net,
        "ai": {"required": False, "used_by_daily_run": False, "keys_in_environment": ai_keys_present(),
               "essential_code_ai_imports": scan_for_ai(), "optional_ai": cfg.get("optional_ai") or None},
        "voice": {"ladder": voices, "will_use": next(v["engine"] for v in voices if v["ready"])},
        "render": {"resources": res, "preset": preset},
        "research": {"market_data_date": research.get("market_date") or research.get("date"),
                     "stale": bool(research.get("market_stale")), "videos": research.get("market_n", 0)},
        "publishing": routes, "last_run": last,
        "owner_only_steps": ["Open dashboard -> watch video -> Approve"],
    }
    return st


def write_status(st=None):
    st = st or detect()
    os.makedirs(os.path.dirname(STATUS), exist_ok=True)
    json.dump(st, open(STATUS, "w"), indent=1, ensure_ascii=False)
    return st


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if "--scan" in argv:
        bad = scan_for_ai()
        print("\n".join(bad) or "no AI imports or AI hosts in bot/ and studio/")
        return 1 if bad else 0
    st = write_status()
    print(json.dumps({k: st[k] for k in ("mode", "modes", "online")}, ensure_ascii=False))
    print("voice:", st["voice"]["will_use"], "| render:", st["render"]["preset"]["name"],
          "| routes:", {k: v["route"] for k, v in st["publishing"].items() if isinstance(v, dict)})
    return 0


if __name__ == "__main__":
    sys.exit(main())
