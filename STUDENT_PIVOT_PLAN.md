# Pivoting the Agent Simulation: Workplace → B.Tech CS Students

> Every parameter is either **(R)** directly from a cited study, **(M)** a modelling
> choice with a stated mathematical bound, or **(S)** structurally inherited from the
> v2 workplace model (same formula, renamed input). No invented numbers without a tag.
> **No code is changed here — this is the specification.**

---

## 1. Why CS × 4 Academic Years

We cannot validate on real employees. We test on B.Tech CS students we have access to.

**Why a single branch:** Multiple branches would need cross-department recruitment
and separate calibration data for each. A single branch eliminates between-group
confounds we cannot control.

**Why CS specifically:** CS students have the highest daily screen-time, email
usage, and digital-platform exposure among engineering branches — the highest
ecological validity for a phishing simulation.

**Why 4 years as the grouping variable:** Year of study is a validated
differentiator for phishing susceptibility:

| Study | Finding |
|-------|---------|
| Broadhurst et al. (2020). "Phishing and Cybercrime Risks in a University Student Community." AIC Tech Report 587 (n=138, ANU). | First-year students fell for significantly more scams than later-year students. |
| Diaz et al. (2018). "Phishing in an Academic Community." arXiv:1811.06078 (n=1,350, UMBC). | Academic-year progression correlated with lowered phishing susceptibility. |

Year of study also predicts self-efficacy trajectory (Chinese longitudinal study,
PMC9168769: dip in years 2–3, recovery in year 4) and stress (Maji, 2024,
*Psychology in the Schools*: academic stress and amotivation in Indian engineering
undergraduates, n=295).

### Scenario structure

```
4 years × 8 students per year = 32 agents
```

Comparable to the current 6 departments × 5 employees = 30.

---

## 2. The Agent: 9 Traits (Down from ~20)

The principle: **keep only traits that enter an active formula.** Everything else
is removed — if it doesn't drive a simulation outcome, it has no business in the
model. No copula-only "coherence" traits: with a small trait set we can set
inter-trait correlations directly.

### 2.1 Complete Trait List

| # | Trait | Range | In Formula? | Replaces (v2) | Source |
|---|-------|-------|-------------|---------------|--------|
| 1 | `academic_year` | 1–4 (int) | Yes → `get_cue_fpl()` | `age` + `education_level` (consolidated) | **(R)** Broadhurst (2020), Diaz (2018): year predicts susceptibility |
| 2 | `course_load` | 1–5 | Yes → `compute_energy_depletion()` | `job_complexity` | **(S)** Same role in ED. SD-R: study demands ≡ job demands (Salanova et al., 2010) |
| 3 | `sleep_quality` | 1–5 | Yes → `compute_f_base()` | `sleep_quality` (unchanged) | **(R)** PSQI validated in students (Buysse, 1989). Indian eng. students: mean PSQI 7.11 (Stress & Sleep study, 2023) |
| 4 | `total_sleep_time` | 5.0–8.5 h | Yes → `compute_f_base()` | `total_sleep_time` (range adjusted) | **(R)** Indian eng. mean 7.29h SD 1.263 (IJSM, 2015). Low end 5.0h (SGT study: 36% < 7h) |
| 5 | `academic_self_efficacy` | 1–5 | Yes → `compute_academic_perf()` | `intrinsic_motivation` | **(R)** Strongest non-cognitive GPA predictor (Richardson et al., 2012, n=58,529). Year-wise trajectory: Luo et al. (2022, *Frontiers in Psychology*, n=Beijing panel): dip years 1–3, partial recovery year 4 |
| 6 | `study_engagement` | 1–5 | Yes → `compute_academic_perf()` | `role_ambiguity` (inverted) | **(R)** UWES-S (Schaufeli et al., 2002). SD-R: resources → engagement β=0.70 (Salanova et al., 2010). **No significant year-wise difference** (Univ. of Málaga longitudinal UWES-S study) → same baseline all years, tagged **(M)** |
| 7 | `perceived_vulnerability` | 0–1 | Yes → `compute_flawed_perception_level()` | `perceived_vulnerability` (unchanged) | **(R)** PMT construct. Broadhurst (2020): first-years *significantly* more susceptible → PV rises with year |
| 8 | `base_suspicion_threshold` | 1.0–5.5 | Yes → `advance_workday()` | unchanged | **(S)** Same mechanism |
| 9 | `max_cues_processed` | 7–12 | Yes → `simulate_email()` | unchanged | **(S)** Same mechanism |

### 2.2 Traits Removed (and why)

