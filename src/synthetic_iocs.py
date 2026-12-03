"""
synthetic_iocs.py — deterministic, FICTIONAL phishing indicators for the v3 corpus.

Two things are generated here, both as plain text/metadata only:
  1. Suspicious-looking URLs that replace the v2 `*.example.com/doc/<hex>` placeholders
     in PHISHING rows (benign rows are never touched).
  2. Attachment METADATA (`name|mime|size_kb`) for emails whose body already says it
     carries an attachment. No file is ever written; nothing here is executable.

Safety rules (enforced again by scripts/validate_dataset.py):
  * No host names a real company or a typo of one (REAL_BRAND_DENYLIST is checked against every
    host). Nine techniques use an INVENTED brand (FICTIONAL_BRANDS) or a misspelling of one;
    hyphen_trust and fake_shortener use generic words only and carry no brand.
  * "Did not resolve in DNS when checked" is NOT "unregistered": anyone could register one of
    these names later, so links are shown as inert text and never fetched.
  * IP-host URLs use only RFC 5737 documentation ranges (non-routable by definition).
  * No real URL shortener (bit.ly etc.) — a random code on a real shortener can resolve.
  * Determinism: every choice is a pure function of (email_id, index, text), so the
    rewrite is reproducible byte-for-byte.

Label isolation: the technique tags returned here are AUDIT metadata. They are written to
separate columns and must never be passed to the cue extractor or the decision loop.
"""
from __future__ import annotations

import hashlib
import re

# ---------------------------------------------------------------------------
# Fictional entities
# ---------------------------------------------------------------------------
FICTIONAL_BRANDS = [
    "corvane", "halvorix", "brenmoor", "quillestra", "taldrix", "vexmere",
    "orlanthe", "peridyne", "kestrova", "zynthora", "marlowen", "ostrevia",
]

# Real brands that must NEVER appear in a synthetic host (validator check).
REAL_BRAND_DENYLIST = [
    "paypal", "paypa1", "microsoft", "micros0ft", "office365", "outlook", "google", "gmail",
    "apple", "icloud", "amazon", "amaz0n", "netflix", "facebook", "instagram", "linkedin",
    "linkedln", "dropbox", "adobe", "docusign", "wellsfargo", "chase", "citibank", "hsbc",
    "barclays", "usaa", "nedbank", "fedex", "dhl", "ups", "usps", "irs", "hmrc", "ebay",
    "yahoo", "bankofamerica", "americanexpress", "visa", "mastercard", "zoom", "slack",
    "cornell", "sharepoint", "onedrive", "whatsapp", "twitter", "coinbase", "binance",
]

REAL_SHORTENERS = ["bit.ly", "tinyurl.com", "goo.gl", "t.co", "ow.ly", "is.gd", "buff.ly",
                   "rebrand.ly", "short.io", "cutt.ly"]

# Standard TLDs only (Nov 2026 decision): synthetic links must look like ordinary domains so the
# extractor judges domain STRUCTURE (look-alikes, subdomains, hyphenation, paths), not an exotic TLD.
# ".co" doubles as the look-alike of ".com" for the cctld_lookalike technique.
SUSPICIOUS_TLDS = ["co", "net", "org"]
COMMON_TLDS = ["com", "net", "org"]
RFC5737_NETS = ["192.0.2", "198.51.100", "203.0.113"]

URL_TECHNIQUES = [
    "typosquat", "combosquat", "brand_subdomain", "cctld_lookalike", "at_userinfo",
    "https_decoy", "padded", "ip_host", "fake_shortener", "hyphen_trust", "open_redirect",
]

ATTACHMENT_TECHNIQUES = ["double_extension", "macro_enabled", "archive", "disk_image",
                         "html_smuggling", "shortcut_or_script"]

