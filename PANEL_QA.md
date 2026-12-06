# Panel Q&A: defending every design choice

This is prep material, not a document to hand the panel. It answers "where did you
build X, and why does it work that way" for every piece of the simulation, with
exact file:line references so you can pull up the code live if asked. Written so
a cold reader (you, at 11pm before the review) can answer a follow-up without
re-deriving it.

Format: **Q** (what the panel is likely to ask) → **A** (the honest answer) →
**Code** (where to point).

---

## 1. "Where have you actually instantiated these people?"

**A:** Two different places, for two different purposes, and this is a real
distinction you should state up front rather than let the panel discover:

1. **`src/scenarios.py: build_scenario_agents()`** (line 72) — the population behind
   every headline number on the showcase (the 239,250-decision v3 run, `data/simulation_results_v3.csv`; the v2 run `data/simulation_results_v2.csv` uses the same population).
   Thirty `AgentV2` objects, six departments x five people, built from six hand-set
   department baseline dicts (`DEPARTMENTS`, line 18) plus five **fixed, deterministic
   offsets** per department (`_OFFSETS = [-0.4, -0.2, 0.0, 0.2, 0.4]`, line 59) — not
   random sampling. Same 30 people every run. Agent IDs are `sim_<dept 1-6><person 1-5>`,
   e.g. `sim_11`..`sim_15` = Finance & Accounts Payable, `sim_21`..`sim_25` = IT Service
   Desk, in the order `DEPARTMENTS` is declared.
2. **`src/agent_v2.py: build_correlated_agents()`** (line ~429) — a *different*,
   Gaussian-copula-sampled population, used by the live scorer's generic 30-agent
   default (`server/scorer.py`) and available as an option to `run_simulation_v2()`.
   **Not** used for the headline run. If asked "is this the same 30 people as the
   results," the honest answer is no for the live scorer — say so.

**A third, dormant path exists in code and is worth knowing about before someone else
finds it:** `AgentV2.random_agent()` (`agent_v2.py:383`) is reachable via
`run_simulation_v2(population=<anything other than "scenario">, correlated=False)`,
but `population` defaults to `"scenario"` and takes priority over `correlated` in the
branching logic — so every actual invocation in this codebase (every script, every
notebook) always resolves to `build_scenario_agents()`, never this path. It's real,
unused code, not vestigial dead code — if a panel member greps `agent_v2.py` and asks
"what's this `random_agent` function," the honest answer is: it exists, it's reachable
in principle, nothing that produced a reported number ever calls it.

**Why fixed, not random, for the headline run?** Scenario point, not a sample claim.
The docstring at the top of `scenarios.py` is explicit about this: "Randomness in the
simulation is confined to the per-cue decision loop (controlled by seed), and
seed-replication is what the robustness analysis varies." The population is a
*scenario* — "if a workforce looked like this" — not an attempt to approximate a
real company's demographic distribution. If the panel asks "is this representative
of a real org," the answer is no, and the department baseline numbers (age, sleep,
stress, etc. in `DEPARTMENTS`) are **modelling assumptions**, explicitly flagged as
such in the dict's own docstring and in `DEMO_NOTES.md`, not measured data from any
company.

**Also exists, demo-only, separate from the above:** `src/demo_roster.py` loads a
hand-supplied 30-person CSV (`data/scenarios/demo_roster.csv`) for the team-scenario
section on the showcase (`results/demo_scenario_results.csv`). This is a **third**,
separate population, explicitly labelled demo-only and kept out of the main results
(see `DEMO_NOTES.md`). Don't conflate it with `build_scenario_agents()` if asked —
they use different team names (Finance/IT/HR/Marketing/Sales/Operations vs
Finance/IT/HR/Regional Sales/Operations/Customer Support) and different numbers.

---

## 2. "What is 'fatigue' here, mechanically, and why does it rise through the day?"

**A:** Fatigue is a single number in [0,1], built from two independently-computed
pieces that get combined, not simulated as one lump "tiredness" stat.

