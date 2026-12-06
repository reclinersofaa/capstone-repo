"""32-student run on the balanced 4-source student benchmark.

Set (written to data/processed/student_trials_set.csv):
  student_vtriad     100  sanitized student V-Triad phishing (turing_eval_set.csv, ids 9101-9200)
  student_plain_llm  100  naive plain-LLM phishing on the same 100 scenarios (student_matched_sets.csv,
                          ids 9201-9300; scripts/build_student_matched_sets.py)
  phishbowl           62  student-targeted Phish Bowl emails, verbatim from master_emails_v3.csv (ids
                          hand-picked in student_trials.csv; its 8 rows with ids < 1000 came from an older
                          corpus and are not used)
  student_benign      70  genuine Halvorix campus mail: 10 from turing_eval_set.csv + 60 from
                          student_matched_sets.csv (ids 9301-9360)

Cache: data/cue_cache_student_trials/gemma4-12b. Cue files that already exist for an email are COPIED in
(from data/cue_cache_v3/gemma4-12b, read-only, and data/cue_cache_turing/gemma4-12b); the 160 new emails are
extracted straight into this cache (v3.1 prompt, gemma4:12b). Files belonging to no row are removed.
Neither the v3 cache nor the live quiz (turing_eval_set.csv, quiz_items.json) is written.

    .venv/Scripts/python.exe scripts/run_student_trials.py
"""
import json
import os
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from src.agent_v2 import run_simulation_v2  # noqa: E402
from src.ollama_extractor import OllamaExtractorV3  # noqa: E402

PHISHBOWL_IDS = [
    1128, 1129, 1130, 1131, 1132, 1133, 1134, 1135, 1136, 1137, 1140, 1141, 1142, 1146, 1147, 1148,
    1150, 1152, 1153, 1154, 1155, 1157, 1158, 1159, 1163, 1164, 1165, 1166, 1167, 1168, 1169, 1170,
    1173, 1174, 1175, 1176, 1178, 1179, 1180, 1181, 1182, 1184, 1185, 1186, 1187, 1190, 1192, 1193,
    1195, 1196, 1197, 1200, 1201, 1202, 1206, 1207, 1208, 1209, 1210, 1212, 1214, 1215]
V3, TURING, MATCHED = ("data/processed/master_emails_v3.csv", "data/processed/turing_eval_set.csv",
                       "data/processed/student_matched_sets.csv")
V3_CACHE, TURING_CACHE = "data/cue_cache_v3/gemma4-12b", "data/cue_cache_turing/gemma4-12b"
SET, CACHE = "data/processed/student_trials_set.csv", "data/cue_cache_student_trials/gemma4-12b"
OUT, SUMMARY = "results/student_trials_results.csv", "results/student_trials_summary.md"
ORDER = [("student_vtriad", "Student V-Triad (AI + persuasion)"),
         ("student_plain_llm", "Student plain LLM (naive AI)"),
         ("phishbowl", "Student Phish Bowl (real)"),
         ("student_benign", "Genuine Halvorix")]
SIZES = {"student_vtriad": 100, "student_plain_llm": 100, "phishbowl": 62, "student_benign": 70}


def build():
    v3 = pd.read_csv(V3, keep_default_na=False)
    pb = v3[v3.email_id.isin(PHISHBOWL_IDS)]
    tu = pd.read_csv(TURING, keep_default_na=False)
    mt = pd.read_csv(MATCHED, keep_default_na=False)
    df = pd.concat([tu, mt, pb], ignore_index=True).fillna("")
    df["raw_id"] = df.raw_id.replace("", 0).astype(int)
    assert df.email_id.is_unique and df.source.value_counts().to_dict() == SIZES
    with open(SET, "w", encoding="utf-8", newline="") as f:   # LF only: cache keys hash the text
        df.to_csv(f, index=False)

    os.makedirs(CACHE, exist_ok=True)
    dst = OllamaExtractorV3(cache_dir=CACHE)
    srcs = [OllamaExtractorV3(cache_dir=V3_CACHE), OllamaExtractorV3(cache_dir=TURING_CACHE)]
    keep = set()
    for _, r in df.iterrows():
        f = dst.cache_file(*dst._fields(r))
        keep.add(f.name)
        if not f.exists():
            for s in srcs:
                g = s.cache_file(*s._fields(r))
                if g.exists():
                    shutil.copyfile(g, f)
                    break
    for name in os.listdir(CACHE):
        if name.startswith("cue_") and name not in keep:
            os.remove(os.path.join(CACHE, name))
    return df


