# Demo guide: setup, recorded video, live file walkthrough

One page to open on the presentation laptop. Three parts:
**A.** get a laptop ready · **B.** the recorded pipeline video (about 3 min) · **C.** the live file walkthrough.

---

## A. Getting a laptop ready

Needs: Python 3.10, git, and (for the live models) Ollama with a GPU. Without a GPU the
simulation, results and file walkthrough still work; only fresh Gemma extraction is slow.

```
git clone https://github.com/reclinersofaa/capstone-repo
cd capstone-repo
git checkout agent-sim-final
python -m venv .venv
.venv/Scripts/python.exe -m pip install -r requirements.txt
ollama pull gemma4:12b                      # only for live extraction
```

Create `.env` in the repo root by hand (it is never committed). Keys come from the team, not from git:

```
ANTHROPIC_API_KEY=...
GROQ_API_KEY=...          # optional: hosted fallback for the live scorer
```

Check everything in one go (prints PASS/FAIL per item, makes one real model call):

```
.venv/Scripts/python.exe scripts/bootstrap.py
```

Rules that matter on any machine:

- Never edit `data/cue_cache_v3/` (the published Gemma cues) or `data/cue_cache_claude/`.
- Don't submit answers on `quiz.html` while demoing: they go into the real study log.
- Claude spend is capped: $3.00 for corpus runs, $0.50 for demo runs (`results/claude_demo_ledger.jsonl`).
  One `full_run.py --claude 40` costs about $0.08.
- `runs/` (output of `full_run.py`) is git-ignored and safe to delete.

---

## B. Recorded video: the full pipeline (about 3 minutes after editing)

**What it shows, end to end:** the corpus checks pass → Gemma (local GPU) and Claude (API) read
emails at the same time → 32 simulated students decide → **the results table, then the
full-corpus Gemma-vs-Claude table at the end.**

### Before recording (off camera)

1. Maximise the terminal and make the font larger. Close `.env`. Turn on Do Not Disturb.
2. Warm Gemma up so the filmed run doesn't stall on loading:
   `.venv/Scripts/python.exe scripts/full_run.py --per-source 1 --claude 0`, then `cls`.
3. Record the screen first, then record your voice over the edit. It sounds far more natural.

### Scene 1: Opening (about 20 s)

**Screen:** empty terminal. Type this, but don't press Enter yet:

```
.venv/Scripts/python.exe scripts/full_run.py --per-source 20 --claude 40
```

**Say:** "This is our capstone, an AI phishing simulation. We can't ethically phish real
students to see who clicks, so we built 32 simulated computer-science students, eight from each
year, and had them read real phishing and AI-written phishing. What you're about to see is the
whole pipeline, running live, start to finish."

**Do:** press Enter.

### Scene 2: Tools and data (about 20 s)

**Screen:** Stage 0 shows both models "ready"; Stage 1 lists PASS lines ending in "39/39 passed".

**Say:** "First it checks both models are up. Gemma runs on my own GPU, and Claude goes through
Anthropic's API. Then it validates the dataset: 1,595 emails from ten sources, covering real
phishing, AI phishing and genuine mail. All 39 checks pass. Every link in there is fake and
doesn't resolve, and the model never gets to see the labels. For this run we take 20 emails from
each source."

### Scene 3: Both models reading (about 40 s; the real wait is about 5 min)

**Screen:** two progress bars filling. Keep about 10 s, ✂ jump-cut, then show the end and the
summary lines.

**Say:** "This is the only step that uses AI. Each model reads every email and lists the red
flags it sees: urgency, a dodgy link, an odd sender, a suspicious attachment. It doesn't decide
anything; it just lists what's there. Both are running at the same time. The counter on the right
compares each fresh answer with our published results, and nearly all of them come out
identical, so the run is reproducible. The Claude part of this cost about eight cents."

### Scene 4: Students decide, and the results (about 40 s)

**Screen:** Stage 3 finishes almost instantly, then the Stage 4 table appears. Point at the
V-Triad row.

**Say:** "Now the students. Each one gets more tired from 8am to 4pm, and every red flag is
something they might notice or miss. Notice four and they report the email; otherwise they click.
That's 32,000 decisions in under a second.

