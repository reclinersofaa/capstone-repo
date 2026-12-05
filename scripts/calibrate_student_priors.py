"""Fit the two hand-set student parameters to human Turing-test responses, with a held-out check.

What is fitted (everything else in the cohort stays as defined in src/scenarios.py):
  * threshold_frac           -- one value shared by all students (base threshold = 1 + 4.5*frac)
  * perceived_vulnerability  -- one value per academic year, ONLY with --fit-pv

IDENTIFIABILITY (measured with --selftest, Dec 2026): with 32 participants (16 train) and 30
emails, threshold_frac is recovered well (true 0.40 -> fitted 0.425) but perceived
vulnerability is NOT (true 0.2/0.4/0.6/0.8 -> fitted 1.0/0.95/1.0/0.95 on the 9-trait cohort). PV only scales the
small cue-miss probability, so its effect is within the noise of 4 people per year. The default
therefore fits threshold_frac only and keeps the year PVs as literature-directed priors.

Data: the quiz log (data/human_quiz/responses.jsonl, one JSON object per answer) or a CSV with
columns participant_id, academic_year, email_id, answer. `answer` is "phishing" or "legitimate";
academic_year is 1-4 (logged directly since Dec 2026; older log lines fall back to the
"department" field, e.g. "Year 2 (B.Tech CS)"). Only emails in the evaluation set are used:
by default the Turing-test set the quiz serves (data/processed/turing_eval_set.csv); pass
--set/--cache to calibrate against the older Student & Placement slice.

Target: per (year, email), the share of answers that would let the email through, i.e.
"legitimate". For a phishing email that is the human miss rate, comparable to the simulated
click rate; for a genuine email it is 1 - false-positive rate.

Method: participants are split 50/50 within each year (seeded). On the TRAIN half a grid search
minimises the squared error between simulated and human rates over all (year, email) cells; the
loss separates by year once threshold_frac is fixed, so each year's PV is fitted independently.
The fitted values are then scored on the HELD-OUT half and compared with the current hand-set
values (the "prior"). A fit is only worth adopting if it beats the prior on held-out data.

    .venv/Scripts/python.exe scripts/calibrate_student_priors.py --responses data/human_quiz/responses.jsonl
    .venv/Scripts/python.exe scripts/calibrate_student_priors.py --selftest     # recovery check, no human data
"""
import argparse
import copy
import json
import os
import random
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from src.decision_loop import simulate_email  # noqa: E402
from src.ollama_extractor import OllamaExtractorV3  # noqa: E402
from src.scenarios import YEAR_GROUPS, build_student_agents  # noqa: E402

SET = "data/processed/turing_eval_set.csv"       # what the quiz serves (scripts/build_quiz_items.py)
CACHE = "data/cue_cache_turing/gemma4-12b"
QUIZ = "showcase/quiz_items.json"
FRAC_GRID = np.round(np.arange(0.20, 0.801, 0.025), 3)
PV_GRID = np.round(np.arange(0.0, 1.001, 0.05), 2)
YEARS = [1, 2, 3, 4]
NAME = {int(p["academic_year"]): n for n, p in YEAR_GROUPS.items()}


def load_cues(set_path=SET, cache=CACHE):
    emails = pd.read_csv(set_path, keep_default_na=False)
    x = OllamaExtractorV3(cache_dir=cache)
    cues = {}
    for _, r in emails.iterrows():
        f = x.cache_file(*x._fields(r))
        if not f.exists():
            sys.exit(f"no cached cues for email {r.email_id}; run scripts/run_turing_eval.py first")
        cues[int(r.email_id)] = json.loads(f.read_text())
    return emails, cues


def sim_rates(year, frac, pv, cues, seed=42, reps=3):
    """Simulated pass-through rate per email for one year group at (frac, pv): 8 students x 5 hours x reps."""
    groups = copy.deepcopy(YEAR_GROUPS)
    g = groups[NAME[year]]
    g["threshold_frac"], g["perceived_vulnerability"] = float(frac), float(pv)
    agents = build_student_agents({NAME[year]: g})
    rng_master = random.Random(seed * 1000 + year)
    out = {}
    for eid, cs in cues.items():
        clicked = n = 0
        for a in agents:
            a.reset_workday()
            for h in type(a).day_hours():
                a.advance_workday(h)
                for _ in range(reps):
                    clicked += simulate_email(a, cs, rng=random.Random(rng_master.randint(0, 10**9)))["decision"] == "clicked"
                    n += 1
        out[eid] = clicked / n
    return out


def human_rates(df):
    """(year, email_id) -> share answered 'legitimate'."""
    return df.assign(passed=(df.answer == "legitimate").astype(float)).groupby(["academic_year", "email_id"]).passed.mean()


def loss(year, frac, pv, target, cues, cache):
    key = (year, frac, pv)
    if key not in cache:
        cache[key] = sim_rates(year, frac, pv, cues)
    s = cache[key]
    t = target.loc[year] if year in target.index.get_level_values(0) else None
    if t is None or len(t) == 0:
        return 0.0, 0
    err = [(s[e] - v) ** 2 for e, v in t.items() if e in s]
    return float(np.sum(err)), len(err)


def fit(train, cues, cache, prior_pv, fit_pv=False):
    tgt = human_rates(train)
    best = None
    for frac in FRAC_GRID:
        pvs, total, n = {}, 0.0, 0
        for y in YEARS:
            grid = PV_GRID if fit_pv else [prior_pv[y]]
            ls = [(loss(y, frac, pv, tgt, cues, cache), pv) for pv in grid]
            (l, k), pv = min(ls, key=lambda z: (z[0][0], abs(z[1] - 0.5)))
            pvs[y], total, n = pv, total + l, n + k
        if best is None or total < best[0]:
            best = (total, frac, pvs, n)
    return best[1], best[2]


