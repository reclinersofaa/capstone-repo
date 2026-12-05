"""Extract cues for, and run the 32-student cohort on, the sanitized Turing-test set.

Reads   data/processed/turing_eval_set.csv     (scripts/build_turing_set.py: 100 student V-Triad
                                                phishing + 10 genuine)
Cache   data/cue_cache_turing/gemma4-12b/      (genuine emails copied from the student slice; the
                                                100 new emails extracted here with the v3.1 prompt
                                                and gemma4:12b, once)
Writes  results/turing_eval_results.csv        (110 emails x 32 students x 5 hours = 17,600 rows)
        results/turing_eval_summary.md

The v3.1 benchmark cache (data/cue_cache_v3/) is never read or written by this script.

    .venv/Scripts/python.exe scripts/run_turing_eval.py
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

SET = "data/processed/turing_eval_set.csv"
CACHE = "data/cue_cache_turing/gemma4-12b"
OUT = "results/turing_eval_results.csv"
SUMMARY = "results/turing_eval_summary.md"
QUIZ = "showcase/quiz_items.json"


def pct(x):
    return f"{x:.1%}"


def main():
    res = run_simulation_v2(emails_csv=SET, seed=42, population="students", cache_dir=CACHE,
                            extractor="ollama_v3", ollama_model="gemma4:12b")
    res.to_csv(OUT, index=False)
    res["c"] = (res.decision == "clicked").astype(int)

    emails = pd.read_csv(SET, keep_default_na=False)
    x = OllamaExtractorV3(cache_dir=CACHE)
    emails["cues"] = [json.loads(x.cache_file(*x._fields(r)).read_text()) for _, r in emails.iterrows()]
    emails["n_cues"] = emails.cues.map(len)
    e = emails.set_index("email_id")
    per = res.groupby("email_id").c.mean().rename("sim_click").to_frame().join(
        e[["source", "actual_class", "subject", "cues", "n_cues", "vtriad_tactic", "requested_action"]])
    per_year = res.pivot_table(index="email_id", columns="group", values="c", aggfunc="mean")
    ph, bn = res[res.actual_class == 1], res[res.actual_class == 0]
    new = per[per.source == "student_vtriad"]
    hours = sorted(res.workday_hour.unique())
    by_hour = ph.groupby("workday_hour").c.mean()
    quiz_ids = set()
    if os.path.exists(QUIZ):
        quiz_ids = {int(i["email_id"]) for i in json.load(open(QUIZ, encoding="utf-8"))}

    L = ["# Turing-test set: 32-student simulation", "",
         f"{len(emails)} emails ({int(emails.actual_class.sum())} student V-Triad phishing, "
         f"{int((emails.actual_class == 0).sum())} genuine) x 32 students x {len(hours)} hours = {len(res):,} decisions. "
         "Click rate = share of decisions where the student did not report. Sanitized with "
         "scripts/build_turing_set.py (fictional institution and companies).", "",
         f"- Phishing click rate: **{pct(ph.c.mean())}**; genuine emails reported (false positives): **{pct(1 - bn.c.mean())}**",
         f"- Mean cues per phishing email: {new.n_cues.mean():.2f} (0 cues: {(new.n_cues == 0).sum()}, "
         f"4+ cues: {(new.n_cues >= 4).sum()})",
         f"- {int(hours[0])}:00 -> {int(hours[-1])}:00 phishing click rate: {pct(by_hour.iloc[0])} -> {pct(by_hour.iloc[-1])}",
         "", "## Phishing click rate by year", "", "| Year group | all 100 | quiz 20 |", "|---|---:|---:|"]
    qph = ph[ph.email_id.isin(quiz_ids)]
    for g, v in ph.groupby("group").c.mean().items():
        q = qph[qph.group == g].c.mean() if len(qph) else float("nan")
        L.append(f"| {g} | {pct(v)} | {pct(q)} |")
    L += ["", "## By V-Triad tactic and requested action (phishing only)", "",
          "| tactic | n | mean cues | sim click |", "|---|---:|---:|---:|"]
    for t, g in new.groupby("vtriad_tactic"):
        L.append(f"| {t} | {len(g)} | {g.n_cues.mean():.2f} | {pct(g.sim_click.mean())} |")
    L += ["", "| requested action | n | mean cues | sim click |", "|---|---:|---:|---:|"]
    for t, g in new.groupby("requested_action"):
        L.append(f"| {t} | {len(g)} | {g.n_cues.mean():.2f} | {pct(g.sim_click.mean())} |")
    L += ["", "## Cue frequency (100 phishing)", ""]
    L += [f"- {c}: {n}" for c, n in pd.Series([c for cs in new.cues for c in cs]).value_counts().items()]
    years = list(per_year.columns)
    L += ["", "## Per email (Q = in the quiz)", "",
          "| id | Q | label | tactic | cues | n | sim click | " + " | ".join(y.split(" (")[0] for y in years) + " | subject |",
          "|---|---|---|---|---|---:|---:|" + "---:|" * len(years) + "---|"]
    for i, r in per.sort_values(["actual_class", "sim_click"], ascending=[False, False]).iterrows():
        ys = " | ".join(f"{per_year.loc[i, y]:.0%}" for y in years)
        L.append(f"| {i} | {'Q' if i in quiz_ids else ''} | {'phish' if r.actual_class else 'genuine'} | "
                 f"{r.vtriad_tactic or '-'} | {', '.join(c.replace('suspicious_', 's_') for c in r.cues) or '-'} | "
                 f"{r.n_cues} | {r.sim_click:.0%} | {ys} | {r.subject[:55]} |")
    open(SUMMARY, "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("\n".join(L[:40]))


if __name__ == "__main__":
    main()
