# Student cohort: specification, theory, sources

The simulated population is a fixed cohort of **32 B.Tech Computer Science students, 4 years × 8**,
matching an 8-per-year human Turing-test sample. It replaced the 30-employee, 6-department corporate
roster as the headline population in December 2026. The corporate run is kept for comparison
(`data/simulation_results_v3_corporate.csv`, `results/v3_comparison_corporate.md`).

Code: `src/agent_v2.py` (`StudentAgent`, `build_correlated_students`) and `src/scenarios.py`
(`YEAR_GROUPS`, `build_student_agents`). Cue extraction is untouched: the 1,595-email v3.1 cue cache
is reused as is.

**Tags used below.** **(R)** taken from a cited study; **(I)** interpolated between cited values;
**(M)** modelling choice; **(S)** inherited unchanged from the v2 workplace model (same formula,
renamed input). No paper supplies a full parameter set for this model: (R) values are scaled
published means, everything else is a prior.

## 1. The agent: 9 traits

Principle: a trait is in the agent only if it enters a formula. Everything else (age, gender,
health, depression, stress, burnout, satisfaction, dropout intention, procrastination, tech
savviness…) was removed, because it changed no outcome or duplicated year of study.

| # | Trait | Range | Enters | Replaces (v2) |
|---|---|---|---|---|
| 1 | `academic_year` | 1–4 | technical-cue miss penalty | age + education level |
| 2 | `course_load` | 1–5 | energy depletion (and task switching, computed inline) | job complexity |
| 3 | `sleep_quality` | 1–5 | sleep baseline fatigue | unchanged |
| 4 | `total_sleep_time` | 5.0–8.5 h | sleep baseline fatigue | range was 5.5–8.5 |
| 5 | `academic_self_efficacy` | 1–5 | academic performance | intrinsic motivation |
| 6 | `study_engagement` | 1–5 | academic performance | role clarity |
| 7 | `perceived_vulnerability` | 0–1 | flawed perception level | unchanged |
| 8 | `base_suspicion_threshold` | 1.0–5.5 | dynamic threshold | unchanged |
| 9 | `max_cues_processed` | 7–12 | decision loop | unchanged |

## 2. Formulas

Day: **8am–4pm**, hours 8, 10, 12, 14, 16; `p = (hour − 8)/8`. Same span and ramps as the corporate
model, so the two are directly comparable (the PES timetable starts at 8am).

| Quantity | Formula | Tag |
|---|---|---|
| Academic load, deadline pressure | AL = 0.30 + 0.55p, DP = 0.20 + 0.70p | (S) |
| Task switching | TS = 0.25 + 0.40·CL, CL = (course_load − 1)/4 (v2 derivation without the job_type term) | (S) |
| Energy depletion | ED = 0.30·AL + 0.25·DP + 0.15·TS + 0.10·CL + 0.20·AL·DP, in [0,1] | (S) |
| Within-day fatigue | 2-hour ticks from 8am: F_dyn += 0.22·(ED − min(0.15·(1−AL)·(1−F_dyn), ED)) | (S) |
| Sleep fatigue | F_base = 0.40·clamp((8 − sleep_h)/4) + 0.20·(1 − (sleep_q − 1)/4) | (S); 8 h reference (R) Hirshkowitz et al. 2015 |
| Total fatigue | Fat = F_base + F_dyn − F_base·F_dyn (noisy-OR) | (S) |
| Academic performance | AP = (1−Fat)^0.50 · (0.1 + 0.9·ASE)^0.30 · (0.1 + 0.9·SE)^0.20 | (S) exponents; constructs (R) Richardson 2012, Salanova 2010 |
| Flawed perception | FPL = Fat · (1 − AP) · (1 − 0.70·PV) | (S) |
| Per-cue miss probability | miss = FPL·(1 − strength[cue]) **+ 0.12·(1 − (year − 1)/3)** on link/sender/attachment cues, clamped to [0.02, 0.90] | penalty (M); its direction (R) Broadhurst 2020, Diaz 2020 |
| Threshold | T = clamp(base + 2.0·F_dyn, 2, 7) | (S) |
| Decision | shuffle cues; each is noticed if a random draw > miss; **report** once noticed ≥ T, else **click** | (S) |

The year penalty replaces v2's two penalties (age 0.12, education 0.10) with one: in a 17–22-year-old
single-branch cohort, age and education are both proxies for year of study, which is what the cited
studies measured. Its size equals the larger v2 penalty. The desk-worker exposure bonus is removed
(every CS student would get it, so it would only shift the floor).