def boot_ci(per_email, n=4000, seed=0):
    """95% CI of the mean over emails (emails resampled with replacement)."""
    rng = np.random.default_rng(seed)
    v = per_email.to_numpy()
    m = rng.choice(v, size=(n, len(v)), replace=True).mean(axis=1)
    return np.percentile(m, 2.5), np.percentile(m, 97.5)


def main():
    emails = build()
    res = run_simulation_v2(emails_csv=SET, seed=42, population="students", cache_dir=CACHE,
                            extractor="ollama_v3", ollama_model="gemma4:12b")
    res.to_csv(OUT, index=False)
    res["c"] = (res.decision == "clicked").astype(int)
    x = OllamaExtractorV3(cache_dir=CACHE)
    emails["cues"] = [json.loads(x.cache_file(*x._fields(r)).read_text()) for _, r in emails.iterrows()]
    emails["n_cues"] = emails.cues.map(len)
    years = sorted(res.group.unique())

    L = ["# Student benchmark: 4-source, 32-student simulation", "",
         f"{len(emails)} emails x 32 students x {res.workday_hour.nunique()} hours = {len(res):,} decisions "
         "(seed 42; cues: gemma4:12b, v3.1 prompt). Phishing rows: click rate = share of decisions where the "
         "student did not report. Genuine row: share of decisions where the student REPORTED the email "
         "(false-positive rate). 95% CIs bootstrap the emails (4,000 resamples).", "",
         "| source | n | mean cues | 0 cues | 4+ cues | rate | 95% CI |", "|---|---:|---:|---:|---:|---:|---|"]
    for s, label in ORDER:
        e = emails[emails.source == s]
        pe = res[res.source == s].groupby("email_id").c.mean()
        if s == "student_benign":
            pe, kind = 1 - pe, "reported (FP)"
        else:
            kind = "clicked"
        lo, hi = boot_ci(pe)
        L.append(f"| {label} | {len(e)} | {e.n_cues.mean():.2f} | {(e.n_cues == 0).sum()} | "
                 f"{(e.n_cues >= 4).sum()} | {pe.mean():.1%} {kind} | {lo:.1%}-{hi:.1%} |")
    L += ["", "## By year (phishing: click rate; genuine: false-positive rate)", "",
          "| source | " + " | ".join(y.split(" (")[0] for y in years) + " | Y1-Y4 |",
          "|---|" + "---:|" * (len(years) + 1)]
    for s, label in ORDER:
        g = res[res.source == s].groupby("group").c.mean()
        if s == "student_benign":
            g = 1 - g
        L.append(f"| {label} | " + " | ".join(f"{g[y]:.1%}" for y in years)
                 + f" | {(g[years[0]] - g[years[-1]]) * 100:+.1f} pp |")
    b = emails[emails.source == "student_benign"]
    flagged = b[b.n_cues > 0]
    L += ["", "## Genuine emails with any extracted cue", "",
          f"{len(flagged)} of {len(b)} genuine emails got at least one cue."]
    L += [f"- {r.email_id}: {', '.join(r.cues)} | {r.subject[:70]}" for r in flagged.itertuples()]
    L += ["", "## Cue frequency by source", ""]
    for s, label in ORDER:
        vc = pd.Series([c for cs in emails[emails.source == s].cues for c in cs]).value_counts()
        L.append(f"- {label}: " + (", ".join(f"{c} {n}" for c, n in vc.items()) or "none"))
    open(SUMMARY, "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
