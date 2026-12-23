"""Loads the knowledge base (markdown/txt) and the question bank (JSON) from disk."""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

import markdown

ROOT = Path(__file__).parent
KB = ROOT / "kb"
QUESTIONS = ROOT / "questions"

SECTIONS = {
    "1": ("Designing and planning a cloud solution architecture", 25.0),
    "2": ("Managing and provisioning a cloud solution infrastructure", 17.5),
    "3": ("Designing for security and compliance", 17.5),
    "4": ("Analyzing and optimizing technical and business processes", 15.0),
    "5": ("Managing implementation", 12.5),
    "6": ("Ensuring solution and operations excellence", 12.5),
}

CASE_STUDIES = {
    "altostrat_media": "Altostrat Media",
    "cymbal_retail": "Cymbal Retail",
    "ehr_healthcare": "EHR Healthcare",
    "knightmotives_automotive": "KnightMotives Automotive",
}

# Question file -> (name shown to the user, study guides that cover it, best match first).
# Paths are relative to kb/. A question file that is missing here still works: see topic_name().
TOPICS: dict[str, tuple[str, tuple[str, ...]]] = {
    "ai_ml": ("AI and machine learning", ("topics/ai_ml.md",)),
    "business_cost": ("Cost and business processes", ("topics/cost_business.md",)),
    "case_studies": ("Case studies", ("case_studies/README.md",)),
    "compute": ("Compute", ("topics/compute.md",)),
    "data_analytics": ("Data processing and analytics", ("topics/data_analytics.md",)),
    "databases": ("Databases", ("topics/databases.md",)),
    "followup_1": ("Mixed review 1", ()),
    "followup_2": ("Mixed review 2", ()),
    "hybrid_connectivity": ("Hybrid connectivity", ("topics/hybrid_connectivity.md",)),
    "implementation": ("CI/CD and implementation", ("topics/devops_implementation.md",)),
    "migration": ("Migration", ("topics/migration.md",)),
    "networking": ("Networking", ("topics/networking.md",)),
    "operations": ("Operations and reliability", ("topics/reliability_dr_observability.md",)),
    "ops_excellence": ("Operational excellence", ("topics/well_architected_framework.md",
                                                  "topics/reliability_dr_observability.md")),
    "process_implementation": ("Delivery processes", ("topics/devops_implementation.md",)),
    "security": ("Security and identity", ("topics/iam_resource_hierarchy.md", "topics/data_security.md",
                                           "topics/compliance_secops.md")),
    "storage": ("Storage", ("topics/storage.md",)),
    "tradeoffs": ("Trade-offs", ("topics/well_architected_framework.md",)),
}


def topic_name(stem: str) -> str:
    return TOPICS[stem][0] if stem in TOPICS else stem.replace("_", " ").capitalize()


def topic_guides(stem: str) -> list[str]:
    """Study guides for a question file. A new file with a guide of the same name is linked without a TOPICS entry."""
    pages = TOPICS[stem][1] if stem in TOPICS else (f"topics/{stem}.md",)
    return [p for p in pages if (KB / p).is_file()]


_PDF = "https://services.google.com/fh/files/misc/"
EXAM_GUIDE_URL = _PDF + "professional_cloud_architect_exam_guide_english.pdf"
CASE_STUDY_URLS = {slug: f"{_PDF}v6.1_pca_{slug}_case_study_english.pdf" for slug in CASE_STUDIES}


# --------------------------------------------------------------------------- KB pages
@dataclass
class Page:
    path: str          # relative to kb/, e.g. "topics/networking.md"
    title: str
    group: str         # the labels in list_pages()


def _title_of(p: Path) -> str:
    if p.suffix == ".md":
        for line in p.read_text(encoding="utf-8").splitlines():
            if line.startswith("# "):
                return line[2:].strip()
    name = p.stem.replace("case_", "").replace("_", " ")
    return name.title()


def list_pages() -> list[Page]:
    groups = [("topics", "Topics"), ("case_studies", "Case studies"), ("official", "Official (your local copies)")]
    pages: list[Page] = []
    for folder, label in groups:
        d = KB / folder
        if not d.exists():
            continue
        for p in sorted(d.iterdir()):
            if p.suffix in (".md", ".txt"):
                pages.append(Page(f"{folder}/{p.name}", _title_of(p), label))
    return pages


def guide_title(rel: str) -> str:
    """Short title for links: the page heading up to its first colon or bracket."""
    return re.split(r"[:(]", _title_of(KB / rel))[0].strip()


def safe_kb_path(rel: str) -> Path | None:
    p = (KB / rel).resolve()
    if KB.resolve() not in p.parents or not p.is_file() or p.suffix not in (".md", ".txt"):
        return None
    return p