RISKY_EXTS = {"exe", "scr", "js", "jse", "vbs", "bat", "cmd", "com", "pif", "lnk", "hta",
              "iso", "img", "vhd", "html", "htm", "shtml", "svg", "docm", "xlsm", "pptm",
              "dotm", "xlam", "zip", "rar", "7z", "gz", "tar", "cab", "jar", "one", "msi", "ps1"}

MIME = {
    "pdf": "application/pdf", "doc": "application/msword",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "xls": "application/vnd.ms-excel",
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "ppt": "application/vnd.ms-powerpoint",
    "pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    "csv": "text/csv", "txt": "text/plain", "rtf": "application/rtf",
    "docm": "application/vnd.ms-word.document.macroEnabled.12",
    "xlsm": "application/vnd.ms-excel.sheet.macroEnabled.12",
    "zip": "application/zip", "7z": "application/x-7z-compressed", "rar": "application/vnd.rar",
    "iso": "application/x-iso9660-image", "img": "application/octet-stream",
    "html": "text/html", "htm": "text/html", "exe": "application/x-msdownload",
    "scr": "application/x-msdownload", "js": "text/javascript", "lnk": "application/x-ms-shortcut",
    "vbs": "text/vbscript", "hta": "application/hta", "gif": "image/gif", "jpg": "image/jpeg",
    "png": "image/png", "dat": "application/octet-stream", "msg": "application/vnd.ms-outlook",
    "eml": "message/rfc822", "tif": "image/tiff", "wpd": "application/wordperfect",
}

# ---------------------------------------------------------------------------
# Deterministic helpers
# ---------------------------------------------------------------------------
def _h(*parts) -> int:
    return int(hashlib.sha256("|".join(map(str, parts)).encode()).hexdigest(), 16)


def _pick(seq, *parts):
    return seq[_h(*parts) % len(seq)]


def _hex(n, *parts) -> str:
    return hashlib.sha256(("hex|" + "|".join(map(str, parts))).encode()).hexdigest()[:n]


# ---------------------------------------------------------------------------
# Topic detection — makes URLs and attachment names fit the email's content
# ---------------------------------------------------------------------------
# (topic, keyword regex, url words, attachment stem, benign extension)
_TOPICS = [
    ("payroll",  r"payroll|salary|pay ?slip|paycheck|w-?2|direct deposit|compensation", ["payroll", "pay"], "Payroll_Adjustment", "pdf"),
    ("invoice",  r"invoice|remittance|billing|payment|wire|outstanding balance|receipt", ["billing", "invoice"], "Invoice", "pdf"),
    ("benefits", r"benefit|enrol?lment|open enrol|401k|pension|insurance", ["benefits", "hr"], "Benefits_Enrollment", "pdf"),
    ("delivery", r"deliver|parcel|shipment|package|tracking|courier|shipping", ["tracking", "delivery"], "Delivery_Notice", "pdf"),
    ("tax",      r"\btax|refund|irs\b|hmrc", ["tax", "refund"], "Tax_Refund_Form", "pdf"),
    ("bank",     r"bank|statement|credit card|debit|transaction|account balance", ["statement", "banking"], "Account_Statement", "pdf"),
    ("security", r"password|security|verif|unusual sign|locked|mfa|two-factor|credential", ["security", "account"], "Security_Verification_Form", "pdf"),
    ("contract", r"contract|agreement|nda|proposal|quotation|quote|tender|bid", ["contracts", "docs"], "Contract_Agreement", "docx"),
    ("job",      r"job|position|recruit|resume|\bcv\b|candidate|employment offer|internship", ["careers", "jobs"], "Job_Offer_Details", "docx"),
    ("order",    r"purchase order|\border\b|procurement|vendor|supplier", ["orders", "procurement"], "Purchase_Order", "xlsx"),
    ("fund",     r"inherit|beneficiar|transfer of funds|million|next of kin|consignment|barrister", ["transfer", "claims"], "Transfer_Documents", "pdf"),
    ("report",   r"report|forecast|data|spreadsheet|figures|budget|schedule|curve|model", ["reports", "files"], "Report", "xlsx"),
    ("meeting",  r"meeting|agenda|minutes|calendar|conference|call notes", ["meetings", "calendar"], "Meeting_Agenda", "docx"),
    ("policy",   r"policy|handbook|compliance|guideline|procedure|training", ["policy", "compliance"], "Policy_Update", "pdf"),
    ("document", r"document|file|scan|fax|voicemail|shared", ["docs", "share"], "Shared_Document", "pdf"),
]
_TOPIC_RE = [(t, re.compile(p, re.I), w, s, e) for t, p, w, s, e in _TOPICS]
_GENERIC = ("general", None, ["account", "portal"], "Document", "pdf")


