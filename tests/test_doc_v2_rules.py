"""Length, picture, source, 3D and approval rules, in Python and in the dashboard."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from documentary_v2 import decisions, facebook_qc
from documentary_v2.approval_manager import ApprovalManager
from documentary_v2.qc_gate import run_qc_gate
from documentary_v2.standards import blocking_reasons, duration_ok

ROOT = Path(__file__).resolve().parent.parent
SRC = [{"title": "NASA", "url": "https://www.nasa.gov/x"}, {"title": "Wikipedia", "url": "https://en.wikipedia.org/wiki/X"}]


def video(mode: str = "main", **change):
    return {"production_id": "doc2-test", "title": "T", "mode": mode, "status": "ready_for_review", "duration_seconds": 210 if mode == "main" else 40, "size_mb": 60, "output_resolution": "1080x1920" if mode == "short" else "1920x1080",
            "render_engine": "blender_3d", "video_url": "https://github.com/x/y.mp4", "sources": SRC, "qc_passed": True, "qc": {"qc_passed": True, "cinematic_3d_verified": True, "data_graphics_present": True, "checks": []}, **change}


CASES = [(video(duration_seconds=d), ok) for d, ok in ((179, 0), (180, 1), (210, 1), (240, 1), (241, 0))] + [(video(long=True, duration_seconds=d, size_mb=mb), ok) for d, mb, ok in ((210, 60, 0), (600, 190, 0), (1080, 60, 1), (1160, 280, 1), (1201, 60, 0), (1160, 286, 0))] + [(video("short", long=True, duration_seconds=600), 0)] + [(video("short", duration_seconds=d), ok) for d, ok in ((29, 0), (30, 1), (60, 1), (61, 0))] + [
    (video("short", output_resolution="1920x1080"), 0), (video(output_resolution="1280x720"), 0), (video(output_resolution="1080x1920"), 0), (video(video_url=""), 0), (video(video_url=None), 0), (video(size_mb=0), 0), (video(size_mb=101), 0),
    (video(qc_passed=False), 0), (video(qc={}), 0), (video(qc={"qc_passed": True, "cinematic_3d_verified": True, "data_graphics_present": True, "checks": [{"name": "x", "passed": False, "severity": "error"}]}), 0), (video(qc={"qc_passed": True, "cinematic_3d_verified": True, "data_graphics_present": True, "checks": [{"name": "x", "passed": False, "severity": "warning"}]}), 1),
    (video(sources=[]), 0), (video(sources=SRC[:1]), 0), (video("short", sources=SRC[:1]), 1), (video(render_engine="matplotlib_2d_fallback"), 0), (video(qc={"qc_passed": True, "data_graphics_present": True}), 0), (video(qc={"qc_passed": True, "cinematic_3d_verified": True}), 0),
    (video(status="qc_failed"), 0), (video(status="rejected"), 0), (video(status="revision_requested"), 0), (video(status="approved"), 0), (video(is_test_only=True), 0), (video(mode="pilot"), 0), (video(mode="sample", duration_seconds=14.7), 1), (video(mode="sample", duration_seconds=11), 0), (video(mode="sample", duration_seconds=19), 0)]


class Rules(unittest.TestCase):
    def test_every_gate(self):
        for item, ok in CASES:
            with self.subTest(item=item): self.assertEqual(not blocking_reasons(item), bool(ok), blocking_reasons(item))

    def test_dashboard_uses_the_same_rules(self):
        page = (ROOT / "docs/studio-v2/index.html").read_text(encoding="utf-8"); js = page.split("RULES-START")[1].split("*/", 1)[1].split("/* RULES-END")[0]
        out = subprocess.run(["node", "-e", js + "let s='';process.stdin.on('data',d=>s+=d).on('end',()=>console.log(JSON.stringify(JSON.parse(s).map(blockingReasons))))"], input=json.dumps([c for c, _ in CASES]), capture_output=True, text=True, check=True).stdout
        self.assertEqual(json.loads(out), [blocking_reasons(c) for c, _ in CASES])

    def test_duration_boundaries(self):
        self.assertEqual([duration_ok("main", x) for x in (179.9, 180, 240, 240.1)], [False, True, True, False]); self.assertEqual([duration_ok("short", x) for x in (29.9, 30, 60, 60.1)], [False, True, True, False])


class QualityGate(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); d = Path(self.tmp.name); self.f = d / "v.mp4"; self.f.write_bytes(b"x" * 4096); self.subs = {}
        for k in ("ur_srt", "ur_vtt", "en_vtt", "hi_vtt"): self.subs[k] = d / k; self.subs[k].write_text("x")
    def tearDown(self): self.tmp.cleanup()

    def gate(self, seconds=210.0, size=(1920, 1080), main=True, fps="24/1", **kw):
        probe = {"format": {"duration": str(seconds)}, "streams": [{"codec_type": "video", "width": size[0], "height": size[1], "r_frame_rate": fps}, {"codec_type": "audio"}]}
        args = {"render_engine": "blender_3d", "cinematic_3d_verified": True, "blender_chapters_rendered": 7, "total_chapters": 7, "data_graphics_present": True, "category_title": "C", "measured": [("no_black_screens", True, "")], **kw}
        with patch("documentary_v2.qc_gate.probe_media", return_value=probe): return run_qc_gate(args.pop("file", self.f), self.subs["ur_srt"], args.pop("subs", self.subs), args.pop("sources", SRC), {"youtube": {"title": "T", "description": "D"}}, "", "", is_main_production=main, **args)

    def test_lengths(self):
        for s, ok in ((179, 0), (180, 1), (210, 1), (240, 1), (241, 0)): self.assertEqual(self.gate(s)["qc_passed"], bool(ok), s)
        for s, ok in ((29, 0), (30, 1), (60, 1), (61, 0)): self.assertEqual(self.gate(s, (1080, 1920), False)["qc_passed"], bool(ok), s)

    def test_each_failure_blocks(self):
        bad = {"wrong aspect for a Short": dict(seconds=40, main=False), "wrong aspect for a main film": dict(size=(1080, 1920)), "720p": dict(size=(1280, 720)), "wrong frame rate": dict(fps="30/1"), "missing file": dict(file=Path("/nowhere.mp4")), "no sources": dict(sources=[]), "one source": dict(sources=SRC[:1]), "no trusted source": dict(sources=[SRC[1], SRC[1]]), "2D": dict(render_engine="matplotlib_2d_fallback"),
               "3D not verified": dict(cinematic_3d_verified=False), "missing 3D shots": dict(blender_chapters_rendered=6), "no data graphics": dict(data_graphics_present=False), "no narration": dict(voice_narrated=False), "missing subtitles": dict(subs={}), "black screen measured": dict(measured=[("no_black_screens", False, "")]), "translation": dict(translation_status={"hi": "incomplete"})}
        for name, kw in bad.items():
            with self.subTest(name): self.assertFalse(self.gate(**kw)["qc_passed"])

    def test_unavailable_tool_is_reported_not_passed(self):
        r = self.gate(measured=[("narration_clarity", None, "unavailable")]); c = next(c for c in r["checks"] if c["name"] == "narration_clarity"); self.assertFalse(c["passed"]); self.assertTrue(r["qc_passed"])

    def test_real_short_file(self):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=s=1080x1920:r=24:d=31", "-f", "lavfi", "-i", "sine=d=31", "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-ar", "48000", "-shortest", "-movflags", "+faststart", str(self.f)], check=True)
        r = run_qc_gate(self.f, self.subs["ur_srt"], self.subs, SRC, {"youtube": {"title": "T", "description": "D"}}, "", "", is_main_production=False, render_engine="blender_3d", cinematic_3d_verified=True, blender_chapters_rendered=1, total_chapters=1, category_title="C"); self.assertTrue(r["qc_passed"], [c for c in r["checks"] if not c["passed"]])
        self.assertTrue(facebook_qc.validate_facebook_mp4(self.f, content_type="short", min_duration_sec=30, max_duration_sec=60, max_size_mb=100)["valid"])


class Decisions(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.d = Path(self.tmp.name); self.m = ApprovalManager(self.d / "review_queue.json"); (self.d / "decisions/inbox").mkdir(parents=True)
        for i in ("a", "b", "c"): self.m.submit_for_review(video(production_id=f"doc-{i}"))
    def tearDown(self): self.tmp.cleanup()
    def read(self, n): return json.loads((self.d / n).read_text())
    def file(self, name, body): (self.d / "decisions/inbox" / name).write_text(body if isinstance(body, str) else json.dumps(body))
    def status(self): return {i["production_id"]: i["status"] for i in self.read("review_queue.json")}

    def test_decisions_are_saved_with_history_and_never_publish(self):
        self.file("1.json", {"video": "doc-a", "decision": "approve", "note": "good"}); self.file("2.json", {"video": "doc-b", "decision": "reject", "note": ""}); self.file("3.json", {"video": "doc-c", "decision": "revision", "note": "slower"})
        self.assertEqual([r["result"] for r in decisions.apply_inbox(self.d, "Owner", "owner")], ["recorded"] * 3); self.assertEqual(self.status(), {"doc-a": "approved", "doc-b": "rejected", "doc-c": "revision_requested"})
        log = self.read("decision_log.json"); self.assertEqual([(x["action"], x["reviewer"], x["publishing_triggered"]) for x in log], [("approve", "Owner", False), ("reject", "Owner", False), ("request_revision", "Owner", False)]); self.assertTrue(all(x["timestamp"] for x in log)); self.assertEqual(self.read("revision_tasks.json")[0]["feedback"], "slower")
        self.assertFalse(any(i["publishing_enabled"] or i["publishing_triggered"] for i in self.read("review_queue.json"))); self.assertEqual(decisions.apply_inbox(self.d, "owner", "owner"), []); self.assertEqual(len(self.read("review_queue.json")[0]["decision_history"]), 1)

    def test_one_pasted_chatgpt_answer_becomes_one_note_per_video(self):
        say = lambda d: {"number": 7, "body": "```json\n" + json.dumps(d) + "\n```"}
        self.assertEqual(decisions.from_issue(self.d, say({"posted": {"doc-a": {"tiktok": ""}, "doc-b": {"youtube": "https://youtu.be/abcdefghijk"}}})), 2)
        notes = [decisions.parse(f) for f in sorted((self.d / "decisions" / "inbox").glob("issue-*.json"))]; self.assertEqual([(n["command"], n["video"], n["urls"]) for n in notes], [("posted", "doc-a", {"tiktok": ""}), ("posted", "doc-b", {"youtube": "https://youtu.be/abcdefghijk"})])
        for wrong in ({}, [], "x"):
            with self.assertRaises(ValueError): decisions.from_issue(self.d, say({"posted": wrong}))

    def test_assistant_commands_only_from_the_owner(self):
        self.file("1.json", {"command": "topic", "day": "Monday", "topic": " Taj   Mahal "}); self.file("2.json", {"command": "avoid", "topic": "Bermuda Triangle"}); self.file("3.json", {"command": "posting", "on": False}); self.file("4.json", {"command": "start"})
        self.assertEqual([r["result"] for r in decisions.apply_inbox(self.d, "owner", "owner")], ["recorded"] * 4); week = self.read("weekly_schedule.json"); self.assertEqual((week["days"]["Monday"]["manual_topic"], week["days"]["Monday"]["status"]), ("Taj Mahal", "locked")); self.assertIn("Bermuda Triangle", week["avoid_topics"])
        self.assertEqual(decisions.settings(self.d), {"posting": False, "production": True, "off": []}); self.assertEqual(len(self.read("command_log.json")), 4)
        for n, b in enumerate(({"command": "posting", "on": "yes"}, {"command": "topic", "day": "Someday", "topic": "Rome"}, {"command": "topic", "day": "Monday", "topic": "<script>"}, {"command": "avoid", "topic": "a"}, {"command": "delete"}, {"command": "posted", "video": "doc-a", "urls": {"youtube": "https://evil.test/x"}}, {"command": "posted", "video": "doc-a", "urls": {"youtube": ""}})): self.file(f"b{n}.json", b)
        self.assertNotIn("recorded", [r["result"] for r in decisions.apply_inbox(self.d, "owner", "owner")]); self.file("s.json", {"command": "posting", "on": True}); decisions.apply_inbox(self.d, "stranger", "owner"); self.assertFalse(decisions.settings(self.d)["posting"])

    def test_one_platform_can_rest_alone(self):
        for n, (p, on) in enumerate((("tiktok", False), ("instagram", False), ("tiktok", True), ("myspace", False))): self.file(f"{n}.json", {"command": "posting", "on": on, "platform": p})
        self.assertEqual([r["result"] for r in decisions.apply_inbox(self.d, "owner", "owner")], ["recorded"] * 3 + ["refused"]); self.assertEqual(decisions.settings(self.d), {"posting": True, "production": True, "off": ["instagram"]})

    def test_strangers_and_broken_notes_are_refused_and_logged(self):
        self.file("1.json", {"video": "doc-a", "decision": "approve"}); decisions.apply_inbox(self.d, "stranger", "owner")
        for n, b in (("2.json", "not json"), ("3.json", {"video": "../../x", "decision": "approve"}), ("4.json", {"video": "doc-a", "decision": "publish"}), ("5.json", {"video": "unknown", "decision": "approve"}), ("6.json", [])): self.file(n, b)
        decisions.apply_inbox(self.d, "owner", "owner"); self.assertEqual(set(self.status().values()), {"ready_for_review"}); self.assertEqual(len(self.read("refused_decisions.json")), 6); self.assertFalse(list((self.d / "decisions/inbox").glob("*")))

    def test_one_issue_approves_every_ticked_video_and_only_those(self):
        issue = lambda v, who="Owner", role="OWNER": {"number": 7, "user": {"login": who}, "author_association": role, "body": "Sent from the dashboard.\n\n```json\n" + json.dumps(v) + "\n```"}
        run = lambda i: ((self.d / "issue.json").write_text(json.dumps(i)), decisions.main(["--data", str(self.d), "--actor", "github-actions[bot]", "--owner", "owner", "--issue", str(self.d / "issue.json")]))
        for bad in (issue({"approve": ["doc-a"]}, "stranger", "NONE"), issue({"approve": ["doc-a"]}, "owner", "NONE"), issue({"approve": []}), {**issue({}), "body": "hello"}): run(bad)
        self.assertEqual(self.status()["doc-a"], "ready_for_review"); run(issue({"approve": ["doc-a", "doc-b"]})); self.assertEqual(self.status(), {"doc-a": "approved", "doc-b": "approved", "doc-c": "ready_for_review"})
        self.assertEqual(self.read("decision_log.json")[-1]["reviewer"], "Owner"); run(issue({"video": "doc-c", "decision": "reject", "note": "no"})); self.assertEqual(self.status()["doc-c"], "rejected")

    def test_rejected_revision_and_failed_videos_cannot_be_approved(self):
        self.m.reject("doc-a"); self.m.request_revision("doc-b", feedback="x"); rows = self.read("review_queue.json"); rows[2]["qc_passed"] = False; (self.d / "review_queue.json").write_text(json.dumps(rows))
        for i in "abc":
            with self.assertRaises(ValueError): self.m.approve(f"doc-{i}")

    def test_the_small_machines_can_load_what_they_run(self) -> None:
        """Posting and the caretaker run where numpy and Blender are not installed: an import too many stopped them on 29 December."""
        code = ("import sys\nclass B:\n    def find_spec(self, n, p=None, t=None):\n        if n.split('.')[0] in ('numpy', 'PIL', 'bpy', 'edge_tts'): raise ModuleNotFoundError(n)\n"
                "sys.meta_path.insert(0, B())\nimport documentary_v2.publisher, documentary_v2.auto_producer, documentary_v2.inspection, documentary_v2.caretaker, documentary_v2.team, documentary_v2.growth")
        done = subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True); self.assertEqual(done.returncode, 0, done.stderr[-600:])

    def test_every_look_the_owner_approved_is_on_and_needs_no_ai(self):
        """He asked on 30 December whether all of it goes on by itself. A switch that is turned off by mistake, or a film machine that asks an AI, stops here."""
        from documentary_v2 import finer, parts
        look, fine = (json.loads((ROOT / f"data/doc_v2/{n}.json").read_text(encoding="utf-8")) for n in ("new_look", "finer_look")); self.assertTrue(look["approved"] is True and fine["approved"] is True)
        self.assertTrue(parts.close_up() and parts.quick_open() and parts.lively_open())
        told = {n: finer.told(s, t) for n, s, t in (("rain", "ocean_ship", "The rain fell hard on the ship."), ("fog", "mountains", "Thick fog covered the hills."), ("dust", "desert_pyramid", "Trucks drove through the desert dust."), ("cinema", "moon_ship", "The ship flew on."))}
        for name, seen in told.items(): self.assertTrue(seen.get(name), (name, seen))
        self.assertFalse(finer.told("mountains", "The hills were quiet.").get("fog")); self.assertEqual(finer.hour("At sunset the light went out."), "gold")
        work = (ROOT / ".github/workflows/doc-v2-daily-pipeline.yml").read_text(encoding="utf-8"); self.assertNotRegex(work, r"(?i)anthropic|openai|gemini|claude|vidiq|secrets\.")

    def test_incomplete_videos_never_enter_the_queue(self):
        for bad in (dict(is_test_only=True), dict(size_mb=105), dict(duration_seconds=24), dict(video_url=""), dict(sources=[]), dict(render_engine="unverified"), dict(qc_passed=False), dict(output_resolution="1280x720")):
            with self.subTest(bad), self.assertRaises(ValueError): self.m.submit_for_review(video(production_id="new", **bad))
        with self.assertRaises(ValueError): self.m.submit_for_review(video(production_id="doc-a"))
        sunday = {"duration_seconds": 1130.2, "size_mb": 270.0}; self.assertEqual(self.m.submit_for_review(video(production_id="doc-sunday", long=True, **sunday))["status"], "ready_for_review"); self.assertEqual(self.m.approve("doc-sunday")["status"], "approved")          # Sunday's film of 19 minutes was refused here in the rehearsal of 30 December, after every other step had passed
        with self.assertRaises(ValueError): self.m.submit_for_review(video(production_id="doc-too-long", **sunday))

    def test_only_the_posting_workflow_holds_credentials(self):
        self.assertFalse(hasattr(self.m, "publish"))
        for f in (ROOT / ".github/workflows").glob("doc-v2-*.yml"):
            if f.name != "doc-v2-approval-publish.yml": self.assertNotIn("secrets.", f.read_text(), f.name)


if __name__ == "__main__":
    unittest.main()
