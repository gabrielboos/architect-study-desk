# Start here: exam facts and how to study

Exam sections: all

## Exam facts (official certification page, checked 2026-11-09; re-checked 2026-12-02, no change)
| Item | Value |
|---|---|
| Length | 2 hours |
| Questions | 50–60, multiple choice + multiple select |
| Case studies | 2 per exam, 20–30% of questions, shown on a split screen |
| Case study pool | Altostrat Media, Cymbal Retail, EHR Healthcare, KnightMotives Automotive (v6.1) |
| Fee | $200 (plus tax) |
| Languages | English, Japanese |
| Delivery | Online-proctored or test center (Pearson VUE ... search "Google Cloud") |
| Validity | 2 years (a shorter GenAI-focused renewal exam exists for renewals) |
| Prerequisites | None (3+ yrs industry, 1+ yr on Google Cloud recommended) |

Google does not publish the passing score.

## Section weights (exam guide v6.1)
| # | Section | Weight |
|---|---|---|
| 1 | Designing and planning a cloud solution architecture | ~25% |
| 2 | Managing and provisioning a cloud solution infrastructure (incl. **2.4/2.5 Agent Platform & AI APIs**, new) | ~17.5% |
| 3 | Designing for security and compliance (incl. **securing AI**: Model Armor) | ~17.5% |
| 4 | Analyzing and optimizing technical and business processes | ~15% |
| 5 | Managing implementation | ~12.5% |
| 6 | Ensuring solution and operations excellence | ~12.5% |

What's new in v6.1 compared with older prep material:
- GenAI and agents throughout. Vertex AI was renamed **Gemini Enterprise Agent Platform** (see the ai_ml note's name map).
- **Gemini Cloud Assist** (1.2, 5.1).
- Four new case studies. Older case studies (Mountkirk, TerramEarth, Helicopter Racing League) are **not** in the v6.1 pool,
  so skip practice questions built on them.
- Many product renames (Cloud Functions → Cloud Run functions, BeyondCorp Enterprise → Chrome Enterprise Premium,
  Dataproc → Managed Service for Apache Spark, Composer → Managed Airflow...). Older material uses the old names,
  so learn both.

## How to answer architect questions
1. Read the **last sentence first**. What is actually being asked: cheapest, least ops, most secure, fastest to migrate?
2. Underline the constraints: compliance, latency, existing skills, budget, timeline, "managed", "minimal changes".
3. Eliminate options that break a constraint. Of the rest, choose **managed over self-managed** and
   **Google-recommended practice** over what merely works.
4. Case studies: on the split screen, check the requirement list before choosing. The case's constraints beat general
   best practice.
5. Multi-select: the stem tells you how many to choose. Judge each option on its own.

## Suggested routine with this dashboard
1. **First:** enter your exam date and weekly hours in Settings (the time budget stays hidden until you do), take the **official sample questions** once and log the score on the **External** tab. That is your first honest calibration.
2. **Courses** tab: the foundation courses if you're new to Google Cloud, then the 5-course core plan (about 16 h: both networking courses, AI Hypercomputer, and selected
   modules of Design Principles and Manage Security). Everything else is optional and targeted at weak areas.
3. After each course, read the matching **Knowledge base** notes and drill that topic. Drills never use the mock-only
   reserve, so mocks stay a fair test.
4. Read all four official case studies at least 3 times, and do every case-study drill. Case questions only say
   "refer to the X case study": the deciding facts are in the case text.
5. Take each **external** practice test (official sample, a reputable paid test) **once, timed, focused**, and log score and missed
   *topics* (your own words, never the question text). New original questions get written for those topics.
6. Timed **mocks** (60 q / 2 h, one sitting): plan **two, at most three**, spaced through the last two weeks. The
   mock-only reserve (175 questions) only fills about two fully unseen mocks; later ones reuse drill questions and
   score high. **Missed** drills between them.
7. The dashboard readiness is a first-try score on a self-written bank that is easier than the real exam. Book (or keep
   the date) when **external timed tests are consistently ≥ 80%** and mocks agree.

## Exam-day logistics checklist (online, verified 2026-11-09)
Sources: https://support.google.com/cloud-certification/answer/9907748 and https://support.google.com/cloud-certification/answer/9907852
- [ ] Delivery is Pearson **OnVUE**. Run the system test and download the OnVUE app **at least 24 h before** the exam.
- [ ] Run the system test on the exact machine and network you will use. Check any rules your employer adds.
- [ ] Legal first and last name in your certification account must **match your government-issued photo ID** (Romanized
      characters). A mismatch means you can't sit the exam and may lose the fee.
- [ ] Quiet, well-lit room; you must be able to do a **room scan**. Desk clear of everything except the computer.
- [ ] No external monitors (disconnect them), no scratch paper or pens, no extra devices, no food, drink or
      headphones. Close all applications.
- [ ] Launch window: from 10 min before to 20 min after the scheduled time; verification takes 5–15 min.
- [ ] **No breaks**; you can't leave the camera's view for the whole exam.
- Unverified (not on these pages): rescheduling deadlines and retake waiting periods. Check the help center's
  "Rescheduling or canceling a scheduled exam" article when booking.

## Official resources
- Certification page: https://cloud.google.com/learn/certification/cloud-architect
- Exam guide: https://services.google.com/fh/files/misc/professional_cloud_architect_exam_guide_english.pdf
- Official sample questions: https://docs.google.com/forms/d/e/1FAIpQLSf54f7FbtSJcXUY6-DUHfBG31jZ3pujgb8-a5io_9biJsNpqg/viewform
- Well-Architected Framework: https://cloud.google.com/architecture/framework

## A note on ExamTopics
ExamTopics is a "dump" site: it publishes questions recalled from the real exam, and using
those breaks the Google Cloud certification terms you accept when you sit the exam
(https://cloud.google.com/certification/terms). Many of its answers are also community-voted and wrong. The
official sample questions are a safer complement to this bank.
