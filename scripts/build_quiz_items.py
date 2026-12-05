"""Build showcase/quiz_items.json: 30 emails for the blind human Turing-test quiz. Deterministic.

Dec 2026: the quiz serves the sanitized student V-Triad set (scripts/build_turing_set.py):
20 of its 100 phishing emails, hand-picked to spread across V-Triad tactic (10 tribal, 6 danger,
4 visceral) and pretext (placement, coursework, fees/exams, peer messages, IT; 6 with an
attachment), plus the 10 genuine contrasts. All 110 emails are simulated
(scripts/run_turing_eval.py); the quiz is the subset humans answer. Each item carries the cue
list the extractor assigned, shown only on the final screen.

Run from the repo root:  .venv/Scripts/python.exe scripts/build_quiz_items.py
"""
import json
import re
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.ollama_extractor import OllamaExtractorV3  # noqa: E402
from src import synthetic_iocs as ioc  # noqa: E402

CACHE = ROOT / "data" / "cue_cache_turing" / "gemma4-12b"   # Turing-test set cache (scripts/run_turing_eval.py)
SET = ROOT / "data" / "processed" / "turing_eval_set.csv"
# raw ids 16 19 22 25 29 30 36 39 (placement / rewards), 1 2 6 (coursework), 43 45 49 51 (fees, exams,
# integrity), 58 64 (IT), 66 67 71 (peer messages); +9100 = email_id
QUIZ_PHISH = [9116, 9119, 9122, 9125, 9129, 9130, 9136, 9139, 9101, 9102, 9106,
              9143, 9145, 9149, 9151, 9158, 9164, 9166, 9167, 9171]
GENUINE = [9007, 9008, 9009, 9010, 9011, 9012, 9013, 9014, 9015, 9016]   # all Halvorix campus emails
OUT = ROOT / "showcase" / "quiz_items.json"
SEED = 2026
_X = OllamaExtractorV3(cache_dir=str(CACHE))


def cues_for(row):
    p = _X.cache_file(*_X._fields(row))
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def main():
    df = pd.read_csv(SET, keep_default_na=False).set_index("email_id", drop=False)
    picks = [r for _, r in df.loc[QUIZ_PHISH + GENUINE].iterrows()]
    assert sum(int(r.actual_class) for r in picks) == 20 and len(picks) == 30

    items = []
    for r in picks:
        cues = cues_for(r)
        # [] is a real result (a clean legitimate email); None means the cache entry is missing.
        assert cues is not None, f"no cached cue list for email_id {r.email_id}; run extraction first"
        if int(r.actual_class) == 1:
            # v3 links are synthetic and fictional: no placeholder left, no real brand in any host.
            for u in re.findall(r"https?://[^\s<>\"')]+", str(r.body)):
                hosts = ioc.all_hosts(u) + [ioc.host_of(u)]
                assert "example.com" not in u, f"placeholder link left in phishing email_id {r.email_id}"
                assert not any(b in re.split(r"[.\-]", h) for h in hosts for b in ioc.REAL_BRAND_DENYLIST), \
                    f"real brand in link host, email_id {r.email_id}: {u}"
        items.append({
            "email_id": int(r.email_id),
            "sender": str(r.sender),
            "subject": str(r.subject),
            "body": str(r.body),
            "attachments": str(r.attachments),
            "is_phishing": int(r.actual_class),
            "source": str(r.source),
            "model_cues": cues,
        })
    # Order is shuffled per participant in the browser; the file keeps a stable order.
    ordered = items
    OUT.write_text(json.dumps(ordered, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"wrote {OUT} with {len(ordered)} items")


if __name__ == "__main__":
    main()