def score(df, frac, pvs, cues, cache):
    tgt = human_rates(df)
    tot = n = 0
    for y in YEARS:
        l, k = loss(y, frac, pvs[y], tgt, cues, cache)
        tot, n = tot + l, n + k
    return (tot / n) ** 0.5 if n else float("nan")


def split(df, seed=2026):
    rng = random.Random(seed)
    train_ids = []
    for y, g in df.groupby("academic_year"):
        ids = sorted(g.participant_id.unique())
        rng.shuffle(ids)
        train_ids += ids[: len(ids) // 2]
    return df[df.participant_id.isin(train_ids)], df[~df.participant_id.isin(train_ids)]


def read_responses(path, eval_ids):
    if path.endswith(".jsonl"):
        rows = [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()]
        df = pd.DataFrame(rows)
        from_dept = df["department"].astype(str).str.extract(r"^Year ([1-4])")[0]
        df["academic_year"] = df["academic_year"].fillna(from_dept) if "academic_year" in df else from_dept
    else:
        df = pd.read_csv(path)
    df = df.dropna(subset=["academic_year"]).assign(academic_year=lambda d: d.academic_year.astype(int))
    df = df[df.email_id.astype(int).isin(eval_ids) & df.academic_year.isin(YEARS)]
    return df.assign(email_id=df.email_id.astype(int))[["participant_id", "academic_year", "email_id", "answer"]]


def synthetic(cues, frac, pvs, per_year=8, seed=7):
    """Fake human responses drawn from the simulator itself at known (frac, pvs)."""
    rng = random.Random(seed)
    rows = []
    for y in YEARS:
        rates = sim_rates(y, frac, pvs[y], cues, seed=seed)
        for p in range(per_year):
            for eid, r in rates.items():
                rows.append(dict(participant_id=f"y{y}p{p}", academic_year=y, email_id=eid,
                                 answer="legitimate" if rng.random() < r else "phishing"))
    return pd.DataFrame(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--responses", help="quiz responses (.jsonl) or CSV")
    ap.add_argument("--selftest", action="store_true", help="recover known values from synthetic responses")
    ap.add_argument("--set", default=SET, help="evaluation set CSV (default: the Turing-test quiz set)")
    ap.add_argument("--cache", default=CACHE, help="cue cache for that set")
    ap.add_argument("--fit-pv", action="store_true", help="also fit per-year perceived vulnerability (weakly identifiable, see docstring)")
    a = ap.parse_args()
    emails, cues = load_cues(a.set, a.cache)
    prior_frac = YEAR_GROUPS[NAME[1]]["threshold_frac"]
    prior_pv = {int(p["academic_year"]): p["perceived_vulnerability"] for p in YEAR_GROUPS.values()}

    if a.selftest and a.set == SET and os.path.exists(QUIZ):
        # Mirror the real design: participants answer only the 30 quiz emails, not all 110.
        quiz_ids = {int(i["email_id"]) for i in json.load(open(QUIZ, encoding="utf-8"))}
        cues = {e: c for e, c in cues.items() if e in quiz_ids}
    if a.selftest:
        true_frac = 0.40
        true_pv = {1: 0.20, 2: 0.40, 3: 0.60, 4: 0.80} if a.fit_pv else dict(prior_pv)
        df = synthetic(cues, true_frac, true_pv)
        print(f"selftest: synthetic responses from threshold_frac={true_frac}, PV={true_pv}")
    elif a.responses:
        df = read_responses(a.responses, set(cues))
    else:
        ap.error("give --responses or --selftest")

    cues = {e: c for e, c in cues.items() if e in set(df.email_id)}   # simulate answered emails only
    counts = df.groupby("academic_year").participant_id.nunique().to_dict()
    print(f"participants per year: {counts}; answers: {len(df)}")
    if min(counts.get(y, 0) for y in YEARS) < 2:
        sys.exit("need at least 2 participants in every year to split train / held-out")
    train, test = split(df)
    cache = {}
    frac, pvs = fit(train, cues, cache, prior_pv, fit_pv=a.fit_pv)
    rep = {
        "fitted": {"threshold_frac": float(frac), "perceived_vulnerability": {NAME[y]: float(v) for y, v in pvs.items()}},
        "prior": {"threshold_frac": prior_frac, "perceived_vulnerability": {NAME[y]: v for y, v in prior_pv.items()}},
        "rmse_train_fitted": score(train, frac, pvs, cues, cache),
        "rmse_heldout_fitted": score(test, frac, pvs, cues, cache),
        "rmse_heldout_prior": score(test, prior_frac, prior_pv, cues, cache),
        "participants": {"train": int(train.participant_id.nunique()), "heldout": int(test.participant_id.nunique())},
    }
    rep["fit_pv"] = bool(a.fit_pv)
    rep["adopt"] = rep["rmse_heldout_fitted"] < rep["rmse_heldout_prior"]
    if a.fit_pv:
        rep["warning"] = "perceived vulnerability is weakly identifiable at this sample size; see the docstring"

    print(json.dumps(rep, indent=1))
    os.makedirs("results", exist_ok=True)
    out = ("results/student_calibration_selftest" + ("_pv" if a.fit_pv else "") + ".json") if a.selftest         else "results/student_calibration.json"
    json.dump(rep, open(out, "w"), indent=1)
    print("wrote", out)


if __name__ == "__main__":
    main()