**Piece 1 — `F_base` (static per agent, set once per day): `compute_f_base()`**
(agent_v2.py:206). A sleep-debt baseline: `F_base = 0.40*SleepFactor + 0.20*QualityFactor`.
`SleepFactor` = `(8 - hours_slept)/4`, clamped to [0,1] — 8+ hours is zero debt, 4 or
fewer hours is maximum debt. This is the Van Dongen dose-response shape (chronic
sleep restriction produces monotone cognitive decline), cited in the module
docstring (agent_v2.py:17). It does **not** change during the day — it's set by
how much sleep the agent got the night before.

**Piece 2 — `F_dynamic` (accumulates across the workday): `advance_workday()`**
(agent_v2.py:337-373). At each 2-hour tick from 8am, `F_dynamic` integrates forward:
`F_dynamic += 0.22 * (EnergyDepletion(t) - Recovery)`, clamped [0,1]. `EnergyDepletion(t)`
(`compute_energy_depletion()`, line 183) is itself a weighted sum of **workload and
time-pressure ramps that rise across the day** (`WORKLOAD_LO→HI = 0.30→0.85`,
`TIMEPRES_LO→HI = 0.20→0.90`, agent_v2.py:64-65), plus task-switching and job
complexity. This is the JD-R (Job Demands-Resources) model (Bakker & Demerouti),
cited at agent_v2.py:19.

**Piece 3 — combine, don't just add: `compute_total_fatigue()`** (agent_v2.py:223).
`TotalFatigue = F_base + F_dynamic - F_base*F_dynamic` — a noisy-OR, not a plain sum.
**Why noisy-OR and not addition?** Said plainly in the docstring: a plain sum drives
poorly-slept agents to the 1.0 ceiling by early afternoon and flattens the very
spread the model needs. Noisy-OR keeps the result bounded in [0,1] without a hard
clamp, and two partial causes (bad sleep + a hard afternoon) compound sub-additively,
the same way "probability A or B" does when A and B aren't independent.

**Why does this matter for the result, and why mention it was rebuilt?** The
module docstring (agent_v2.py:5-16) is unusually candid about this: the *original*
model (before v2) had a circadian alertness term (Åkerstedt) that peaks around
4:48pm, which **fought** the JD-R accumulation and produced a flat-to-decreasing
workday curve — fatigue barely moved outcomes (correlated -0.06 with click,
wrong-signed -0.05 with FPL). V2 deliberately **removes the circadian term** and
keeps only the monotone JD-R accumulation. If asked "why isn't there a circadian
rhythm, real humans do get a second wind," the honest answer: there was one, it
canceled the effect we were trying to measure, and we cut it rather than tune
around it — stated directly in the code comments, not hidden.

**What the fatigue number actually drives (two channels, not one):**
1. `FPL` (see Q3) — fatigue lowers job performance, which raises the chance of
   missing a cue.
2. The suspicion **threshold itself drifts upward** with `F_dynamic` specifically
   (not `TotalFatigue`): `threshold = clamp(base + 2.0*F_dynamic, 2, 7)`
   (agent_v2.py:370-373). By late afternoon a depleted agent needs roughly one
   additional red flag before they'll stop and report, on top of being more likely
   to miss each individual cue. Two independent mechanisms, not double-counting the
   same number — the code comment at agent_v2.py:367-369 explains why `F_dynamic`
   (not total fatigue) drives this: it resets to ~0 each morning and avoids a
   morning-dip artifact that total fatigue (which includes the static sleep term)
   would introduce.

**Current measured size of the effect (say this if asked for a number):** +2.4
percentage points, 8am→4pm (59.8% → 62.1%), averaged over all 32 simulated students, positive
for 31 of 32 (student cohort, showcase/index.html section 03; archived corporate v3.1 run was
+3.4, 30/30; v3.0 +3.3, 28/30; v2 +3.6, 30/30). With drift K=3 it
rises to +21 points, so the effect is mostly the threshold-drift constant K. This is **smaller than an earlier reported
effect**; the earlier, larger effect traced to a roster bug (threshold/perceived-
vulnerability values were inverted in one run) — see the honest framing already on
the showcase and in `DEMO_NOTES.md`. If asked "why is the fatigue effect modest,"
say this directly: with every simulated employee sharing the same suspicion
threshold and perceived-vulnerability starting value (see Q4), the effect you're
isolating is real but intentionally small — a larger effect only appears when you
let *baseline* caution vary between people too, which is a different, noisier claim.