| Removed Trait | Why |
|---------------|-----|
| `age` | Collinear with `academic_year` in a 17–22 range. Year captures the same gradient. |
| `gender` | Never in any formula. Demographics-only trait with no formula role and no assumed year-wise gradient. |
| `education_level` | Replaced by `academic_year` (year IS the education progression for students). |
| `tenure` / `semesters_completed` | Redundant with `academic_year`. |
| `job_type` | All CS — no variance. |
| `subjective_health` | Not in any formula. Cannot be assumed by year. Would need per-student measurement. |
| `depression` | Same. Cannot assume depression level by academic year. |
| `illness` | Same. Random event, not year-dependent. |
| `job_satisfaction` / `academic_satisfaction` | Not in any v2 formula. Cannot be assumed by year (varies individually). |
| `role_conflict` | Not in any v2 formula. Cannot be assumed by year. |
| `leave_intention` / `dropout_intention` | Not in any v2 formula. Cannot be assumed by year. |
| `lack_motivation` / `amotivation` | Not in any v2 formula. Cannot be assumed by year (Maji 2024 found no clear year-wise gradient for amotivation specifically). |
| `tech_savviness` | Redundant with `academic_year` for CS students. Broadhurst (2020) measured *year*, not an independent tech-literacy scale. Adding it would double-count. |
| `procrastination` | Not in any formula (v2 plan correctly removed it from ED and FPL). Its indirect pathway (→ worse sleep → higher fatigue) cannot be assumed by year (Steel 2007 found no year-wise gradient). Would need measurement. |
| `task_switching` (as a separate field) | Derived from `course_load` only (all CS, no `job_type` term). Computed inline in ED, not stored. |
| `academic_stress` / `stress_avg` | Not in any formula. Cross-year evidence is **inconsistent**: Italian multicenter study (n=2,103) found first-years more stressed; Tamil Nadu medical study (n=700) found final-years more stressed; Indian nursing study (n=242) found no significant year difference. Cannot defensibly assign year-wise baselines. |
| `academic_burnout` / `burnout` | Not in any formula. Same problem: Peruvian dentistry study (n=566) found first-years had higher burnout; Spanish systematic review flagged year-of-study associations as "inconsistent"; Indian nursing study (n=266) found no significant difference across years. Within-semester accumulation IS supported (Galbraith & Merrill, 2012) but that's already captured by `f_dynamic`. |

---

## 3. The Academic Day

### 3.1 Time Points

```python
DEFAULT_HOURS = [8.0, 10.0, 12.0, 14.0, 16.0]
```

| Hour | Evidence for this choice |
|------|------------------------|
| 8:00 (start) | PES University timetable: first slot starts 8:00 AM. Matches the v2 workplace model start time exactly. |
| 10:00 | 2h in. Sievertsen et al. (2016, PNAS): ~1.8% SD performance decline by hour 2. |
| 12:00 | 4h in. Pre-lunch cognitive load accumulation. |
| 14:00 | Post-lunch. Post-prandial dip documented in Sievertsen (2016, supplementary data). |
| 16:00 (end) | 8h window complete. Williams (2018): consecutive-course fatigue becomes causal after ~5h. Matches v2 workplace model end time (8am–4pm) exactly. |

### 3.2 Demand Ramps