## 3. Theoretical framing

- **Signal detection.** Canfield, Fischhoff & Davis (2016) measure phishing judgement as detection
  sensitivity (d′) plus a response criterion (c), how much evidence a person needs before calling
  an email phishing. The model's threshold *T* plays the role of c: `base_suspicion_threshold` is the
  individual criterion and `2.0·F_dyn` lets fatigue shift it during the day.
- **Dual process.** People mostly handle email with fast heuristic processing (System 1) rather than
  slow deliberate checking (System 2) (Kahneman, 2011); in phishing, peripheral (heuristic)
  processing of cues such as urgency drives victimisation (Vishwanath et al., 2011). In the model,
  each cue's miss probability is the chance it is skimmed rather than inspected; fatigue raises it
  across the day; `max_cues_processed` bounds how much is inspected at all.
- **Sleep and phishing.** A 2026 PNAS field study at UC Irvine (doi:10.1073/pnas.2622467123) sent the
  same simulated phishing email to about 11,000 employees on the Monday before or after the spring
  daylight-saving change; clicks rose from 15.56% to 17.76% (about 13% relatively, by the paper's own
  analysis) with no change in opening. It supports the direction of the sleep → fatigue → click
  chain. Caveats: employees, not students, and the clock change also shifts light exposure, so the
  authors could not isolate sleep loss. (Check the author line before citing; listings we saw did
  not give it consistently.)

## 4. Year profiles

| Trait | Year 1 | Year 2 | Year 3 | Year 4 | Tag and source |
|---|---:|---:|---:|---:|---|
| course_load | 3.0 | 3.8 | 4.0 | 3.2 | (M) foundation year → core theory years 2–3 → lighter final year |
| sleep_quality | 3.2 | 3.0 | 2.7 | 3.0 | (M)/(I) worse in the heaviest years |
| total_sleep_time (h) | 7.0 | 6.8 | 6.5 | 6.8 | (M)/(I) below the 7–9 h recommendation for 18–25-year-olds (Hirshkowitz et al., 2015) |
| academic_self_efficacy | 3.8 | 3.6 | 3.5 | 3.6 | **(R)** Luo, Gao & Liu (2022): panel of 2,473 students, means 18.14 (year 1), 17.27 (year 3), 17.49 (year 4) out of 24 → 3.78, 3.60, 3.64 on a 1–5 scale. Year 2 interpolated (no published mean); year 3 set 0.1 lower as a modelling choice |
| study_engagement | 3.2 | 3.2 | 3.2 | 3.2 | (M) held constant: no defensible year-wise gradient, so none is imposed |
| perceived_vulnerability | 0.30 | 0.38 | 0.47 | 0.55 | (M) direction from Broadhurst et al. (2020) and Diaz et al. (2020); magnitudes are priors |
| year-of-study miss penalty | +0.12 | +0.08 | +0.04 | 0 | (M) value; direction (R) Broadhurst 2020, Diaz 2020 |
| threshold_frac (start threshold) | 0.50 (3.25) | 0.50 | 0.50 | 0.50 | (S); to be fitted to human data |
| max_cues | 9 | 9 | 9 | 9 | (S) |

Within a year the 8 students sit at fixed offsets −0.4, −0.2, −0.1, 0, +0.1, +0.2, +0.3, +0.4 (× range/4)
on course load, sleep hours and quality, self-efficacy and engagement. Perceived vulnerability and the
threshold are fixed per year so they can be fitted.

### Sources and what each supports

