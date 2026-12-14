"""Phase 22 regression tests: the mini-movie engine's planning side and the free trend research (no Blender, no network).

    python tests/test_movie.py
"""
import json
import os
import subprocess
import sys
import tempfile
import traceback

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "studio"))
os.environ["BUBU_DEV_VOICE"] = "1"  # planning only: a hum stands in for the voice (the gate fails it on purpose)
TMP = tempfile.mkdtemp(prefix="bubu_movie_")


def test_devanagari_visemes():
    from movie.lipsync import syllables
    s = syllables("मेरे लड्डू कहाँ गए")
    assert s[0] == ("e", "closed"), s  # म: lips shut before the vowel
    assert ("uu", None) in s and ("aa", None) in s, s
    assert [v for v, _ in syllables("तुमने")] == ["u", "e"], syllables("तुमने")  # medial schwa dropped: tum-ne
    assert syllables("फ़िक्र")[0] == ("i", "teeth"), syllables("फ़िक्र")  # फ़ = lip on teeth
    assert [v for v, _ in syllables("मत")] == ["a"], syllables("मत")  # final schwa dropped


def test_lipsync_track_follows_the_sound():
    from movie import lipsync, voices
    v = voices.say("mishi", {"hi": "हाय! मेरे लड्डू कहाँ गए?", "ur": "x", "emo": "shock"}, TMP)
    trk = lipsync.track("हाय! मेरे लड्डू कहाँ गए?", v["wav"], 30)
    opens = [f["open"] for f in trk["frames"]]
    assert max(opens) > 0.5 and min(opens) < 0.05, (max(opens), min(opens))  # opens on syllables, rests in silence
    assert any(f["closed"] for f in trk["frames"]), "the m of मेरे never closes the lips"
    assert lipsync.correlation(trk, v["wav"]) > 0.3


def test_every_story_plans_with_a_hook_and_an_ending():
    from movie import film, story_gen
    from movie.story import STORIES
    stories = list(STORIES.values()) + [f() for f in story_gen.SHAPES.values()] + [story_gen.khana_chor(f) for f in story_gen.FOODS]
    for st in stories:
        P = film.plan(st, os.path.join(TMP, st["id"]))
        first = min(s["t0"] for s in P["speech"])
        assert first <= 1.5, f"{st['id']}: first line at {first}"
        assert len({s["kind"].split(':')[0] for s in P["shots"]}) >= 4, f"{st['id']}: too few camera angles"
        assert {s["who"] for s in P["speech"]} == {"mishi", "bobo"}, f"{st['id']}: both must speak"
        for c in P["cast"]:
            assert len({f["emo"] for f in P["perf"][c]["face"]}) >= 3, f"{st['id']}: {c} needs >= 3 expressions"
            # arm gestures never overlap without a cross-fade end
            arms = sorted([a for a in P["perf"][c]["actions"] if a["a"] in film.ARM_GESTURES], key=lambda a: a["t0"])
            for a, b in zip(arms, arms[1:]):
                assert a["t1"] <= b["t0"] + 0.26, f"{st['id']} {c}: {a['a']} still running into {b['a']}"
        assert 15 <= P["duration"] <= 60, (st["id"], P["duration"])


def test_food_stories_change_the_words_not_just_the_title():
    from movie import story_gen
    st = story_gen.khana_chor("samosa")
    lines = " ".join(b.get("hi", "") for b in st["beats"])
    assert "समोसे" in lines and "लड्डू" not in lines, lines[:120]


def test_story_follows_the_research():
    from movie import story_gen
    st, why = story_gen.pick(1, {"status": "LIVE", "fetched": "t", "formats": [{"format": "suspense", "score": 2.0, "suggestions_live": 8, "top": []}]})
    assert st["shape"] == "bhoot_chadar" and "suspense" in why, why
    st, why = story_gen.pick(1, {})
    assert "no research" in why  # nothing invented when there is no research


def test_gate_fails_a_stand_in_voice():
    from movie import film, qc
    from movie.story import LADDOO
    w = os.path.join(TMP, "gate")
    film.plan(LADDOO, w)
    r = qc.check(w, None)
    assert r["status"] != "PASS"
    assert any(c["check"].startswith("every line in its character's neural voice") and not c["ok"] for c in r["checks"])


def test_trend_research_scores_only_evidence():
    from bot import trends_pk_in as T
    assert T.relevance("funny cartoon video") > 0.5
    assert T.relevance("election result live") == 0.0  # news we never make stories from
    assert T.relevance("teacher student love story") == 0.0  # romance is never a kids' story (seen live, 14 Dec)
    assert T._volume("20K+") == 20000 and T._volume("1M+") == 1000000 and T._volume("") == 0


def test_no_ai_in_the_engine():
    from bot import independence
    assert not independence.scan_for_ai(), independence.scan_for_ai()


TESTS = [v for k, v in list(globals().items()) if k.startswith("test_")]

if __name__ == "__main__":
    failed = 0
    for t in TESTS:
        try:
            t()
            print("PASS", t.__name__)
        except Exception:
            failed += 1
            print("FAIL", t.__name__)
            traceback.print_exc()
    print(f"{len(TESTS) - failed}/{len(TESTS)} passed")
    sys.exit(1 if failed else 0)
