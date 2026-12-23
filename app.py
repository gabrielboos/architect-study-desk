"""Local study dashboard. Run:  uv run flask --app app run --debug   (http://127.0.0.1:5000)"""
from __future__ import annotations

import hashlib
import json
import math
import os
import random
import secrets
import sqlite3
from datetime import date, datetime
from pathlib import Path

from flask import Flask, abort, flash, g, jsonify, redirect, render_template, request, url_for
from werkzeug.exceptions import HTTPException

import content
from content import CASE_STUDIES, SECTIONS

ROOT = Path(__file__).parent
DB_PATH = Path(os.environ.get("STUDY_DB") or ROOT / "data" / "study.db")   # STUDY_DB: tests use a throwaway file

APP_NAME = "Architect Study Desk"

RATINGS = ["weak", "shaky", "good", "solid"]   # stored as 0-3
COURSE_STATUS = {"todo": "To do", "in_progress": "In progress", "done": "Done", "skipped": "Skipped"}

app = Flask(__name__)
app.secret_key = secrets.token_hex(32)   # only signs the one-time "Saved" messages, so a new key per start is fine

SCHEMA = """
CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS courses (
  id INTEGER PRIMARY KEY, title TEXT UNIQUE, kind TEXT, minutes INTEGER, status TEXT,
  progress INTEGER DEFAULT 0, rank INTEGER, why TEXT);
CREATE TABLE IF NOT EXISTS syllabus (item_key TEXT PRIMARY KEY, confidence INTEGER, updated TEXT);
CREATE TABLE IF NOT EXISTS kb_status (path TEXT PRIMARY KEY, reviewed_at TEXT, confidence INTEGER);
CREATE TABLE IF NOT EXISTS notes (path TEXT PRIMARY KEY, body TEXT, updated TEXT);
CREATE TABLE IF NOT EXISTS exams (
  id INTEGER PRIMARY KEY, created TEXT, mode TEXT, title TEXT, qids TEXT,
  time_limit_s INTEGER, answers TEXT DEFAULT '{}', flagged TEXT DEFAULT '[]',
  submitted_at TEXT, score INTEGER, total INTEGER, elapsed_s INTEGER);
CREATE TABLE IF NOT EXISTS attempts (
  id INTEGER PRIMARY KEY, exam_id INTEGER, qid TEXT, selected TEXT, correct INTEGER, ts TEXT);
CREATE INDEX IF NOT EXISTS attempts_qid ON attempts(qid);
CREATE TABLE IF NOT EXISTS external_scores (
  id INTEGER PRIMARY KEY, taken TEXT, source TEXT, title TEXT, score INTEGER, total INTEGER,
  minutes INTEGER, timed INTEGER, missed_topics TEXT, notes TEXT);
"""


# --------------------------------------------------------------------------- db helpers
def db() -> sqlite3.Connection:
    if "db" not in g:
        DB_PATH.parent.mkdir(exist_ok=True)
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def _close(_exc):
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()


def init_db() -> None:
    with app.app_context():
        conn = db()
        conn.executescript(SCHEMA)
        if "reused" not in [r[1] for r in conn.execute("PRAGMA table_info(exams)")]:
            conn.execute("ALTER TABLE exams ADD COLUMN reused INTEGER DEFAULT 0")   # seen questions in a mock
        if conn.execute("SELECT COUNT(*) FROM courses").fetchone()[0] == 0:
            seed = json.loads((ROOT / "kb" / "courses.json").read_text(encoding="utf-8"))
            for c in seed:
                conn.execute(
                    "INSERT INTO courses (title, kind, minutes, status, progress, rank, why) VALUES (?,?,?,?,?,?,?)",
                    (c["title"], c["kind"], c.get("minutes"), c["status"],
                     c.get("progress", 100 if c["status"] == "done" else 0), c.get("rank"), c.get("why", "")))
        conn.commit()


def setting(key: str, default: str = "") -> str:
    row = db().execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
    return row["value"] if row else default