_LIST_ITEM = re.compile(r"[-*+] |1\. ")


def separate_lists(text: str) -> str:
    """Put a blank line before a list that directly follows text or a table. The converter needs it;
    without it the items run together in one paragraph."""
    out: list[str] = []
    in_code = in_list = False
    for line in text.split("\n"):
        if line.lstrip().startswith("```"):
            in_code = not in_code
        elif not in_code:
            if not line.strip():
                in_list = False
            elif _LIST_ITEM.match(line):
                if out and out[-1].strip() and not in_list:
                    out.append("")
                in_list = True
        out.append(line)
    return "\n".join(out)


def render_page(rel: str) -> tuple[str, str] | None:
    p = safe_kb_path(rel)
    if p is None:
        return None
    text = p.read_text(encoding="utf-8")
    if p.suffix == ".txt":
        from markupsafe import escape
        return _title_of(p), f"<h1>{escape(_title_of(p))}</h1><pre class='verbatim'>{escape(text)}</pre>"
    md = markdown.Markdown(extensions=["tables", "fenced_code", "toc", "sane_lists"])
    return _title_of(p), md.convert(separate_lists(text))


def split_sections(html: str) -> tuple[str, list[dict]]:
    """A rendered guide as its opening part and one entry per <h2>, so each section can fold."""
    intro, *rest = re.split(r'<h2(?: id="([^"]*)")?>(.*?)</h2>', html, flags=re.S)
    return intro, [{"id": rest[i] or "", "title": rest[i + 1], "body": rest[i + 2]} for i in range(0, len(rest), 3)]


def case_study_text(slug: str) -> str:
    """Your own local copy of the case text, if you made one. The repo ships only links to Google's PDFs."""
    p = KB / "official" / f"case_{slug}.txt"
    return p.read_text(encoding="utf-8") if p.exists() else ""


# --------------------------------------------------------------------------- syllabus
@dataclass
class SyllabusItem:
    key: str
    text: str


@dataclass
class Subsection:
    num: str
    title: str
    items: list[SyllabusItem] = field(default_factory=list)


def load_syllabus() -> dict[str, list[Subsection]]:
    """Reads kb/syllabus.json (the exam guide's outline in our own words) into {section: [subsections]}.
    Item keys are "<subsection>#<position>" and are stored in study.db, so keep the order of items."""
    out: dict[str, list[Subsection]] = {s: [] for s in SECTIONS}
    for s in json.loads((KB / "syllabus.json").read_text(encoding="utf-8")):
        items = [SyllabusItem(f"{s['num']}#{i}", text) for i, text in enumerate(s["items"])]
        out[s["num"].split(".")[0]].append(Subsection(s["num"], s["title"], items))
    return out


# --------------------------------------------------------------------------- network path builder
ROUND_GROUPS = ["Common mistakes", "Rules and routes", "VPC design", "Load balancing", "Private access and DNS",
                "Hybrid and multicloud", "Network security", "Find the fault"]


def load_rounds() -> list[dict]:
    rounds = json.loads((ROOT / "path_builder" / "rounds.json").read_text(encoding="utf-8"))
    for r in rounds:
        r.pop("refs", None), r.pop("kind", None)   # notes for whoever edits the rounds, not used by the page
    return sorted(rounds, key=lambda r: ROUND_GROUPS.index(r["group"]))


# --------------------------------------------------------------------------- questions
REQUIRED = {"id", "section", "type", "question", "options", "answer", "explanation"}


def load_questions() -> tuple[dict[str, dict], list[str]]:
    bank: dict[str, dict] = {}
    problems: list[str] = []
    if not QUESTIONS.exists():
        return bank, problems
    for f in sorted(QUESTIONS.glob("*.json")):
        try:
            items = json.loads(f.read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            problems.append(f"{f.name}: invalid JSON ({e})")
            continue
        for i, q in enumerate(items):
            missing = REQUIRED - q.keys()
            if missing:
                problems.append(f"{f.name}[{i}]: missing {sorted(missing)}")
                continue
            ans = q["answer"]
            if not ans or any(not isinstance(a, int) or a >= len(q["options"]) or a < 0 for a in ans):
                problems.append(f"{f.name} {q['id']}: bad answer indices")
                continue
            if q["id"] in bank:
                problems.append(f"{f.name} {q['id']}: duplicate id")
                continue
            q = dict(q)
            q["section"] = str(q["section"])
            q["main_section"] = q["section"].split(".")[0]
            q.setdefault("case_study", None)
            q.setdefault("topic", f.stem)
            q.setdefault("difficulty", 2)
            q.setdefault("sources", [])
            q["file"] = f.stem
            bank[q["id"]] = q
    return bank, problems