| Source | Supports |
|---|---|
| Broadhurst, R., Skinner, K., Sifniotis, N., Matamoros-Macias, B. & Ipsen, Y. (2020). *Phishing risks in a university student community.* Trends & Issues in Crime and Criminal Justice No. 587, Australian Institute of Criminology (also *Int. J. Cybersecurity Intelligence & Cybercrime* 2(1), 2019). | 138 students over months of simulated phishing: first-year students were deceived by significantly more scams than later-year students. |
| Diaz, A., Sherman, A. T. & Joshi, A. (2020). Phishing in an academic community: A study of user susceptibility and behavior. *Cryptologia*, 44(1), 53–67. | 1,350 students: lower susceptibility with academic-year progression, cyber training and time on the computer. Same paper: more self-reported phishing knowledge went with **more** susceptibility, so awareness is not guaranteed to mean caution. |
| Luo, Y., Gao, W. & Liu, X. (2022). Longitudinal relationship between self-esteem and academic self-efficacy among college students in China. *Frontiers in Psychology*, 13, 877343. | Year-wise academic self-efficacy means (above). |
| Richardson, M., Abraham, C. & Bond, R. (2012). *Psychological Bulletin*, 138(2), 353–387. | Self-efficacy is the strongest non-cognitive correlate of GPA (the construct in the performance formula). |
| Salanova, M., Schaufeli, W. B., Martínez, I. & Bresó, E. (2010). *Anxiety, Stress & Coping*, 23(1), 53–70. | Study engagement mediates obstacles/facilitators → performance; burnout did not predict performance (one reason burnout is not in the agent). |
| Sievertsen, H. H., Gino, F. & Piovesan, M. (2016). *PNAS*, 113(10), 2621–2624. | Students' test performance falls for every hour later in the day (direction of the within-day effect). |
| Hirshkowitz, M. et al. (2015). *Sleep Health*, 1(1), 40–43. | 7–9 h sleep recommended for 18–25-year-olds (8 h reference). |
| Canfield, C. I., Fischhoff, B. & Davis, A. (2016). Quantifying phishing susceptibility for detection and behavior decisions. *Human Factors*, 58(8), 1158–1172. | Signal-detection framing of phishing judgement (threshold ↔ criterion c). |
| Kahneman, D. (2011). *Thinking, Fast and Slow.* Farrar, Straus and Giroux. | System 1 / System 2. |
| Vishwanath, A., Herath, T., Chen, R., Wang, J. & Rao, H. R. (2011). Why do people get phished? *Decision Support Systems*, 51(3), 576–586. | Heuristic (peripheral) processing of email cues drives phishing victimisation. |
| UC Irvine sleep-loss field study, *PNAS* (2026), doi:10.1073/pnas.2622467123. | Direction of the sleep → phishing-click link (see section 3 caveats). |

## 5. Random student population (copula)

`build_correlated_students(n)` draws random students for sensitivity work: the 6 continuous traits from
a Gaussian copula, year uniform 1–4, threshold uniform 1.0–5.5, cue limit 7–12. Correlations (unlisted
pairs 0; matrix verified positive definite, smallest eigenvalue 0.43):

| Pair | r | Tag |
|---|---:|---|
| sleep quality – sleep hours | 0.50 | (S) |
| sleep quality – self-efficacy | 0.20 | (M) |
| sleep quality – engagement | 0.15 | (M) |
| self-efficacy – engagement | 0.40 | (M), resources cluster (Salanova et al., 2010) |
| self-efficacy – course load | 0.15 | (S) |
| perceived vulnerability – self-efficacy | 0.25 | (M) |
| course load – sleep quality | −0.20 | (M) |
| course load – sleep hours | −0.15 | (M) |

The 17-trait corporate copula is left unchanged so earlier v2 runs still reproduce.

## 6. Results

Full corpus (1,595 emails × 32 students × 5 hours = 255,200 decisions; `results/v3_comparison.md`):

- Source ranking unchanged from the corporate run: CEAS-08 95.5%, **V-Triad 87.0% (2nd of 7)**, Phish
  Bowl 82.8%, Nazario 54.7%, multi_llm 43.2%, Nigerian 32.5%, naive AI 25.7%. Spearman −0.96, benign
  false-positive rate 0.0%, CEAS-08 first in 99.8% of bootstrap resamples, V-Triad second in all 8
  robustness configurations.
- By year: **Year 1 62.2%, Year 2 61.5%, Year 3 60.3%, Year 4 58.6%**.
- 8am → 4pm: 59.8% → 62.1% (+2.4 points; positive for 31 of 32).

**Sensitivity to the perceived-vulnerability weight λ** (40-email-per-source subsample). Student
studies of protection motivation report perceived susceptibility as a weak or non-significant
predictor, so λ was swept:

| λ | Year 1 | Year 2 | Year 3 | Year 4 | V-Triad rank |
|---|---:|---:|---:|---:|---:|
| 0.30 | 62.7% | 61.6% | 60.9% | 59.2% | 2 |
| 0.50 | 62.5% | 61.4% | 60.5% | 59.0% | 2 |
| 0.70 (main) | 62.3% | 61.2% | 60.1% | 58.6% | 2 |

λ moves each year by under one point. The year gradient comes mainly from the year-of-study penalty.

Student & Placement slice (30 emails; `results/student_eval_summary.md`): phishing click rate 64.4%,
0% false positives; Year 1 67.2% → Year 4 62.0%.

