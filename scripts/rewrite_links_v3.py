"""
rewrite_links_v3.py — build data/processed/master_emails_v3.csv from master_emails_v2.csv.

What changes (and nothing else):
  * PHISHING rows: every `https://<sub>.example.com/doc/<hex>` placeholder (body AND
    extracted_urls) is replaced by a fictional suspicious URL from src/synthetic_iocs.py.
    One URL technique per email, chosen by hash(email_id) — independent of source, so the
    link manipulation is not a cross-source confound.
  * ALL rows: a new `attachments` column (metadata only, `name|mime|size_kb`, `;`-joined),
    filled ONLY when the body itself says it carries an attachment. Benign rows get an
    ordinary, contextually-named document; phishing rows get a weaponised one.
  * Audit columns `link_technique` / `attachment_technique` — NEVER fed to the extractor or
    the decision loop (scripts/validate_dataset.py checks this).

Benign bodies, all subjects, all senders, ids, sources and labels are left untouched.
Deterministic: re-running produces a byte-identical file.

    .venv/Scripts/python.exe scripts/rewrite_links_v3.py
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import pandas as pd
from src import synthetic_iocs as ioc
from src.phishing_validator import has_attack_path

SRC = os.path.join(ROOT, "data", "processed", "master_emails_v2.csv")
DST = os.path.join(ROOT, "data", "processed", "master_emails_v3.csv")
PLACEHOLDER = re.compile(r"https://[a-z-]+\.example\.com/doc/[0-9a-f]{8}")


def rewrite_row(r):
    eid, subj, body = r.email_id, str(r.subject if pd.notna(r.subject) else ""), str(r.body)
    tech = ioc.url_technique(eid)
    old_urls = PLACEHOLDER.findall(body)

    def build(action=None):
        mapping = {}
        for i, u in enumerate(dict.fromkeys(old_urls)):  # same placeholder -> same new URL
            mapping[u] = ioc.make_url(eid, i, subj, body, tech, action=action)
        nb = PLACEHOLDER.sub(lambda m: mapping[m.group(0)], body)
        return nb, [mapping[u] for u in old_urls]

    new_body, new_urls = build()
    # The attack-path validator (ground truth, not a cue) must not lose rows because the
    # old placeholder happened to carry the only action word. Prefer the natural action;
    # fall back to an explicit sign-in/verify path only if the row would otherwise fail.
    if r.source == "hybrid_vtriad" and not has_attack_path(new_body):
        for act in ("signin", "verify"):
            new_body, new_urls = build(action=act)
            if has_attack_path(new_body):
                break
    return new_body, ";".join(new_urls), tech


def main(dst: str = DST):
    # Normalise line endings first: with core.autocrlf the v2 CSV checks out with CRLF on
    # some machines and LF on others. Without this the output bytes depend on the clone.
    df = pd.read_csv(SRC).replace({"\r\n": "\n"}, regex=True)
    bodies, urls, ltech, atts, atech = [], [], [], [], []
    for r in df.itertuples(index=False):
        phish = int(r.actual_class) == 1
        if phish:
            b, u, t = rewrite_row(r)
        else:
            b, u, t = r.body, r.extracted_urls, ""
        a, at = ioc.make_attachment(r.email_id, str(r.subject if pd.notna(r.subject) else ""), str(r.body), phish)
        bodies.append(b); urls.append(u); ltech.append(t); atts.append(a or ""); atech.append(at or "")
    out = df.copy()
    out["body"] = bodies
    out["extracted_urls"] = urls
    out["attachments"] = atts
    out["link_technique"] = ltech
    out["attachment_technique"] = atech
    out.to_csv(dst, index=False, lineterminator="\n")

    ph = out[out.actual_class == 1]
    print(f"wrote {dst}: {len(out)} rows")
    print("link techniques:", ph.link_technique.value_counts().to_dict())
    print("attachments by source/class:")
    print(out[out.attachments != ""].groupby(["source", "actual_class"]).size().to_string())


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else DST)
