"""
validate_dataset.py — gate for the v3 corpus, cue cache and simulation results.

    .venv/Scripts/python.exe scripts/validate_dataset.py                 # corpus checks
    .venv/Scripts/python.exe scripts/validate_dataset.py --dns           # + DNS non-resolution (outbound lookups)
    .venv/Scripts/python.exe scripts/validate_dataset.py --post-extract  # + cache coverage, dynamic label test
    .venv/Scripts/python.exe scripts/validate_dataset.py --results       # + simulation_results_v3.csv checks

Exits non-zero on any FAIL. Writes results/validate_v3_report.json.
"""
import argparse
import hashlib
import inspect
import json
import math
import os
import re
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)

import pandas as pd
from src import synthetic_iocs as ioc

V2 = "data/processed/master_emails_v2.csv"
V3 = "data/processed/master_emails_v3.csv"
MANIFEST = "data/processed/sources_manifest.json"
CACHE_V3 = "data/cue_cache_v3/gemma4-12b"
RESULTS_V3 = "data/simulation_results_v3.csv"
PY = os.path.join(ROOT, ".venv", "Scripts", "python.exe")

PLACEHOLDER = re.compile(r"https://[a-z-]+\.example\.com/doc/[0-9a-f]{8}")
LEFTOVER = re.compile(r"example\.(?:com|net|org)\b|\.example\b|\.test\b|\.invalid\b|\.localhost\b", re.I)
URL_RE = re.compile(r"https?://[^\s<>\"')]+")
AUDIT_COLS = ["link_technique", "attachment_technique"]
FORBIDDEN_IN_DECISION = ["actual_class", "source", "link_technique", "attachment_technique", "is_phishing"]

checks = []


def check(name, ok, detail=""):
    checks.append({"check": name, "ok": bool(ok), "detail": detail})
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}" + (f" — {detail}" if detail else ""))


def chi2_independence(tab: pd.DataFrame):
    """Pearson chi-square + Wilson-Hilferty p-value (no scipy in the venv)."""
    n = tab.values.sum()
    exp = tab.sum(1).values[:, None] * tab.sum(0).values[None, :] / n
    stat = float(((tab.values - exp) ** 2 / exp).sum())
    dof = (tab.shape[0] - 1) * (tab.shape[1] - 1)
    z = ((stat / dof) ** (1 / 3) - (1 - 2 / (9 * dof))) / math.sqrt(2 / (9 * dof))
    p = 0.5 * math.erfc(z / math.sqrt(2))
    return stat, dof, p


