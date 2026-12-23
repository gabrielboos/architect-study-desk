"""Run:  uv run python -m unittest discover tests      (uses a throwaway database, never data/study.db)"""
import json
import os
import re
import sys
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

_tmp = tempfile.TemporaryDirectory()
os.environ["STUDY_DB"] = str(Path(_tmp.name) / "study.db")
sys.path.insert(0, str(Path(__file__).parent.parent))

import app as study  # noqa: E402
import content  # noqa: E402


class Pages(unittest.TestCase):
    def setUp(self):
        self.c = study.app.test_client()

    def sql(self, q, *args):
        with study.app.app_context():
            rows = study.db().execute(q, args).fetchall()
            study.db().commit()
            return rows

    def start(self, **form):
        r = self.c.post("/practice/start", data=form)
        self.assertRegex(r.location, r"^/exam/\d+$")
        return int(r.location.rsplit("/", 1)[1])

    def test_every_page_opens(self):
        for url in ["/", "/progress", "/syllabus", "/kb", "/practice", "/paths", "/external", "/bank", "/courses", "/settings"]:
            self.assertEqual(self.c.get(url).status_code, 200, url)
        for p in content.list_pages():
            self.assertEqual(self.c.get(f"/kb/{p.path}").status_code, 200, p.path)

    def test_path_builder_shows_every_round(self):
        shown = json.loads(re.search(r'id="rounds">(.*?)</script>', self.c.get("/paths").text, re.S)[1])
        rounds = json.loads((study.ROOT / "path_builder" / "rounds.json").read_text())
        self.assertEqual({r["id"]: r["title"] for r in shown}, {r["id"]: r["title"] for r in rounds})

    def test_folding_a_guide_keeps_all_of_it(self):
        for p in content.list_pages():
            html = content.render_page(p.path)[1]
            intro, sections = content.split_sections(html)
            self.assertEqual(html.count("<h2"), len(sections), p.path)
            text = intro + "".join(s["title"] + s["body"] for s in sections)
            self.assertEqual(text, re.sub(r"</?h2[^>]*>", "", html), p.path)

    def test_today_suggests_a_next_step(self):
        self.assertIn("Answer your first questions", self.c.get("/").text)
        self.assertEqual([s["kind"] for s in study.next_steps(
            {"q": {}}, [{"topic": "a", "seen": 2, "acc": 0}, {"topic": "b", "seen": 9, "acc": 60}], 3, [])],
            ["topic", "missed", "mock"])

    def test_skipped_courses_take_no_time(self):
        course = {"title": "A", "minutes": 120, "progress": 0, "rank": 1, "status": "todo"}
        plan = study.study_plan(70, "10", [course, course | {"title": "B", "status": "skipped"}, course | {"title": "C", "status": "done"}])
        self.assertEqual([c["title"] for c in plan["todo"]], ["A"])
        gke = self.sql("SELECT id, status, progress, rank FROM courses WHERE minutes = 4320")[0]
        self.assertIn("including 72 for", self.c.get("/courses").text)
        self.c.post("/courses", data={"id": gke["id"], "status": "skipped", "progress": 0, "rank": gke["rank"]})
        self.assertNotIn("including 72 for", self.c.get("/courses").text)
        self.c.post("/courses", data=dict(gke))

    def test_lists_render_as_lists(self):
        for p in content.list_pages():
            html = re.sub(r"<pre>.*?</pre>", "", content.render_page(p.path)[1], flags=re.S)
            for block in re.findall(r"<(?:p|td)[^>]*>(.*?)</(?:p|td)>", html, flags=re.S):
                self.assertNotRegex(block, r"(?m)^(- |\* |1\. )", p.path)

    def test_every_question_file_has_a_name_and_existing_guides(self):
        self.assertEqual({q["file"] for q in study.content.load_questions()[0].values()}, set(content.TOPICS))
        for stem, (_, guides) in content.TOPICS.items():
            self.assertEqual(content.topic_guides(stem), list(guides))

    def test_errors_use_the_app_layout(self):
        r = self.c.get("/exam/999999")
        self.assertEqual(r.status_code, 404)
        self.assertIn(b"Go to Today", r.data)
        self.assertEqual(self.c.post("/practice/start", data={"mode": "mock", "n": "x"}).status_code, 400)

    def test_past_exam_date_is_refused_and_the_old_one_kept(self):
        ok = (date.today() + timedelta(days=30)).isoformat()
        self.c.post("/settings", data={"exam_date": ok, "hours_per_week": "8"})
        r = self.c.post("/settings", data={"exam_date": "2020-01-01", "hours_per_week": "9"})
        self.assertEqual(r.status_code, 422)
        self.assertIn(b"in the past", r.data)
        saved = {r["key"]: r["value"] for r in self.sql("SELECT * FROM settings")}
        self.assertEqual((saved["exam_date"], saved["hours_per_week"]), (ok, "8"))
        self.assertIn(b"Which courses fit", self.c.get("/courses").data)

    def test_ratings_save_and_clear_separately(self):
        guide = "/kb/topics/compute.md"
        for url, data, table in [("/syllabus", {"key": "1.1#0"}, "syllabus"), (guide, {}, "kb_status")]:
            self.assertTrue(self.c.post(url, data=data | {"confidence": "2"}).json["ok"])
            self.assertEqual([r["confidence"] for r in self.sql(f"SELECT confidence FROM {table}")], [2])
        self.c.post("/syllabus", data={"key": "1.1#0", "confidence": ""})
        self.assertEqual(self.sql("SELECT * FROM syllabus"), [])
        self.assertEqual(len(self.sql("SELECT * FROM kb_status")), 1)
        self.c.post(guide, data={"confidence": ""})
        self.assertEqual(self.sql("SELECT * FROM kb_status"), [])

    def test_exam_from_start_to_drill_of_its_misses(self):
        bank = content.load_questions()[0]
        eid = self.start(mode="topic", topic="security", n="4")
        self.assertIn(b"Finish your Security and identity drill", self.c.get("/").data)
        self.assertIn(b"Exam in progress", self.c.get("/kb").data)
        page = self.c.get(f"/exam/{eid}").data
        self.assertNotIn(b"explanation", page)
        qids = json.loads(self.sql("SELECT qids FROM exams WHERE id=?", eid)[0]["qids"])
        answers = {q: bank[q]["answer"] for q in qids[:3]}   # the fourth stays empty, so it is a miss
        r = self.c.post(f"/exam/{eid}/submit", json={"answers": answers, "flagged": [], "elapsed": 60})
        self.assertEqual(self.c.post(f"/exam/{eid}/submit", json={}).json["url"], r.json["url"])
        self.assertIn("Practise the 1 you missed", self.c.get(r.json["url"]).text)
        again = self.start(mode="missed", exam_id=str(eid), n="1")
        self.assertEqual(json.loads(self.sql("SELECT qids FROM exams WHERE id=?", again)[0]["qids"]), [qids[3]])
        for e in (eid, again):
            self.c.post(f"/exam/{e}/delete")
        self.assertEqual(self.sql("SELECT * FROM attempts"), [])

    def test_auto_pause_setting(self):
        self.c.post("/settings/auto-pause", data={"on": "1"})
        eid = self.start(mode="mock", n="10", timed="on")
        self.assertIn("let autoPause = true", self.c.get(f"/exam/{eid}").text)
        self.c.post("/settings/auto-pause", data={"on": "0"})
        self.assertIn("let autoPause = false", self.c.get(f"/exam/{eid}").text)
        self.c.post(f"/exam/{eid}/delete")


if __name__ == "__main__":
    unittest.main()