def detect_topic(subject: str, body: str):
    text = f"{subject or ''} {subject or ''} {body or ''}"  # subject weighted x2
    best, best_n = _GENERIC, 0
    for t in _TOPIC_RE:
        n = len(t[1].findall(text))
        if n > best_n:
            best, best_n = t, n
    return best


# ---------------------------------------------------------------------------
# URLs
# ---------------------------------------------------------------------------
_TYPO_SUBS = [("o", "0"), ("l", "1"), ("i", "l"), ("e", "3"), ("a", "4"), ("m", "rn"), ("s", "5")]
_TRUST_WORDS = ["secure", "account", "verify", "login", "portal", "update", "auth", "service",
                "center", "support", "online", "access", "review"]
_ACTIONS = ["signin", "verify", "review", "approve", "download", "view", "confirm"]


def _typo(brand: str, *parts) -> str:
    """One visually-similar substitution, or one doubled/dropped letter."""
    cands = [(a, b) for a, b in _TYPO_SUBS if a in brand]
    k = _h("typo", brand, *parts)
    if cands and k % 3:
        a, b = cands[k % len(cands)]
        i = [m.start() for m in re.finditer(a, brand)][k % brand.count(a)]
        return brand[:i] + b + brand[i + len(a):]
    i = 1 + k % (len(brand) - 2)
    return brand[:i] + brand[i] + brand[i:] if k % 2 else brand[:i] + brand[i + 1:]


def make_url(email_id, idx: int, subject: str, body: str, technique: str, action: str | None = None,
             brand: str | None = None) -> str:
    """One fictional, suspicious-looking URL for the email, on a standard TLD."""
    _, _, words, _, _ = detect_topic(subject, body)
    brand = brand or _pick(FICTIONAL_BRANDS, "brand", email_id)
    w = _pick(words, "w", email_id, idx)
    act = action or _pick(_ACTIONS, "act", email_id, idx)
    tok = _hex(8, email_id, idx)
    tld = _pick(COMMON_TLDS, "tld", email_id, idx)
    stld = _pick(SUSPICIOUS_TLDS, "stld", email_id, idx)
    pool = [x for x in _TRUST_WORDS if x != w]
    _s = _h("tw", email_id, idx)
    tw = [pool[(_s + k * 5) % len(pool)] for k in range(3)]  # 3 distinct (5 is coprime to 12)
    path = f"/{w}/{act}/{tok}"

    if technique == "typosquat":
        return f"https://{_typo(brand, email_id, idx)}-{w}.{tld}{path}"
    if technique == "combosquat":
        return f"https://{brand}-{w}-{tw[0]}-{tw[1]}.{tld}{path}"
    if technique == "brand_subdomain":
        return f"https://{act}.{brand}-{w}.com.{tw[0]}-{tw[1]}-{tw[2]}.{stld}{path}"
    if technique == "cctld_lookalike":  # brand on .co where the real site would be .com
        return f"https://{brand}-{w}.co{path}"
    if technique == "at_userinfo":
        return f"https://{w}.{brand}.com@{tw[0]}-{tw[1]}-{_hex(4, 'at', email_id, idx)}.{stld}{path}"
    if technique == "https_decoy":
        return f"https://https-{brand}-{w}-{tw[0]}.{tld}{path}"
    if technique == "padded":
        return (f"https://{tw[0]}-{tw[1]}-{brand}-{w}-{tw[2]}-verification-center.{stld}"
                f"/{w}/auth/oauth2/redirect/{act}?session={_hex(24, 'pad', email_id, idx)}&state={tok}")
    if technique == "ip_host":
        net = _pick(RFC5737_NETS, "net", email_id, idx)
        return f"http://{net}.{2 + _h('ip', email_id, idx) % 250}/{brand}/{w}/{act}?id={tok}"
    if technique == "fake_shortener":
        sh = _pick(["zyntlnk", "qrvlnk", "shrtfwd", "tnyurl-go", "bitlnk-to"], "sh", email_id)
        return f"https://{sh}.{_pick(['co', 'net'], 'shtld', email_id)}/{_hex(6, 'sh', email_id, idx)}"
    if technique == "hyphen_trust":
        return f"https://{tw[0]}-{tw[1]}-{tw[2]}-{w}.{tld}{path}"
    if technique == "open_redirect":
        dest = f"https%3A%2F%2F{brand}-{w}-{tw[0]}.{stld}%2F{act}%2F{tok}"
        return f"https://{_typo(brand, 'or', email_id)}-mail.{tld}/redirect?url={dest}"
    raise ValueError(technique)