Structurally identical to v2 `_ramps_at()` ([agent_v2.py:333–338](src/agent_v2.py#L333-L338)):

```
p = (hour - 8.0) / 8.0        # 0 at 8am, 1 at 4pm
AL = AL_LO + (AL_HI - AL_LO) * p     # Academic Load, replaces Workload
DP = DP_LO + (DP_HI - DP_LO) * p     # Deadline Pressure, replaces Time Pressure
```

| Constant | Value | Same as v2? | Tag |
|----------|-------|-------------|-----|
| `AL_LO` / `AL_HI` | 0.30 / 0.85 | Yes (was `WORKLOAD_LO/HI`) | **(S)** No student-specific data to change. |
| `DP_LO` / `DP_HI` | 0.20 / 0.90 | Yes (was `TIMEPRES_LO/HI`) | **(S)** Same. |

---

## 4. Formulas — Full Mathematical Specification

### 4.1 Energy Depletion

**v2 original** ([agent_v2.py:186–204](src/agent_v2.py#L186-L204)):
```
ED = 0.30·W + 0.25·TP + 0.15·TS + 0.10·JC_norm + 0.20·(W·TP)
```

**Student version:**
```
ED = 0.30·AL + 0.25·DP + 0.15·TS + 0.10·CL_norm + 0.20·(AL·DP)
```

Where:
- `AL`, `DP` are dynamic ramps (§3.2)
- `CL_norm = (course_load - 1) / 4` ∈ [0, 1]
- `TS = 0.25 + 0.40 · CL_norm` ∈ [0.25, 0.65] — computed inline, not stored

**Task-switching derivation:**
```
TS = 0.25 + 0.40 · (course_load - 1) / 4
```
This is the v2 formula ([agent_v2.py:415](src/agent_v2.py#L415)) with the `job_type`
term removed (was `+ 0.10 · job_type`; all CS ≡ `job_type=1`, so it would be a
constant offset absorbed into the intercept: 0.25 + 0.10 = 0.35). We keep the
original intercept 0.25 rather than 0.35 because the constant offset does not
differentiate agents — it only shifts ED uniformly, which is equivalent to
adjusting `AL_LO`. Removing it avoids a hidden, unjustified recalibration.

| Weight | Value | Tag | Mathematical justification |
|--------|-------|-----|---------------------------|
| 0.30 (AL) | **(S)** | Inherited | Weights sum to 1.0 → ED ∈ [0,1] by construction (all inputs ∈ [0,1], weights non-negative, sum ≤ 1.0). Ordering (AL > DP > TS > CL) reflects JD-R demand hierarchy: immediate workload has the strongest resource-depletion effect (Bakker & Demerouti, 2007, Fig. 1). |
| 0.25 (DP) | **(S)** | Inherited | Same. |
| 0.15 (TS) | **(S)** | Inherited | Same. |
| 0.10 (CL_norm) | **(S)** | Inherited | Same. |
| 0.20 (AL·DP) | **(S)** | Inherited | Interaction term: JD-R predicts demands compound superadditively (Bakker & Demerouti, 2007). The product AL·DP ∈ [0,1] since both factors ∈ [0,1]. |

**Bound proof:** Since all 5 inputs ∈ [0,1] and weights sum to 1.0:
```
ED ≤ 0.30(1) + 0.25(1) + 0.15(1) + 0.10(1) + 0.20(1) = 1.0  ✓
ED ≥ 0.30(0) + 0.25(0) + 0.15(0) + 0.10(0) + 0.20(0) = 0.0  ✓
```

### 4.2 Sleep Baseline Fatigue (F_base)

**Identical to v2** ([agent_v2.py:209–221](src/agent_v2.py#L209-L221)):
```
SleepFactor   = clamp((8.0 - total_sleep_time) / (8.0 - 4.0), 0, 1)
QualityFactor = 1 - (sleep_quality - 1) / 4
F_base        = clamp(0.40 · SleepFactor + 0.20 · QualityFactor, 0, 1)
```

| Constant | Value | Tag | Source |
|----------|-------|-----|--------|
| `SLEEP_GOOD_HRS = 8.0` | **(R)** | NSF recommendation for 18–25 year olds (Hirshkowitz et al., 2015, *Sleep Health*, 1(1), 40–43). |
| `SLEEP_BAD_HRS = 4.0` | **(S)** | Inherited. Models a typical day, not exam week. |
| `FBASE_W_DURATION = 0.40` | **(S)** | Inherited modelling choice. |
| `FBASE_W_QUALITY = 0.20` | **(S)** | Inherited modelling choice. |

**Bound proof:** `SleepFactor ∈ [0,1]` by clamp. `QualityFactor ∈ [0,1]` since
`sleep_quality ∈ [1,5]`. Thus `F_base ≤ 0.40 + 0.20 = 0.60`, and the clamp
ensures `F_base ∈ [0, 1]`. Practical range: [0, 0.60].

**Change from v2:** `total_sleep_time` range widened from [5.5, 8.5] to [5.0, 8.5].
Justified by Indian engineering sleep data: SGT Gurugram study found 36% sleeping
<7h; mean PSQI = 7.11 indicates widespread poor sleep (Stress & Sleep study, 2023).
5.0h is a conservative low-end for the agent range (not the population mean).

**Direct phishing validation:** The sleep → fatigue → susceptibility pathway modelled
by F_base is now empirically confirmed for phishing specifically. Cheng et al. (2024,
UC Irvine, n≈11,000) found that losing just 1 hour of sleep (daylight saving time
transition) raised simulated phishing click rates from 15.56% to 17.76% — a 14%
relative increase. A JMIS study (Vishwanath lab, Colorado State) found that dips in
sleep quality reduced impulse control for phishing content on social media. These
validate the entire F_base → TotalFatigue → FPL → click chain, not just generic
cognitive performance decline.

### 4.3 Dynamic Fatigue Accumulation (f_dynamic)

**Identical to v2** ([agent_v2.py:340–376](src/agent_v2.py#L340-L376)):
```
For each 2-hour tick from 8am to current_hour:
    ed = ED(t)                                              # from §4.1
    recovery = 0.15 · (1 - AL(t)) · (1 - f_dynamic)
    f_dynamic += 0.22 · (ed - recovery)
    f_dynamic = clamp(f_dynamic, 0, 1)
```

| Constant | Value | Tag | Justification |
|----------|-------|-----|---------------|
| `FDYN_DT = 0.22` | **(S)** | Forward-Euler step size ≈ 2/9. Controls integration granularity, not domain-specific. |
| `RECOVERY_RATE = 0.15` | **(S)** | JD-R: recovery occurs when demands are low (Bakker & Demerouti, 2007). The `(1 - AL)` factor means recovery ≈ 0 at peak load. The `(1 - f_dynamic)` factor prevents recovery from exceeding depletion (diminishing returns). Magnitude is a modelling choice. |

**Monotonicity guarantee:** `recovery ≤ ed` is enforced by `recovery = min(recovery, ed)` in the v2 code (line 362), so `f_dynamic` is non-decreasing across the day. This is the core design property that makes the workday curve rise.

### 4.4 Total Fatigue (Noisy-OR)

**Identical to v2** ([agent_v2.py:226–238](src/agent_v2.py#L226-L238)):
```
TotalFatigue = F_base + f_dynamic - F_base · f_dynamic
```

This is the probability-union formula `P(A ∪ B) = P(A) + P(B) - P(A)P(B)` for
independent events. It guarantees:

- **Bounded:** If `F_base ∈ [0,1]` and `f_dynamic ∈ [0,1]`, then `TotalFatigue ∈ [0,1]`. Proof: `F_base + f_dynamic - F_base·f_dynamic = 1 - (1-F_base)(1-f_dynamic)`, and both `(1-F_base)` and `(1-f_dynamic)` ∈ [0,1], so their product ∈ [0,1], and `1 - product ∈ [0,1]`. ✓
- **Monotone in both inputs:** ∂/∂F_base = 1 - f_dynamic ≥ 0; ∂/∂f_dynamic = 1 - F_base ≥ 0. ✓
- **No ceiling compression:** Unlike a plain sum, it cannot exceed 1.0 without a clamp. ✓

### 4.5 Academic Performance (AP)

**Replaces `compute_job_performance()`** ([agent_v2.py:243–258](src/agent_v2.py#L243-L258)):

```
AP = (1 - Fat)^0.50 · (0.10 + 0.90 · ASE_norm)^0.30 · (0.10 + 0.90 · SE_norm)^0.20
```

Where:
- `Fat = TotalFatigue` ∈ [0, 1]
- `ASE_norm = (academic_self_efficacy - 1) / 4` ∈ [0, 1]
- `SE_norm = (study_engagement - 1) / 4` ∈ [0, 1]

| Component | Exponent | Tag | Justification |
|-----------|----------|-----|---------------|
| `(1 - Fat)` | 0.50 | **(S)** | Inherited. Fatigue is the dominant performance factor. Sievertsen et al. (2016, PNAS) confirms fatigue → performance decline in students but does not provide a relative weight. |
| `(Floor + 0.90 · ASE_norm)` | 0.30 | **(S)** | Inherited (was `intrinsic_motivation`). Richardson et al. (2012): self-efficacy was the strongest non-cognitive GPA predictor among 50 variables (meta-analysis, 241 datasets, n=58,529). Year-wise trajectory validated by Luo et al. (2022): dip years 1–3, partial recovery year 4. |
| `(Floor + 0.90 · SE_norm)` | 0.20 | **(S)** | Inherited (was `role_clarity`). Salanova et al. (2010): study engagement is the SD-R mediator between resources and performance (β=0.70). Baselines held constant across years — Univ. of Málaga longitudinal UWES-S study found no significant year-wise difference. |
| `Floor = 0.10` | **(S)** | Prevents a zero-trait agent from annihilating AP to 0 through the geometric mean. |

**Why are the exponents the same?** Richardson et al. (2012) reports bivariate
correlations, not geometric-mean exponents. Honicke & Broadbent (2016) report
"moderate" effect sizes without a ratio between self-efficacy and engagement.
No study provides values for this specific functional form. The exponents are
modelling choices constrained by:

1. **Sum to 1.0** → AP ∈ [0, 1] (geometric mean of [0,1]-bounded factors with
   exponents summing to 1 is itself in [0,1]).
2. **Ordering** (fatigue > self-efficacy > engagement) → reflects the theoretical
   hierarchy where state factors (fatigue) dominate over trait factors.
3. **Identical to v2** → preserves comparability between workplace and student simulations.

**Bound proof:** Each base factor ∈ [0.10, 1.0] (due to Floor). Exponents are
positive and sum to 1.0. The geometric mean of values in [0.10, 1.0] is itself
in [0.10, 1.0]. With `(1 - Fat)` allowed to reach 0 (full exhaustion → AP = 0),
AP ∈ [0, 1]. ✓

### 4.6 Flawed Perception Level (FPL)

**Identical structure to v2** ([agent_v2.py:279–292](src/agent_v2.py#L279-L292)):

```
FPL_base = TotalFatigue · (1 - AP) · (1 - 0.70 · PV)
```

| Factor | Role | Tag | Source |
|--------|------|-----|--------|
| `TotalFatigue` | Higher fatigue → more cue misses | **(S)** | Signal Detection Theory: fatigue raises the perceptual threshold (Smith, 2018: mental fatigue → lower performance in students). Directly validated for phishing by Cheng et al. (2024): sleep loss → higher click rates (see §4.2). |
| `(1 - AP)` | Higher performance → fewer misses | **(S)** | Cognitive resources available for deliberate inspection. |
| `(1 - 0.70 · PV)` | Higher perceived vulnerability → fewer misses (protective) | **(S)** | PMT: perceived vulnerability increases protective behaviour. λ=0.70 is a modelling choice; the SIGN (protective) is from PMT theory and confirmed by phishing intervention study (IJSRCSE, 2026). |

**Bound proof:** All three factors ∈ [0, 1]:
- `TotalFatigue ∈ [0, 1]` (§4.4)
- `(1 - AP) ∈ [0, 1]` since `AP ∈ [0, 1]` (§4.5)
- `(1 - 0.70·PV) ∈ [0.30, 1.0]` since `PV ∈ [0, 1]`

Product of [0,1] factors ∈ [0, 1]. ✓

**Sensitivity note on λ (FPL_LAMBDA_PV):** Two student PMT studies found perceived
susceptibility (the construct PV models) was **not a significant predictor** of
security behaviour:
- Indonesian university students (n=569, *J. Cybersecurity*, 2026): severity,
  self-efficacy, and cues to action were significant; perceived susceptibility was not.
- Student email security study (n=544, *Info. & Computer Security*, 2026): same
  pattern — threat severity and self-efficacy significant, susceptibility non-significant.

The protective SIGN of PV is theoretically sound (PMT) and confirmed by intervention
studies, but its MAGNITUDE in students may be weaker than in employees. The robustness
analysis should therefore test λ ∈ {0.30, 0.50, 0.70} to bound the sensitivity of
click rates to this parameter. If the human validation shows PV has little effect,
λ = 0.30 or 0.50 may be more appropriate for the student model.

### 4.7 Per-Cue FPL

**v2 original** ([agent_v2.py:294–313](src/agent_v2.py#L294-L313)):
```python
adjusted = FPL_base * (1 - CueStrength[cue])

if cue in (suspicious_link, suspicious_sender, suspicious_attachment):
    age01 = clamp((age - 22) / 38, 0, 1)
    edu01 = clamp((education_level - 1) / 4, 0, 1)
    adjusted += 0.12 * age01 + 0.10 * (1 - edu01)
elif cue in (threats, personal_info, too_good_true):
    if job_type == 1 and job_complexity > 3:
        adjusted -= 0.05
```

**Student version:**
```python
adjusted = FPL_base * (1 - CueStrength[cue])

if cue in (suspicious_link, suspicious_sender, suspicious_attachment):
    year01 = clamp((academic_year - 1) / 3, 0, 1)    # 0 for year 1, 1 for year 4
    adjusted += YEAR_PENALTY * (1 - year01)
# exposure bonus removed: all CS students have high digital exposure
```

| Change | Detail | Tag |
|--------|--------|-----|
| Two penalties → one | `age01` and `edu01` are both proxied by `academic_year` in a student population (older ≈ higher year ≈ more educated). No research supports separating them for 17–22 year old CS students. | **(R)** Broadhurst (2020): year of study was the significant predictor, not age or education independently. |
| `YEAR_PENALTY` value | **0.12** | **(M)** Modelling choice. This is the same value as the v2 `URL_AGE_PENALTY` (the larger of the two original penalties). The original max total penalty was 0.12 + 0.10 = 0.22 (oldest worker, least educated). For students, the range is narrower (year 1→4 vs. age 22→60 + education 1→5), so a single penalty at the larger value already provides the full year-1 penalty. |
| Exposure bonus removed | v2 gave a −0.05 bonus to desk workers in complex jobs. All CS students are laptop-heavy, so this would be universal (a constant shift, not differentiation). A universal bonus ≡ lowering `CUE_FPL_FLOOR`, which is already set at 0.02. | — |

**Bound check:** `adjusted` starts as `FPL_base · (1 - CueStrength)` ∈ [0, 1].
Adding `0.12 · (1 - year01)` ≤ 0.12. Final clamp to `[CUE_FPL_FLOOR, CUE_FPL_CAP]`
= [0.02, 0.90] ensures the result stays in bounds. ✓

### 4.8 Suspicion Threshold (Dynamic)

**Identical to v2** ([agent_v2.py:370–376](src/agent_v2.py#L370-L376)):
```
T(t) = clamp(base + 2.0 · f_dynamic, 2.0, 7.0)
```

| Constant | Value | Tag |
|----------|-------|-----|
| `BASE_THRESHOLD_LO/HI` = 1.0 / 5.5 | **(S)** | Per-agent variation in baseline caution. |
| `THRESHOLD_DRIFT_K` = 2.0 | **(S)** | Cognitive depletion raises the reporting bar. `f_dynamic ∈ [0, ~0.5]` by afternoon → threshold drifts by up to ~1.0 cue. |
| `THRESHOLD_MIN/MAX` = 2.0 / 7.0 | **(S)** | Safety bounds. |

All constants inherited unchanged. No student-specific data to revise any of them.

**SDT interpretation:** The suspicion threshold maps directly to the **response
criterion (c)** in Signal Detection Theory. Canfield, Fischhoff & Davis (2016,
*Human Factors*, n=297) applied SDT to phishing and found mean d' = 0.96 for
detection sensitivity, with response bias shifting based on perceived consequences —
people who thought consequences were worse adopted a more cautious criterion. In our
model, `base_suspicion_threshold` captures individual criterion variation, while
`THRESHOLD_DRIFT_K · f_dynamic` captures the fatigue-driven criterion shift (tired
agents require more evidence before flagging an email). The drift mechanism is
consistent with Canfield's finding that criterion is not fixed but modulated by
the decision-maker's state.

### 4.9 Theoretical Grounding: Dual-Process Model

The decision loop implements a dual-process model of phishing detection without
naming it as such. This section makes the mapping explicit, grounding each simulation
construct in the theoretical framework.

**Background:** Dual-process theory (Kahneman, 2011) distinguishes System 1
(fast, heuristic, error-prone) from System 2 (slow, deliberate, accurate).
Vishwanath et al. (2011, *Decision Support Systems*, n=actual phishing victims)
found that people process phishing emails primarily via System 1 (peripheral
processing), and that urgency cues short-circuit System 2, explaining ~50% of
susceptibility variance. Taylor & Raj (2024, Bournemouth University, n=122)
confirmed that cognitive load pushes people from systematic to heuristic
processing, reducing phishing detection accuracy.

| Simulation construct | Dual-process equivalent | Evidence |
|---------------------|------------------------|----------|
| `max_cues_processed` | Bounded attention — the agent cannot inspect every cue, forcing a System 1 cutoff on the remaining ones | Vishwanath et al. (2011): peripheral processing is the default for email |
| `get_cue_fpl()` | Per-cue probability of heuristic (miss-prone) processing | Taylor & Raj (2024): higher cognitive load → more heuristic processing → more misses |
| `f_dynamic` raising FPL over the day | Cognitive load accumulation shifting the System 1 / System 2 balance | Kahneman (2011): ego depletion favours System 1; Sievertsen et al. (2016): ~0.9% SD decline per hour in students |
| `suspicion_threshold` (base + drift) | SDT criterion (c) — how much evidence is "enough" to flag | Canfield et al. (2016, *Human Factors*): criterion shifts with perceived consequences and cognitive state |
| `CueStrength[cue]` weighting FPL | Strong cues trigger automatic (System 1) recognition; weak cues require deliberate (System 2) inspection | Vishwanath et al. (2011): visceral/urgency cues consume processing resources; Wang et al. (2012, *IEEE Trans. Prof. Comm.*): attention to deception indicators ↔ cognitive effort |

**Why this matters:** The simulation's decision loop was designed for computational
tractability, but it turns out to be a close operationalisation of the Vishwanath
dual-process model. This is not a post-hoc justification — the constructs align
because both are downstream of the same cognitive reality. Naming the alignment
explicitly strengthens the model's theoretical validity for a panel/viva.

---

## 5. Copula — 6 Active Traits

### 5.1 Traits in the Copula

| Trait | Type | Range |
|-------|------|-------|
| `course_load` | Continuous | 1–5 |
| `sleep_quality` | Continuous | 1–5 |
| `total_sleep_time` | Continuous | 5.0–8.5 |
| `academic_self_efficacy` | Continuous | 1–5 |
| `study_engagement` | Continuous | 1–5 |
| `perceived_vulnerability` | Continuous | 0–1 |

`academic_year` is discrete (1–4) → drawn separately, not in copula.
`base_suspicion_threshold` and `max_cues_processed` → drawn independently (same as v2).

This is a **6×6 correlation matrix** (down from 17×17 in v2).

### 5.2 Correlation Matrix

Every entry is tagged. Entries not listed are 0 (uncorrelated).

| Pair | r | Tag | Source |
|------|---|-----|--------|
| (sleep_quality, total_sleep_time) | 0.50 | **(S)** | Inherited from v2. Better sleep quality ↔ more sleep. |
| (sleep_quality, academic_self_efficacy) | 0.20 | **(M)** | Well-rested students tend to be more self-efficacious. In v2 this correlation was mediated indirectly through stress/burnout; with those removed, we set it directly. Magnitude is conservative — no study provides a direct r between PSQI and ASE in students. |
| (sleep_quality, study_engagement) | 0.15 | **(M)** | Same mechanism: sleep deprivation reduces engagement. Conservative estimate; indirect in v2. |
| (academic_self_efficacy, study_engagement) | 0.40 | **(R)** | SD-R: resources cluster together (Salanova et al., 2010). Self-efficacy and engagement are both resource-side variables. |
| (academic_self_efficacy, course_load) | 0.15 | **(S)** | Inherited (was intrinsic_motivation ↔ job_complexity). Students with higher self-efficacy may choose harder electives. |
| (perceived_vulnerability, academic_self_efficacy) | 0.25 | **(S)** | Inherited (was PV ↔ education_level, r=0.35, reduced). More competent students are more aware of threats. |
| (course_load, sleep_quality) | −0.20 | **(M)** | Heavier course load → worse sleep. In v2 this pathway ran through stress; set directly now. Conservative magnitude. |
| (course_load, total_sleep_time) | −0.15 | **(M)** | Same mechanism for sleep duration. |

### 5.3 Why No Stress or Burnout in the Copula

The previous version used `academic_stress` and `academic_burnout` as copula-only
traits to create indirect correlations (e.g., stress → poor sleep AND stress →
low self-efficacy, producing an indirect sleep ↔ self-efficacy link). With only
6 active traits, we set these correlations **directly** instead. This is simpler,
more transparent, and avoids the problem that stress and burnout had no defensible
year-wise gradient (see §2.2).

---

## 6. Year-Wise Scenario Baselines

### Classification tags
- **(R)** = from a cited study
- **(I)** = interpolated between cited values
- **(M)** = modelling choice with structural argument

### Year 1 (Freshers)

| Trait | Value | Tag | Source |
|-------|-------|-----|--------|
| `course_load` | 3.0 | **(M)** | B.Tech year 1 is foundation courses (Maths, Physics, Basic CS). MAKAUT first-year syllabus: breadth over depth. |
| `sleep_quality` | 3.2 | **(R)** | SGT Gurugram: 27% poor sleep overall. First-years have fewer deadlines → above midpoint. |
| `total_sleep_time` | 7.0 | **(R)** | Indian eng. mean 7.29h (IJSM, 2015). First-years similar or higher. |
| `academic_self_efficacy` | 3.8 | **(R)** | Luo et al. (2022): freshmen mean 18.14/24 → scaled to 3.78/5 ≈ 3.8. Highest entry point before the dip. |
| `study_engagement` | 3.2 | **(M)** | No significant year-wise difference (Univ. of Málaga UWES-S longitudinal). Held constant across all years. Mid-range reflects general student engagement. |
| `perceived_vulnerability` | 0.30 | **(R)** | Broadhurst (2020): first-years fell for *significantly* more scams → lowest threat awareness. Widened from 0.35 to better reflect the "significant" gap. |

### Year 2 (Sophomores)

| Trait | Value | Tag | Source |
|-------|-------|-----|--------|
| `course_load` | 3.8 | **(M)** | Core CS courses (DSA, OS, Discrete Maths) are among the heaviest. B.Tech curricula front-load theory in years 2–3. |
| `sleep_quality` | 3.0 | **(I)** | Slight decline from year 1 (increased demands). |
| `total_sleep_time` | 6.8 | **(I)** | Slight decline. Consistent with higher course_load. |
| `academic_self_efficacy` | 3.6 | **(R)** | Luo et al. (2022): decline begins year 2. Interpolated between freshman (18.14) and junior (17.27) → ~17.7/24 ≈ 3.6/5. |
| `study_engagement` | 3.2 | **(M)** | Held constant (see Year 1 justification). |
| `perceived_vulnerability` | 0.38 | **(I)** | Increasing from year 1: more institutional exposure to security awareness. |

### Year 3 (Pre-final)

| Trait | Value | Tag | Source |
|-------|-------|-----|--------|
| `course_load` | 4.0 | **(M)** | Electives + project work + labs + placement prep. Heaviest semester in most B.Tech curricula. |
| `sleep_quality` | 2.7 | **(I)** | Degraded by placement anxiety and heavier course load. Consistent with copula (course_load, sleep_quality) = −0.20. |
| `total_sleep_time` | 6.5 | **(I)** | Continues decline. Indian data: "88.72% sleeping <7h" likely overrepresents students in heavy semesters like this. |
| `academic_self_efficacy` | 3.5 | **(R)** | Luo et al. (2022): trough at junior year. Mean 17.27/24 → scaled 3.60/5. Rounded to 3.5 to account for Indian placement anxiety compounding the dip. |
| `study_engagement` | 3.2 | **(M)** | Held constant (see Year 1 justification). |
| `perceived_vulnerability` | 0.47 | **(I)** | More institutional exposure. Diaz (2018): knowledge sometimes paradoxically increased susceptibility, so growth is sublinear. |

### Year 4 (Final-year)

| Trait | Value | Tag | Source |
|-------|-------|-----|--------|
| `course_load` | 3.2 | **(M)** | Lighter: many institutions reduce credits in sem 7–8 for capstone/placements. |
| `sleep_quality` | 3.0 | **(I)** | Partial recovery as schedule pressure eases. |
| `total_sleep_time` | 6.8 | **(I)** | Returns toward year-2 levels. |
| `academic_self_efficacy` | 3.6 | **(R)** | Luo et al. (2022): partial recovery in senior year. Mean 17.49/24 → scaled 3.64/5 ≈ 3.6. Placed students feel more competent. |
| `study_engagement` | 3.2 | **(M)** | Held constant (see Year 1 justification). |
| `perceived_vulnerability` | 0.55 | **(R)** | Highest. Broadhurst (2020): later-year students significantly more cautious. Most institutional experience. |

---

## 7. Scenario Definition (Code-Ready)

```python
YEAR_GROUPS = {
    "Year 1 (Freshers)": dict(
        academic_year=1, course_load=3.0,
        sleep_quality=3.2, total_sleep_time=7.0,
        academic_self_efficacy=3.8, study_engagement=3.2,
        perceived_vulnerability=0.30,
        threshold_frac=0.50, max_cues=9,
    ),
    "Year 2 (Sophomores)": dict(
        academic_year=2, course_load=3.8,
        sleep_quality=3.0, total_sleep_time=6.8,
        academic_self_efficacy=3.6, study_engagement=3.2,
        perceived_vulnerability=0.38,
        threshold_frac=0.50, max_cues=9,
    ),
    "Year 3 (Pre-final)": dict(
        academic_year=3, course_load=4.0,
        sleep_quality=2.7, total_sleep_time=6.5,
        academic_self_efficacy=3.5, study_engagement=3.2,
        perceived_vulnerability=0.47,
        threshold_frac=0.50, max_cues=9,
    ),
    "Year 4 (Final-year)": dict(
        academic_year=4, course_load=3.2,
        sleep_quality=3.0, total_sleep_time=6.8,
        academic_self_efficacy=3.6, study_engagement=3.2,
        perceived_vulnerability=0.55,
        threshold_frac=0.50, max_cues=9,
    ),
}

_OFFSETS = [-0.4, -0.2, -0.1, 0.0, 0.1, 0.2, 0.3, 0.4]  # 8 per year
```

---

## 8. What Does NOT Change (Exhaustive)

| Component | Why |
|-----------|-----|
| Decision loop (`simulate_email`) | Consumes `get_cue_fpl()`, `suspicion_threshold`, `max_cues_processed`. Model-agnostic. |
| Cue categories and strengths (`_CUE_STRENGTH`) | Properties of the email, not the reader. |
| Noisy-OR fatigue | Mathematical aggregation. Domain-agnostic. |
| P_click reporting index | Out-of-loop metric. `PCLICK_SLOPE=6.0`, `PCLICK_CENTER=0.34`. |
| `CUE_FPL_FLOOR=0.02`, `CUE_FPL_CAP=0.90` | Universal perceptual bounds. |
| `FPL_LAMBDA_PV=0.70` | PMT coefficient. |
| `AP_TRAIT_FLOOR=0.10` | Same as `JP_TRAIT_FLOOR`. |
| All ED weights | 0.30/0.25/0.15/0.10/0.20. |
| All AP exponents | 0.50/0.30/0.20. |
| All threshold constants | `BASE_LO/HI`, `DRIFT_K`, `MIN/MAX`. |
| All accumulation constants | `FDYN_DT`, `RECOVERY_RATE`. |
| `max_cues_processed` range: 7–12 | No student-specific data. |

---

## 9. Summary of Changes

| What | Count | Nature |
|------|-------|--------|
| Traits removed | 14 | gender, age, tenure, subjective_health, depression, illness, job_satisfaction, role_conflict, leave_intention, lack_motivation, tech_savviness, procrastination, academic_stress, academic_burnout |
| Traits renamed (same formula slot) | 3 | job_complexity→course_load, intrinsic_motivation→academic_self_efficacy, role_ambiguity→study_engagement |
| Traits consolidated | 2→1 | age + education_level → academic_year |
| Traits removed from dataclass | 1 | task_switching (computed inline) |
| Formula changes | 1 | Per-cue FPL: two penalties → one `YEAR_PENALTY` |
| Constant value changes | 1 | total_sleep_time range: 5.5→5.0 |
| Time window | unchanged | 8am–4pm, identical to v2 workplace model |
| Copula size | 17→6 | Only traits that enter formulas. Direct correlations replace indirect stress/burnout pathways. |
| Scenario structure | 6 dept→4 years | 32 agents (4×8) |
| Self-efficacy baselines | aligned | Luo et al. (2022) longitudinal data: 3.8/3.6/3.5/3.6 |
| Engagement baselines | constant | No significant year-wise difference (Málaga UWES-S): 3.2 all years |
| PV gradient | widened | 0.30→0.55 (was 0.35→0.55) to match Broadhurst's "significant" first-year gap |

**Total formula-level changes: 1** (per-cue FPL modifier consolidation).

---

## 10. References

1. Bakker, A. B. & Demerouti, E. (2007). "The Job Demands-Resources model." *J. Managerial Psychology*, 22(3), 309–328.
2. Broadhurst, R. et al. (2020). "Phishing and Cybercrime Risks in a University Student Community." Australian Institute of Criminology, Tech Report 587.
3. Buysse, D. J. et al. (1989). "The Pittsburgh Sleep Quality Index." *Psychiatry Research*, 28(2), 193–213.
4. Canfield, C. I., Fischhoff, B. & Davis, A. (2016). "Quantifying Phishing Susceptibility for Detection and Behavior Decisions." *Human Factors*, 58(8), 1158–1172. — SDT framing: d'=0.96 detection sensitivity; criterion shifts with perceived consequences.
5. Cheng, Y. et al. (2024). "Sleep Loss and Phishing Susceptibility." UC Irvine / eScholarship. n≈11,000 employees; DST-induced 1h sleep loss → click rate 15.56%→17.76%. — Direct empirical validation of sleep→phishing chain.
6. Diaz, A. et al. (2018). "Phishing in an Academic Community." arXiv:1811.06078.
7. Galbraith, C. S. & Merrill, G. B. (2012). "Academic and Work-Related Burnout: A Longitudinal Study of Working Undergraduate University Business Students." *J. College Student Development*, 53(3). — Within-semester exhaustion accumulation; supports f_dynamic design.
8. Hirshkowitz, M. et al. (2015). "NSF sleep time duration recommendations." *Sleep Health*, 1(1), 40–43.
9. Honicke, T. & Broadbent, J. (2016). "Academic self-efficacy and academic performance." *Educational Research Review*, 17, 63–84.
10. Kahneman, D. (2011). *Thinking, Fast and Slow.* Farrar, Straus and Giroux. — System 1 / System 2 framework underpinning the dual-process model.
11. Luo, Y., Gao, J. & Liu, D. (2022). "Longitudinal Relationship Between Self-Esteem and Academic Self-Efficacy Among College Students in China." *Frontiers in Psychology*, 13, 877343. — Year-wise self-efficacy trajectory: dip years 1–3, partial recovery year 4.
12. Richardson, M. et al. (2012). "Psychological Correlates of University Students' Academic Performance." *Psychological Bulletin*, 138(2), 353–387.
13. Salanova, M. et al. (2010). "How obstacles and facilitators predict academic performance." *Anxiety, Stress & Coping*, 23(1), 53–70.
14. Schaufeli, W. B. et al. (2002). "The measurement of engagement and burnout." *J. Happiness Studies*, 3, 71–92.
15. Sievertsen, H. H. et al. (2016). "Cognitive Fatigue Influences Students' Performance." *PNAS*, 113(10), 2621–2624.
16. Smith, A. P. (2018). "Cognitive Fatigue and the Wellbeing and Academic Attainment of University Students." *J. Education, Society and Behavioral Science*, 24(2).
17. Taylor, J. & Raj, R. (2024). "Time Constraints and Cognitive Traits in Phishing Detection." Bournemouth University, n=122. — Cognitive load → heuristic processing → reduced detection accuracy.
18. Van Dongen, H. P. A. et al. (2003). "The Cumulative Cost of Additional Wakefulness." *Sleep*, 26(2), 117–126.
19. Vishwanath, A. et al. (2011). "Why Do People Get Phished? Testing Individual Differences in Phishing Vulnerability within an Integrated, Information Processing Model." *Decision Support Systems*, 51(3), 576–586. — Peripheral processing is default for email; urgency cues short-circuit System 2; explains ~50% of susceptibility variance.
20. Wang, J., Herath, T., Chen, R., Vishwanath, A. & Rao, H. R. (2012). "Research Article: Phishing Susceptibility." *IEEE Trans. Professional Communication*, 55(1). — Attention to visceral cues ↑ phishing response; attention to deception indicators ↓ it.
21. Williams, K. (2018). "Time of Day and Cognitive Performance." *Economics of Education Review*.
22. University of Málaga UWES-S longitudinal study — no significant year-wise difference in study engagement. Used to justify constant engagement baseline.
23. Indonesian PMT student study (n=569, *J. Cybersecurity*, 2026) — perceived susceptibility non-significant; severity and self-efficacy significant. Informs λ sensitivity analysis.
24. Student email security PMT study (n=544, *Info. & Computer Security*, 2026) — same pattern as #23. Independent replication.

---

## 11. Decisions (Resolved)

1. **Agent count**: 4 × 8 = 32. ✓

2. **Validation timing**: Full day, 5 time points. Online validation —
   students receive emails and classify them. ✓

3. **Email corpus**: Team is working on the dataset separately. Simulation
   uses the existing 1,595-email corpus; human validation corpus is TBD. ✓
