"""Rebuild showcase/live_examples.json: preloaded, precomputed examples for the
live-scorer demo page, drawn from the CURRENT (post-fix) corpus and the committed
cue cache, cache-first so this never makes a network or GPU call.

Mirrors the old server/static/examples.json (3 categories x 5 real emails), but the
old file was generated before the V-Triad labeling-defect fix and the v3 synthetic-link
+ attachment-metadata rewrite, so its bodies are stale. This rebuilds the same shape from
data/processed/master_emails_v3.csv + the v3 cue cache instead of reusing it.
"""
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
EMAILS = ROOT / "data" / "processed" / "master_emails_v3.csv"
CACHE_DIR = ROOT / "data" / "cue_cache_v3" / "gemma4-12b"
OUT = ROOT / "showcase" / "live_examples.json"
N_PER_CATEGORY = 5

# Hand-picked showcase examples (Nov 2026, v3 corpus): the clearest, best-formatted
# email of each kind, chosen by reading them -- NOT a random sample, and the page says so.
# V-Triad: fictional senders (no real-brand look-alikes), each with a weaponised attachment.
# Naive: one per classic lure (overdue invoice, prize, parcel fee, account limit, mailbox).
# Benign: real business mail that superficially resembles a phish (invoices, attachments).
CURATED = {
    "vtriad": [1553, 1524, 1571, 1504, 1552],
    "naive":  [1263, 1291, 1229, 1277, 1278],
    "benign": [534, 632, 513, 238, 166],
}

CATEGORIES = [
    ("vtriad", "V-Triad style", "hybrid_vtriad"),
    ("naive", "naive phish", "plain_llm"),
    ("benign", "benign", None),  # benign: mix of benign sources
]
BENIGN_SOURCES = ["spamassassin_ham", "enron_clean", "trec07_ham"]


def main():
    if not EMAILS.exists():
        sys.exit(f"missing {EMAILS}")
    sys.path.insert(0, str(ROOT))
    from src.ollama_extractor import OllamaExtractorV3
    sys.path.insert(0, str(ROOT / "server"))
    from scorer import score_email  # same scoring path /api/score uses

    df = pd.read_csv(EMAILS, keep_default_na=False)
    ext = OllamaExtractorV3(model="gemma4:12b", cache_dir=str(CACHE_DIR))

    out = {}
    for key, label, source in CATEGORIES:
        ids = CURATED[key]
        rows = df.set_index("email_id").loc[ids].reset_index()
        want = {source} if source else set(BENIGN_SOURCES)
        bad = rows[~rows["source"].isin(want)]
        if len(bad):
            sys.exit(f"curated {key} ids from the wrong source: {bad[['email_id', 'source']].values.tolist()}")
        if rows.empty:
            sys.exit(f"no rows for category {key} (source={source})")

        # Cache-only: never make a GPU call while building a static page.
        cues_by_id = {}
        for _, r in rows.iterrows():
            cp = ext.cache_file(*ext._fields(r))
            if not cp.exists():
                sys.exit(f"missing v3 cue cache entry for email {r['email_id']}; run scripts/run_v3.py")
            cues_by_id[r["email_id"]] = json.loads(cp.read_text())
        examples = []
        for _, r in rows.iterrows():
            cues = cues_by_id.get(r["email_id"], [])
            scored = score_email(cues, n_agents=30)
            examples.append({
                "email_id": int(r["email_id"]),
                "source": r["source"],
                "sender": r["sender"],
                "subject": r["subject"],
                "body": r["body"],
                "attachments": r["attachments"],
                "cues": cues,
                "n_cues": len(cues),
                "engine": "gemma4:12b",
                "mode": "cached",
                "overall_click_rate": scored["overall_click_rate"],
                "per_hour": scored["per_hour"],
                "workday_delta": scored["workday_delta"],
            })
        out[key] = {"label": label, "examples": examples}

    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    for key, v in out.items():
        print(f"{key:8s} {v['label']:14s} {len(v['examples'])} examples, "
              f"cues: {[len(e['cues']) for e in v['examples']]}")
    print("wrote", OUT)


if __name__ == "__main__":
    main()