def url_technique(email_id) -> str:
    return _pick(URL_TECHNIQUES, "tech", email_id)



def host_of(url: str) -> str:
    """Effective host (after any userinfo '@')."""
    netloc = re.sub(r"^[a-z]+://", "", url, flags=re.I).split("/")[0].split("?")[0]
    return netloc.rsplit("@", 1)[-1].lower()


def all_hosts(url: str) -> list[str]:
    """Every host-like string in a URL, incl. userinfo and percent-encoded redirect targets."""
    from urllib.parse import unquote
    u = unquote(url)
    return [h.lower() for h in re.findall(r"(?:https?://|@)([a-z0-9.-]+\.[a-z]{2,})", u, re.I)]


# ---------------------------------------------------------------------------
# Attachments
# ---------------------------------------------------------------------------
# A body "carries an attachment" only when it says so about ITSELF — not "please attach
# your CV", "attach a sample", or a legal footer about "any attachments".
_ATT_SENT = re.compile(
    r"\b(?:is|are|has been|have been|was|were|i've|i have|we have|we've)\s+(?:also\s+)?(?:attached|enclosed)\b"
    r"|\battached\s+(?:is|are|please|you will|you'll|herewith|to this|file|document|form|report|invoice|"
    r"copy|statement|slip|letter|spreadsheet|schedule|pdf|for|below|here)\b"
    r"|\b(?:see|find|review|open|download|check|view|refer to)\s+(?:the\s+)?(?:attached|enclosed|attachment)\b"
    r"|\bplease find\s+(?:attached|enclosed)\b|\bfind\s+(?:attached|enclosed)\b"
    r"|\bthe attachment\b|\battachment\s*:|\(see attached file:|\bin the attachment\b"
    r"|\battached to this (?:e-?mail|message)\b|\benclosed (?:is|are|please)\b",
    re.I,
)
_FILENAME = re.compile(r"\b([A-Za-z0-9][\w\-. ]{0,60}?\.(pdf|docx?|xlsx?|pptx?|csv|txt|rtf|zip|gif|jpg|png|dat|msg|tif|wpd))\b", re.I)


def mentions_attachment(body: str) -> bool:
    return bool(_ATT_SENT.search(str(body or "")))


def _mentioned_filename(body: str):
    b = str(body or "")
    m = _ATT_SENT.search(b)
    if not m:
        return None
    window = b[max(0, m.start() - 200): m.end() + 300]
    f = _FILENAME.search(window)
    if not f:
        return None
    name = f.group(1).strip().split()[-1] if " " in f.group(1).strip() else f.group(1).strip()
    return name if "." in name and len(name) >= 5 else None


