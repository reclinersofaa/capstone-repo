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

# Shown first on emails.html: hand-picked examples, two or three per phishing source, chosen
# for clean, believable text (no template placeholders, no doubled bodies, no adult spam).
# None has an unflagged brand conflict between the From domain and the link (dropped 1553, 1538,
# 1017, 814 for that). The page says they are hand-picked. The rest follow in corpus order.
FEATURED = [
    1524, 1578, 1569,   # hybrid_vtriad (.html / .pdf.exe / .js attachments)
    1328, 1451, 1465,   # multi_llm (1328: body says .pdf, file is .docm)
    1293, 1217, 1240,   # plain_llm
    964, 940, 957,      # nazario
    1145, 1170, 1147,   # phishbowl
    849, 924,           # ceas08 (only two readable, non-duplicate phishing emails)
    1126, 1052, 1113,   # nigerian_fraud
]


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
                      "link_technique": str(r.link_technique),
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
