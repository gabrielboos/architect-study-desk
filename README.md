# Architect Study Desk

A local study dashboard for the Google Cloud **Professional Cloud Architect** exam (exam guide v6.1).

This is an independent project. It is not affiliated with, sponsored by or endorsed by Google. Google Cloud and
Professional Cloud Architect are trademarks of Google LLC, used here only to say what the material is about.

![The Today page: one suggested next step, then a short list of what to do after it](docs/today.png)

<details>
<summary>More screenshots</summary>

**Taking an exam**

![An exam question with its options, the clock, and buttons to flag, pause and open the case study](docs/exam.png)

**Progress**

![The Progress page: first-try accuracy for each exam section](docs/progress.png)

**Path builder**

![A path builder round: choose the block for each step of a network path](docs/path-builder.png)

</details>

The results in these screenshots are made up.

## Run

```bash
uv run flask --app app run      # then open http://127.0.0.1:5000
```

The first run creates `data/study.db` (SQLite). It holds all your progress and is ignored by git, so back it up yourself.
The app has no login. Run it on your own machine only.

## What's inside

| Path | What |
|---|---|
| `questions/*.json` | Practice questions written for this project (schema in `kb/CONTRIBUTING.md`) |
| `kb/topics/*.md` | Decision-guide notes per domain, with sources and "Open questions" (anything not verified) |
| `kb/case_studies/*.md` | Requirement-to-solution analysis for each case study |
| `kb/syllabus.json` | The exam guide's outline in our own words |
| `kb/courses.json` | Learning path activities and a recommended order (copied into the database on first run) |
| `path_builder/rounds.json` | The rounds of the network path builder |
| `tests/` | Checks for the pages, ratings, exams and list rendering |
| `app.py`, `content.py`, `templates/`, `static/` | Flask app |

## Pages
- **Today**: one suggested next step (an unfinished exam, your weakest topic, what you missed), what to do after it, and
  how ready you are per exam section.
- **Learn**
  - **Study guides**: folding sections, your own confidence rating, your notes, and one-click drills.
  - **Syllabus**: every outline item, each rated weak/shaky/good/solid (choose a rating again to clear it), plus your practice accuracy per sub-section.
  - **Courses**: status, progress and rank for each learning-path activity, and a time budget from your hours per week.
- **Practise**
  - **Start a session**: mocks shaped like the real exam (2 case studies ≈ 25%, section weights, 2 h timer, flag for review,
    keyboard A–F and ←/→), plus drills by case study, section or topic, missed questions and unseen questions.
    A timed exam's clock keeps running when you leave the page, and you are warned first. To stop it instead, turn on
    "Pause an exam's clock when I leave its page" in Settings or on the exam page (off by default).
  - **Question bank**: browse with answers, filtered by topic or missed/unseen.
  - **Path builder**: build network paths, sort scenarios, order steps and find the fault. Progress stays in your browser.
- **Progress**: accuracy with ranges per exam section, weakest topics, mock and external scores, and past sessions.
  - **External tests**: a log of scores from other practice tests. Topics only, never question text.

## Tests

```bash
uv run python -m unittest discover tests
```

They use a throwaway database (`STUDY_DB`), never `data/study.db`.

## Official exam guide and case studies

Google's text is not included. The app links to Google's PDFs, listed in `kb/CONTRIBUTING.md`. To see a case study next
to its questions, save its text on your machine as `kb/official/case_<name>.txt`, where `<name>` is `altostrat_media`,
`cymbal_retail`, `ehr_healthcare` or `knightmotives_automotive`. Git ignores that folder.

## Where the questions come from

The questions were written from public documentation, and each one links its sources. They are not real exam questions
and are not copied from practice tests or "dump" sites. Please don't contribute anything you remember from the real
exam: Google's exam terms make that content confidential.

## Licence

Code: [MIT](LICENSE). Notes and questions (`kb/`, `questions/`, `path_builder/rounds.json`):
[CC BY 4.0](LICENSE-CONTENT.md).

## Credits

Notes and questions draw on the [Google Cloud documentation](https://docs.cloud.google.com/), which is licensed under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), with code samples under
[Apache 2.0](https://www.apache.org/licenses/LICENSE-2.0). The material has been summarised, reworded and combined with
other sources; each note and question lists the pages it used. Errors are ours, not Google's.