_STOP = {"re", "fw", "fwd", "the", "a", "an", "of", "for", "and", "to", "your", "you", "is", "on",
         "in", "with", "from", "has", "have", "been", "our", "my", "action", "required", "notice", "fyi"}
_BRAND_WORDS = set(REAL_BRAND_DENYLIST) | {"wells", "fargo", "bank", "america", "express", "royal", "mail"}


def _subject_stem(subject: str) -> str:
    """Filename stem from the email's own subject — the most contextual name available.
    Real brand words are dropped (fictional-entities rule applies to filenames too)."""
    s = re.sub(r"^((re|fw|fwd)\s*:\s*)+", "", str(subject or ""), flags=re.I)
    words = [w for w in re.findall(r"[A-Za-z0-9]+", s)
             if w.lower() not in _STOP and w.lower() not in _BRAND_WORDS and not re.fullmatch(r"\d{5,}", w)]
    return "_".join(w.capitalize() if w.islower() else w for w in words[:4])


def _size_kb(ext: str, *parts) -> int:
    lo, hi = {"pdf": (60, 900), "docx": (25, 300), "doc": (30, 400), "xlsx": (20, 800), "xls": (30, 900),
              "zip": (80, 2500), "7z": (80, 2500), "iso": (900, 4800), "img": (900, 4800),
              "html": (4, 60), "htm": (4, 60), "exe": (300, 1800), "scr": (300, 1800), "js": (2, 40),
              "lnk": (1, 4), "docm": (40, 350), "xlsm": (40, 600)}.get(ext, (10, 400))
    return lo + _h("size", *parts) % (hi - lo)


def _fmt(name: str, *parts) -> str:
    ext = name.rsplit(".", 1)[-1].lower()
    return f"{name}|{MIME.get(ext, 'application/octet-stream')}|{_size_kb(ext, name, *parts)}"


def make_attachment(email_id, subject: str, body: str, phishing: bool):
    """(attachment_metadata, technique) or (None, None) when the body references no attachment.

    Benign: the filename the body itself names (verbatim) if there is one, otherwise a stem
    built from the email's topic/subject with an ordinary office extension.
    Phishing: the same contextual base name, weaponised with one technique.
    """
    if not mentions_attachment(body):
        return None, None
    topic, _, _, tstem, text = detect_topic(subject, body)
    named = _mentioned_filename(body)
    num = 1000 + _h("num", email_id) % 89000
    if named:
        stem, ext = named.rsplit(".", 1)
        ext = ext.lower()
    else:
        sstem = _subject_stem(subject)
        stem = sstem if sstem.count("_") >= 1 else f"{tstem}_{num}"
        ext = text

    if not phishing:
        return _fmt(f"{stem}.{ext}", email_id), "benign_document"

    tech = _pick(ATTACHMENT_TECHNIQUES, "atech", email_id)
    if tech == "double_extension":
        name = f"{stem}.{ext}.{_pick(['exe', 'scr', 'js'], 'dx', email_id)}"
    elif tech == "macro_enabled":
        name = f"{stem}.{'xlsm' if ext in ('xls', 'xlsx', 'csv') else 'docm'}"
    elif tech == "archive":
        name = f"{stem}.{_pick(['zip', '7z', 'rar'], 'ax', email_id)}"
    elif tech == "disk_image":
        name = f"{stem}.{_pick(['iso', 'img'], 'ix', email_id)}"
    elif tech == "html_smuggling":
        name = f"{stem}.{_pick(['html', 'htm'], 'hx', email_id)}"
    else:  # shortcut_or_script
        name = f"{stem}.{ext}.lnk" if _h("sx", email_id) % 2 else f"{stem}.{_pick(['js', 'vbs', 'hta'], 'sx2', email_id)}"
    return _fmt(name, email_id), tech
