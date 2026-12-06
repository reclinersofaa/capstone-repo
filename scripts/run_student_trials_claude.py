"""Robustness check: the 4-source student benchmark with Claude Sonnet 5.5 as the cue extractor.

Same 332 emails (data/processed/student_trials_set.csv, built by scripts/run_student_trials.py), same v3.1
prompt and parser, same 32 students and seed; only the extractor changes. Cues go to their own cache,
data/cue_cache_student_trials/claude-sonnet-5-5. The simulation only starts when every email has cached cues
(a missing one would otherwise be extracted by the default local model and mix two extractors).

Writes results/student_trials_claude_results.csv and results/student_trials_claude_summary.md (side by side
with the gemma4:12b run in results/student_trials_results.csv).

    .venv/Scripts/python.exe scripts/run_student_trials_claude.py
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "scripts"))
os.chdir(ROOT)

import pandas as pd  # noqa: E402
from src.agent_v2 import run_simulation_v2  # noqa: E402
from src.claude_extractor import ClaudeExtractorV3  # noqa: E402
from src.ollama_extractor import OllamaExtractorV3  # noqa: E402
from run_student_trials import CACHE as GEMMA_CACHE, ORDER, SET, boot_ci  # noqa: E402

MODEL = "claude-sonnet-5-5"
CACHE = f"data/cue_cache_student_trials/{MODEL}"
OUT, SUMMARY = "results/student_trials_claude_results.csv", "results/student_trials_claude_summary.md"
GEMMA_OUT = "results/student_trials_results.csv"


def cues_for(emails, cache):
    x = OllamaExtractorV3(cache_dir=cache)
    return [json.loads(x.cache_file(*x._fields(r)).read_text()) for _, r in emails.iterrows()]


def rates(res):
    res = res.assign(c=(res.decision == "clicked").astype(int))
    out = {}
    for s, _ in ORDER:
        pe = res[res.source == s].groupby("email_id").c.mean()
        by = res[res.source == s].groupby("group").c.mean()
        if s == "student_benign":
            pe, by = 1 - pe, 1 - by
        out[s] = (pe, by)
    return out


def main():
    emails = pd.read_csv(SET, keep_default_na=False)
    x = ClaudeExtractorV3(model=MODEL, cache_dir=CACHE)
    x.extract_batch(emails)
    missing = [r.email_id for _, r in emails.iterrows() if not x.cache_file(*x._fields(r)).exists()]
    if missing:
        sys.exit(f"{len(missing)} emails have no Claude cues (failed: {x.failed}); not simulating")

    res = run_simulation_v2(emails_csv=SET, seed=42, population="students", cache_dir=CACHE,
                            extractor="ollama_v3", ollama_model="gemma4:12b")   # all cached: no model is called
    res.to_csv(OUT, index=False)
    emails["claude"] = cues_for(emails, CACHE)
    emails["gemma"] = cues_for(emails, GEMMA_CACHE)
    rc, rg = rates(res), rates(pd.read_csv(GEMMA_OUT))
    years = sorted(res.group.unique())

    L = ["# Student benchmark with Claude Sonnet 5.5 as extractor (vs gemma4:12b)", "",
         f"Same {len(emails)} emails, v3.1 prompt, 32 students, seed 42; only the cue extractor differs. "
         "Phishing: click rate. Genuine: share of decisions where the email was reported (false positive). "
         "95% CIs bootstrap the emails.", "",
         "| source | n | mean cues gemma | mean cues Claude | 4+ cues gemma | 4+ cues Claude | rate gemma | "
         "rate Claude | 95% CI Claude |", "|---|---:|---:|---:|---:|---:|---:|---:|---|"]
    for s, label in ORDER:
        e = emails[emails.source == s]
        ng, nc = e.gemma.map(len), e.claude.map(len)
        lo, hi = boot_ci(rc[s][0])
        L.append(f"| {label} | {len(e)} | {ng.mean():.2f} | {nc.mean():.2f} | {(ng >= 4).sum()} | {(nc >= 4).sum()} | "
                 f"{rg[s][0].mean():.1%} | {rc[s][0].mean():.1%} | {lo:.1%}-{hi:.1%} |")
    L += ["", "## By year, Claude extractor (gemma in brackets)", "",
          "| source | " + " | ".join(y.split(" (")[0] for y in years) + " |", "|---|" + "---:|" * len(years)]
    for s, label in ORDER:
        L.append(f"| {label} | " + " | ".join(f"{rc[s][1][y]:.1%} ({rg[s][1][y]:.1%})" for y in years) + " |")
    L += ["", "## Cue frequency by source (Claude | gemma)", ""]
    for s, label in ORDER:
        e = emails[emails.source == s]
        vc = pd.Series([c for cs in e.claude for c in cs]).value_counts()
        vg = pd.Series([c for cs in e.gemma for c in cs]).value_counts()
        cues = sorted(set(vc.index) | set(vg.index), key=lambda c: -vc.get(c, 0))
        L.append(f"- {label}: " + (", ".join(f"{c} {vc.get(c, 0)}|{vg.get(c, 0)}" for c in cues) or "none"))
    b = emails[emails.source == "student_benign"]
    L += ["", "## Genuine emails with any Claude cue", ""]
    L += [f"- {r.email_id}: {', '.join(r.claude)} | {r.subject[:70]}" for r in b.itertuples() if r.claude] or ["- none"]
    open(SUMMARY, "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
