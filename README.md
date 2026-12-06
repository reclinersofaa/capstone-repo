# AI Phishing Simulation with a Simulated Student Cohort

PES University Capstone · Project ID `PW26_SVM_01`
Adithya Kallaje · B. Thanav Reddy · Dattatreya K A · Krishna Venkatesh — guide: Dr. Sapna V M

An agent-based simulation of **how a reader's cognitive state — fatigue, self-efficacy, vigilance — changes whether they fall for a phishing email**, and whether AI-crafted phishing evades detection better than real, human-authored phishing. Live phishing tests on people are unethical without consent, so we simulate readers working through a labelled corpus. Since December 2026 the simulated readers are **32 B.Tech Computer Science students (4 years × 8)**, matching the human Turing-test cohort the simulation will be compared with; the earlier 30-employee corporate roster is archived for comparison. Parameters and sources: [`docs/STUDENT_COHORT.md`](docs/STUDENT_COHORT.md).

---

## The headline result (v3.1 run)

**1,595 emails · 10 segregated sources · 32 simulated students · 255,200 decisions · 10 cue rules**
Cues extracted locally by `gemma4:12b` (Ollama), one model across the whole corpus, using the
v3 rules (`src/cue_rules_v3.py`). v3 = fictional suspicious phishing links (11 techniques),
attachment **metadata** where an email says it carries a file, and a new `suspicious_attachment`
cue. v3.1 (Nov 2026) removed presentation artefacts and re-ran everything: a link sentence an
earlier step had appended to 391 emails now sits where the email asks for the click (61
reply-only scams, mostly 419, have no link), 43 doubled bodies were collapsed, synthetic links
use ordinary .com/.net/.org/.co domains (none resolved when checked), and two AI emails' real
brands (DHL, DocuSign) became fictional. Full output: [`results/v3_comparison.md`](results/v3_comparison.md).

| Source | avg detectable cues | click rate | 95% CI (email bootstrap) | |
|---|---:|---:|---:|---|
| ceas08 (real phishing) | 2.10 | 95.5% | 92.1–98.6 | top in 99.8% of resamples |
| **hybrid_vtriad** (AI, V-Triad-guided) | **2.73** | **87.0%** | 81.6–92.3 | ← second of seven, behind ceas08 |
| phishbowl (real phishing) | 2.63 | 82.8% | 75.6–89.7 | CI overlaps V-Triad's |
| nazario (real phishing) | 3.51 | 54.7% | 46.7–62.8 | |
| multi_llm (modern AI, 3 models) | 3.77 | 43.2% | 36.5–50.3 | |
| nigerian_fraud (real 419) | 4.54 | 32.5% | 23.6–41.6 | |
| plain_llm (naive AI) | 4.65 | 25.7% | 18.7–33.6 | most cues, fewest clicks |

Student cohort (9 formula traits per agent), 8am–4pm. The ranking is identical to the archived 30-employee run (V-Triad 87.6%, `results/v3_comparison_corporate.md`). **By year of study:** Year 1 62.2%, Year 2 61.5%, Year 3 60.3%, Year 4 58.6% phishing click rate. Perceived-vulnerability weight λ = 0.30 / 0.50 / 0.70 moves each year by under one point. On the 30-email Student & Placement slice (`results/student_eval_summary.md`): 64.4% phishing click rate, 0% false positives, Year 1 67.2% → Year 4 62.0%. On the 110-email Turing-test set the quiz now serves (100 sanitized student V-Triad phishing + 10 genuine campus emails, `results/turing_eval_summary.md`): 99.2% phishing click rate in every year, 0% false positives. That is a ceiling: about one cue per email against a four-cue bar, so the human answers carry the information there (`docs/STUDENT_COHORT.md` §9).

