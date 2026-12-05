"""Run the 32-student cohort on the 30-email Student & Placement slice.

Reads   data/processed/student_eval_set.csv   (scripts/build_student_eval_set.py)
Cache   data/cue_cache_student/gemma4-12b/     (corpus emails copied from the v3.1 cache;
                                                the 10 new emails extracted here, once)
Writes  results/student_eval_results.csv       (30 emails x 32 students x 5 hours = 4,800 rows)
        results/student_eval_summary.md

The v3.1 benchmark cache (data/cue_cache_v3/) is never read for writing by this script.

    .venv/Scripts/python.exe scripts/run_student_eval.py
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)

import pandas as pd  # noqa: E402
from src.agent_v2 import run_simulation_v2  # noqa: E402
from src.ollama_extractor import OllamaExtractorV3  # noqa: E402

SET = "data/processed/student_eval_set.csv"
CACHE = "data/cue_cache_student/gemma4-12b"
OUT = "results/student_eval_results.csv"
SUMMARY = "results/student_eval_summary.md"


def main():
    res = run_simulation_v2(emails_csv=SET, seed=42, population="students", cache_dir=CACHE,
                            extractor="ollama_v3", ollama_model="gemma4:12b")
    res.to_csv(OUT, index=False)
    res["c"] = (res.decision == "clicked").astype(int)

    emails = pd.read_csv(SET, keep_default_na=False)
    x = OllamaExtractorV3(cache_dir=CACHE)
    emails["cues"] = [json.loads(x.cache_file(*x._fields(r)).read_text()) for _, r in emails.iterrows()]
    per_email = (res.groupby("email_id").c.mean().rename("sim_click").to_frame()
                 .join(emails.set_index("email_id")[["source", "actual_class", "subject", "cues"]]))
    per_email["n_cues"] = per_email.cues.map(len)
    ph, bn = res[res.actual_class == 1], res[res.actual_class == 0]
    by_year = ph.groupby("group").c.mean()
    hours = sorted(res.workday_hour.unique())
    by_hour = ph.groupby("workday_hour").c.mean()
    new = per_email[per_email.index > 9000]

    L = ["# Student & Placement slice: 32-student simulation", "",
         f"30 emails ({int(emails.actual_class.sum())} phishing, {int((emails.actual_class == 0).sum())} genuine) x 32 students "
         f"x 5 hours = {len(res):,} decisions. Click rate = share of decisions where the student did not report.", "",
         f"- Phishing click rate: **{ph.c.mean():.1%}**; genuine emails reported (false positives): **{1 - bn.c.mean():.1%}**",
         f"- {int(hours[0])}:00 -> {int(hours[-1])}:00 phishing click rate: {by_hour.iloc[0]:.1%} -> {by_hour.iloc[-1]:.1%}",
         "", "## Phishing click rate by year", "", "| Year group | click rate |", "|---|---:|"]
    L += [f"| {g} | {v:.1%} |" for g, v in by_year.items()]
    L += ["", "## Per email (sorted by simulated click rate)", "",
          "| id | source | label | cues | sim click | subject |", "|---|---|---|---:|---:|---|"]
    for i, r in per_email.sort_values("sim_click", ascending=False).iterrows():
        L.append(f"| {i} | {r.source} | {'phish' if r.actual_class else 'genuine'} | {r.n_cues} | {r.sim_click:.0%} | {r.subject[:60]} |")
    L += ["", "## Cues extracted for the 10 new student emails", ""]
    L += [f"- {i} ({r.source}): {', '.join(r.cues) or 'none'}" for i, r in new.iterrows()]
    open(SUMMARY, "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
