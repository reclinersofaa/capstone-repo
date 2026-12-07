# Demo file map: every file to open, the exact lines, what to say

Use this for the live walkthrough after the video. It goes in the same order as the pipeline
(data → red flags → students → results → what's next). In VS Code, open each file with **Ctrl+P**
and jump to a line with **Ctrl+G**. Line numbers are from commit `800ae6a` on `agent-sim-final`.

Opening line: *"That was the pipeline running. Here's the code behind each stage."*

---

## 0. The one command

| File | Lines | What it is |
|---|---|---|
| `scripts/full_run.py` | **82** Stage 0, **101** Stage 1, **128** Stage 2, **205** Stage 3, **220** Stage 4 | The script you ran in the video. Each `stage(...)` call is one heading you saw on screen. |
| `scripts/full_run.py` | **138** `gem.call_v3(...)` and **171–175** the two threads | Gemma and Claude read the emails at the same time, in two threads. |
| `scripts/full_run.py` | **61** `same_as_published` | Compares each fresh answer with the published cues: the "identical" counter. |

**Say:** "This one script runs everything you just saw, stage by stage."

---

## 1. Data: the 1,595 emails

| File | Lines | What it is |
|---|---|---|
| `data/processed/master_emails_v3.csv` | **1** (header) | One row per email. Columns: `subject, sender, body, extracted_urls, source, actual_class, attachments, link_technique, attachment_technique`. |
| `data/processed/master_emails_v4.csv` | **rows 2–10** (ids 9901–9909) | v3 plus the 9 fictional placement emails from the live scorer on top. The rows below them are the v3 corpus unchanged. The research numbers all come from v3; v4 is for showing the live-scorer emails in the same format. |
| `src/synthetic_iocs.py` | **32** `FICTIONAL_BRANDS`, **38** `REAL_BRAND_DENYLIST` | Every company in a link is invented, and real brands are blocked. |
| `src/synthetic_iocs.py` | **57** `URL_TECHNIQUES`, **62** `ATTACHMENT_TECHNIQUES` | The real-world link tricks (look-alike domains, shorteners, IP links…) and attachment tricks (double extension, macros, archives). |
| `scripts/validate_dataset.py` | **101–107** | Segregation: each source has exactly one label, and labels never change. |
| `scripts/validate_dataset.py` | **234–251** | Label isolation: the model and the students never see whether an email is phishing. |

**Say:** "Ten sources, real phishing, AI phishing and genuine mail, kept separate. Every link is fake
and doesn't resolve, and the label never reaches the model or the students. That's what the 39
checks in Stage 1 prove."

---

## 2. Red flags: the only step that uses AI

| File | Lines | What it is |
|---|---|---|
| `src/cue_rules_v3.py` | **26** `PROMPT_V3` | The prompt both models get. |
| `src/cue_rules_v3.py` | **34–101** | The ten red flags, numbered 1–10: urgency (34), threats (39), generic greeting (44), spelling (49), emotional appeal (53), too good to be true (57), asks for personal info (61), suspicious sender (66), suspicious link (79), suspicious attachment (101). Each has rules for when *not* to flag. |
| `src/cue_rules_v3.py` | **185** `cache_key_v3` | The answer is stored under a hash of the email *and* the rules. Change either one and the old answer can't be reused. |
| `src/ollama_extractor.py` | **295** `OllamaExtractorV3`, **343** `call_v3` | Gemma 4 (12B), running locally on the GPU through Ollama. |
| `src/ollama_extractor.py` | **244** `num_predict` and **266** | The bug we caught: a cut-off answer used to turn into "no red flags". Now the output budget fits the whole answer, and cut-off output is recovered rather than dropped. |
| `src/claude_extractor.py` | **104–116** | Claude Sonnet 5.5 as the second opinion: batched, the rule block cached, a hard budget, every request logged. |
| `src/claude_extractor.py` | **133** `_schema` | Claude has to answer in a fixed JSON format, a list of the ten flag names and nothing else. |

**Say:** "The AI only lists the red flags it sees. It never decides phish or not. Gemma is the main
reader. Claude does exactly the same job as a second opinion, so the result doesn't hinge on one model."

---

## 3. Students: who clicks

| File | Lines | What it is |
|---|---|---|
| `src/scenarios.py` | **126–143** `YEAR_GROUPS` | Four years, eight students each, with course load, sleep, self-efficacy and perceived vulnerability per year. |
| `src/scenarios.py` | **150**, threshold at **167** | Builds the 32 students. Everyone starts with the same report threshold (3.25, so 4 noticed flags). |
| `src/agent_v2.py` | **696** `class StudentAgent` | One simulated student. |
| `src/agent_v2.py` | **740** `compute_total_fatigue` | Fatigue builds from 8am to 4pm, driven by course load and sleep. |
| `src/agent_v2.py` | **755–757** | How likely a student is to miss a flag: tired × low performance, reduced by perceived vulnerability. |
| `src/agent_v2.py` | **690–692** and **760–766** | The year effect: first-years miss technical flags (link, sender, attachment) more. The penalty shrinks to zero by fourth year. |
| `src/agent_v2.py` | **792** | The threshold creeps up as the day wears on, so tired students need more flags before they report. |
| `src/decision_loop.py` | **42–56** | The whole decision. For each red flag, roll whether the student notices it. Enough noticed → **report**, otherwise → **click**. |
| `src/agent_v2.py` | **580** `run_simulation_v2` | Runs every email × 32 students × 5 times of day, about 255,000 decisions. |

**Say:** "Each student gets more tired through the day, and every red flag is something they might
notice or miss. Notice four and they report, otherwise they click. Fewer visible red flags means more clicks."

---

## 4. Results

| File | Lines | What it is |
|---|---|---|
| `scripts/run_claude_corpus.py` | **34** `per_email_clicks`, **38** `ranking` | Click rate per source, plus how often each source comes first over 2,000 resamples of the emails. |
| `results/claude_corpus_comparison.md` | **7–15** | The Gemma vs Claude table. V-Triad is 2nd under Gemma (87.0%) and 1st under Claude (69.3%). |
| `results/claude_corpus_comparison.md` | the "Genuine sources" table just below | No genuine email is reported under either model (0% false positives). |
| `notebooks/06_agent_simulation_v2.ipynb` | top to bottom | The full analysis, run from the cached red flags with no model needed. |
| `showcase/index.html` | open in the browser | The results page with the charts. |

**Say:** "Persuasion-written AI phishing is near the top under both models: second under Gemma, first
under Claude, and well ahead of the plain AI emails. Which of the top two wins depends on the reader,
so we report it as a top-two result, not a clear win."

---

## 5. The live scorer and the website

| File | Lines | What it is |
|---|---|---|
| `server/app.py` | **70** `/api/score`, **106** `/api/pipeline/run`, **116** `/api/quiz/response` | The FastAPI server: score one email, run the two-model pipeline on a small sample, record quiz answers. |
| `server/scorer.py` | **87** `extract_cues` | Live extraction. Tries local Gemma first, then falls back to a hosted model. |
| `server/scorer.py` | **125** `score_email` | Runs one email's red flags through the same 32 students. |
| `showcase/live.html` | open in the browser | Fictional placement emails (Excel shortlists, drive details) with the click-through rate through the day. |

---

## 6. What's next: real students

| File | Lines | What it is |
|---|---|---|
| `showcase/quiz.html` | open in the browser (**don't submit**) | The blind quiz for real students from every year. |
| `server/app.py` | **116** | Answers are checked on the server and tagged by year. |
| `scripts/calibrate_student_priors.py` | **109** `fit` | Fits each year's threshold on half the real students, then tests it on the other half. |

**Say:** "These are simulated students, so the next step is calibrating them against real ones with
this quiz."

---

**If they ask to see it run live:** `.venv/Scripts/python.exe scripts/full_run.py --per-source 2`
(20 emails; Gemma takes seconds, Claude's batch a few minutes).
**Hard questions:** `PANEL_QA.md`. **Student model details:** `docs/STUDENT_COHORT.md`.