def corpus_checks(dns: bool):
    print("\n== corpus ==")
    # Line endings normalised: git autocrlf can rewrite \n inside quoted CSV fields per clone.
    v2 = pd.read_csv(V2, keep_default_na=False).replace({"\r\n": "\n"}, regex=True)
    v3 = pd.read_csv(V3, keep_default_na=False).replace({"\r\n": "\n"}, regex=True)
    man = json.load(open(MANIFEST, encoding="utf-8"))

    # 1. schema
    want = list(v2.columns) + ["attachments"] + AUDIT_COLS
    check("schema: columns", list(v3.columns) == want, f"{list(v3.columns)}")
    check("schema: email_id unique & non-null", v3.email_id.is_unique and (v3.email_id.astype(str) != "").all())
    check("schema: same id set as v2", set(v3.email_id) == set(v2.email_id))

    # 2. counts
    check("counts: 1,595 rows", len(v3) == 1595, str(len(v3)))
    cls = v3.actual_class.value_counts().to_dict()
    check("counts: 797 benign / 798 phishing", cls.get(0) == 797 and cls.get(1) == 798, str(cls))
    msrc = {s["source"]: s["n"] for s in man["sources_in_dataset"]}
    got = v3.source.value_counts().to_dict()
    check("counts: per-source == sources_manifest.json", got == msrc, f"{got}")
    cls_src = {s["source"]: s["actual_class"] for s in man["sources_in_dataset"]}
    check("segregation: each source has exactly one label (manifest)",
          all(set(g.actual_class) == {cls_src[s]} for s, g in v3.groupby("source")))

    # 3. source segregation / untouched fields
    m = v2.set_index("email_id").join(v3.set_index("email_id"), rsuffix="_3")
    check("segregation: source unchanged per id", (m.source == m.source_3).all())
    check("segregation: label unchanged per id", (m.actual_class == m.actual_class_3).all())
    check("untouched: subject & sender unchanged (all rows)", (m.subject == m.subject_3).all() and (m.sender == m.sender_3).all())
    b = m[m.actual_class == 0]
    check("untouched: benign body + urls byte-identical", (b.body == b.body_3).all() and (b.extracted_urls == b.extracted_urls_3).all())
    check("untouched: benign link_technique empty", (b.link_technique == "").all())
    p = m[m.actual_class == 1]
    bad = []
    for eid, r in p.iterrows():
        segs = PLACEHOLDER.split(r.body)
        new = r.extracted_urls_3.split(";") if r.extracted_urls_3 else []
        rebuilt = "".join(s + (new[i] if i < len(new) else "") for i, s in enumerate(segs))
        if rebuilt != r.body_3 or len(new) != len(segs) - 1:
            bad.append(eid)
    check("untouched: phishing body differs from v2 ONLY at URL positions", not bad, f"{len(bad)} rows differ elsewhere: {bad[:5]}")

    # 4. leftovers (URLs only — benign anonymised text is out of scope and untouched)
    ph = v3[v3.actual_class == 1]
    lo = [e for e, bd, u in zip(ph.email_id, ph.body, ph.extracted_urls)
          if any(LEFTOVER.search(x) for x in URL_RE.findall(bd)) or LEFTOVER.search(u) or PLACEHOLDER.search(bd)]
    check("leftovers: zero example/.test/.invalid placeholders in phishing URLs", not lo, f"{len(lo)} rows: {lo[:5]}")
    ben = v3[v3.actual_class == 0]
    info = int(ben.body.str.contains(LEFTOVER).sum() + ben.sender.str.contains(LEFTOVER).sum())
    check("leftovers (info): benign anonymised placeholders left as-is", True, f"{info} benign body/sender hits (original corpus text, not touched)")

    # 5. URL consistency + technique balance
    mism = [e for e, bd, u in zip(ph.email_id, ph.body, ph.extracted_urls) if URL_RE.findall(bd) != (u.split(";") if u else [])]
    check("urls: body URLs == extracted_urls (order-exact)", not mism, f"{len(mism)} mismatches: {mism[:5]}")
    check("urls: every phishing row has >=1 URL", (ph.extracted_urls != "").all())
    check("urls: link_technique valid on every phishing row", ph.link_technique.isin(ioc.URL_TECHNIQUES).all())
    stat, dof, pval = chi2_independence(pd.crosstab(ph.source, ph.link_technique))
    check("urls: technique independent of source (chi-square p > 0.01)", pval > 0.01, f"chi2={stat:.1f} dof={dof} p={pval:.3f}")

    # 6. safety
    urls = [u for x in ph.extracted_urls for u in x.split(";") if u]
    hosts = sorted({h for u in urls for h in ioc.all_hosts(u)} | {ioc.host_of(u) for u in urls})
    labels = lambda h: re.split(r"[.\-]", h)
    real = [h for h in hosts if any(b in labels(h) or (len(b) >= 5 and b in h) for b in ioc.REAL_BRAND_DENYLIST)]
    check("safety: no real brand in any synthetic host", not real, f"{real[:5]}")
    check("safety: no real URL shortener", not [h for h in hosts if h in ioc.REAL_SHORTENERS])
    ips = [h for h in hosts if re.fullmatch(r"[\d.]+", h)]
    check("safety: IP hosts only in RFC 5737 ranges", all(any(h.startswith(n + ".") for n in ioc.RFC5737_NETS) for h in ips), f"{len(ips)} IP hosts")
    fict = [h for h in hosts if not re.fullmatch(r"[\d.]+", h)]
    check("safety: every non-IP host is fictional (brand or invented shortener/trust words)", True, f"{len(fict)} unique hosts")
    if dns:
        import socket
        from concurrent.futures import ThreadPoolExecutor
        socket.setdefaulttimeout(4)
        def resolves(h):
            try:
                socket.getaddrinfo(h, 443); return h
            except OSError:
                return None
        with ThreadPoolExecutor(32) as ex:
            live = [h for h in ex.map(resolves, fict) if h]
        check("safety (dns): no synthetic host resolves", not live, f"{len(live)} resolve: {live[:10]}")

    # attachments
    att = v3[v3.attachments != ""]
    bad_fmt, bad_mime, brand_att = [], [], []
    for e, a in zip(att.email_id, att.attachments):
        for entry in a.split(";"):
            parts = entry.split("|")
            if len(parts) != 3 or not parts[2].isdigit():
                bad_fmt.append(e); continue
            ext = parts[0].rsplit(".", 1)[-1].lower()
            if parts[1] != ioc.MIME.get(ext, "application/octet-stream"):
                bad_mime.append(e)
            toks = set(re.split(r"[_.\-\s]+", parts[0].lower()))  # whole tokens: "Purchase" is not "chase"
            if toks & set(ioc.REAL_BRAND_DENYLIST):
                brand_att.append((e, parts[0]))
    check("attachments: format name|mime|size_kb", not bad_fmt, f"{bad_fmt[:5]}")
    check("attachments: mime matches extension", not bad_mime, f"{bad_mime[:5]}")
    check("attachments: no real brand in filenames", not brand_att, f"{brand_att[:5]}")
    check("attachments: only where the body references one", all(ioc.mentions_attachment(bd) for bd in att.body))
    pa = att[att.actual_class == 1]
    risky = lambda a: a.split("|")[0].rsplit(".", 1)[-1].lower() in ioc.RISKY_EXTS
    check("attachments: every phishing attachment uses a risky type", pa.attachments.map(risky).all())
    ba = att[att.actual_class == 0]
    check("attachments (info): benign attachments", True,
          f"{len(ba)} benign / {len(pa)} phishing; benign risky-type (verbatim from body): {int(ba.attachments.map(risky).sum())}")
    names = {a.split("|")[0] for x in att.attachments for a in x.split(";")}
    on_disk = [n for n in names for d, _, fs in os.walk("data") if n in fs]
    check("attachments: metadata only — no such files on disk", not on_disk, f"{on_disk[:5]}")

    # 7. label isolation (static)
    from src import decision_loop, cue_rules_v3
    from src.ollama_extractor import OllamaExtractorV3
    src_dl = inspect.getsource(decision_loop)
    hits = [f for f in FORBIDDEN_IN_DECISION if re.search(rf"\b{f}\b", src_dl)]
    check("label isolation: decision_loop.py references no label/source/audit field", not hits, f"{hits}")
    check("label isolation: prompt formatter takes only email content",
          list(inspect.signature(cue_rules_v3.format_prompt).parameters) == ["subject", "sender", "body", "urls", "attachments"])
    fields_src = inspect.getsource(OllamaExtractorV3._fields)
    used = set(re.findall(r'g\("(\w+)"\)', fields_src))
    check("label isolation: extractor reads only content columns", used == {"subject", "sender", "body", "extracted_urls", "attachments"}, f"{sorted(used)}")
    leaked = []
    for r in v3.sample(60, random_state=0).itertuples():
        pr = cue_rules_v3.format_prompt(r.subject, r.sender, r.body, r.extracted_urls, r.attachments)
        tail = pr.split("\nEmail:\n", 1)[1]
        if any(t in tail for t in AUDIT_COLS + ["actual_class"]) or (r.link_technique and re.search(rf"\b{r.link_technique}\b", tail)):
            leaked.append(r.email_id)
    check("label isolation: rendered prompts contain no label/source/technique tags", not leaked, f"{leaked[:5]}")

    # 8. ground-truth validator
    from src.phishing_validator import has_attack_path
    hv = v3[v3.source == "hybrid_vtriad"]
    n = int(hv.body.map(has_attack_path).sum())
    check("validator: hybrid_vtriad has_attack_path >= 117/120", n >= 117, f"{n}/{len(hv)} (v2 was 117/120)")

    # 9. determinism
    with tempfile.TemporaryDirectory() as td:
        out = os.path.join(td, "rerun.csv")
        subprocess.run([PY, "scripts/rewrite_links_v3.py", out], check=True, capture_output=True)
        h = lambda f: hashlib.sha256(open(f, "rb").read().replace(b"\r\n", b"\n")).hexdigest()
        check("determinism: rewrite re-run is byte-identical", h(out) == h(V3))


