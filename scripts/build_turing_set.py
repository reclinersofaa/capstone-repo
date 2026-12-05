"""Build data/processed/turing_eval_set.csv: the sanitized student V-Triad set for the Turing test.

Input   data/raw/student_vtriad_phishing.csv  (100 student-scenario V-Triad phishing emails, added on
        the turing-test branch, commit 800ad29). The raw file impersonates a real university (its
        name, course codes, portal look-alikes, possibly-real staff names, student-ID-style
        addresses) and real recruiters. It is NOT committed on this branch.
Output  data/processed/turing_eval_set.csv    110 rows, same columns as master_emails_v3.csv plus
        raw_id / vtriad_tactic / attack_goal / requested_action (audit only, never shown to the
        extractor):
          * 100 phishing, ids 9101-9200 (= 9100 + raw id), source "student_vtriad"
          * 10 genuine Halvorix campus emails, source "student_benign": 9007-9010 from the Student
            & Placement slice (display names dropped from the sender so every sender in the set is
            a bare address, as in the phishing items) and 9011-9016 written here in the same tone
            and layout as the phishing items. Older corpus genuine emails (2001-02 mailing-list
            and Enron mail) are not used: their dated style would give the answer away.
        Cues for all 110 are extracted by scripts/run_turing_eval.py into
        data/cue_cache_turing/gemma4-12b/.

Sanitization (Dec 2026 decision: full fictional swap, matching the showcase policy):
  * university -> the fictional "Halvorix Institute of Technology" used by the student slice;
    its genuine domain is halvorixtech.ac.in, so the phishing senders keep look-alikes of it
  * portal look-alikes keep their technique: typosquat (rn for m), hyphen combosquat, and the
    brand on .co (the raw .in look-alike was a live, registered domain)
  * staff names, student-ID-style addresses, course codes, campus/building and fest names ->
    invented ones
  * real companies and services used as the lure's pretext -> invented names. Incidental tool
    mentions that impersonate nobody are kept (Chrome, ICPC, Valorant).
  * inline "Attachment: X" lines move into the attachments column (name|mime|size_kb) that the
    extractor and the showcase attachment cards read; the body keeps the surrounding text.
The build fails if any raw identity survives or if any sender/link host resolves in DNS.

    .venv/Scripts/python.exe scripts/build_turing_set.py
"""
import os
import re
import socket
import sys
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import pandas as pd  # noqa: E402
from src import synthetic_iocs as ioc  # noqa: E402