Here's the result. AI emails written with the V-Triad persuasion approach come in second. Only
CEAS-08, a real phishing set, beats them, and they're way ahead of the plain AI emails at the
bottom, which are full of obvious red flags. Genuine emails get zero false alarms. And first-years
click the most."

(On a 20-per-source sample the order matches the full run: CEAS-08 about 96%, V-Triad about 88%,
Phish Bowl about 79%, down to plain AI at about 19%. Fresh extraction can move single numbers by a
few points.)

### Scene 5: Two readers (about 20 s)

**Screen:** the Stage 5 table, then the green "Done" box.

**Say:** "The one model-dependent step is the red-flag reader, so we also ran the same students
on Claude's reading. Claude finds more red flags in real phishing than Gemma does, but hardly more
in the V-Triad emails."

### Scene 6: Full-corpus result (about 30 s)

**Screen:** run this (it's instant):

```
cls
.venv/Scripts/python.exe scripts/demo.py results
```

**Say:** "And here's all 1,595 emails under both readers. With Gemma, V-Triad is second. With
Claude it's first, top in 97% of resamples. Either way it beats every other AI and real-world
source, and it never flags a genuine email. Running the whole corpus through Claude cost us a
dollar forty-eight."

### Scene 7: Close (about 10 s)

**Screen:** optionally `http://localhost:8000/showcase/quiz.html`, scrolled. **Don't submit.**

**Say:** "The honest catch is that these are simulated students. So the next step is this blind
quiz with real students from every year, and their answers will calibrate the model. That's the
pipeline. Next I'll walk you through the code behind each stage."

| Scenes | Raw | After the cut |
|---|---|---|
| 1–2 | 0:40 | 0:40 |
| 3 | about 5:00 | 0:40 |
| 4–7 | 1:45 | 1:40 |
| **Total** | **about 7:30** | **about 3:00** |

The sampled emails are real corpus emails, and some name real companies, so don't zoom in on
individual emails.

---

## C. Live file walkthrough (same order as the video's stages)

Opening line: "That was the pipeline running. Here's the code behind each stage."

| Stage | File | Point at | One line to say |
|---|---|---|---|
| Run it all | `scripts/full_run.py` | the stage headings | "This is the script you just watched." |
| 1. Data | `data/processed/master_emails_v3.csv` | `source`, `actual_class`, `attachments` columns | "One row per email, ten sources, never mixed." |
| 1. Data | `src/synthetic_iocs.py` | `URL_TECHNIQUES` | "Eleven real-world link tricks, on invented domains that don't resolve." |
| 1. Data | `scripts/validate_dataset.py` | label-isolation checks | "The model and the students never see the label." |
| 2. Red flags | `src/cue_rules_v3.py` | `PROMPT_V3` (line 26) | "Ten red flags, each with rules for when *not* to flag it." |
| 2. Red flags | `src/cue_rules_v3.py` | `cache_key_v3` | "Change the email or the rules and the old answer can't be reused." |
| 2. Red flags | `src/claude_extractor.py` | `MAX_BUDGET_USD = 3.00`, ledger | "Batched, cached, hard-capped: $1.48 for everything." |
| 3. Students | `src/scenarios.py` | `YEAR_GROUPS` | "Four years, eight students each; load, sleep, self-efficacy." |
| 3. Students | `src/agent_v2.py` | `StudentAgent` (line 696) | "Fatigue builds through the day; tired students miss more flags; first-years miss more technical ones." |
| 3. Students | `src/decision_loop.py` | lines 42–56 | "Notice four flags and report, otherwise click. That's the whole decision." |
| 4. Results | `results/claude_corpus_comparison.md` | the table | "Gemma vs Claude on every source." |
| 4. Results | `results/claude_batch_ledger.jsonl` | one line | "Exact tokens and dollars for every batch." |
| Next | `server/app.py` | `/api/quiz/response` | "Quiz answers are checked server-side and tagged by year." |
| Next | `scripts/calibrate_student_priors.py` | `fit` (line 109) | "Fits each year's threshold on half the students, tests it on the other half." |

**If they ask to see it run live:**
`.venv/Scripts/python.exe scripts/full_run.py --per-source 3 --claude 10` takes about 1 minute and
costs about 3 cents. The recording is the backup.

**Hard questions:** `PANEL_QA.md`. **Model details:** `docs/STUDENT_COHORT.md`. **Headline and limits:** `README.md`.
