"""
run_v3.py â€” v3 testing phase end-to-end: extract (v3 rules) -> simulate -> compare.

    .venv/Scripts/python.exe scripts/run_v3.py

Reads   data/processed/master_emails_v3.csv
Writes  data/cue_cache_v3/gemma4-12b/        (new cache; v2 cache untouched)
        data/simulation_results_v3.csv        (v2 results untouched)
        data/processed/_robustness_subsample_v3.csv
        results/v3_comparison.json, results/v3_comparison.md

Same tests as notebooks/06 (per-source cues -> click, Spearman, benign FPR, within-agent
workday effect, fatigue tertiles, 7-config robustness), plus an EMAIL-LEVEL bootstrap
(the email is the unit of independence, not the 160 decisions it receives).

Population (Dec 2026): the 32-agent B.Tech CS student cohort (src/scenarios.py YEAR_GROUPS,
8am-4pm). Robustness includes the perceived-vulnerability weight lambda_PV in {0.30, 0.50, 0.70}
(0.70 = the main run), with per-year click rates, because student PMT studies find perceived
susceptibility a weak predictor. The earlier 30-employee corporate run is archived as
data/simulation_results_v3_corporate.csv and results/v3_comparison_corporate.{md,json}.
"""
import contextlib
import io
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)

import numpy as np
import pandas as pd
import src.agent_v2 as v2
from src.agent_v2 import run_simulation_v2
from src.cue_rules_v3 import VALID_CUES_V3

MASTER = "data/processed/master_emails_v3.csv"
CACHE = "data/cue_cache_v3/gemma4-12b"
RESULTS = "data/simulation_results_v3.csv"
SUB = "data/processed/_robustness_subsample_v3.csv"
OLD = "data/simulation_results_v2.csv"
HL = "hybrid_vtriad"
KW = dict(population="students", cache_dir=CACHE, extractor="ollama_v3", ollama_model="gemma4:12b")


def per_source(df):
    df = df.assign(clicked=(df.decision == "clicked").astype(int))
    ph = df[df.actual_class == 1]
    cues = df.drop_duplicates("email_id").groupby("source")["cues_extracted"].mean()
    click = ph.groupby("source")["clicked"].mean()
    t = pd.DataFrame({"avg_cues": cues[click.index], "click_rate": click}).sort_values("click_rate", ascending=False)
    t["rank"] = np.arange(1, len(t) + 1)
    return t


def bootstrap(df, B=2000, seed=0):
    """Resample EMAILS within each source; per-email click rate is the unit."""
    df = df.assign(clicked=(df.decision == "clicked").astype(int))
    pe = df[df.actual_class == 1].groupby(["source", "email_id"])["clicked"].mean()
    rng = np.random.default_rng(seed)
    groups = {s: g.values for s, g in pe.groupby(level=0)}
    draws = {s: np.array([rng.choice(v, len(v)).mean() for _ in range(B)]) for s, v in groups.items()}
    D = pd.DataFrame(draws)
    ranks = (-D).rank(axis=1, method="min")
    out = {s: {"ci_lo": float(np.percentile(D[s], 2.5)), "ci_hi": float(np.percentile(D[s], 97.5)),
               "p_rank1": float((ranks[s] == 1).mean()), "rank_mode": int(ranks[s].mode()[0])} for s in D}
    top = D.idxmax(axis=1).value_counts(normalize=True).to_dict()
    return out, top, D


def robustness():
    emails = pd.read_csv(MASTER, keep_default_na=False)
    emails.groupby("source", group_keys=False).apply(lambda g: g.head(40)).reset_index(drop=True).to_csv(SUB, index=False)

    def _run(seed=42, **over):
        saved = {k: getattr(v2, k) for k in over}
        for k, val in over.items():
            setattr(v2, k, val)
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                d = run_simulation_v2(emails_csv=SUB, seed=seed, **KW)
        finally:
            for k, val in saved.items():
                setattr(v2, k, val)
        d["c"] = (d.decision == "clicked").astype(int)
        p = d[d.actual_class == 1]
        r = p.groupby("source")["c"].mean()
        pv_ = p.pivot_table("c", "agent_id", "workday_hour")
        rank = int((-r).rank(method="min").get(HL, np.nan))
        yr = p.groupby("group")["c"].mean() if "group" in p else pd.Series(dtype=float)
        ys = {f"y{i + 1}_click": float(v) for i, v in enumerate(yr.sort_index().values)}
        return dict(top_source=r.idxmax(), vtriad_click=float(r.get(HL, np.nan)), vtriad_rank=rank, **ys,
                    within_delta=float((pv_[pv_.columns.max()] - pv_[pv_.columns.min()]).mean()), FPR=float(1 - d[d.actual_class == 0]["c"].mean()))

    rows = []
    for s in [42, 1, 7]:
        rows.append({"test": f"seed={s}", **_run(seed=s)})
    for K in [1.0, 3.0]:
        rows.append({"test": f"drift K={K}", **_run(THRESHOLD_DRIFT_K=K)})
    for lp in [0.3, 0.5, 0.7]:   # 0.7 is the main-run value; listed explicitly for the sweep
        rows.append({"test": f"lambda_PV={lp}", **_run(FPL_LAMBDA_PV=lp)})
    return pd.DataFrame(rows)