RAW = os.path.join(ROOT, "data", "raw", "student_vtriad_phishing.csv")
STUDENT_SET = os.path.join(ROOT, "data", "processed", "student_eval_set.csv")
OUT = os.path.join(ROOT, "data", "processed", "turing_eval_set.csv")
TURING_CACHE = os.path.join(ROOT, "data", "cue_cache_turing", "gemma4-12b")
GENUINE_FROM_SLICE = [9007, 9008, 9009, 9010]
INST = "Halvorix Institute of Technology"
# Genuine Halvorix emails, written to match the phishing items' tone and layout. Links and senders
# use only the institution's own (fictional) domain, halvorixtech.ac.in, and its subdomains.
GENUINE_NEW = [
    dict(email_id=9011, subject="Corvane \u2014 Pre-Placement Talk on December 12",
         sender="placements@halvorixtech.ac.in",
         body=("Dear students,\n\nCorvane will hold a pre-placement talk for the 2027 batch on Thursday, December 12 at "
               "2 PM in the Main Auditorium. The talk covers the SDE Intern role, the selection process and the "
               "internship timeline.\n\nAttendance is optional and open to all CSE and AIML students. No registration "
               "is needed.\n\nRegards,\nTraining and Placement Cell\n" + INST),
         attachments=""),
    dict(email_id=9012, subject="DBMS Lab 9 \u2014 Instructions Posted",
         sender="mohan.shetty@halvorixtech.ac.in",
         body=("Dear all,\n\nThe instructions for DBMS Lab 9 (indexing and query plans) are on the course page:\n"
               "https://academy.halvorixtech.ac.in/Academy/s/resourceDownload?course=HX22CS252&type=lab9\n\n"
               "Please read them before Tuesday's lab and bring your SQL scripts from Lab 8; we will extend them in "
               "class.\n\nRegards,\nProf. Mohan Shetty\nDept. of CSE, " + INST),
         attachments=""),
    dict(email_id=9013, subject="SEE Seating Arrangement \u2014 December 2026",
         sender="examcell@halvorixtech.ac.in",
         body=("Dear students,\n\nThe seating arrangement for the Semester End Examination (December 2026) is attached. "
               "Please check your room and seat number before the first paper on December 16.\n\nHall tickets can be "
               "collected from your department office from December 10. Carry your college ID card to every paper."
               "\n\nRegards,\nExamination Cell\n" + INST),
         attachments="SEE_Seating_Arrangement_Dec2026.pdf|application/pdf|164"),
    dict(email_id=9014, subject="Hostel Wi-Fi \u2014 Scheduled Maintenance on Saturday",
         sender="itsupport@halvorixtech.ac.in",
         body=("Dear students,\n\nWi-Fi in the hostel blocks will be unavailable on Saturday, December 14, from 6 AM to "
               "9 AM for a scheduled firmware upgrade. Wired connections in the library are not affected.\n\nYou do "
               "not need to do anything, and your login details stay the same.\n\nRegards,\nIT Services\n" + INST),
         attachments=""),
    dict(email_id=9015, subject="DSA Revision \u2014 Library, Thursday 5 PM",
         sender="hx24cs131@students.halvorixtech.ac.in",
         body=("Hey everyone,\n\nA few of us are revising graphs and dynamic programming for the DSA SEE in the "
               "library discussion room on Thursday from 5 to 7 PM. Bring your notes and last year's papers and we "
               "will go through them together.\n\nNo sign-up needed, just drop by.\n\n\u2014 Neha (4th Sem, CSE-A)"),
         attachments=""),
    dict(email_id=9016, subject="Resume Review Workshop \u2014 Placement 2027",
         sender="placements@halvorixtech.ac.in",
         body=("Dear students,\n\nThe placement cell is running a resume review workshop for the 2027 batch on "
               "Wednesday, December 18, 3 to 5 PM in Seminar Hall B. The resume guidelines we will use are on the "
               "placement resources page:\nhttps://academy.halvorixtech.ac.in/Academy/s/placementResources?type=resume"
               "\n\nThe workshop slides are attached for anyone who cannot attend.\n\nRegards,\nTraining and "
               "Placement Cell\n" + INST),
         attachments="Resume_Workshop_Slides_2027.pdf|application/pdf|412"),
]
ID_OFFSET = 9100