**Why year differences are small.** Every student starts at threshold 3.25 (four noticed cues to
report) and none passes 4.0 by 4pm (highest 3.999), so years differ only in how often they miss a cue.
That is a knife-edge: a calibrated threshold slightly higher would make some students need five cues
by afternoon and widen the gaps.

## 7. Calibration to the human Turing test

`scripts/calibrate_student_priors.py` reads the quiz log (participants give their year of study),
splits participants 50/50 within each year, fits on the training half and reports error on the
held-out half against the current priors. A fit is adopted only if it beats the prior on held-out data.

Since Dec 2026 it defaults to the Turing-test set the quiz serves (§9) and simulates only the emails
participants answered; `--set/--cache` point it at the older slice. Each logged answer carries
`academic_year` (1-4, derived server-side from the year dropdown), so the log feeds in directly:
`--responses data/human_quiz/responses.jsonl`.

Self-test on synthetic responses from known values (8 per year):

- **Threshold is identifiable:** true 0.40 → fitted 0.425 on both sets; held-out RMSE 0.075 vs 0.125
  for the prior on the quiz set (0.130 vs 0.194 on the older slice).
- **Per-year perceived vulnerability is not** at this sample size: true 0.2 / 0.4 / 0.6 / 0.8 came back as 1.0 / 0.95 / 1.0 / 0.95 (`--selftest --fit-pv`). It only scales a small
  miss probability. The default therefore fits the threshold only; `--fit-pv` is available with a warning.

The quiz runs **blind**: no verdict or model cues are shown until all answers are in, so earlier
reveals cannot coach later answers.

## 8. Student & Placement evaluation slice

`data/processed/student_eval_set.csv` (`scripts/build_student_eval_set.py`): 20 corpus emails (14
conflict-free showcase phishing + 6 genuine) and 10 new campus emails (6 phishing: placement fee, LMS
re-login, scholarship bank verification, internship offer with a macro file, Wi-Fi password, hostel
fee; 4 genuine: LMS notice, placement schedule, library reminder, exam timetable). The institution
and all domains are fictional and were checked not to resolve; the one real domain is `gmail.com`,
used deliberately as a free-mail sender in the scholarship scam. Cues for the new emails use the same
v3.1 prompt and model, cached separately in `data/cue_cache_student/` so the benchmark cache is never
written. Until Dec 2026 the quiz showed these 30 emails; it now serves the Turing-test set (§9).

## 9. Turing-test set (student V-Triad phishing)

`data/processed/turing_eval_set.csv` (`scripts/build_turing_set.py`) holds 110 emails:

- **100 phishing** (ids 9101-9200) from the team's student-scenario V-Triad set
  (`data/raw/student_vtriad_phishing.csv`, turing-test branch). The raw file impersonated a real
  university and real recruiters, so it is not committed here. The build swaps in the fictional
  Halvorix Institute of Technology, invented staff, course codes and companies, and look-alikes of the
  genuine domain `halvorixtech.ac.in`. It also moves inline `Attachment:` lines into the attachments
  column. It fails if any original identity survives or any sender or link host resolves.
- **10 genuine** Halvorix campus and placement emails (9007-9016), written in the same layout as the
  phishing items with bare sender addresses, so the dated style of the 2001-02 corpus genuine emails
  cannot give answers away.

Cues come from the same v3.1 prompt and model and are cached in `data/cue_cache_turing/`.
`scripts/run_turing_eval.py` runs the 32 students (17,600 decisions, `results/turing_eval_summary.md`):

| | result |
|---|---|
| phishing click rate | 99.2% (Y1 99.3, Y2 99.4, Y3 99.2, Y4 99.1) |
| genuine emails reported | 0.0% (all 10 have 0 cues) |
| cues per phishing email | 1.02 mean; 29 with none, 1 with 4+ (main-corpus V-Triad: 2.73) |

**This is a ceiling result.** The emails are deliberately subtle, and the student model needs four noticed
cues to report. Look-alike sender domains are rarely flagged (14/100), because the extractor is never
told which domain is genuine. Human participants at a fictional institution are in the same position:
they lose the "that is not our domain" cue real students would have. The simulation therefore cannot
separate the years on this set. The human answers are the informative half, and calibration (§7) will
lower the threshold if participants catch these emails.

The quiz (`scripts/build_quiz_items.py`) shows 30 of these emails in blind mode: 20 phishing
picked across tactic (10 tribal, 6 danger, 4 visceral) and pretext (placement, coursework, fees and
exams, peer messages, IT; 6 with an attachment) plus the 10 genuine.