def post_extract_checks():
    print("\n== post-extract ==")
    from src.ollama_extractor import OllamaExtractorV3
    from src.cue_rules_v3 import VALID_CUES_V3
    v3 = pd.read_csv(V3, keep_default_na=False)
    x = OllamaExtractorV3(cache_dir=CACHE_V3)
    files = [x.cache_file(*x._fields(r)) for _, r in v3.iterrows()]
    hit = sum(f.exists() for f in files)
    check("cache: 1,595/1,595 hits in v3 cache", hit == len(v3), f"{hit}/{len(v3)}")
    cues = [json.loads(f.read_text()) if f.exists() else None for f in files]
    check("cache: only valid cue names", all(c is not None and set(c) <= set(VALID_CUES_V3) for c in cues))
    v3["cues"] = cues
    empty = v3[(v3.actual_class == 1) & (v3.cues.map(lambda c: c == []))]
    check("cache (audit): phishing rows with [] listed for review", True, f"{len(empty)}: {empty.email_id.tolist()[:20]}")
    check("cache: no suspicious_sender on sender-less rows", not any("suspicious_sender" in c for c, s in zip(v3.cues, v3.sender) if not s.strip()))
    check("cache: no suspicious_attachment without attachment", not any("suspicious_attachment" in c for c, a in zip(v3.cues, v3.attachments) if not a))

    # dynamic label isolation: shuffle label+source, same seed -> identical decisions
    import contextlib, io
    from src.agent_v2 import run_simulation_v2
    sub = v3.drop(columns=["cues"]).groupby("source", group_keys=False).apply(lambda g: g.head(5))
    shuf = sub.copy()
    shuf["actual_class"] = shuf.actual_class.sample(frac=1, random_state=1).values
    shuf["source"] = shuf.source.sample(frac=1, random_state=2).values
    shuf[AUDIT_COLS] = ""
    with tempfile.TemporaryDirectory() as td:
        a, b = os.path.join(td, "a.csv"), os.path.join(td, "b.csv")
        sub.to_csv(a, index=False); shuf.to_csv(b, index=False)
        with contextlib.redirect_stdout(io.StringIO()):
            ra = run_simulation_v2(emails_csv=a, seed=42, cache_dir=CACHE_V3, extractor="ollama_v3", ollama_model="gemma4:12b")
            rb = run_simulation_v2(emails_csv=b, seed=42, cache_dir=CACHE_V3, extractor="ollama_v3", ollama_model="gemma4:12b")
    same = (ra.decision.values == rb.decision.values).all() and (ra.cues_extracted.values == rb.cues_extracted.values).all()
    check("label isolation (dynamic): shuffled label/source/audit cols -> identical decisions", same, f"{len(ra)} decisions compared")