---

## 3. "What is FPL and how does a 'click' actually get decided?"

**A:** FPL = Flawed Perception Level, the base probability of missing a red flag,
before any individual cue's own difficulty is factored in.

**`compute_flawed_perception_level()`** (agent_v2.py:276):
`FPL = TotalFatigue * (1 - JP) * (1 - 0.70*PerceivedVulnerability)`.

- `TotalFatigue` — from Q2.
- `JP` (job performance, `compute_job_performance()`, agent_v2.py:240) — a weighted
  geometric mean: `(1-Fatigue)^0.5 * Motivation^0.3 * RoleClarity^0.2`. Geometric,
  not multiplicative-product, specifically because the old multiplicative form
  compressed JP into a narrow [0.05, 0.39] band (said directly in the docstring,
  agent_v2.py:246) — exponents summing to 1 keep a geometric mean of three [0,1]
  factors itself in [0,1] with full dynamic range, no clamp needed.
- `PerceivedVulnerability` (PV) enters **protectively** — higher PV means lower FPL,
  i.e. more caution. This is deliberate and cited: it matches the sign of the
  Shin-Carley regression (PV's effect on "Damage" is negative) and Protection
  Motivation Theory generally (agent_v2.py:281-284). `λ_pv = 0.70` is a tuning
  constant, stated as such — not fit to any dataset.

**Per-cue adjustment: `get_cue_fpl()`** (agent_v2.py:291). FPL is a *base* rate;
each individual cue is easier or harder to miss depending on its inherent salience
(`_CUE_STRENGTH` dict, agent_v2.py:46-56 — e.g. `suspicious_link`/`suspicious_sender`
= 0.8 strength = hard to miss, `spelling_grammar` = 0.4 = easy to miss):
`cue_fpl = FPL_base * (1 - CueStrength[cue])`, then two trait-based nudges (age/
education raise the miss chance for link/sender cues; desk workers with complex
jobs get a small "exposure" discount on threat/personal-info/too-good-true cues —
agent_v2.py:302-308), then floored at 0.02 and capped at 0.90 (agent_v2.py:310) so
no cue is ever completely unmissable or completely uncatchable.

**The decision loop itself: `simulate_email()`** (src/decision_loop.py:5-60). Per
email, per agent, per hour: shuffle the email's extracted cues, walk through up to
`max_cues_processed` of them, for each one draw `random() > cue_fpl` to decide if
it registers, increment a suspicion counter on a hit, stop early if the counter
reaches the agent's current threshold → **"reported"**. If the loop exhausts the
cue list or the cap without crossing threshold → **"clicked"**. The random draw is
seeded (seed=42 for the headline run) so results reproduce exactly.

**Important nuance if pressed:** ground-truth phishing/benign labels **never enter
this function** — the loop only ever sees the extracted cue list. A benign email
with zero cues can never be reported (it's mechanically impossible for suspicion to
rise), which is exactly why benign false-positive rate is 0.0% on the showcase —
that's a structural consequence of the model, not a tuned result.

---

## 4. "Why is perceived vulnerability and the suspicion threshold the SAME for everyone?"

**Update (Dec 2026, student cohort):** the starting threshold is still the same for all 32
students (3.25). Perceived vulnerability now differs by year (0.30, 0.38, 0.47, 0.55), following
the direction of Broadhurst et al. (2020) and Diaz et al. (2020), but it is a prior, not a
measurement, and our calibration self-test shows 32 participants cannot pin it down (the
threshold they can). The answer below describes the archived 30-employee run.

**A:** A deliberate control, not an oversight — and worth stating before it's
challenged. `src/scenarios.py:10-12` (module docstring): "Suspicion threshold and
perceived vulnerability are deliberately the SAME for all 30 employees. Departments
differ in workload, fatigue and job traits only." Every department dict sets
`perceived_vulnerability=0.50, threshold_frac=0.50` (scenarios.py:24, 30, 36, 42, 48,
54) — which maps to `base_suspicion_threshold = 1.0 + 0.50*(5.5-1.0) = 3.25` for
every one of the 30 agents (scenarios.py:99-100, `BASE_THRESHOLD_LO/HI` at
agent_v2.py:107-108).

**Why hold these two constant specifically?** They're the two traits with the
largest documented individual-difference effect on phishing susceptibility
(perceived vulnerability is called out as "Shin-Carley's strongest predictor" at
agent_v2.py:167). If departments varied on these *and* on workload/fatigue/job
traits simultaneously, any workday or department effect you measured would be a
tangle of several causes. Holding PV and threshold fixed isolates the workday/
fatigue/job-trait effect specifically — that's the whole point of this scenario,
and it's why the measured workday effect is modest (Q2) rather than dramatic: it's
the effect of the thing being tested, with the strongest confound removed.

**If asked "but real departments probably DO differ in risk awareness"** — true,
and said as much in the docstring: "any per-team caution profile is left for the
team to specify with citations." This was an earlier, unvalidated version of the
model that over-stated a fatigue effect because of a roster bug that (among other
things) let threshold and PV vary uncontrolled per team — see Q2's note on the
earlier, larger, now-retracted effect size.

---

## 5. "Where do the cues come from, and how do you know the model isn't hallucinating them?"

**A:** `server/scorer.py: extract_cues()` / `src/ollama_extractor.py: OllamaExtractor`.
Local Ollama (`gemma4:12b`) is tried first; if unreachable, a hosted fallback chain
(Groq → Cerebras, `src/llm_providers.py`) runs instead — same prompt, same output
contract. Every one of the 1,595 corpus emails has its cue list **cached** by content
hash (`data/cue_cache_v3/gemma4-12b/cue_<md5>.json`, keyed on subject + sender + body +
URLs + attachments + the prompt version, so a rule change can never silently reuse stale
cues), so the 239,250-decision headline run makes **zero live model calls**: it's
deterministic replay of an inspectable cache. The ten v3 cue rules (each with triggers,
do-not-flag cases and boundary rulings, plus 19 link and 10 attachment sub-rules) are in
`src/cue_rules_v3.py`. Two "absent field" rules are enforced in code, not left to the
model: no sender means no `suspicious_sender`, no attachment means no
`suspicious_attachment` (the model still flagged ~25% of sender-less emails when only
told in the prompt).

**Known, disclosed failure mode (don't let this be a "gotcha" — bring it up first
if it's relevant):** `num_predict`/token-budget-too-small extraction truncation was
a real bug (a cue-rich email's JSON array got cut off mid-list and silently parsed
as `[]`, inverting that email's result) — fixed in `src/ollama_extractor.py`, noted
in CLAUDE.md's "known traps" section. If asked how you know this isn't still
happening: the fix changed "give up on malformed JSON" to "never silently return
empty," and re-verification was done against a deliberately cue-rich test email, not
just a normal one — this is literally what the bootstrap check (`scripts/bootstrap.py`)
exercises with ONE REAL extraction call, specifically so "a key is present" and
"extraction actually works" are never conflated.

**Validator, separate from cue extraction:** `src/phishing_validator.py:
has_attack_path()` — a labeling check, not a cue check. It requires the email to
contain both an action pattern (something asking the reader to do something) and a
destination pattern (a link/address to do it at) before a `hybrid_vtriad` email is
accepted into the corpus as phishing. This fixed a real labeling defect where some
V-Triad-style emails were purely persuasive with no actual attack path and shouldn't
have been labeled phishing at all (see notebook `07_vtriad_validity_fix.ipynb`).

---

## 6. "Are those phishing links real? Why do they look so suspicious?"

**A:** They are synthetic and fictional, and built to look like real attack links. In
v3, `scripts/rewrite_links_v3.py` replaced each phishing email's placeholder link with
a look-alike URL using one of 11 documented techniques: typosquat, combosquat,
brand-as-subdomain, abused TLD, `@` userinfo, `https-` decoy, padded URL, bare IP,
look-alike shortener, hyphenated trust words, open redirect. In v3.1 every synthetic host
uses an ordinary .com/.net/.org/.co domain (the abused-TLD technique became a `.co`
look-alike of `.com`), so the extractor judges domain structure, not an exotic TLD. Safety:
- no host names a real company or a typo of one; nine techniques use **invented** brands (corvane, halvorix, ...) or misspellings of them, and two (144 emails) use generic words only;
- `scripts/validate_dataset.py --dns` found that **none of the 697 hosts resolved when checked** (Nov 2026; not the same as unregistered: three invented short-link names that did resolve were replaced, and anyone could register one later, which is why the showcase shows every link as plain text);
- IP links use only RFC 5737 documentation ranges;
- no real shortener is used, since a random bit.ly code could resolve.

The technique is assigned by a hash of the email id that never reads the source. The
realised mix is not perfectly balanced (chi-square 75.3, dof 60, p = 0.087).
Benign emails keep their own original links.

**The honest caveat (say it before they do):** only phishing emails got synthetic
links, so `suspicious_link` fires on **57–100% of phishing per source** and 2–13% of benign
emails. It separates phishing from benign largely by construction. It does affect the ranking
where sources differ in how many emails carry a link at all: in v3.1, 61 reply-only scams (39
of them 419) have none, which is why nigerian_fraud moved from 7th to 6th.
The same design choice existed in v2 (`example.com` placeholders on phishing only).

**Attachments:** a new `attachments` column holds **metadata only**
(`name|mime|size_kb`, no file exists). It is filled only where the email's own body
says it carries a file:
- 77 phishing emails get a weaponised, contextually named file, e.g.
  `Revised_Compensation_Package.pdf.lnk`, `DRS_Parcel_8421.pdf.exe`;
- 22 benign emails get an ordinary document, e.g. `HPLN1122.xls`, `SeminarFlyer5-18.doc`.

`suspicious_attachment` fired on 100% of the phishing attachments and 0% of the benign ones.

**If asked "did changing the links change the ranking":** partly. Against v2 the top four
held and multi_llm and nigerian_fraud swapped 5th and 6th. The v3.1 clean-up (links placed
where the email asks for the click instead of an appended sentence, doubled bodies collapsed,
ordinary-TLD domains) kept the top five and swapped nigerian_fraud and plain_llm (6th/7th).
V-Triad stayed 2nd of 7 and CEAS-08 1st, in the main run and all 7 robustness configurations.
CEAS-08 is top in 99.8% of email-level bootstrap resamples (student cohort; `results/v3_comparison.md`). Earlier, the
`.test` → `example.com` change was checked with a decomposition run
(`results/decomposition_v2.csv`). That one found the corpus fix, not the population
choice, drove V-Triad's rank between those two versions.

**If asked "what IS the actual rule the model uses, with sources":** see
`PHISHING_LINK_RULES.md` — a full, cited rule set (UCI Mohammad/Thabtah/McCluskey
feature set, APWG Global Phishing Survey data, the `@`-symbol and IDN-homograph
techniques, etc.), scoped explicitly to what a text-only LLM extractor with no
live network calls can and can't apply. Its rules are applied in v3 as sub-rules
9a–9s of `src/cue_rules_v3.py`.

---

## 7. "What's the actual headline number, and what can't you claim from it?"

**A:** Persuasion-guided AI phishing (hybrid_vtriad) ranks **second of seven**
sources by simulated click rate (87.0%, 95% CI 81.6–92.3 by email-level bootstrap, 32-student
cohort; 87.6% in the archived 30-employee run), behind the strongest real-phishing source
(ceas08, 95.8%) and ahead of naive/multi-model
AI phishing (v3.1 run; showcase/index.html section 01, 08; Spearman cues↔click −0.96).
Phish Bowl (83.7%, CI 76.8–90.3) overlaps V-Triad, so say "second in this run", not a clear gap.
**What this is not:** a claim that AI phishing beats ALL real phishing, or that
the absolute click rates (27–96%) predict real-world click rates — Verizon's DBIR
reports a ~1.4% real-world median; these numbers are an artifact of this model's own
parameterization, not a field prediction. Read the rank order, not the percentages
— this caveat is stated directly on the showcase (section 08, "How to read these
numbers") specifically so it isn't a surprise when the panel pushes on it.

**If asked "does the result depend on the model that extracts the cues?":** yes, the rank at the
top does, and we tested it. The full corpus was re-extracted with Claude Sonnet 5.5 (Message Batches,
$1.48, `scripts/run_claude_corpus.py`, `results/claude_corpus_comparison.md`), same rules, students and
seed:

| | Gemma 4 (local) | Claude Sonnet 5.5 |
|---|---|---|
| V-Triad click rate (rank) | 87.0% (2nd) | 69.3% (1st, CI 61.9–76.6) |
| CEAS-08 click rate (rank) | 95.5% (1st) | 58.8% (2nd, CI 51.3–66.0) |
| P(V-Triad ranked 1st), bootstrap | 0.5% | 97.2% |
| Benign emails reported | 0.0% | 0.0% |

Takeaway: V-Triad ranks 1st under Claude Sonnet 5.5 (69.3% click rate, 97.2% bootstrap top-1
probability) and 2nd behind CEAS-08 under local Gemma 4 (87.0%), outperforming every other AI and
real-world baseline across both extractors with 0% false positives.

Say plainly why it moves: Claude finds about 1.2–1.6 more cues per email in the real sources (CEAS-08
2.10 → 3.38, Phish Bowl 2.62 → 4.23) but only +0.48 in V-Triad, so real phishing loses more clicks. What
we can't claim: which extractor is closer to the truth. Neither has been scored against hand-labelled
cues, and the 0% false-positive rate holds by construction under both (no benign email reaches four
cues). Under Gemma, Phish Bowl's interval overlaps V-Triad's; under Claude, CEAS-08's does. The stable
statement across both: V-Triad is in the top two, and above every AI baseline and every real source
except CEAS-08.

---

## 8. Known, disclosed limitations (bring these up before the panel finds them)

- `suspicious_link` (and mostly `suspicious_attachment`) appear only on phishing emails
  by construction (see Q6), so they separate the classes but do not rank sources.
- `suspicious_attachment`'s strength (0.7, same as `personal_info`) is an **assumed**
  value with no literature anchor.
- The V-Triad emails were not regenerated in v3; their generation prompt mislabels the
  framework as visceral/tribal/danger (the real V-Triad is Vishwanath's
  credibility/compatibility/customizability). Disclosed in DATA_PROVENANCE.md.
- The within-day fatigue effect (+2.4 pts for students, +3.4 in the corporate v3.1 run, +3.3 in v3.0, +3.6 in v2) is **smaller** than an earlier internal
  version of this result; the larger effect traced to a roster bug, not a genuine
  finding — already corrected, see Q2/Q4.
- Cue extraction coverage on the highlighted-email showcase view is **partial**
  (roughly half of flagged cues get a located text span; the rest show as "cue
  detected, no single phrase located" chips) — the client-side highlighter uses
  regex phrase-matching as an approximation of what the LLM actually flagged, and
  regexes don't catch every phrasing. This is disclosed on the showcase itself
  (dashed "(no phrase located)" chips), not hidden.
- Department baseline traits (age, sleep, stress, etc. in `DEPARTMENTS`) are
  **modelling assumptions**, not measured data from any real organization — stated
  in the docstring and DEMO_NOTES.md.
- The separate demo-roster team scenario (Sales 62.7% down to IT 24.6%) uses a
  **different population** than the headline run and is explicitly kept out of the
  main results — don't let it get conflated with the six-department scenario numbers
  if the panel asks about "the" team breakdown; there are two, for different purposes.
- All model constants (ED weights, FDYN_DT, FPL λ_pv, threshold drift K, etc.) are
  stated directly in the code as **modeling choices**, not fit to any dataset or
  taken from a paper — literature motivates the *structure* and the *sign* of each
  effect, not the exact numbers. If asked "where did 0.70 come from," the honest
  answer is: it's a tuning choice that keeps the quantity in [0,1] and gives the
  sign the cited literature predicts; it was not fit.

---

## 9. Quick map: "show me where X happens" (for live code pull-up)

| Ask | File : line |
|---|---|
| The 32 fixed simulated students | `src/scenarios.py:150` `build_student_agents()` |
| Year-group baseline traits | `src/scenarios.py:126` `YEAR_GROUPS` |
| Student agent (9 traits; self-efficacy/engagement, year-of-study penalty) | `src/agent_v2.py:696` `StudentAgent` |
| Random student population (6-trait copula) | `src/agent_v2.py:833` `build_correlated_students()` |
| Fitting threshold to the human quiz | `scripts/calibrate_student_priors.py` |
| Archived corporate roster | `src/scenarios.py:18` `DEPARTMENTS`, `:72` `build_scenario_agents()` |
| Energy depletion (rises across the day) | `src/agent_v2.py:183` |
| Sleep-debt baseline | `src/agent_v2.py:206` |
| Total fatigue (noisy-OR) | `src/agent_v2.py:223` |
| Job performance (geometric mean) | `src/agent_v2.py:240` |
| Flawed Perception Level | `src/agent_v2.py:276` |
| Per-cue miss probability | `src/agent_v2.py:291` |
| Threshold drift across the day | `src/agent_v2.py:370` |
| The per-cue decision loop | `src/decision_loop.py:5` |
| Full run orchestration (239,250 decisions) | `src/agent_v2.py:567` `run_simulation_v2()` |
| Cue extraction swapper | `server/scorer.py: extract_cues()` |
| Cue cache | `data/cue_cache_v3/gemma4-12b/` (v3) · `data/cue_cache_v2/gemma4-12b/` (v2) |
| v3 cue rules (10 cues) | `src/cue_rules_v3.py` |
| v3 corpus rewrite + validator | `scripts/rewrite_links_v3.py`, `scripts/validate_dataset.py` |
| v3 tests (same as nb 06 + bootstrap) | `scripts/run_v3.py` → `results/v3_comparison.md` |
| V-Triad labeling validator | `src/phishing_validator.py: has_attack_path()` |
| Link / attachment corpus rewrites | `DATA_PROVENANCE.md` ("Corpus transforms") |
| Demo-only team roster (separate from the above) | `src/demo_roster.py`, `DEMO_NOTES.md` |


---

## 10. "Why students instead of employees? Is the student cohort evidence-based?"

**A:** The simulation has to be compared with real people, and the people we can test are
B.Tech CS students, so the simulated population now matches them: 32 students, 4 years × 8,
on an 8am–4pm day. Each agent carries only the 9 traits that enter a formula (year, course load,
sleep hours and quality, self-efficacy, engagement, perceived vulnerability, threshold, cue limit).

**Be exact about evidence.** The literature supports the *direction* of each year difference
(first-years fall for more scams: Broadhurst et al., 2020; susceptibility falls with academic
year: Diaz et al., 2020, *Cryptologia*; self-efficacy dips mid-degree: Luo, Gao & Liu, 2022, and
predicts performance: Richardson et al., 2012; performance declines later in the day: Sievertsen
et al., 2016; an hour of lost sleep raised phishing clicks in a 2026 PNAS field study). Only the
self-efficacy values are scaled from published means; **the rest are priors**. Theory: the
threshold is the signal-detection response criterion c (Canfield et al., 2016) and the per-cue
miss probability is heuristic System 1 processing (Kahneman, 2011; Vishwanath et al., 2011).
Full table: `docs/STUDENT_COHORT.md`.

**What changed in the results:** the source ranking is identical (V-Triad 2nd, 87.0%). By year,
phishing click rate falls from 62.2% (Year 1) to 58.6% (Year 4). The gradient is small because
everyone needs four noticed cues to report; years differ only in how often they miss a cue, mostly
through the year-of-study penalty on link/sender/attachment cues. Perceived vulnerability barely
matters: λ = 0.30/0.50/0.70 moves each year by under one point.

**How it will be validated:** the quiz records each participant's year; the calibration script
fits the starting threshold on half the participants and tests on the other half. The self-test
shows the threshold is recoverable from 32 people but per-year perceived vulnerability is not.

**Watch out:** in the quiz, the model's cues are revealed after each answer, so later answers can
be influenced by earlier reveals. For a clean human baseline, consider hiding the reveal until the
end.
