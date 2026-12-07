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
- Claude spend is capped: $3.00 for corpus runs, $0.50 for demo runs (`results/claude_demo_ledger.jsonl`), re-runs logged in
  `results/claude_rerun_ledger.jsonl`.
  A full `full_run.py` (both models, all emails) costs about $1.50 of Claude credit; `--per-source 2`
  about 3 cents. Total cap across all Claude ledgers is $5.00 (`TOTAL_CAP_USD` in `scripts/full_run.py`).
- `runs/` (output of `full_run.py`) is git-ignored and safe to delete.

---

## B. Recorded video: the full pipeline (about 3 minutes after editing)

**What it shows, end to end:** one command. The corpus checks pass, then Gemma (local GPU) and
Claude (batch API) each read all 1,595 emails from scratch at the same time. The 32 students run on
each model's red flags, and **it ends on the Gemma-vs-Claude results table.**

### Before recording (off camera)

1. Maximise the terminal, make the font larger, close `.env`, and turn on Do Not Disturb.
2. Warm Gemma up so the filmed run doesn't stall on loading:
   `.venv/Scripts/python.exe scripts/full_run.py --per-source 1 --gemma-only`, then `cls`.
3. Record the screen first, then record your voice over the edit.
4. Don't mention money or how long it takes, on screen or in the voiceover.

### Scene 1: Opening (about 25 s)

**Screen:** empty terminal. Type and run:

```
.venv/Scripts/python.exe scripts/full_run.py
```

**Say:** "This is our capstone, an AI phishing simulation. We can't ethically phish real students
to see who clicks, so we built 32 simulated computer-science students, eight from each year, and had
them read real phishing and AI-written phishing. What you're watching is the whole pipeline, from
scratch, in one run."

### Scene 2: Tools and data (about 20 s)

**Screen:** Stage 0 shows both models "ready"; Stage 1 lists PASS lines ending in "39/39 passed".

**Say:** "First it checks both AI models are ready. Gemma runs on my own GPU, and Claude runs on
Anthropic's servers. Then it validates the dataset: 1,595 emails from ten sources, covering real
phishing, AI phishing and genuine mail. All 39 checks pass. Every link in there is fake and doesn't
resolve, and the models never see whether an email is phishing."

### Scene 3: Both models reading (about 60 s, jump-cut)

**Screen:** two progress bars. Show the start, ✂ cut to the middle (Claude showing "batch N in
progress"), ✂ cut to both finished and the two summary lines.

**Say:** "This is the only step that uses AI. Both models read every single email and list the red
flags they see: urgency, a dodgy link, an odd sender, a suspicious attachment. They don't decide
anything; they just list what's there. Gemma is our main reader, and Claude does exactly the same job
as a second opinion, so we can check the result doesn't hinge on one model.

The counter compares every fresh answer with our published results. Most emails get exactly the
same red flags again, and where they differ it's usually one borderline flag. So the pipeline is
reproducible."

### Scene 4: Students decide (about 20 s)

**Screen:** Stage 3, both lines of "… decisions".

**Say:** "Now the students. Each one gets more tired from 8am to 4pm, and every red flag is
something they might notice or miss. Notice four and they report the email; otherwise they click.
That's over 255,000 decisions for each model."

### Scene 5: Results (about 45 s)

**Screen:** the Stage 4 table, then the green "Done" box. Point at the V-Triad row.

**Say:** "And here's the result. With Claude reading the red flags, the AI emails written with the
V-Triad persuasion approach come out first. With Gemma they're second, just behind CEAS-08, a real
phishing set. So which of those two is on top depends on the AI reader, but either way V-Triad beats
every other AI and real-world source, and way ahead of the plain AI emails at the bottom, which are
full of obvious red flags. No genuine email is ever flagged, and first-years click the most under
both models."

### Scene 6: Close (about 10 s)

**Screen:** optionally `http://localhost:8000/showcase/quiz.html`, scrolled. **Don't submit.**

**Say:** "The honest catch is that these are simulated students. So the next step is this blind
quiz with real students from every year, and their answers will calibrate the model. That's the
pipeline. Next I'll walk you through the code behind each stage."

| Scenes | After the cut |
|---|---|
| 1–2 | 0:45 |
| 3 | 1:00 |
| 4 | 0:20 |
| 5 | 0:45 |
| 6 | 0:10 |
| **Total** | **about 3:00** |

The sampled emails are real corpus emails, and some name real companies, so don't zoom in on
individual emails.

---

## C. Live file walkthrough (same order as the video's stages)

Every file, the exact lines to have open, and what to say: **[DEMO_FILE_MAP.md](DEMO_FILE_MAP.md)**.

**If they ask to see it run live:**
`.venv/Scripts/python.exe scripts/full_run.py --per-source 2` runs the same pipeline on 20 emails
(Gemma finishes in seconds; Claude's batch takes a few minutes). The recording is the backup.

**Hard questions:** `PANEL_QA.md`. **Model details:** `docs/STUDENT_COHORT.md`. **Headline and limits:** `README.md`.