# Longest / most specific first: applied in order to subject, body and attachment names.
TEXT = [
    # institution
    ("PESU Academy", "Halvorix Academy"),
    ("PESU_", "HIT_"),
    ("PES University", "Halvorix Institute of Technology"),
    ("PESU", "Halvorix"),
    ("pesu2026", "halvorix2026"),
    ("pesupyq", "hxpyq"),
    ("RR Campus", "Main Campus"),
    ("MRD Block", "C Block"),
    ("Aatmatrisha", "Halvorfest"),
    # staff (invented replacements)
    ("Prof. Prakash", "Prof. Varadan"),
    ("Suresh Babu", "Harish Kamath"),
    ("Meera Nair", "Lavanya Iyer"),
    ("Anita Sharma", "Rekha Joshi"),
    ("Rajesh Kumar", "Sanjay Pillai"),
    ("Deepak Hegde", "Mohan Shetty"),
    ("Venkatesh R", "Arvind S"),
    ("Kavitha Rao", "Shalini Bhat"),
    ("Srinivas M", "Ashok N"),
    # services used as pretexts
    ("Google Workspace", "Skyvane Workspace"),
    ("Google login", "Skyvane login"),
    ("Microsoft 365", "Nimbrelle 365"),
    ("Outlook, Teams, and OneDrive", "Nimbrelle Mail, Chat, and Drive"),
    ("Amazon Web Services", "Talvoro Cloud"),
    ("AWS Cloud Practitioner", "Talvoro Cloud Practitioner"),
    ("AWS", "Talvoro Cloud"),
    ("Coursera", "Learnova"),
    ("department GitLab", "department Git server"),
    ("GitLab", "Git Server"),
    ("IEEE Xplore", "ScholarNet"),
    ("ACM Digital Library", "CompuLit Library"),
    ("IEEE", "ScholarNet"),
    ("ACM", "CompuLit"),
    ("Springer Nature", "Brightwell Academic"),
    ("Turnitin", "SimiCheck"),
    ("TU Munich", "Rhenvale Technical University"),
    ("International Conference on Intelligent Computing and Communication Systems",
     "International Conference on Adaptive Computing and Networked Systems"),
    ("ICICCS", "ICACNS"),
    # recruiters
    ("TCS Digital", "Quentara Digital"),
    ("Infosys", "Brixelon"),
    ("Deloitte", "Halden & Pryce"),
    ("Wipro", "Zentaro"),
    ("SAP Labs", "Orvine Labs"),
    (r"\bSAP\b", "Orvine"),
    ("Cisco", "Trellisys"),
    ("Adobe", "Lumacraft"),
    ("Goldman Sachs", "Ashgrove Capital"),
    ("Atlassian", "Drovik"),
    ("Flipkart", "Kartvela"),
    ("Google", "Corvane"),
    ("Microsoft", "Nimbrelle"),
    ("Amazon", "Talvoro"),
    (r"\bIBM\b", "Quorvex"),
    (r"\bMeta\b", "Pellucid"),
    # course codes: UE22CS352 -> HX22CS352
    (r"\bUE(\d\d)CS(\d{3})", r"HX\1CS\2"),
]

# Inside URLs (lower-case slugs and query values).
URL = [
    ("www.pesuacaderny.com", "www.halvorixacaderny.com"),   # typosquat (rn for m)
    ("www.pesu-academy.com", "www.halvorix-academy.com"),   # hyphen combosquat
    ("www.pesuacademy.in", "www.halvorixacademy.co"),       # brand on .co (raw .in host resolves)
    ("tcs-digital", "quentara-digital"), ("goldman-sachs", "ashgrove-capital"),
    ("sap-hackathon", "orvine-hackathon"), ("springer-nature", "brightwell-academic"),
    ("tu-munich", "rhenvale"), ("iciccs", "icacns"), ("ieee-new", "scholarnet-new"),
    ("gitlabProject", "gitProject"), ("m365Renew", "officeSuiteRenew"), ("/coursera?", "/learnova?"),
    ("=google", "=corvane"), ("=microsoft", "=nimbrelle"), ("=amazon", "=talvoro"),
    ("=infosys", "=brixelon"), ("=deloitte", "=halden-pryce"), ("=wipro", "=zentaro"),
    ("=atlassian", "=drovik"), ("=flipkart", "=kartvela"), ("=aws", "=talvoro"),
    (r"\bUE(\d\d)CS(\d{3})", r"HX\1CS\2"),
]

SENDER_DOMAIN = {   # genuine domain is halvorixtech.ac.in; these are look-alikes of it
    "pes.edu.in": "halvorixtech.edu.in",
    "pes.ac.in": "halvorix.ac.in",
    "pesu.edu": "halvorixtech.edu",
    "pesu.pes.edu.in": "students.halvorixtech.edu.in",
}
SENDER_LOCAL = {
    "prakash": "n.varadan", "suresh.babu": "harish.kamath", "meera.nair": "lavanya.iyer",
    "anita.sharma": "rekha.joshi", "rajesh.kumar": "sanjay.pillai", "deepak.hegde": "mohan.shetty",
    "venkatesh.r": "arvind.s", "kavitha.rao": "shalini.bhat", "srinivas.m": "ashok.n",
    "pesuplacements": "hxplacements",
}
LINK_TECH = {"www.halvorixacaderny.com": "typosquat", "www.halvorix-academy.com": "combosquat",
             "www.halvorixacademy.co": "cctld_lookalike"}