def main():
    t0 = time.time()
    print("== step 4: extraction + simulation (v3 rules) ==", flush=True)
    res = run_simulation_v2(emails_csv=MASTER, seed=42, **KW)
    res.to_csv(RESULTS, index=False)
    print(f"saved {RESULTS} ({len(res):,} rows) after {(time.time()-t0)/60:.1f} min", flush=True)

    print("== comparison ==", flush=True)
    res["clicked"] = (res.decision == "clicked").astype(int)
    ph, bn = res[res.actual_class == 1], res[res.actual_class == 0]
    t3 = per_source(res)
    rho = t3.avg_cues.rank().corr(t3.click_rate.rank())
    piv = ph.pivot_table("clicked", "agent_id", "workday_hour")
    delta = piv[piv.columns.max()] - piv[piv.columns.min()]   # first vs last hour of the day
    tert = ph.assign(f=pd.qcut(ph.total_fatigue, 3, labels=["Low", "Medium", "High"])).groupby("f", observed=True)["clicked"].mean()
    boot, top_share, _ = bootstrap(res)

    emails = pd.read_csv(MASTER, keep_default_na=False)
    # per-cue prevalence by source (emails, not decisions)
    from src.ollama_extractor import OllamaExtractorV3
    x = OllamaExtractorV3(cache_dir=CACHE)
    emails["cues"] = [json.loads(x.cache_file(*x._fields(r)).read_text()) for _, r in emails.iterrows()]
    prev = pd.DataFrame({c: emails.groupby("source")["cues"].apply(lambda s: np.mean([c in v for v in s])) for c in VALID_CUES_V3})
    att = emails[emails.attachments != ""]
    att_detect = att.groupby("source")["cues"].apply(lambda s: np.mean(["suspicious_attachment" in v for v in s]))
    ben_any = float((emails[emails.actual_class == 0].cues.map(len) > 0).mean())

    t2 = per_source(pd.read_csv(OLD)) if os.path.exists(OLD) else None
    print("robustness (7 configs)...", flush=True)
    rob = robustness()

    tbl = t3.copy()
    for s in tbl.index:
        tbl.loc[s, "ci_lo"], tbl.loc[s, "ci_hi"] = boot[s]["ci_lo"], boot[s]["ci_hi"]
        tbl.loc[s, "p_rank1"] = boot[s]["p_rank1"]
        if t2 is not None:
            tbl.loc[s, "v2_click"], tbl.loc[s, "v2_rank"], tbl.loc[s, "v2_cues"] = t2.loc[s, "click_rate"], t2.loc[s, "rank"], t2.loc[s, "avg_cues"]
    summary = {
        "top_source": t3.index[0], "vtriad_rank": int(t3.loc[HL, "rank"]),
        "benign_FPR": float(1 - bn.clicked.mean()), "benign_emails_with_any_cue": ben_any,
        "within_agent_workday_delta": float(delta.mean()), "workday_positive_agents": f"{int((delta>0).sum())}/{len(delta)}",
        "spearman_cues_click": float(rho), "fatigue_tertiles": tert.round(4).to_dict(),
        "bootstrap_top_source_share": top_share, "decisions": len(res), "emails": int(res.email_id.nunique()),
        "minutes": round((time.time() - t0) / 60, 1),
    }
    out = {"summary": summary, "per_source": tbl.reset_index().to_dict("records"),
           "cue_prevalence_by_source": prev.round(3).reset_index().to_dict("records"),
           "attachment_detection_by_source": att_detect.round(3).to_dict(),
           "robustness": rob.to_dict("records")}
    json.dump(out, open("results/v3_comparison.json", "w"), indent=1, default=str)

    md = ["# v3 comparison (new links + attachments + 10-cue rules)\n",
          "```\n" + tbl.round(3).to_string() + "\n```", "\n## summary\n", "```", json.dumps(summary, indent=1, default=str), "```",
          "\n## cue prevalence by source (share of emails)\n", "```\n" + prev.round(2).to_string() + "\n```",
          "\n## suspicious_attachment detection among emails WITH an attachment\n", "```\n" + att_detect.round(3).to_string() + "\n```",
          "\n## robustness (40/source subsample)\n", "```\n" + rob.round(3).to_string(index=False) + "\n```"]
    open("results/v3_comparison.md", "w", encoding="utf-8").write("\n".join(md))
    print("\n".join(md), flush=True)


def charts():
    """results/v3_cues_vs_click.png + results/v3_click_by_source.png from simulation_results_v3.csv."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    t = per_source(pd.read_csv(RESULTS))
    col = lambda s: "#c0392b" if s == HL else "#7f8c8d"
    fig, ax = plt.subplots(figsize=(8.5, 6))
    for s in t.index:
        ax.scatter(t.avg_cues[s], t.click_rate[s], s=190, color=col(s), zorder=3, edgecolor="white", linewidth=1.5)
        ax.annotate(s, (t.avg_cues[s], t.click_rate[s]), xytext=(7, 7), textcoords="offset points",
                    fontsize=10, fontweight=("bold" if s == HL else "normal"))
    ax.set_xlabel("Avg detectable cues per email (v3 rules, 10 cues)")
    ax.set_ylabel("Phishing click rate")
    ax.set_title("v3: fewer detectable cues -> more clicks. V-Triad (red) second of seven, behind ceas08.")
    ax.grid(alpha=0.3)
    plt.tight_layout(); plt.savefig("results/v3_cues_vs_click.png", dpi=150); plt.close()
    o = t.click_rate.sort_values()
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.barh(o.index, o.values, color=[col(s) for s in o.index])
    for s, v in o.items():
        ax.text(v + 0.008, s, f"{v:.0%}", va="center", fontsize=9)
    ax.set_xlim(0, 1); ax.set_xlabel("phishing click rate"); ax.set_title("v3: phishing click rate by source (V-Triad in red)")
    plt.tight_layout(); plt.savefig("results/v3_click_by_source.png", dpi=150); plt.close()
    print("charts -> results/v3_cues_vs_click.png, results/v3_click_by_source.png")


if __name__ == "__main__":
    if "--charts-only" in sys.argv:
        charts()
    else:
        main()
        charts()
