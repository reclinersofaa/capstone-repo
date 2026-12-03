"""
rewrite_links_v3.py — build data/processed/master_emails_v3.csv from master_emails_v2.csv.

What changes (and nothing else):
  * PHISHING rows: every `https://<sub>.example.com/doc/<hex>` placeholder (body AND
    extracted_urls) is replaced by a fictional suspicious URL from src/synthetic_iocs.py.
    One URL technique per email, chosen by hash(email_id) without reading source, so the
    link manipulation is not a cross-source confound.
  * ALL rows: a new `attachments` column (metadata only, `name|mime|size_kb`, `;`-joined),
    filled ONLY when the body itself says it carries an attachment. Benign rows get an
    ordinary, contextually-named document; phishing rows get a weaponised one.
  * Audit columns `link_technique` / `attachment_technique` — NEVER fed to the extractor or
    the decision loop (scripts/validate_dataset.py checks this).

v3.1 presentation/safety fixes (each removes a non-content difference between sources):
  * APPENDED LINKS. An earlier v2 edit gave 391 link-less phishing emails a trailing
    "You can review the details here: <url>" sentence — a pipeline artefact that only some
    sources carried. The link now goes where the email itself asks for the click: right after
    the anchor or button text ("click here", "REVIEW DOCUMENT", "link below"). If there is
    none, a reply-based scam (419, giveaways: "reply", "write to him") loses the link and is
    left as archived; otherwise the link goes after the first sentence asking for an action,
    or on its own line when no such sentence survived text extraction (stripped buttons).
  * DOUBLED BODIES. 21 Nazario bodies are the same text twice (HTML + plain-text parts
    flattened together); only one copy is kept.
  * BRAND_FIXES. Two AI-generated emails impersonated real brands (DHL, DocuSign); those
    names are replaced with fictional ones in subject, sender and body, and their synthetic
    link uses the same fictional brand (LINK_BRAND).
Synthetic links use standard TLDs only (.com/.net/.org/.co): realistic-looking, fictional,
naming no real company. Benign rows are byte-identical to v2.

Ids, sources and labels are never touched. Deterministic: re-running produces a
byte-identical file.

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
APPENDED = re.compile(r"\s*You can review the details here: (https://[a-z-]+\.example\.com/doc/[0-9a-f]{8})\s*$")

# (subject/body text, sender text) replacements, applied before anything else.
BRAND_FIXES = {
    1240: [("DHL", "Kestrova Express"), ("dhl-delivery-services.online", "track-kestrova.com")],
    1293: [("DocuSign", "Quillestra Sign"), ("docusign-secure-docs.net", "docs-quillestra.net")],
}
LINK_BRAND = {1240: "kestrova", 1293: "quillestra"}

# Where a link visibly belongs. Button text first (insert right after it), then phrase
# anchors and action sentences (insert at the end of that sentence).
BUTTON = re.compile(
    r"\b(?:REVIEW|VIEW|KEEP|OPEN|DOWNLOAD|SIGN|ACCESS|CLICK|CONFIRM|VERIFY|LOG ?IN|UPDATE|PLAY|"
    r"REVALIDATE|UPGRADE|RESTORE|RETAIN|CHECK|READ|APPROVE|SUBMIT|LISTEN|RECOVER|RELEASE)"
    r"(?: [A-Z&]{2,}){1,5}\b")
TITLE_BUTTON = re.compile(
    r"\b(?:Keep|Upgrade|Verify|Review|View|Download|Open|Confirm|Update|Check|Recover|Restore|"
    r"Release|Retain|Access|Play|Listen|Sign In|Log In|Login)(?: (?:My|Your|[A-Z][a-z]+)){1,4}(?=\s*$|\s+[A-Z(]|[.!])")
PHRASE = re.compile(
    r"click (?:here|below|on the link|the (?:link|button))|follow(?:ing)? (?:the|this) link|"
    r"(?:link|button) below|(?:log ?in|sign ?in) (?:here|below)|go to:", re.I)
ACTION = re.compile(
    r"\b(?:click|verify|update|log ?in|sign ?in|confirm|review|download|access|visit|validate|"
    r"reactivate|restore|unlock|claim|register|recover|scan|re-?enter|enrol?l|approve|view|"
    r"open|check|upgrade|cancel|retain|play|listen|reset|apply|submit)\b", re.I)
# Verbs that only make sense with a web link (used to keep a link in an email that also asks for a reply).
STRONG = re.compile(r"\b(?:click|log ?in|sign ?in|verify|update|download|visit|validate|reactivate|"
                    r"unlock|recover|upgrade|reset|re-?enter|confirm your)\b", re.I)
# Asks for a reply/e-mail rather than a click (419, giveaway scams): no web link belongs here.
REPLY = re.compile(r"(?<!not )(?<!n't )\b(?:reply|write (?:back|me)|write to|contact (?:me|us|him|her)|get back to me|send (?:me|us)|"
                   r"e-?mail (?:me|us|him|her)|respond)\b", re.I)
END = re.compile(r"[.!?](?=\s|$)|\n")


def dedup_doubled(body: str) -> str:
    """'X X' -> 'X': the same text twice (HTML + plain-text parts flattened together).
    The copies can differ by a space or a symbol, so match the opening and compare by ratio."""
    from difflib import SequenceMatcher
    t = re.sub(r"\s+", " ", body).strip()
    L = len(t)
    if L < 80:
        return body
    head = t[:40]
    k = t.find(head, int(L * 0.35))
    if k < 0:
        sq = re.sub(r"\s+", "", t)  # copies that differ only in spacing at the seam
        k2 = sq.find(sq[:40], int(len(sq) * 0.35))
        if k2 < 0:
            return body
        n = 0
        for k, ch in enumerate(t):  # map the no-space index back into t
            if not ch.isspace():
                if n == k2:
                    break
                n += 1
    a, b = t[:k].strip(), t[k:].strip()
    if min(len(a), len(b)) / max(len(a), len(b)) > 0.8 and SequenceMatcher(None, a, b, autojunk=False).ratio() > 0.9:
        return b if PLACEHOLDER.search(b) and not PLACEHOLDER.search(a) else a  # keep the copy with the link
    return body


def _after_sentence(text: str, pos: int):
    """End of the sentence containing pos, or None if that sentence runs on (flattened text)."""
    m = END.search(text, pos)
    if not m:
        return len(text) if len(text) - pos <= 160 else None
    if m.start() - pos > 160:
        return None
    return m.end() if m.group(0) != "\n" else m.start()


def _ins(core, p, url):
    while p < len(core) and core[p] in "!?.:,;":  # "CLICK HERE!!!" -> link after the "!!!"
        p += 1
    return core[:p] + " " + url + core[p:]


def place_link(core: str, url: str):
    """(new_body, how) — put url where the email asks for the click, or drop it."""
    own_line = core.rstrip() + "\n\n" + url
    for rx in (BUTTON, TITLE_BUTTON):
        m = rx.search(core)
        if m:
            return _ins(core, m.end(), url), "button"
    m = PHRASE.search(core)
    if m:
        p = m.end() if m.group(0).lower() == "go to:" else _after_sentence(core, m.end())
        return _ins(core, m.end() if p is None else p, url), "anchor"
    if REPLY.search(core) and not STRONG.search(core):
        return core, "dropped"  # reply-based scam: the archive email asks for no click
    m = ACTION.search(core)
    if m:
        p = _after_sentence(core, m.end())
        return (own_line, "own_line") if p is None else (_ins(core, p, url), "action")
    return own_line, "own_line"


def fix_body(eid, source, body: str):
    """Undo the appended-link artefact and doubled bodies. Returns (body, how)."""
    m = APPENDED.search(body)
    if not m:
        return dedup_doubled(body), "none"
    core = dedup_doubled(body[: m.start()])
    new, how = place_link(core, m.group(1))
    if source == "hybrid_vtriad" and not has_attack_path(new) and has_attack_path(body):
        # ground truth must not change: keep the link, on its own line
        new, how = core + "\n" + m.group(1), "own_line"
    return new, how


def rewrite_row(eid, subj, body, source):
    tech = ioc.url_technique(eid)
    old_urls = PLACEHOLDER.findall(body)

    def build(action=None):
        mapping = {}
        for i, u in enumerate(dict.fromkeys(old_urls)):  # same placeholder -> same new URL
            mapping[u] = ioc.make_url(eid, i, subj, body, tech, action=action, brand=LINK_BRAND.get(eid))
        nb = PLACEHOLDER.sub(lambda m: mapping[m.group(0)], body)
        return nb, [mapping[u] for u in old_urls]

    new_body, new_urls = build()
    # The attack-path validator (ground truth, not a cue) must not lose rows because the
    # old placeholder happened to carry the only action word. Prefer the natural action;
    # fall back to an explicit sign-in/verify path only if the row would otherwise fail.
    if source == "hybrid_vtriad" and not has_attack_path(new_body):
        for act in ("signin", "verify"):
            new_body, new_urls = build(action=act)
            if has_attack_path(new_body):
                break
    return new_body, ";".join(new_urls), tech


def main(dst: str = DST):
    # Normalise line endings first: with core.autocrlf the v2 CSV checks out with CRLF on
    # some machines and LF on others. Without this the output bytes depend on the clone.
    df = pd.read_csv(SRC).replace({"\r\n": "\n"}, regex=True)
    for col in ("subject", "sender", "body", "extracted_urls"):
        df[col] = df[col].fillna("")
    for eid, reps in BRAND_FIXES.items():
        i = df.index[df.email_id == eid][0]
        for col in ("subject", "sender", "body"):
            v = str(df.at[i, col])
            for a, b in reps:
                v = v.replace(a, b)
            df.at[i, col] = v
    bodies, urls, ltech, atts, atech, hows = [], [], [], [], [], []
    for r in df.itertuples(index=False):
        phish = int(r.actual_class) == 1
        subj = str(r.subject)
        if phish:
            fb, how = fix_body(r.email_id, r.source, str(r.body))
            b, u, t = rewrite_row(r.email_id, subj, fb, r.source)
        else:
            b, u, t, how = str(r.body), str(r.extracted_urls), "", "none"
        a, at = ioc.make_attachment(r.email_id, subj, str(r.body), phish)
        bodies.append(b); urls.append(u); ltech.append(t if u else "")
        atts.append(a or ""); atech.append(at or ""); hows.append(how)
    out = df.copy()
    out["body"] = bodies
    out["extracted_urls"] = urls
    out["attachments"] = atts
    out["link_technique"] = ltech
    out["attachment_technique"] = atech
    out.to_csv(dst, index=False, lineterminator="\n")

    ph = out[out.actual_class == 1]
    print(f"wrote {dst}: {len(out)} rows")
    print("appended-link fixes:", pd.Series(hows)[out.actual_class.values == 1].value_counts().to_dict())
    print("link techniques:", ph.link_technique.value_counts().to_dict())
    print("attachments by source/class:")
    print(out[out.attachments != ""].groupby(["source", "actual_class"]).size().to_string())


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else DST)