ATT_TECH = {"docm": "macro_enabled", "xlsm": "macro_enabled", "html": "html_smuggling",
            "zip": "archive", "iso": "disk_image", "msi": "shortcut_or_script"}

# Anything from the raw identity that must not survive (case-insensitive).
FORBIDDEN = [r"\bpes\b", r"pesu", r"pes\.", r"\bUE\d\dCS", r"pes\dug\d\d", "aatmatrisha", r"\bRR Campus",
             "MRD", "prakash", "suresh", "meera", "anita", "rajesh", "deepak", "venkatesh", "kavitha",
             "srinivas", "google", "microsoft", "amazon", r"\baws\b", r"\btcs\b", "infosys", "deloitte",
             "wipro", r"\bsap\b", "cisco", "adobe", "goldman", "atlassian", "flipkart", "coursera",
             r"\bibm\b", r"\bmeta\b", "gitlab", "ieee", r"\bacm\b", "springer", "turnitin", "munich",
             "iciccs", "outlook", "onedrive", r"Teams, and"]


def sub_all(s, pairs):
    for a, b in pairs:
        s = re.sub(a, b, s) if ("\\" in a) else s.replace(a, b)
    return s


def sanitize_sender(addr):
    local, dom = addr.lower().split("@")
    local = SENDER_LOCAL.get(local, local)
    m = re.fullmatch(r"pes\d?ug(\d\d)([a-z]{2})(\d{3})", local)   # student-ID-style address
    if m:
        local = f"hx{m.group(1)}{m.group(2)}{m.group(3)}"
    return f"{local}@{SENDER_DOMAIN[dom]}"


def split_attachment(body):
    """Move 'Attachment: name.ext' lines out of the body. Returns (body, [names])."""
    names = re.findall(r"(?im)^[ \t]*Attachment:[ \t]*(\S+)[ \t]*$", body)
    body = re.sub(r"(?im)^[ \t]*Attachment:[ \t]*\S+[ \t]*$\n?", "", body)
    body = re.sub(r"\n{3,}", "\n\n", body).strip()
    return body, names


def att_meta(name, eid):
    ext = name.rsplit(".", 1)[-1].lower()
    if ext == "msi":
        return f"{name}|application/x-msi|{900 + ioc._h('size', name, eid) % 2400}"
    return ioc._fmt(name, eid)


def build_phish(raw):
    rows = []
    for _, r in raw.iterrows():
        eid = ID_OFFSET + int(r.id)
        subject = sub_all(r.subject, TEXT)
        body, atts = split_attachment(r.body)
        body = sub_all(body, TEXT)
        body = re.sub(r"https?://[^\s<>\"')]+", lambda m: sub_all(m.group(0), URL), body)
        atts = [sub_all(a, TEXT) for a in atts]
        urls = re.findall(r"https?://[^\s<>\"')]+", body)
        hosts = {ioc.host_of(u) for u in urls}
        exts = [a.rsplit(".", 1)[-1].lower() for a in atts]
        rows.append(dict(
            email_id=eid, subject=subject, sender=sanitize_sender(r.sender), body=body,
            extracted_urls=";".join(urls), source="student_vtriad", actual_class=1,
            attachments=";".join(att_meta(a, eid) for a in atts),
            link_technique=";".join(sorted(LINK_TECH[h] for h in hosts)),
            attachment_technique=";".join(ATT_TECH[e] for e in exts),
            raw_id=int(r.id), vtriad_tactic=r.vtriad_tactic, attack_goal=r.attack_goal,
            requested_action=r.requested_action))
    return pd.DataFrame(rows)


def resolves(h):
    try:
        socket.gethostbyname(h)
        return h
    except OSError:
        return None