- **Spearman(cues, click rate) = −0.96** across the seven phishing sources (phishbowl has slightly fewer cues than hybrid_vtriad but a lower click rate).
- **hybrid_vtriad ranks 2nd of seven**, behind ceas08 and ahead of phishbowl (their confidence intervals overlap), in the main run and in all 7 robustness configurations (3 seeds, drift K 1/3, λ_PV 0.5/0.9). The top five places match v3.0; `nigerian_fraud` and `plain_llm` swapped 6th and 7th because 39 reply-only 419 emails lost the link that had only been appended. Against v2: `multi_llm` 6→5, `nigerian_fraud` 5→6. CEAS-08 also contains spam-like mail (pharmacy and designer-goods adverts labelled phishing), so "strongest real phishing" needs that caveat. A September 2026 review found a labelling-validity defect in an earlier version of this corpus (documented in `notebooks/07_vtriad_validity_fix.ipynb`); all numbers here are post-fix. Cross-extractor check: see "Cross-extractor sensitivity" below (Claude Sonnet 5.5 on the full v3.1 corpus, Dec 2026); the older `llama-4-scout-17b` replication was pre-fix and is superseded.
- **How the result arises (state this first):** every student's threshold starts at 3.25, so a report needs four noticed cues (none passes 4.0 by 4pm, so years differ only in how often they miss a cue). Emails with 0–3 cues are clicked 100% of the time, with 4 cues 24.0%, with 5 cues 3.6%. A source's click rate is therefore close to its share of emails with fewer than four cues (CEAS-08 94.6%, V-Triad 84.2%). No benign email has more than 3 cues, so the 0.0% false-positive rate is guaranteed by construction.
- **Benign false-positive rate: 0.0%.** 13.7% of benign emails carry at least one cue (at most 3), but none reaches the reporting threshold.
- **Within-day fatigue effect: +2.4 points** (same simulated student, 4pm vs 8am, 59.8% → 62.1%, positive for 31/32). Every student shares the same starting threshold, which is why it is modest. With drift K=3 it rises to +21 points on the robustness subsample. The reporting bar moves in whole cues: at K=2 no student passes a threshold of 4 by 4pm (highest 3.999). (Archived corporate run: +3.4 points, 30/30.)
- **Known construction caveat:** only phishing emails carry synthetic links (benign links are the corpora's own), so `suspicious_link` fires on 57–100% of phishing per source (sources with reply-only scams lowest) and 2–13% of benign emails. It separates the classes by construction and does not rank sources; the ranking comes from the other cues. Attachments are content-driven: 77 phishing and 22 benign emails reference one.

### Cross-extractor sensitivity: Gemma 4 vs Claude Sonnet 5.5

The same 1,595 emails, v3.1 rules, 32 students and seed, with only the cue extractor changed: local
`gemma4:12b` (the headline above) vs Claude Sonnet 5.5 through the Message Batches API
(`scripts/run_claude_corpus.py`, cache `data/cue_cache_claude/claude-sonnet-5-5/`, total API cost $1.48
under a hard $3 cap, every batch logged in `results/claude_batch_ledger.jsonl`). Full output:
[`results/claude_corpus_comparison.md`](results/claude_corpus_comparison.md).

| Source | cues Gemma | cues Claude | click Gemma (rank) | click Claude (rank) | 95% CI Claude | P(1st) Gemma | P(1st) Claude |
|---|---:|---:|---:|---:|---:|---:|---:|
| **hybrid_vtriad** (AI, V-Triad) | 2.73 | 3.21 | 87.0% (2) | **69.3% (1)** | 61.9–76.6 | 0.5% | **97.2%** |
| ceas08 (real) | 2.10 | 3.38 | 95.5% (1) | 58.8% (2) | 51.3–66.0 | 99.5% | 2.8% |
| phishbowl (real) | 2.62 | 4.23 | 82.8% (3) | 38.0% (3) | 28.9–47.4 | 0% | 0% |
| multi_llm (AI) | 3.77 | 4.45 | 43.2% (5) | 24.2% (4) | 18.8–30.3 | 0% | 0% |
| nazario (real) | 3.51 | 4.72 | 54.7% (4) | 23.3% (5) | 16.8–30.2 | 0% | 0% |
| plain_llm (AI) | 4.65 | 5.03 | 25.7% (7) | 16.3% (6) | 10.4–22.4 | 0% | 0% |
| nigerian_fraud (real) | 4.54 | 5.83 | 32.5% (6) | 7.3% (7) | 3.0–12.6 | 0% | 0% |
| benign (3 sources, reported) | 0.09–0.20 | 0.03–0.10 | 0.0% | 0.0% | | | |

**Takeaway:** V-Triad ranks 1st under Claude Sonnet 5.5 (69.3% click rate, 97.2% bootstrap top-1
probability) and 2nd behind CEAS-08 under local Gemma 4 (87.0%), outperforming every other AI and
real-world baseline across both extractors with 0% false positives.

Claude finds more cues in every phishing source, most in the real ones (CEAS-08 +1.28, Phish Bowl +1.61,
Nazario +1.21, V-Triad +0.48), so absolute click rates fall and CEAS-08 drops below V-Triad. Under Gemma,
Phish Bowl's interval overlaps V-Triad's (above); under Claude, V-Triad's and CEAS-08's overlap, although
V-Triad is first in 97.2% of resamples. Neither extractor is ground truth: which one reads real phishing
more accurately has not yet been checked against hand labels. By year under Claude: Year 1 36.9% →
Year 4 32.7%.

<details><summary>Previous v2 run (example.com placeholder links, 9 cues), kept for comparison</summary>

| Source | avg cues | click rate |
|---|---:|---:|
| ceas08 | 2.21 | 94.5% |
| hybrid_vtriad | 2.45 | 86.1% |
| phishbowl | 3.10 | 73.2% |
| nazario | 3.57 | 53.3% |
| nigerian_fraud | 4.66 | 30.3% |
| multi_llm | 4.49 | 27.7% |
| plain_llm | 4.87 | 18.5% |

Spearman −0.96 · benign FPR 0.0% · workday +3.6 points (30/30 agents). `data/simulation_results_v2.csv`, `data/cue_cache_v2/gemma4-12b/`. The paper draft (`paper/main.tex`) reports an older, Sept-17 run and is deliberately left on those values.
</details>

![Fewer detectable cues means more clicks. V-Triad (AI, persuasion-guided) ranks second of seven, behind the strongest real phishing.](results/v3_cues_vs_click.png)

**Interpretation:** persuasion-guided AI phishing carries relatively few detectable red flags for its length — and it lands second of seven by click rate under Gemma, behind the strongest real phishing (ceas08), and first under Claude Sonnet 5.5 (see the cross-extractor table above). Under Gemma it does not reach parity with the best real phishing on this corpus. Sophistication is inversely related to detectability; V-Triad's win is closing that gap with skilled human attackers, not surpassing all real phishing outright.

![Dataset composition: 1,595 emails across 10 sources, kept segregated.](results/v2_dataset_composition.png)

> **Reproducing:** cue counts are only comparable within one extractor AND one rule set, so the
> cache is scoped per model and per rule version (`data/cue_cache_v3/<model>/` for v3, keyed on
> subject+sender+body+URLs+attachments+prompt version; `data/cue_cache_v2/<model>/` for v2).
> Never mix caches in one corpus.

The v3 tests are run by **`scripts/run_v3.py`** (same tests as notebook 06, plus an email-level bootstrap). **[`notebooks/06_agent_simulation_v2.ipynb`](notebooks/06_agent_simulation_v2.ipynb)** is the full v2 analysis and still reads the v2 files.

---

## Quick start

```bash
python -m venv .venv && .venv\Scripts\activate        # Windows
pip install -r requirements.txt

jupyter notebook notebooks/06_agent_simulation_v2.ipynb
```

> **Install from `requirements.txt`, not an ad-hoc `pip install` list.** `huggingface_hub`
> and `pyarrow` gate the `enron_clean` benign source, which fails *silently* — without both,
> the corpus builds as 1,395 instead of 1,595 and every number shifts, with nothing looking
> broken. Verify before trusting results:
> ```bash
> python -c "import pandas, numpy, matplotlib, seaborn, dotenv, huggingface_hub, pyarrow"
> ```

`06` runs top-to-bottom with **no API key and no local model** — cue extractions are cached in `data/cue_cache_v2/`. Safe to run live in front of an audience.

To rebuild and re-test the **v3** corpus (local GPU, ~30 min the first time, instant once cached):

```bash
.venv/Scripts/python.exe scripts/rewrite_links_v3.py          # v2 corpus -> master_emails_v3.csv (deterministic)
.venv/Scripts/python.exe scripts/validate_dataset.py --dns    # schema, leftovers, label isolation, safety (DNS optional)
.venv/Scripts/python.exe scripts/run_v3.py                    # extract (v3 rules) -> simulate -> compare
.venv/Scripts/python.exe scripts/validate_dataset.py --results  # cache coverage, dynamic label test, 150/email
```

To rebuild the v2 corpus / re-simulate v2:

```bash
python run_demo.py                 # build corpus → extract locally (cache-first) → simulate → report
python run_demo.py --extractor groq  # hosted extraction instead (needs GROQ_API_KEY; rate-limited)
python run_demo.py --generate 120  # also generate 120 more of each synthetic class (needs GROQ_API_KEY)
python run_demo.py --charts        # also write presentation charts
```

Extraction defaults to **local Ollama** (`gemma4:12b`) — no key needed, and it is the
reproducible path used for the published numbers. `.env` keys are only for the optional
hosted path: `GROQ_API_KEY` (generation, and `--extractor groq`), `KAGGLE_USERNAME` /
`KAGGLE_KEY` (corpus download).

---

## Two generations of the model

Both live in the repo side by side — **v1 is untouched and still runs.**

| | **v1** (`05_agent_simulation.ipynb`) | **v2** (`06_agent_simulation_v2.ipynb`) |
|---|---|---|
| Model | `src/agent.py` | `src/agent_v2.py` |
| Emails | 250, 4 sources | **1,595, 10 segregated sources** |
| Fatigue | KSS circadian + static ED | **dynamic ED, circadian dropped, noisy-OR** |
| Job performance | 2 stacked regressions | **weighted geometric mean** |
| FPL | fatigue × (1−JP) | + **Perceived Vulnerability** |
| Threshold | fixed 2–6 | **partly dynamic** (base + F_dynamic drift) |
| Simulated employees | independent traits | **copula-correlated** |
| Workday curve | **flat / slightly falling** | **rises (+3.6%)** |
| Decisions | 37,500 | **239,250** (corporate) · **255,200** (student cohort, current) |

**The simulated population (four year groups).** The 32 simulated students are fixed, not sampled: eight per year of a B.Tech CS degree, each year with a baseline in `src/scenarios.py` (`YEAR_GROUPS`) and eight fixed offsets around it. Each `StudentAgent` carries only the nine traits that enter a formula: year of study, course load, sleep hours and quality, academic self-efficacy, study engagement, perceived vulnerability, starting threshold and cue limit. Self-efficacy is scaled from a 4-year panel (Luo, Gao & Liu, 2022); the perceived-vulnerability gradient and the extra first-year miss penalty on link/sender/attachment cues follow Broadhurst et al. (2020) and Diaz et al. (2020); course load and engagement are modelling choices. The day is 8am–4pm (PES timetable start; identical span to the corporate model). The quiz asks participants their year of study and runs blind (answers revealed only at the end), and `scripts/calibrate_student_priors.py` fits the starting threshold to their answers with a 50/50 held-out check. Full specification, theory (signal detection, dual-process) and sources: [`docs/STUDENT_COHORT.md`](docs/STUDENT_COHORT.md). The earlier six-department, 30-employee roster is kept in `src/scenarios.py` (`DEPARTMENTS`) only to reproduce the archived corporate run.

**Why v2 exists:** in v1, click rate correlated **+0.98 with the fixed suspicion threshold** but only **−0.06 with fatigue** (and −0.05 with FPL — the wrong sign). The Åkerstedt circadian term peaks at 4:48pm, making simulated employees *more* alert late in the day, cancelling fatigue accumulation and flattening the workday curve. v2 rebuilds the model on a single `[0,1]` scale so fatigue is monotone and actually moves outcomes.

---

## How it works

```
raw sources → normalise + clean + dedupe → master_emails_v2.csv (segregated by `source`)
           → rewrite_links_v3.py (fictional links + attachment metadata) → master_emails_v3.csv
           → cue extraction (10 cues, v3 rules, cache-first) → data/cue_cache_v3/
           → simulated employees (copula-correlated traits) × 5 workday hours × emails
           → per-cue stochastic decision loop → clicked | reported
           → data/simulation_results_v3.csv → scripts/run_v3.py (v2: notebook 06)
```

**The v2 cognitive chain** (all quantities in `[0,1]`):

```
ED(t)        = dynamic energy depletion (workload, time-pressure, task-switching, job complexity)
F_dynamic   += dt · (ED − Recovery)              accumulates across the day
TotalFatigue = noisy-OR(F_base(sleep), F_dynamic)
JP           = (1−Fatigue)^0.5 · Motivation^0.3 · RoleClarity^0.2
FPL          = TotalFatigue · (1−JP) · (1 − λ·PerceivedVulnerability)
cue_fpl      = FPL · (1 − CueStrength[cue]) + trait modifiers
decision     : perceive cues until suspicion ≥ threshold → reported, else clicked
```

The **decision** comes from the per-cue Bernoulli loop. `P_click` (a centred sigmoid) is a reporting index only.

### The 9 phishing cues

`urgency` · `threats` · `generic_greeting` · `spelling_grammar` · `emotional_appeal` · `too_good_true` · `personal_info` · `suspicious_sender` · `suspicious_link`

Extracted once per email by an LLM and cached to disk. Each cue has a **CueStrength** (0.4–0.8) — blatant cues are hard to miss, subtle ones easy to skim past.

---

## The dataset

**1,595 emails, 10 sources, kept strictly segregated** (never blended) so cue behaviour and click rate can always be sliced per origin.

| Class | Count | Sources |
|---|---:|---|
| Benign | **797** | SpamAssassin ham (447) · Enron pre-cleaned (200) · TREC-07 (150) |
| Real phishing | **418** | CEAS-08 (130) · Nazario (110) · Nigerian/419 (90) · Cornell Phishbowl (88) |
| Synthetic phishing | **380** | multi_llm (150, 3 models) · hybrid_vtriad (120, V-Triad-guided) · plain_llm (110, naive) |

Every source's **origin, licence, retrieval date, cleaning steps and the models that processed it** are auto-documented in **[`DATA_PROVENANCE.md`](DATA_PROVENANCE.md)** — regenerated from the actual data, so it cannot drift out of sync.

Sources marked ⚠️ have inherited/unclear licences: **verify before publishing, and cite the original corpora, not the Kaggle mirrors.** We ship **loader code + DOIs, not re-hosted corpora** — `src/dataset_v2.py` reconstructs the dataset from the original sources.

> **Data-quality note:** the Cornell Phishbowl records wrap each real phish in Cornell IT's *warning* boilerplate ("This phish typically originates from… Do not reply…"). v1 fed that anti-phishing language straight into cue extraction; `dataset_v2.clean_phishbowl()` strips it.

---

## Repo structure

```
notebooks/
  02_pattern_testing.ipynb        cue regex development
  03_audit_synthetic_vs_real.ipynb  dataset quality audit
  04/05_agent_simulation.ipynb    v1 simulation (untouched)
  06_agent_simulation_v2.ipynb    v2 — THE analysis: dataset, model, results, robustness
src/
  agent.py            v1 cognitive model
  agent_v2.py         v2 model + copula simulated employee generation + simulation runner
  decision_loop.py    per-cue stochastic click/report loop (shared by v1 & v2)
  simulation.py       v1 pipeline orchestration
  dataset_v2.py       corpus assembly: clean, parse, dedupe, segregate
  groq_client.py      Groq cue extraction (batched) + synthetic generation
  provenance.py       auto-generates DATA_PROVENANCE.md + composition chart
  ollama_extractor.py / cue_extractor.py / regex_extractor.py   extraction backends
run_demo.py           single entry point: build → extract → simulate → report
ARCHITECTURE.md       onboarding map of the v1 baseline
DATA_PROVENANCE.md    auto-generated dataset datasheet
SYSTEM.md             technical codebase reference
```

---

## Honest limits

- **Coefficients are modeling choices.** ED weights, JP exponents, `λ_PV`, threshold drift and the P_click centring were tuned for `[0,1]` bounds and monotonicity — **not** taken from any paper. The literature motivates *structure and signs* only.
- **The extraction model matters.** Cue counts differ measurably by model (llama-3.1-8b over-flags benign at ~1.7 cues/email vs ~0.0 for the models we use), so a corpus must be extracted by **one** model — the cue cache is scoped per model for exactly this reason. Results here use **local `gemma4:12b`**, recorded in the datasheet. An earlier cross-check on `llama-4-scout-17b` (Groq) reproduced the same ranking, but that check ran on the **pre-fix** corpus and has not been re-verified since the hybrid_vtriad validity fix — treat cross-extractor replication as pending, not confirmed, and cue *magnitudes* as never comparable across extractors regardless.
- **The Shin-Carley `−5.584` PV coefficient** comes from the Phase-1 report and must be verified against the primary paper. The organizational damage index is an *index*, not validation — it's built from its own inputs, and tracks actual clicks at only r ≈ +0.08.
- **The suspicion threshold still dominates between simulated employees** (r ≈ 0.98). It's a large individual difference; fatigue is a *within-person* effect. Both are reported honestly in `06 §12`.
- **Synthetic phishing is self-generated** (fictional entities only) — no public V-Triad corpus exists.
- The v1-vs-v2 workday chart changes **model *and* dataset**; the within-employee measure is the clean evidence.

> Demo-only material (team scenario, email preview, quiz) is described in [`DEMO_NOTES.md`](DEMO_NOTES.md).