def set_setting(key: str, value: str) -> None:
    db().execute("INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                 (key, value))


def form_int(key: str, lo: int, hi: int, default: int | None = None) -> int | None:
    """A whole number from the form, or the default when the field is empty. Anything else is a 400, not a crash."""
    raw = request.form.get(key, "").strip()
    if not raw:
        return default
    try:
        value = int(raw)
    except ValueError:
        value = None
    if value is None or not lo <= value <= hi:
        abort(400, f"“{key.replace('_', ' ')}” must be a whole number from {lo} to {hi}.")
    return value


def form_rating() -> int | None:
    """0-3, or None to clear the rating."""
    if "confidence" not in request.form:
        abort(400, "No rating was sent.")
    return form_int("confidence", 0, len(RATINGS) - 1)


def now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def bank() -> dict[str, dict]:
    # re-read on every request so new/edited question files show up without a restart
    return content.load_questions()[0]


# --------------------------------------------------------------------------- stats
RESERVE_PCT = 35   # share of the bank kept for mock exams only


def is_reserved(qid: str) -> bool:
    """Stable pseudo-random ~35% of questions that only appear in mock exams, so mock scores
    are measured on questions never drilled before."""
    return int(hashlib.md5(qid.encode()).hexdigest(), 16) % 100 < RESERVE_PCT


def question_stats() -> dict[str, dict]:
    """Per question: attempts, corrects, FIRST result (honest measure) and last result (for re-practice)."""
    stats: dict[str, dict] = {}
    for r in db().execute("SELECT qid, correct FROM attempts ORDER BY id"):
        s = stats.setdefault(r["qid"], {"n": 0, "ok": 0, "first": bool(r["correct"]), "last": None})
        s["n"] += 1
        s["ok"] += r["correct"]
        s["last"] = bool(r["correct"])
    return stats


def wilson(k: int, n: int, z: float = 1.96) -> tuple[int, int] | None:
    """95% confidence interval (percent) for k right out of n."""
    if n == 0:
        return None
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return round(100 * max(c - h, 0)), round(100 * min(c + h, 1))


def readiness(qbank: dict[str, dict], stats: dict[str, dict]) -> dict[str, dict]:
    """Per exam section: accuracy on the FIRST attempt of each question (re-drills don't inflate it)."""
    out = {}
    for sec, (name, weight) in SECTIONS.items():
        qs = [q for q in qbank.values() if q["main_section"] == sec]
        seen = [q for q in qs if q["id"] in stats]
        right = sum(1 for q in seen if stats[q["id"]]["first"])
        out[sec] = {
            "name": name, "weight": weight, "total": len(qs), "seen": len(seen), "right": right,
            "acc": round(100 * right / len(seen)) if seen else None, "ci": wilson(right, len(seen)),
        }
    return out


def topic_readiness(qbank, stats) -> list[dict]:
    topics: dict[str, dict] = {}
    for q in qbank.values():
        t = topics.setdefault(q["file"], {"topic": q["file"], "total": 0, "seen": 0, "right": 0})
        t["total"] += 1
        if q["id"] in stats:
            t["seen"] += 1
            t["right"] += stats[q["id"]]["first"]
    for t in topics.values():
        t["acc"] = round(100 * t["right"] / t["seen"]) if t["seen"] else None
    return sorted(topics.values(), key=lambda t: (t["acc"] is None, t["acc"] if t["acc"] is not None else 0))


# --------------------------------------------------------------------------- exam building
def build_mock(qbank: dict[str, dict], n: int, stats: dict[str, dict], rng: random.Random) -> list[str]:
    """Real-exam shaped: 2 case studies = ~25% of questions, rest spread by section weight.
    Uses unseen mock-only (reserved) questions first, then other unseen ones; seen questions only
    as a last resort, so the score measures first-time performance."""
    def pick(pool: list[dict], k: int) -> list[dict]:
        def prio(q):
            if q["id"] in stats:
                return (2, rng.random())
            return (0 if is_reserved(q["id"]) else 1, rng.random())
        return sorted(pool, key=prio)[:k]

    chosen: list[dict] = []
    available_cs = [c for c in CASE_STUDIES if any(q["case_study"] == c for q in qbank.values())]
    cs_pick = rng.sample(available_cs, min(2, len(available_cs)))
    n_case = round(n * 0.25)
    for i, cs in enumerate(cs_pick):
        k = n_case // len(cs_pick) + (1 if i < n_case % len(cs_pick) else 0)
        chosen += pick([q for q in qbank.values() if q["case_study"] == cs], k)
    # group case-study questions together, like the real exam
    rest = n - len(chosen)
    generic = [q for q in qbank.values() if not q["case_study"]]
    total_w = sum(w for _, w in SECTIONS.values())
    quotas = {s: rest * w / total_w for s, (_, w) in SECTIONS.items()}
    alloc = {s: math.floor(v) for s, v in quotas.items()}
    for s in sorted(quotas, key=lambda s: quotas[s] - alloc[s], reverse=True)[: rest - sum(alloc.values())]:
        alloc[s] += 1
    taken = {q["id"] for q in chosen}
    for s, k in alloc.items():
        got = pick([q for q in generic if q["main_section"] == s and q["id"] not in taken], k)
        chosen += got
        taken |= {q["id"] for q in got}
    if len(chosen) < n:  # a section ran short: fill from anything generic
        chosen += pick([q for q in generic if q["id"] not in taken], n - len(chosen))
    case_part = [q["id"] for q in chosen if q["case_study"]]
    other = [q["id"] for q in chosen if not q["case_study"]]
    rng.shuffle(other)
    # place the case-study block in the middle of the exam
    mid = len(other) // 2
    return other[:mid] + case_part + other[mid:]


def mock_outlook(qbank: dict[str, dict], stats: dict[str, dict], n: int = 60, max_mocks: int = 8) -> dict:
    """Simulate back-to-back full mocks: how many more can be built with no already-seen question,
    and how many seen questions the very next mock would reuse."""
    rng = random.Random(0)
    seen = set(stats)
    clean, next_reused = 0, None
    for _ in range(max_mocks):
        qids = build_mock(qbank, n, {q: {} for q in seen}, rng)
        reused = sum(1 for q in qids if q in seen)
        if next_reused is None:
            next_reused = reused
        if reused:
            break
        clean += 1
        seen |= set(qids)
    return {"clean": clean, "next_reused": next_reused or 0, "capped": clean == max_mocks}


# --------------------------------------------------------------------------- names shown to the user
def section_label(num: str) -> str:
    """"2" or "2.1" -> "Section 2.1: <title>", the same on every page."""
    if "section_titles" not in g:
        g.section_titles = {s.num: s.title for subs in content.load_syllabus().values() for s in subs}
        g.section_titles |= {k: name for k, (name, _) in SECTIONS.items()}
    title = g.section_titles.get(num)
    return f"Section {num}: {title}" if title else f"Section {num}"


@app.template_filter("session_name")
def session_name(title: str) -> str:
    """Sessions started before topics had names are stored as "Topic: ai_ml" or "Section 1"."""
    kind, _, rest = title.partition(": ")
    if kind == "Topic" and rest in content.TOPICS:
        return f"Topic: {content.topic_name(rest)}"
    if title.startswith("Section ") and title[8:] in SECTIONS:
        return section_label(title[8:])
    return title


@app.template_filter("session_phrase")
def session_phrase(ex) -> str:
    """Completes "Finish your ...": "EHR Healthcare drill", "mock exam"."""
    if ex["mode"] == "section":
        return ex["title"].split(":")[0] + " drill"
    if ex["mode"] in ("topic", "case"):
        return session_name(ex["title"]).partition(": ")[2] + " drill"
    return {"mock": "mock exam", "missed": "missed questions", "unseen": "unseen questions"}.get(ex["mode"], "session")


def open_exams() -> list[sqlite3.Row]:
    return db().execute("SELECT id, mode, title, created, time_limit_s, qids, answers FROM exams WHERE submitted_at IS NULL ORDER BY id DESC").fetchall()


# --------------------------------------------------------------------------- pages
@app.errorhandler(HTTPException)
def error_page(e):
    return render_template("error.html", e=e), e.code


@app.context_processor
def _globals():
    return {"SECTIONS": SECTIONS, "CASE_STUDIES": CASE_STUDIES, "APP_NAME": APP_NAME, "RATINGS": RATINGS,
            "topic_name": content.topic_name, "topic_guides": content.topic_guides, "guide_title": content.guide_title,
            "section_label": section_label, "open_exams": open_exams(), "auto_pause": setting("auto_pause") == "1",
            "EXAM_GUIDE_URL": content.EXAM_GUIDE_URL, "CASE_STUDY_URLS": content.CASE_STUDY_URLS}


def exam_countdown() -> int | None:
    day = setting("exam_date")
    return (date.fromisoformat(day) - date.today()).days if day else None


def next_steps(stats, topics, missed, courses) -> list[dict]:
    """What to do next, most useful first. The first one leads the Today page unless an exam is unfinished."""
    if not stats:
        steps = [{"kind": "first"}]
    else:
        # fewer than 5 answers say little about a topic
        weak = next((t for t in topics if t["seen"] >= 5 and t["acc"] < 80), None)
        steps = [{"kind": "topic", **weak}] if weak else []
        if missed:
            steps.append({"kind": "missed", "n": missed})
    course = next((c for c in courses if c["status"] in ("todo", "in_progress") and c["rank"] is not None), None)
    if course:
        left = (course["minutes"] or 0) * (100 - (course["progress"] or 0)) / 6000
        steps.append({"kind": "course", "id": course["id"], "title": course["title"], "hours": round(left, 1)})
    return steps + [{"kind": "mock"}]


def all_courses() -> list[sqlite3.Row]:
    return db().execute("SELECT * FROM courses ORDER BY status='done', rank IS NULL, rank, id").fetchall()


@app.route("/")
def index():
    qbank, problems = content.load_questions()
    stats = question_stats()
    missed = sum(1 for s in stats.values() if s["last"] is False)
    unfinished = [{"ex": e, "total": len(json.loads(e["qids"])),
                   "answered": sum(1 for a in json.loads(e["answers"]).values() if a)} for e in open_exams()]
    return render_template(
        "index.html", problems=problems, days_left=exam_countdown(), hours=setting("hours_per_week"),
        unfinished=unfinished, steps=next_steps(stats, topic_readiness(qbank, stats), missed, all_courses()),
        ready=readiness(qbank, stats))


@app.route("/progress")
def progress():
    qbank, problems = content.load_questions()
    stats = question_stats()
    n_items = sum(len(s.items) for subs in content.load_syllabus().values() for s in subs)
    conf = db().execute("SELECT confidence, COUNT(*) c FROM syllabus GROUP BY confidence").fetchall()
    return render_template(
        "progress.html", problems=problems, outlook=mock_outlook(qbank, stats), ready=readiness(qbank, stats),
        topics=[t for t in topic_readiness(qbank, stats) if t["seen"]][:6],
        n_items=n_items, conf={r["confidence"]: r["c"] for r in conf},
        missed=sum(1 for s in stats.values() if s["last"] is False), total_q=len(qbank), seen_q=len(stats),
        mocks=db().execute("SELECT * FROM exams WHERE mode='mock' AND submitted_at IS NOT NULL ORDER BY id").fetchall(),
        external=db().execute("SELECT * FROM external_scores ORDER BY taken DESC, id DESC LIMIT 6").fetchall(),
        exams=db().execute("SELECT * FROM exams ORDER BY id DESC LIMIT 30").fetchall())


CLOSED = ("done", "skipped")   # course statuses with no study time left to plan


def hours_left(c) -> float:
    return (c["minutes"] or 0) * (100 - (c["progress"] or 0)) / 100 / 60


def study_plan(days_left, hours, courses) -> dict | None:
    """Budget split computed only from the user's own settings; no assumed hours."""
    if days_left is None or days_left < 0 or not hours:
        return None
    try:
        h = float(hours)
    except ValueError:
        return None
    weeks = max(days_left, 0) / 7
    budget = round(h * weeks, 1)
    # Reserve the final week (or 30%, whichever is smaller) for mocks + case studies + review.
    reserve = round(min(h, budget * 0.3), 1)
    learn = max(budget - reserve, 0)
    todo, used = [], 0.0
    for c in courses:
        if c["status"] in CLOSED or c["rank"] is None:
            continue
        need = hours_left(c)
        fits = used + need <= learn
        todo.append({"title": c["title"], "need": round(need, 1), "fits": fits, "unknown": c["minutes"] is None})
        if fits:
            used += need
    return {"budget": budget, "reserve": reserve, "learn": round(learn, 1), "used": round(used, 1), "todo": todo}


@app.route("/settings", methods=["GET", "POST"])
def settings():
    if request.method == "POST":
        typed = {k: request.form.get(k, "").strip() for k in ("exam_date", "hours_per_week")}
        errors = settings_errors(typed)
        if errors:   # nothing is saved, so the previous values stay
            return render_template("settings.html", errors=errors, saved_date=setting("exam_date"), today=date.today().isoformat(),
                                   exam_date=typed["exam_date"], hours=typed["hours_per_week"],
                                   pause_on="auto_pause" in request.form), 422
        for key, value in typed.items():
            set_setting(key, value)
        set_setting("auto_pause", "1" if "auto_pause" in request.form else "")
        db().commit()
        flash("Settings saved.")
        return redirect(url_for("index"))
    return render_template("settings.html", errors={}, saved_date=setting("exam_date"), today=date.today().isoformat(),
                           exam_date=setting("exam_date"), hours=setting("hours_per_week"),
                           pause_on=setting("auto_pause") == "1")


def settings_errors(typed: dict[str, str]) -> dict[str, str]:
    errors = {}
    day, hours = typed["exam_date"], typed["hours_per_week"]
    if day and day != setting("exam_date"):   # an old date that is already saved must not block other changes
        try:
            if date.fromisoformat(day) < date.today():
                errors["exam_date"] = "That date is in the past. Pick today or later."
        except ValueError:
            errors["exam_date"] = "That isn't a valid date."
    if hours:
        try:
            ok = 0 <= float(hours) <= 168
        except ValueError:
            ok = False
        if not ok:
            errors["hours_per_week"] = "Enter a number of hours from 0 to 168."
    return errors


@app.route("/settings/auto-pause", methods=["POST"])
def set_auto_pause():
    """The same setting, changed from the exam page."""
    set_setting("auto_pause", "1" if request.form.get("on") == "1" else "")
    db().commit()
    return jsonify(ok=True)


# ---- courses
@app.route("/courses", methods=["GET", "POST"])
def courses():
    if request.method == "POST":
        f = request.form
        if f.get("action") == "add":
            title = f["title"].strip()
            added = db().execute("INSERT OR IGNORE INTO courses(title, kind, minutes, status, progress, rank, why) VALUES (?,?,?,?,0,?,?)",
                         (title, f.get("kind", "Course"), form_int("minutes", 1, 100_000),
                          "todo", form_int("rank", 0, 10_000), f.get("why", ""))).rowcount
            flash(f"Added “{title}”." if added else f"“{title}” is already in the list. Nothing was added.")
            anchor = None
        else:
            cid = form_int("id", 1, 2**31)
            status = f["status"]
            if status not in COURSE_STATUS:
                abort(400, "Unknown course status.")
            progress = 100 if status == "done" else form_int("progress", 0, 100, 0)
            db().execute("UPDATE courses SET status=?, progress=?, rank=? WHERE id=?",
                         (status, progress, form_int("rank", 0, 10_000), cid))
            row = db().execute("SELECT title FROM courses WHERE id=?", (cid,)).fetchone()
            flash(f"Saved “{row['title']}”." if row else "That activity no longer exists.")
            anchor = f"course-{cid}"
        db().commit()
        return redirect(url_for("courses", _anchor=anchor))
    rows = all_courses()
    todo = [c for c in rows if c["status"] not in CLOSED]
    longest = max(todo, key=hours_left, default=None)   # one very long course explains a surprising total
    days_left = exam_countdown()
    return render_template("courses.html", courses=rows, statuses=COURSE_STATUS, remaining_h=round(sum(map(hours_left, todo)), 1),
                           longest=longest if longest and hours_left(longest) >= 40 else None, longest_h=round(hours_left(longest)) if longest else 0,
                           days_left=days_left, plan=study_plan(days_left, setting("hours_per_week"), rows))


# ---- knowledge base
@app.route("/kb")
def kb_index():
    pages = content.list_pages()
    status = {r["path"]: r for r in db().execute("SELECT * FROM kb_status")}
    noted = {r["path"] for r in db().execute("SELECT path FROM notes WHERE body != ''")}
    groups: dict[str, list] = {}
    for p in pages:
        groups.setdefault(p.group, []).append(p)
    return render_template("kb_index.html", groups=groups, status=status, noted=noted)


@app.route("/kb/<path:rel>", methods=["GET", "POST"])
def kb_page(rel):
    rendered = content.render_page(rel)
    if rendered is None:
        abort(404)
    if request.method == "POST":
        if "notes" in request.form:
            db().execute("INSERT INTO notes(path, body, updated) VALUES(?,?,?) ON CONFLICT(path) DO UPDATE SET body=excluded.body, updated=excluded.updated",
                         (rel, request.form["notes"], now()))
            flash("Your notes are saved.")
        if "confidence" in request.form:
            rating, ts = form_rating(), now()
            if rating is None:
                db().execute("DELETE FROM kb_status WHERE path=?", (rel,))
            else:
                db().execute("INSERT INTO kb_status(path, reviewed_at, confidence) VALUES(?,?,?) ON CONFLICT(path) DO UPDATE SET reviewed_at=excluded.reviewed_at, confidence=excluded.confidence",
                             (rel, ts, rating))
            db().commit()
            return jsonify(ok=True, note="Not reviewed yet" if rating is None else f"Last reviewed {ts[:16].replace('T', ' ')}")
        db().commit()
        return redirect(url_for("kb_page", rel=rel))
    title, html = rendered
    intro, sections = content.split_sections(html)
    note = db().execute("SELECT body FROM notes WHERE path=?", (rel,)).fetchone()
    st = db().execute("SELECT * FROM kb_status WHERE path=?", (rel,)).fetchone()
    # drills for this page: the case study it is about, or every topic whose first study guide is this page
    slug = Path(rel).stem.removeprefix("case_")
    qbank, stats = bank(), question_stats()
    counts: dict[tuple, int] = {}
    for q in qbank.values():
        if q["id"] not in stats and is_reserved(q["id"]):
            continue
        if q["case_study"] == slug:
            key = ("case", slug, CASE_STUDIES[slug])
        elif content.topic_guides(q["file"])[:1] == [rel]:
            key = ("topic", q["file"], content.topic_name(q["file"]))
        else:
            continue
        counts[key] = counts.get(key, 0) + 1
    drills = [{"mode": m, "value": v, "name": name, "n": min(15, c)} for (m, v, name), c in counts.items()]
    return render_template("kb_page.html", rel=rel, title=title, intro=intro, sections=sections,
                           note=note["body"] if note else "", st=st, drills=drills)


# ---- syllabus checklist
@app.route("/syllabus", methods=["GET", "POST"])
def syllabus():
    if request.method == "POST":
        key, rating = request.form["key"], form_rating()
        if rating is None:
            db().execute("DELETE FROM syllabus WHERE item_key=?", (key,))
        else:
            db().execute("INSERT INTO syllabus(item_key, confidence, updated) VALUES(?,?,?) ON CONFLICT(item_key) DO UPDATE SET confidence=excluded.confidence, updated=excluded.updated",
                         (key, rating, now()))
        db().commit()
        return jsonify(ok=True)
    conf = {r["item_key"]: r["confidence"] for r in db().execute("SELECT * FROM syllabus")}
    qbank, stats = bank(), question_stats()
    sub_stats: dict[str, dict] = {}
    for q in qbank.values():
        s = sub_stats.setdefault(q["section"], {"total": 0, "seen": 0, "right": 0})
        s["total"] += 1
        if q["id"] in stats:
            s["seen"] += 1
            s["right"] += stats[q["id"]]["first"]
    return render_template("syllabus.html", syl=content.load_syllabus(), conf=conf, sub_stats=sub_stats)


# ---- practice
@app.route("/practice")
def practice():
    qbank, problems = content.load_questions()
    stats = question_stats()
    drill = [q for q in qbank.values() if q["id"] in stats or not is_reserved(q["id"])]
    files: dict[str, int] = {}
    for q in drill:
        files[q["file"]] = files.get(q["file"], 0) + 1
    files = dict(sorted(files.items(), key=lambda kv: content.topic_name(kv[0])))
    cs_counts = {c: sum(1 for q in drill if q["case_study"] == c) for c in CASE_STUDIES}
    missed = sum(1 for s in stats.values() if s["last"] is False)
    unseen = sum(1 for q in drill if q["id"] not in stats)
    mock_fresh = sum(1 for qid in qbank if qid not in stats and is_reserved(qid))
    return render_template("practice.html", outlook=mock_outlook(qbank, stats), files=files, cs_counts=cs_counts, missed=missed,
                           unseen=unseen, total=len(qbank), problems=problems,
                           mock_fresh=mock_fresh)


@app.route("/paths")
def path_builder():
    return render_template("paths.html", rounds=content.load_rounds())


@app.route("/practice/start", methods=["POST"])
def start_exam():
    qbank, stats = bank(), question_stats()
    f = request.form
    mode = f.get("mode", "mock")
    n = form_int("n", 1, 200, 60)
    rng = random.Random()
    timed = f.get("timed") == "on"
    if mode == "mock":
        qids = build_mock(qbank, n, stats, rng)
        reused = sum(1 for q in qids if q in stats)
        title = f"Mock exam ({len(qids)} q" + (f", {reused} seen before)" if reused else ")")
        limit = round(120 * len(qids)) if timed else 0   # real exam: 2 h; plan for the hard case, 60 q
    else:
        if mode == "section":
            pool = [q for q in qbank.values() if q["main_section"] == f["section"]]
            title = section_label(f["section"])
        elif mode == "topic":
            pool = [q for q in qbank.values() if q["file"] == f["topic"]]
            title = f"Topic: {content.topic_name(f['topic'])}"
        elif mode == "case":
            pool = [q for q in qbank.values() if q["case_study"] == f["case"]]
            title = f"Case study: {CASE_STUDIES.get(f['case'], f['case'])}"
        elif mode == "missed" and f.get("exam_id"):   # only what was missed in that one session
            wrong = {r["qid"] for r in db().execute("SELECT qid FROM attempts WHERE exam_id=? AND correct=0",
                                                    (form_int("exam_id", 1, 2**31),))}
            pool = [q for q in qbank.values() if q["id"] in wrong]
            title = "Missed in one session"
        elif mode == "missed":
            pool = [q for q in qbank.values() if stats.get(q["id"], {}).get("last") is False]
            title = "Missed questions"
        elif mode == "unseen":
            pool = [q for q in qbank.values() if q["id"] not in stats]
            title = "Unseen questions"
        else:
            abort(400)
        if mode != "missed":   # unseen mock-only questions stay out of drills
            pool = [q for q in pool if q["id"] in stats or not is_reserved(q["id"])]
        rng.shuffle(pool)
        qids = [q["id"] for q in pool[:n]]
        limit = round(120 * len(qids)) if timed else 0   # 2 min per question (120 min / 60)
        reused = 0
    if not qids:
        flash("No questions match that choice yet, so no session was started.")
        return redirect(url_for("practice"))
    cur = db().execute("INSERT INTO exams(created, mode, title, qids, time_limit_s, reused) VALUES (?,?,?,?,?,?)",
                       (now(), mode, title, json.dumps(qids), limit, reused))
    db().commit()
    return redirect(url_for("take_exam", exam_id=cur.lastrowid))


def _exam(exam_id):
    row = db().execute("SELECT * FROM exams WHERE id=?", (exam_id,)).fetchone()
    if row is None:
        abort(404)
    return row


@app.route("/exam/<int:exam_id>")
def take_exam(exam_id):
    ex = _exam(exam_id)
    if ex["submitted_at"]:
        return redirect(url_for("exam_result", exam_id=exam_id))
    qbank = bank()
    qs = []
    for qid in json.loads(ex["qids"]):
        q = qbank.get(qid)
        if q:  # answers/explanations are NOT sent to the browser before submission
            qs.append({"id": qid, "question": q["question"], "options": q["options"],
                       "multi": q["type"] == "multi", "n_answers": len(q["answer"]),
                       "case_study": q["case_study"], "section": q["section"]})
    for q in qs:
        q["section_label"] = section_label(q["section"])
    cases = {c: {"name": CASE_STUDIES.get(c, c), "text": content.case_study_text(c), "pdf": content.CASE_STUDY_URLS.get(c),
                 "guide": url_for("kb_page", rel=f"case_studies/{c}.md")}
             for c in {q["case_study"] for q in qs if q["case_study"]}}
    return render_template("exam.html", ex=ex, qs=qs, cases=cases,
                           answers=json.loads(ex["answers"]), flagged=json.loads(ex["flagged"]))


@app.route("/exam/<int:exam_id>/save", methods=["POST"])
def save_exam(exam_id):
    ex = _exam(exam_id)
    if ex["submitted_at"]:
        return jsonify(ok=False), 409
    data = request.get_json()
    db().execute("UPDATE exams SET answers=?, flagged=? WHERE id=?",
                 (json.dumps(data.get("answers", {})), json.dumps(data.get("flagged", [])), exam_id))
    db().commit()
    return jsonify(ok=True)


@app.route("/exam/<int:exam_id>/submit", methods=["POST"])
def submit_exam(exam_id):
    ex = _exam(exam_id)
    if ex["submitted_at"]:   # submitted from another tab: the page follows the link
        return jsonify(ok=True, url=url_for("exam_result", exam_id=exam_id))
    data = request.get_json(silent=True) or {}
    answers = data.get("answers", json.loads(ex["answers"]))
    qbank = bank()
    qids = json.loads(ex["qids"])
    score = 0
    ts = now()
    for qid in qids:
        q = qbank.get(qid)
        if not q:
            continue
        sel = sorted(int(i) for i in answers.get(qid, []))
        ok = int(sel == sorted(q["answer"]))
        score += ok
        db().execute("INSERT INTO attempts(exam_id, qid, selected, correct, ts) VALUES (?,?,?,?,?)",
                     (exam_id, qid, json.dumps(sel), ok, ts))
    db().execute("UPDATE exams SET answers=?, flagged=?, submitted_at=?, score=?, total=?, elapsed_s=? WHERE id=?",
                 (json.dumps(answers), json.dumps(data.get("flagged", [])), ts, score, len(qids),
                  int(data.get("elapsed", 0)), exam_id))
    db().commit()
    return jsonify(ok=True, url=url_for("exam_result", exam_id=exam_id))


@app.route("/exam/<int:exam_id>/result")
def exam_result(exam_id):
    ex = _exam(exam_id)
    if not ex["submitted_at"]:
        return redirect(url_for("take_exam", exam_id=exam_id))
    qbank = bank()
    answers = json.loads(ex["answers"])
    flagged = set(json.loads(ex["flagged"]))
    stored = {r["qid"]: bool(r["correct"]) for r in
              db().execute("SELECT qid, correct FROM attempts WHERE exam_id=?", (exam_id,))}
    items, by_sec = [], {}
    for qid in json.loads(ex["qids"]):
        q = qbank.get(qid)
        if not q:
            continue
        sel = sorted(int(i) for i in answers.get(qid, []))
        ok = sel == sorted(q["answer"])
        # the question was edited after this exam: the stored result is what counted
        revised = qid in stored and stored[qid] != ok
        if revised:
            ok = stored[qid]
        items.append({"q": q, "sel": sel, "ok": ok, "flagged": qid in flagged, "revised": revised})
        s = by_sec.setdefault(q["main_section"], [0, 0])
        s[0] += ok
        s[1] += 1
    return render_template("result.html", ex=ex, items=items, by_sec=by_sec,
                           missed=sum(1 for ok in stored.values() if not ok))


@app.route("/exam/<int:exam_id>/delete", methods=["POST"])
def delete_exam(exam_id):
    db().execute("DELETE FROM attempts WHERE exam_id=?", (exam_id,))
    db().execute("DELETE FROM exams WHERE id=?", (exam_id,))
    db().commit()
    flash("Session deleted.")
    return redirect(url_for("progress", _anchor="history"))


# ---- external practice log (scores and missed TOPICS only, never question text)
@app.route("/external", methods=["GET", "POST"])
def external():
    if request.method == "POST":
        f = request.form
        if f.get("action") == "delete":
            db().execute("DELETE FROM external_scores WHERE id=?", (form_int("id", 1, 2**31),))
            flash("Result deleted.")
        else:
            score, total = form_int("score", 0, 10_000), form_int("total", 1, 10_000)
            if score is None or total is None or score > total:
                abort(400, "The score must be a number no higher than the total.")
            db().execute(
                "INSERT INTO external_scores(taken, source, title, score, total, minutes, timed, missed_topics, notes) "
                "VALUES (?,?,?,?,?,?,?,?,?)",
                (f.get("taken") or date.today().isoformat(), f.get("source", "").strip(), f.get("title", "").strip(),
                 score, total, form_int("minutes", 1, 10_000),
                 1 if f.get("timed") == "on" else 0, f.get("missed_topics", "").strip(), f.get("notes", "").strip()))
            flash("Result saved.")
        db().commit()
        return redirect(url_for("external"))
    rows = db().execute("SELECT * FROM external_scores ORDER BY taken DESC, id DESC").fetchall()
    return render_template("external.html", rows=rows, today=date.today().isoformat())


# ---- question bank browser
@app.route("/bank")
def question_bank():
    qbank, problems = content.load_questions()
    stats = question_stats()
    filt = request.args.get("filter", "all")
    topic = request.args.get("topic", "")
    qs = list(qbank.values())
    if topic:
        qs = [q for q in qs if q["file"] == topic or q["case_study"] == topic]
    if filt == "missed":
        qs = [q for q in qs if stats.get(q["id"], {}).get("last") is False]
    elif filt == "unseen":
        qs = [q for q in qs if q["id"] not in stats]
    hidden = sum(1 for q in qs if q["id"] not in stats and is_reserved(q["id"]))
    qs = [q for q in qs if q["id"] in stats or not is_reserved(q["id"])]
    return render_template("bank.html", qs=qs, stats=stats, filt=filt, topic=topic, hidden=hidden,
                           topics=sorted({q["file"] for q in qbank.values()}, key=content.topic_name), problems=problems)


init_db()

if __name__ == "__main__":
    app.run(debug=True)
