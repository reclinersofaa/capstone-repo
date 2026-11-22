"""Build showcase/evidence_items.json: every phishing email in the corpus with the cue list the
extractor assigned (the same cues the simulation used). Run from the repo root."""
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.ollama_extractor import OllamaExtractorV3  # noqa: E402

CACHE = ROOT / "data" / "cue_cache_v3" / "gemma4-12b"
OUT = ROOT / "showcase" / "evidence_items.json"
_X = OllamaExtractorV3(cache_dir=str(CACHE))

# Shown first on emails.html: hand-picked strong examples, at least one per phishing source
# (two V-Triad), chosen for clean formatting and clear cues. The rest follow in corpus order.
FEATURED = [1553, 1571, 1177, 1037, 1328, 1263, 1116, 905]


def cues_for(row):
    """v3 cache lookup — key covers subject, sender, body, URLs, attachments, prompt version."""
    p = _X.cache_file(*_X._fields(row))
    if not p.exists():
        raise SystemExit(f"missing v3 cue cache entry for email {row['email_id']}; run scripts/run_v3.py")
    return json.loads(p.read_text(encoding="utf-8"))


def main():
    m = pd.read_csv(ROOT / "data" / "processed" / "master_emails_v3.csv", keep_default_na=False)
    items = []
    for _, r in m[m.actual_class == 1].iterrows():
        items.append({"email_id": int(r.email_id), "source": str(r.source), "sender": str(r.sender),
                      "subject": str(r.subject), "body": str(r.body), "attachments": str(r.attachments),
                      "is_phishing": 1, "cues": cues_for(r),
                      "featured": int(r.email_id) in FEATURED})
    rank = {e: i for i, e in enumerate(FEATURED)}
    missing = set(FEATURED) - {it["email_id"] for it in items}
    if missing:
        raise SystemExit(f"featured ids not phishing rows: {sorted(missing)}")
    items.sort(key=lambda it: (rank.get(it["email_id"], len(rank)), it["email_id"]))
    OUT.write_text(json.dumps(items, ensure_ascii=False), encoding="utf-8")
    print(f"wrote {len(items)} phishing items to {OUT}")


if __name__ == "__main__":
    main()