## 10. Balanced 4-source student benchmark

`scripts/run_student_trials.py` runs the 32 students on 332 student-targeted emails
(`data/processed/student_trials_set.csv`, 53,120 decisions, `results/student_trials_summary.md`):

- **Student V-Triad** (100): the Turing-set phishing above.
- **Student plain LLM** (100, ids 9201-9300): one email per V-Triad scenario, generated by
  `scripts/build_student_matched_sets.py` with the corporate plain_llm prompt verbatim
  (`groq_client._PLAIN_PROMPT`, `qwen/qwen3.8-27b`); only the theme slot changes. Links are rewritten to
  fictional Halvorix-styled URLs with the v3 link techniques, as the corporate set's were.
- **Student Phish Bowl** (62): student-targeted Phish Bowl emails, verbatim from the v3 corpus.
- **Genuine Halvorix** (70): the 10 Turing-set genuine emails plus 60 generated campus notices (ids
  9301-9360) from `halvorixtech.ac.in` offices. They were NOT filtered on extracted cues, since they exist
  to measure the false-positive rate.

Every new email passes the identity patterns, the real-brand denylist and a DNS non-resolution check.
Raw model output is kept in `data/raw/student_*_groq.jsonl`, so the build re-runs without API calls.

| source | cues (gemma4:12b) | click / FP rate (gemma) | cues (Claude Sonnet 5.5) | click / FP rate (Claude) |
|---|---:|---:|---:|---:|
| Student V-Triad | 1.02 | 99.2% | 1.27 | 100.0% |
| Student plain LLM | 5.50 | 4.4% | 6.17 | 0.6% |
| Student Phish Bowl | 2.92 | 79.7% | 4.47 | 28.8% |
| Genuine Halvorix (reported) | 0.03 | 0.0% | 0.06 | 0.0% |

The Claude column (`scripts/run_student_trials_claude.py`, `src/claude_extractor.py`, cache
`data/cue_cache_student_trials/claude-sonnet-5-5/`) is a robustness check: same prompt, parser and
students, only the extractor changes. The ranking is the same under both. A far stronger reader still
finds about one cue per V-Triad email, so that ceiling is a property of the cue vocabulary, not of
gemma. But gemma under-reads real phishing (Phish Bowl spelling/grammar 4 vs 38 cues), which inflates
Phish Bowl's simulated click rate. No genuine email reaches the 4-cue threshold under either extractor
(0 of 70; per-email false-positive rate below 4.3% at 95%, rule of three).

## 11. Cross-extractor sensitivity on the full corpus (Gemma 4 vs Claude Sonnet 5.5)

The 1,595-email v3.1 corpus was re-extracted with Claude Sonnet 5.5 through the Message Batches API
(`scripts/run_claude_corpus.py`; thinking off, structured JSON, cached rule block; $1.48 under a hard $3
cap) and the 32 students re-scored with the same seed. Full table: `results/claude_corpus_comparison.md`
and README "Cross-extractor sensitivity".

| source | click Gemma (rank) | click Claude (rank) | P(1st) Claude |
|---|---:|---:|---:|
| hybrid_vtriad | 87.0% (2) | 69.3% (1) | 97.2% |
| ceas08 | 95.5% (1) | 58.8% (2) | 2.8% |
| phishbowl | 82.8% (3) | 38.0% (3) | 0% |
| multi_llm | 43.2% (5) | 24.2% (4) | 0% |
| nazario | 54.7% (4) | 23.3% (5) | 0% |
| plain_llm | 25.7% (7) | 16.3% (6) | 0% |
| nigerian_fraud | 32.5% (6) | 7.3% (7) | 0% |
| benign reported | 0.0% | 0.0% | |

V-Triad ranks 1st under Claude Sonnet 5.5 (69.3% click rate, 97.2% bootstrap top-1 probability) and 2nd
behind CEAS-08 under local Gemma 4 (87.0%), outperforming every other AI and real-world baseline across
both extractors with 0% false positives. By year under Claude: Year 1 36.9%, Year 2 35.9%, Year 3 34.6%,
Year 4 32.7% (Gemma: 62.2% → 58.6%). The two Claude configurations agree: on the 62 Phish Bowl emails
both saw, thinking on (§10) gave 4.47 cues per email and the batch run 4.53 (Jaccard 0.89). Neither
extractor has yet been checked against hand-labelled cues.
