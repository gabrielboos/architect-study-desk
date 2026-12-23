# Knowledge base conventions (read before writing anything)

Goal: help people prepare for the Google Cloud **Professional Cloud Architect** exam (standard exam, guide v6.1,
case studies v6.1).

Source of truth: Google's own PDFs. Link to them; don't copy their text into the repo.
- Exam guide: https://services.google.com/fh/files/misc/professional_cloud_architect_exam_guide_english.pdf
- Altostrat Media case study: https://services.google.com/fh/files/misc/v6.1_pca_altostrat_media_case_study_english.pdf
- Cymbal Retail case study: https://services.google.com/fh/files/misc/v6.1_pca_cymbal_retail_case_study_english.pdf
- EHR Healthcare case study: https://services.google.com/fh/files/misc/v6.1_pca_ehr_healthcare_case_study_english.pdf
- KnightMotives Automotive case study: https://services.google.com/fh/files/misc/v6.1_pca_knightmotives_automotive_case_study_english.pdf
- `kb/syllabus.json` is the guide's outline in our own words. Keep the order of items: saved ratings use their position.

Exam facts (verified from cloud.google.com/learn/certification/cloud-architect on 2026-11-09):
2 hours, 50–60 multiple choice / multiple select questions, 2 case studies per exam = 20–30% of questions,
$200, English/Japanese, valid 2 years. Section weights: S1 ~25%, S2 ~17.5%, S3 ~17.5%, S4 ~15%, S5 ~12.5%, S6 ~12.5%.

## Accuracy rules (non-negotiable)
- Every factual claim must come from a source you actually opened (cloud.google.com docs preferred). No guessing.
- Product names change often (e.g. Vertex AI -> "Gemini Enterprise Agent Platform" in guide v6.1; Cloud Functions ->
  "Cloud Run functions"; BeyondCorp Enterprise -> "Chrome Enterprise Premium"). Use the CURRENT name and mention the
  old name in parentheses, because older practice material uses old names.
- If something is ambiguous or you cannot verify it, write it under a `## Open questions` heading instead of asserting it.
- Never copy questions from ExamTopics or other "dump" sites, or from paid practice tests. Write original questions.
- Never write a question from something you remember from the real exam. Google's exam terms make that content confidential.

## Topic notes: `kb/topics/<slug>.md`
Markdown. Structure:
1. `# Title` and a one-line "Exam sections:" listing the guide sub-sections covered (e.g. 1.3, 2.1).
2. **Decision guides first**: "When the question says X → choose Y" tables and decision trees. This is what the exam tests.
3. Key facts / limits / numbers that commonly decide answers (SLAs, max sizes, latency, regional vs global, etc.).
4. "Common traps" — distractors that look right and why they are wrong.
5. `## Sources` — list of URLs used.
Keep it dense; prefer tables and bullets over prose.

## Questions: `questions/<slug>.json`
A JSON array. Each item:
```json
{
  "id": "net-001",
  "section": "2.1",
  "topic": "networking",
  "case_study": null,
  "type": "single",
  "difficulty": 2,
  "question": "Scenario text in exam style (business context + constraints) ...",
  "options": ["...", "...", "...", "..."],
  "answer": [1],
  "explanation": "Why the correct option is best AND why each other option is wrong, tied to the constraint in the scenario.",
  "sources": ["https://cloud.google.com/..."]
}
```
- `id`: `<slug-prefix>-NNN`, unique.
- `section`: exam guide sub-section like "1.3" (string).
- `case_study`: null or one of "altostrat_media", "cymbal_retail", "ehr_healthcare", "knightmotives_automotive".
- `type`: "single" (exactly one answer) or "multi" (question text must say "Choose two." / "Choose three.").
- `answer`: zero-based indices into `options`.
- `difficulty`: 1 easy, 2 exam-typical, 3 hard.
- Exam style: 4 options (5 for multi), all plausible, the best answer decided by a stated constraint (cost, least
  operational overhead, compliance, latency, existing skills, "Google-recommended practice").
- Validate your file parses: `python3 -c "import json;json.load(open('questions/<slug>.json'))"`.
