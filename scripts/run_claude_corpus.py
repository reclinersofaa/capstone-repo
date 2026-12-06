"""Full v3.1 corpus (1,595 emails) through Claude Sonnet 5.5, hard-capped at $3, then the 32 students re-scored.

1. Estimate: exact input tokens from the free count_tokens endpoint -> results/claude_corpus_estimate.json.
   Stops if even the all-cache-hits projection is not under the cap.
2. Extract with src/claude_extractor.ClaudeBatchExtractor (Message Batches, cached rule block, thinking off,
   structured JSON, max_tokens 300) into data/cue_cache_claude/claude-sonnet-5-5/. Every batch's exact
   tokens and USD go to results/claude_batch_ledger.jsonl; the run stops cleanly before the cap.
3. Only if every email has Claude cues: simulate the 32 students on the Claude cues and on the gemma4:12b
   v3 cues (data/cue_cache_v3/gemma4-12b, read-only), same seed, and compare the source ranking
   -> results/claude_corpus_comparison.md.

    .venv/Scripts/python.exe scripts/run_claude_corpus.py
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from src.agent_v2 import run_simulation_v2  # noqa: E402
from src.claude_extractor import MAX_BUDGET_USD, ClaudeBatchExtractor  # noqa: E402
from src.ollama_extractor import OllamaExtractorV3  # noqa: E402

CORPUS = "data/processed/master_emails_v3.csv"
CLAUDE_CACHE = "data/cue_cache_claude/claude-sonnet-5-5"
GEMMA_CACHE = "data/cue_cache_v3/gemma4-12b"
EST, OUT = "results/claude_corpus_estimate.json", "results/claude_corpus_comparison.md"


def per_email_clicks(res):
    return res.assign(c=(res.decision == "clicked").astype(int)).groupby(["source", "email_id"]).c.mean()


def ranking(pe, phish_sources, n_boot=2000, seed=0):
    """Point click rate per source, its rank, and the bootstrap share of resamples in which it ranks 1st."""
    rng = np.random.default_rng(seed)
    groups = {s: pe.loc[s].to_numpy() for s in phish_sources}
    point = {s: g.mean() for s, g in groups.items()}
    first = dict.fromkeys(phish_sources, 0)
    ranks = {s: [] for s in phish_sources}
    for _ in range(n_boot):
        m = {s: rng.choice(g, len(g)).mean() for s, g in groups.items()}
        order = sorted(m, key=m.get, reverse=True)
        first[order[0]] += 1
        for i, s in enumerate(order, 1):
            ranks[s].append(i)
    order = sorted(point, key=point.get, reverse=True)
    return {s: (point[s], order.index(s) + 1, first[s] / n_boot, np.mean(ranks[s])) for s in phish_sources}


def main():
    emails = pd.read_csv(CORPUS, keep_default_na=False)
    x = ClaudeBatchExtractor(cache_dir=CLAUDE_CACHE)

    if os.path.exists(EST):
        est = json.load(open(EST))
    else:
        est = x.estimate(emails)
        json.dump(est, open(EST, "w"), indent=1)
    print("estimate:", json.dumps(est))
    if est["usd_all_cache_hits"] + x.spent() >= MAX_BUDGET_USD:
        sys.exit(f"projected ${est['usd_all_cache_hits']:.2f} even with every cache hit: not running")

    r = x.run(emails, worst_per_email=est["worst_usd_per_email"])
    print("extraction:", r, f"| spent ${x.spent():.4f}")
    missing = [e.email_id for _, e in emails.iterrows() if not x.cache.cache_file(*x.cache._fields(e)).exists()]
    if missing:
        sys.exit(f"{len(missing)} emails without Claude cues; not simulating (re-run resumes from the cache)")

    res_c = run_simulation_v2(emails_csv=CORPUS, seed=42, population="students", cache_dir=CLAUDE_CACHE,
                              extractor="ollama_v3", ollama_model="gemma4:12b")   # all cached: no model call
    res_g = run_simulation_v2(emails_csv=CORPUS, seed=42, population="students", cache_dir=GEMMA_CACHE,
                              extractor="ollama_v3", ollama_model="gemma4:12b")
    res_c.to_csv("results/claude_corpus_results.csv", index=False)

    rd = lambda cache: [len(json.loads(OllamaExtractorV3(cache_dir=cache).cache_file(
        *OllamaExtractorV3._fields(e)).read_text())) for _, e in emails.iterrows()]
    emails["n_c"], emails["n_g"] = rd(CLAUDE_CACHE), rd(GEMMA_CACHE)
    pc, pg = per_email_clicks(res_c), per_email_clicks(res_g)
    phish = sorted(emails[emails.actual_class == 1].source.unique())
    benign = sorted(emails[emails.actual_class == 0].source.unique())
    rc, rg = ranking(pc, phish), ranking(pg, phish)
    led = [json.loads(line) for line in open(x.ledger, encoding="utf-8")]
    tok = {}
    for rec in led:
        for k, v in rec["tokens"].items():
            tok[k] = tok.get(k, 0) + v

    L = ["# Full v3.1 corpus: gemma4:12b vs Claude Sonnet 5.5 as cue extractor (32 students)", "",
         f"{len(emails)} emails x 32 students x 5 hours each; seed 42; v3.1 rules. Claude via Message Batches "
         f"(thinking off, structured JSON). Total API cost ${sum(r_['cost_usd'] for r_ in led):.4f} "
         f"(cap ${MAX_BUDGET_USD:.2f}); tokens {tok}. Bootstrap: emails resampled within source, 2,000 times.", "",
         "## Phishing sources, ranked by simulated click rate", "",
         "| source | n | cues gemma | cues Claude | click gemma (rank) | click Claude (rank) | P(1st) gemma | "
         "P(1st) Claude | mean rank Claude |", "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for s in sorted(phish, key=lambda s: rc[s][1]):
        e = emails[emails.source == s]
        L.append(f"| {s} | {len(e)} | {e.n_g.mean():.2f} | {e.n_c.mean():.2f} | {rg[s][0]:.1%} ({rg[s][1]}) | "
                 f"{rc[s][0]:.1%} ({rc[s][1]}) | {rg[s][2]:.1%} | {rc[s][2]:.1%} | {rc[s][3]:.2f} |")
    L += ["", "## Genuine sources (share reported = false positives)", "",
          "| source | n | cues gemma | cues Claude | reported gemma | reported Claude |", "|---|---:|---:|---:|---:|---:|"]
    for s in benign:
        e = emails[emails.source == s]
        L.append(f"| {s} | {len(e)} | {e.n_g.mean():.2f} | {e.n_c.mean():.2f} | {1 - pg.loc[s].mean():.1%} | "
                 f"{1 - pc.loc[s].mean():.1%} |")
    open(OUT, "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
