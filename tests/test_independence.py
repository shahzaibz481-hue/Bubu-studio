"""AI-removal simulation (owner, 14 Dec 2026, Phase 21 "L. Mandatory testing").

    python tests/test_independence.py            all scenarios (the "day" one renders a real Short)
    BUBU_TEST_3D=2d python tests/test_independence.py   use the 2D engine for the Short (fast)

Each scenario runs in its own process inside a throw-away copy of the repository with:
  * every AI key removed from the environment (bot/independence.py AI_ENV),
  * a network guard that refuses every AI host (and, for the "day", the whole internet),
  * the preferred voice (Edge) off, trend sources unreachable, the machine limited to 1 CPU / 2 GB,
  * a stand-in "gh" that only records what would be said on GitHub.
Results: docs/independence_test.json (dashboard) and the table printed here. Exit 1 if anything failed.
"""
import datetime as dt
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from bot.independence import AI_ENV  # noqa: E402

SCENARIOS = [
    ("static", "AI is not in the code, the packages or the workflows", {}),
    ("text", "Text checks + the 14 Dec '{T}' caption bug", {"BUBU_NETGUARD": "ai"}),
    ("variety", "No story told twice in a batch", {"BUBU_NETGUARD": "ai"}),
    ("voice", "Voice ladder: Edge off, offline engines, empty-audio guard", {"BUBU_NETGUARD": "offline", "BUBU_OFFLINE": "1", "BUBU_NO_EDGE": "1"}),
    ("modes", "Operating modes, recovery, 3D->2D fallback", {"BUBU_NETGUARD": "ai"}),
    ("publishing", "Publishing routes: vidIQ free-only rules, Facebook API (mock), approval-only, duplicates, retry",
     {"BUBU_NETGUARD": "offline", "BUBU_OFFLINE": "1"}),
    ("day", "A whole day: no AI, no internet, no Edge voice, no trend sources, 1 CPU / 2 GB",
     {"BUBU_NETGUARD": "offline", "BUBU_OFFLINE": "1", "BUBU_NO_EDGE": "1", "YT_API_KEY": "blocked-by-test",
      "BUBU_LIMIT_CPUS": "1", "BUBU_LIMIT_RAM_GB": "2"}),
]

GH_STUB = """#!/bin/sh
echo "$@" >> "$GH_STUB_LOG"
case "$1 $2" in
  "issue list") echo "[]";;
  "release download")
    # a test release (GH_STUB_RELEASE_DIR) stands in for the batch's GitHub release; no release = offline
    [ -n "$GH_STUB_RELEASE_DIR" ] || exit 1
    dir=""; prev=""
    for a in "$@"; do [ "$prev" = "--dir" ] && dir="$a"; prev="$a"; done
    cp "$GH_STUB_RELEASE_DIR"/* "$dir"/ ;;
  "release view"|"api "*) exit 1;;
esac
exit 0
"""


def sandbox():
    d = tempfile.mkdtemp(prefix="bubu_aifree_")
    dst = os.path.join(d, "repo")
    shutil.copytree(ROOT, dst, ignore=shutil.ignore_patterns(".git", "out", "frames", "__pycache__", "*.pyc", "voices"))
    b = os.path.join(d, "bin")
    os.makedirs(b)
    g = os.path.join(b, "gh")
    open(g, "w").write(GH_STUB)
    os.chmod(g, os.stat(g).st_mode | stat.S_IEXEC)
    return d, dst, b


def main():
    results, t0 = [], time.time()
    only = sys.argv[1:]
    for name, what, extra in SCENARIOS:
        if only and name not in only:
            continue
        d, repo, b = sandbox()
        env = {k: v for k, v in os.environ.items() if k not in AI_ENV}
        env.update(extra)
        env.update(PATH=b + os.pathsep + env.get("PATH", ""), GH_STUB_LOG=os.path.join(d, "gh.log"),
                   BUBU_NETGUARD_LOG=os.path.join(d, "net.log"), GITHUB_REPOSITORY="owner/bubu-test",
                   PYTHONPATH=os.path.join(repo, "tests"), PYTHONDONTWRITEBYTECODE="1")
        env.pop("GITHUB_EVENT_PATH", None)
        env.pop("GITHUB_EVENT_NAME", None)
        for k in AI_ENV:  # double sure: not even an empty AI key
            env.pop(k, None)
        res = os.path.join(d, "result.json")
        ts = time.time()
        print(f"\n=== {name}: {what}", flush=True)
        r = subprocess.run([sys.executable, os.path.join(repo, "tests", "independence_scenarios.py"), name, res], env=env, cwd=repo, timeout=5400)
        out = json.load(open(res)) if os.path.exists(res) else {"checks": [{"check": f"{name} crashed", "ok": False, "detail": f"exit {r.returncode}"}]}
        results.append({"scenario": name, "what": what, "seconds": round(time.time() - ts), "conditions": extra, "checks": out["checks"]})
        shutil.rmtree(d, ignore_errors=True)
    dst = os.path.join(ROOT, "docs", "independence_test.json")
    if only and os.path.exists(dst):  # a partial run updates its own scenarios and keeps the others' last result
        try:
            prev = {r["scenario"]: r for r in json.load(open(dst)).get("scenarios", [])}
            prev.update({r["scenario"]: r for r in results})
            results = [prev[n] for n, _, _ in SCENARIOS if n in prev]
        except Exception:
            pass
    checks = [c for r in results for c in r["checks"] if not c["check"].startswith("_")]
    passed = sum(c["ok"] for c in checks)
    report = {"ran": dt.datetime.now(dt.timezone(dt.timedelta(hours=5))).isoformat(timespec="minutes"),
              "machine": f"{os.cpu_count()} CPUs", "passed": passed, "total": len(checks), "seconds": round(time.time() - t0),
              "scenarios": results}
    json.dump(report, open(dst, "w"), indent=1, ensure_ascii=False)
    print(f"\n{passed}/{len(checks)} checks passed in {report['seconds']}s")
    for r in results:
        bad = [c for c in r["checks"] if not c["ok"]]
        print(f"  {'PASS' if not bad else 'FAIL'}  {r['scenario']:8s} {r['seconds']:5d}s  {r['what']}")
        for c in bad:
            print(f"        ✗ {c['check']}: {c['detail'][:300]}")
    return 0 if passed == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