def checks(ph):
    """Identity, brand and DNS checks over every row (phishing and genuine)."""
    text = (ph.subject + "\n" + ph.sender + "\n" + ph.body + "\n" + ph.attachments).str.cat(sep="\n")
    left = {p: len(re.findall(p, text, re.I)) for p in FORBIDDEN}
    left = {p: n for p, n in left.items() if n}
    assert not left, f"raw identity survived sanitization: {left}"
    hosts = set()
    for u in ";".join(ph.extracted_urls).split(";"):
        if u:
            hosts.add(ioc.host_of(u))
            hosts.add(ioc.host_of(u).removeprefix("www."))
    hosts |= {s.split("@")[1] for s in ph.sender}
    for h in hosts:
        assert not any(b in re.split(r"[.\-]", h) for b in ioc.REAL_BRAND_DENYLIST), f"real brand in host {h}"
    with ThreadPoolExecutor(16) as ex:
        live = [h for h in ex.map(resolves, sorted(hosts)) if h]
    assert not live, f"these hosts resolve in DNS: {live}"
    p = ph[ph.actual_class == 1]
    assert (p.attachments != "").sum() == 21 and not ph.body.str.contains(r"(?im)^\s*attachment:", regex=True).any()
    assert ((p.extracted_urls != "") | (p.attachments != "")).all(), "every phishing email needs a link or attachment"
    g = ph[ph.actual_class == 0]
    assert all(h == "halvorixtech.ac.in" or h.endswith(".halvorixtech.ac.in")
               for h in [ioc.host_of(u) for u in ";".join(g.extracted_urls).split(";") if u]
               + [s.split("@")[1] for s in g.sender]), "genuine emails must use only halvorixtech.ac.in"
    assert not g.sender.str.contains("<").any() and not ph.sender.str.contains("<").any()
    return sorted(hosts)


def main():
    if not os.path.exists(RAW):
        sys.exit(f"missing {RAW}: git show origin/turing-test:data/raw/student_vtriad_phishing.csv > {RAW}")
    raw = pd.read_csv(RAW, keep_default_na=False)
    assert len(raw) == 100 and raw.id.is_unique
    ph = build_phish(raw)

    student = pd.read_csv(STUDENT_SET, keep_default_na=False)
    old = student.set_index("email_id").loc[GENUINE_FROM_SLICE].reset_index()
    assert (old.actual_class == 0).all()
    old["sender"] = old.sender.str.replace(r"^.*<([^>]+)>\s*$", r"\1", regex=True)
    new = pd.DataFrame(GENUINE_NEW)
    new["extracted_urls"] = [";".join(re.findall(r"https?://[^\s<>\"')]+", b)) for b in new.body]
    new = new.assign(source="student_benign", actual_class=0, link_technique="", attachment_technique="")
    gen = pd.concat([old, new], ignore_index=True)
    out = pd.concat([ph, gen], ignore_index=True)
    out[["raw_id"]] = out[["raw_id"]].fillna(0).astype(int)
    out = out.fillna("")
    hosts = checks(out)
    out.to_csv(OUT, index=False, lineterminator="\n")

    # Drop cue files that no longer belong to any row (content-hash keys), so the cache matches the set.
    from src.ollama_extractor import OllamaExtractorV3
    x = OllamaExtractorV3(cache_dir=TURING_CACHE)
    keep = {x.cache_file(*x._fields(r)).name for _, r in out.iterrows()}
    if os.path.isdir(TURING_CACHE):
        for f in os.listdir(TURING_CACHE):
            if f.startswith("cue_") and f not in keep:
                os.remove(os.path.join(TURING_CACHE, f))
    print(f"wrote {OUT}: {len(out)} rows ({len(ph)} phishing, {len(gen)} genuine); "
          f"{len(hosts)} hosts checked, none resolve; no raw identity left")
    print("link techniques:", ph.link_technique.value_counts().to_dict())
    print("attachment techniques:", ph.attachment_technique.value_counts().to_dict())


if __name__ == "__main__":
    main()