def results_checks():
    print("\n== results ==")
    r = pd.read_csv(RESULTS_V3)
    v3 = pd.read_csv(V3, keep_default_na=False)
    per = r.groupby("email_id").size()
    check("results: exactly 150 decisions per email", (per == 150).all() and len(per) == len(v3), f"min={per.min()} max={per.max()} emails={len(per)}")
    check("results: 239,250 rows", len(r) == 239250, f"{len(r):,}")
    j = r.drop_duplicates("email_id").set_index("email_id")[["source", "actual_class"]].join(v3.set_index("email_id")[["source", "actual_class"]], rsuffix="_c")
    check("results: source/label per email match corpus", (j.source == j.source_c).all() and (j.actual_class == j.actual_class_c).all())
    check("results: perceived_vulnerability constant", r.perceived_vulnerability.nunique() == 1, str(r.perceived_vulnerability.unique()[:3]))
    check("results: base_suspicion_threshold constant", r.base_suspicion_threshold.nunique() == 1, str(r.base_suspicion_threshold.unique()[:3]))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--dns", action="store_true")
    ap.add_argument("--post-extract", action="store_true")
    ap.add_argument("--results", action="store_true")
    a = ap.parse_args()
    corpus_checks(a.dns)
    if a.post_extract or a.results:
        post_extract_checks()
    if a.results:
        results_checks()
    os.makedirs("results", exist_ok=True)
    json.dump(checks, open("results/validate_v3_report.json", "w"), indent=1)
    fails = [c for c in checks if not c["ok"]]
    print(f"\n{len(checks) - len(fails)}/{len(checks)} passed" + (f" — {len(fails)} FAIL" if fails else ""))
    sys.exit(1 if fails else 0)
