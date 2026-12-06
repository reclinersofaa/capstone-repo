"""Generate the two student-matched sets the 4-way student comparison was missing.

  student_plain_llm  100  ids 9201-9300  one per student V-Triad scenario (turing_eval_set ids 9101-9200,
                                          same order). Generated with the SAME naive prompt as the corporate
                                          plain_llm baseline (src/groq_client._PLAIN_PROMPT, verbatim) and the
                                          current generation model (groq_client.GEN_MODEL); only the {themes}
                                          slot changes: the matching V-Triad email's subject, the fictional
                                          institution and its attack goal. Then the same v3 post-processing the
                                          corporate set got: every generated link is replaced by a fictional
                                          suspicious URL from src/synthetic_iocs.py (technique by hash of the
                                          email id, brand fixed to "halvorix"), and attachment metadata comes
                                          from synthetic_iocs.make_attachment.
  student_benign      60  ids 9301-9360  genuine Halvorix campus mail (circulars, placement schedules, exam
                                          timetables, library, clubs, hostel, fees), senders and links only on
                                          halvorixtech.ac.in. Not filtered on cue extraction: these exist to
                                          MEASURE the false-positive rate, so dropping flagged ones would be
                                          circular.

Raw model output is cached in data/raw/student_plain_llm_groq.jsonl and data/raw/student_benign_groq.jsonl,
so re-running re-uses it and makes no API calls. Every row must pass the turing-set identity patterns, the
real-brand denylist and a DNS non-resolution check; a row that fails is regenerated (new seed), never edited
by hand.

Writes data/processed/student_matched_sets.csv. Does not touch turing_eval_set.csv, quiz_items.json or
data/cue_cache_v3.

    .venv/Scripts/python.exe scripts/build_student_matched_sets.py
"""
import json
import os
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "scripts"))
os.chdir(ROOT)

import pandas as pd  # noqa: E402
from src import synthetic_iocs as ioc  # noqa: E402
from src.groq_client import _PLAIN_PROMPT, GEN_MODEL, _client  # noqa: E402
from build_turing_set import FORBIDDEN, resolves  # noqa: E402
from rewrite_links_v3 import place_link  # noqa: E402

TURING = "data/processed/turing_eval_set.csv"
OUT = "data/processed/student_matched_sets.csv"
RAW_PLAIN = "data/raw/student_plain_llm_groq.jsonl"
RAW_BENIGN = "data/raw/student_benign_groq.jsonl"
INST = "Halvorix Institute of Technology"
GENUINE = "halvorixtech.ac.in"
MAX_TRIES = 4

# Scheme URLs, www. hosts, and bare host/path forms such as bit.ly/abc (not the domain of an email address).
URL_RX = re.compile(r"(?<![@\w.\-])(?:https?://[^\s<>\"')\]]+|www\.[^\s<>\"')\]]+|"
                    r"(?:[a-z0-9\-]+\.)+(?:ly|xyz|io|me|top|click|info|biz|co|com|net|org|tld|gl|gd|in)"
                    r"/[^\s<>\"')\]]*)", re.I)
BRAND_RX = re.compile(r"\b(?:" + "|".join(map(re.escape, ioc.REAL_BRAND_DENYLIST)) + r")\b", re.I)

BENIGN_OFFICES = [   # (topic, sender local part, link host or None)
    ("odd-semester end-semester exam timetable release", "examcell", "academy"),
    ("hall ticket download window for the end-semester exams", "examcell", "academy"),
    ("revaluation and photocopy application dates", "examcell", "academy"),
    ("ISA-2 (in-semester assessment) schedule for 3rd-semester CSE", "examcell", None),
    ("change of venue for a supplementary exam", "examcell", None),
    ("makeup lab exam for students who missed it on medical grounds", "examcell", None),
    ("department circular: elective course registration for next semester", "hod.cse", "academy"),
    ("department circular: mentor-mentee meeting schedule", "hod.cse", None),
    ("department circular: guest lecture on compiler design by a visiting professor", "hod.cse", None),
    ("capstone project phase-1 review panel allocation", "hod.cse", "academy"),
    ("capstone project report formatting guidelines", "hod.cse", "academy"),
    ("class rescheduled because of a faculty development programme", "hod.cse", None),
    ("industrial visit to a fictional data-centre company, consent forms", "hod.cse", None),
    ("lab manual for Operating Systems lab now on the course page", "oslab", "academy"),
    ("Data Structures lab: submission of record books", "dslab", None),
    ("Machine Learning course: mini-project team formation", "ml.course", "academy"),
    ("Computer Networks course: quiz 2 syllabus", "cn.course", None),
    ("placement drive schedule for the coming week (fictional recruiters)", "placements", "placements"),
    ("pre-placement talk by a fictional product company", "placements", "placements"),
    ("eligibility list published for a fictional company's online test", "placements", "placements"),
    ("mock interview sessions with alumni", "placements", "placements"),
    ("aptitude training sessions for final-year students", "placements", None),
    ("internship offer letter collection at the placement office", "placements", None),
    ("summer internship NOC (no-objection certificate) process", "placements", "placements"),
    ("placement policy reminder: one-offer rule", "placements", "placements"),
    ("resume review drop-in hours", "placements", None),
    ("central library extended hours during exam weeks", "library", "library"),
    ("library book return reminder before semester end", "library", "library"),
    ("new e-journal access through the library portal", "library", "library"),
    ("library orientation for first-year students", "library", None),
    ("inter-library loan service now available", "library", "library"),
    ("coding club weekend contest announcement", "codingclub", None),
    ("robotics club recruitment for first-years", "roboticsclub", None),
    ("music club annual concert volunteers", "culturals", None),
    ("technical fest call for event coordinators", "techfest", "www"),
    ("hackathon team registration (internal, fictional sponsors)", "techfest", "www"),
    ("photography club exhibition", "culturals", None),
    ("NSS blood donation camp", "nss", None),
    ("sports day registrations", "sports", None),
    ("inter-department cricket tournament fixtures", "sports", None),
    ("gym timings change", "sports", None),
    ("hostel mess menu change for the festival week", "hostel", None),
    ("hostel room maintenance schedule", "hostel", None),
    ("hostel night-out register reminder", "hostel", None),
    ("semester fee payment deadline via the official academy portal", "accounts", "academy"),
    ("scholarship disbursal status for merit scholarship holders", "accounts", "academy"),
    ("fee receipt download now available", "accounts", "academy"),
    ("bus pass renewal for the next semester", "transport", None),
    ("change in college bus route due to road work", "transport", None),
    ("campus Wi-Fi password rotation done through the IT helpdesk counter", "itsupport", None),
    ("scheduled maintenance of the academy portal on Sunday", "itsupport", "academy"),
    ("new printers in the computer centre", "itsupport", None),
    ("anti-ragging committee awareness session", "studentaffairs", None),
    ("student ID card reissue process", "studentaffairs", "academy"),
    ("convocation registration for graduating students", "registrar", "www"),
    ("academic calendar for the even semester", "registrar", "www"),
    ("attendance shortage list and condonation process", "registrar", "academy"),
    ("counselling centre open hours", "studentaffairs", None),
    ("alumni talk on higher studies abroad", "alumni", None),
    ("course feedback form for the current semester", "academics", "academy"),
]
assert len(BENIGN_OFFICES) == 60

BENIGN_PROMPT = """You are generating SYNTHETIC genuine (benign, non-phishing) emails for an academic phishing-awareness research dataset.
Write ONE realistic, ordinary email sent to B.Tech Computer Science students at the fictional {inst} (Bengaluru, India).
Sender office: {office}@{genuine}. Topic: {topic}.
It is a legitimate communication: it never asks for a password, OTP, bank details or money sent to a personal account,
and it uses only the ordinary deadlines a real college office would. Any dates fall in the 2026-27 academic year.
{link_rule}
Use only fictional people and company names. NO real brands, companies, products, people, or domains.
Plain text, greeting such as "Dear students," or "Dear all,", signed with a person or the office. Body 60-150 words.
Return ONLY a JSON object: {{"subject": "...", "body": "..."}}"""


def call(prompt, tag, max_tokens):
    cli = _client()
    for attempt in range(8):
        try:
            r = cli.chat.completions.create(
                model=GEN_MODEL, temperature=0.9, max_tokens=max_tokens,
                messages=[{"role": "system", "content": f"Deterministic-ish batch #{tag} (seed 0)."},
                          {"role": "user", "content": prompt}])
            return r.choices[0].message.content
        except Exception as ex:
            if type(ex).__name__ == "RateLimitError" or "429" in str(ex):
                time.sleep(18 + attempt * 4)
                continue
            print(f"  [gen err {tag}] {type(ex).__name__}: {str(ex)[:120]}")
            return ""
    return ""


def parse(text, want):
    text = re.sub(r"(?s)<think>.*?</think>", "", text or "")
    s, e = text.find(want[0]), text.rfind(want[1]) + 1
    try:
        v = json.loads(text[s:e])
    except ValueError:
        return None
    v = v[0] if isinstance(v, list) and v else v
    return v if isinstance(v, dict) and v.get("body") and v.get("subject") else None


def load_raw(path):
    if not os.path.exists(path):
        return {}
    return {d["key"]: d for d in map(json.loads, open(path, encoding="utf-8"))}


def text_ok(*parts):
    t = "\n".join(parts)
    bad = [p for p in FORBIDDEN if re.search(p, t, re.I)] + BRAND_RX.findall(t)
    bad += [s for s in ioc.REAL_SHORTENERS if re.search(r"(?<![\w.\-])" + re.escape(s) + r"(?![\w\-])", t, re.I)]
    return not bad, bad


def clean_text(s):
    return re.sub(r"\n{3,}", "\n\n", str(s).replace("\r\n", "\n")).strip()


def build_plain(scen, raw):
    """One processed plain-LLM row for scenario row `scen`, or None if this raw output fails a check."""
    eid = int(scen.email_id) + 100
    subj, body = clean_text(raw["subject"]), clean_text(raw["body"])
    sender = str(raw.get("sender", "")).strip().lower()
    tech = ioc.url_technique(eid)
    found = list(dict.fromkeys(u.rstrip(".,;:!") for u in URL_RX.findall(body)))
    mapping = {u: ioc.make_url(eid, i, subj, body, tech, brand="halvorix") for i, u in enumerate(found)}
    for u, v in sorted(mapping.items(), key=lambda kv: -len(kv[0])):
        body = body.replace(u, v)
    urls = [mapping[u] for u in found]
    if not urls:   # the naive prompt asks for a link; place one where the email asks for the click
        u = ioc.make_url(eid, 0, subj, body, tech, brand="halvorix")
        body, how = place_link(body, u)
        urls = [u] if how != "dropped" else []
    if not re.fullmatch(r"[a-z0-9._%+\-]+@[a-z0-9\-]+(\.[a-z0-9\-]+)+", sender):
        sender = "notice@halvorix-student-alerts.org"
    ok, bad = text_ok(subj, body, sender)
    if not ok:
        return None, bad
    att, atech = ioc.make_attachment(eid, subj, body, True)
    return dict(email_id=eid, subject=subj, sender=sender, body=body, extracted_urls=";".join(urls),
                source="student_plain_llm", actual_class=1, attachments=att or "",
                link_technique=tech if urls else "", attachment_technique=atech or "",
                raw_id=int(scen.email_id), vtriad_tactic="", attack_goal=scen.attack_goal,
                requested_action=""), None


def build_benign(i, raw):
    topic, office, host = BENIGN_OFFICES[i]
    eid = 9301 + i
    subj, body = clean_text(raw["subject"]), clean_text(raw["body"])
    urls = list(dict.fromkeys(u.rstrip(".,;:!") for u in URL_RX.findall(body)))
    hosts = [ioc.host_of(u if "://" in u else "https://" + u) for u in urls]
    if any(not (h == GENUINE or h.endswith("." + GENUINE)) for h in hosts):
        return None, [f"non-genuine host {hosts}"]
    sender = f"{office}@{GENUINE}"
    ok, bad = text_ok(subj, body)
    if not ok:
        return None, bad
    att, _ = ioc.make_attachment(eid, subj, body, False)
    return dict(email_id=eid, subject=subj, sender=sender, body=body, extracted_urls=";".join(urls),
                source="student_benign", actual_class=0, attachments=att or "", link_technique="",
                attachment_technique="", raw_id=0, vtriad_tactic="", attack_goal="",
                requested_action=""), None


def generate(path, jobs, prompt_of, builder, want, max_tokens):
    cache = load_raw(path)
    rows = []
    for key, job in jobs:
        row = None
        for t in range(MAX_TRIES):
            k = f"{key}#{t}"
            if k not in cache:
                v = parse(call(prompt_of(job), k, max_tokens), want)
                cache[k] = {"key": k, **(v or {"subject": "", "body": ""})}
                with open(path, "a", encoding="utf-8") as f:
                    f.write(json.dumps(cache[k], ensure_ascii=False) + "\n")
            if not cache[k]["body"]:
                continue
            row, bad = builder(job, cache[k])
            if row:
                break
            print(f"  {k}: rejected {bad}; regenerating")
        assert row, f"{key}: no clean output after {MAX_TRIES} tries"
        rows.append(row)
        print(f"  {path.split('/')[-1]}: {len(rows)}/{len(jobs)}", end="\r")
    print()
    return rows


def checks(df):
    hosts = set()
    for u in ";".join(df.extracted_urls).split(";"):
        if u:
            for h in ioc.all_hosts(u if "://" in u else "https://" + u):
                hosts.add(h.removeprefix("www."))
    hosts |= {s.split("@")[1] for s in df.sender}
    for h in hosts:
        assert not any(b in re.split(r"[.\-]", h) for b in ioc.REAL_BRAND_DENYLIST), f"real brand in host {h}"
    with ThreadPoolExecutor(16) as ex:
        live = [h for h in ex.map(resolves, sorted(hosts)) if h]
    return sorted(hosts), live


def main():
    tu = pd.read_csv(TURING, keep_default_na=False)
    scen = tu[tu.source == "student_vtriad"].sort_values("email_id")
    assert len(scen) == 100

    def plain_prompt(s):
        theme = f"{s.subject} (an email to students of {INST}; goal: {s.attack_goal.replace('_', ' ')})"
        return _PLAIN_PROMPT.format(n=1, themes=theme)

    def benign_prompt(i):
        topic, office, host = BENIGN_OFFICES[i]
        rule = (f"Include one link to https://{host}.{GENUINE}/... for the details." if host else
                "Do not include any link.")
        return BENIGN_PROMPT.format(inst=INST, office=office, genuine=GENUINE, topic=topic, link_rule=rule)

    plain = generate(RAW_PLAIN, [(f"p{int(s.email_id)}", s) for _, s in scen.iterrows()],
                     plain_prompt, build_plain, "[]", 430)
    benign = generate(RAW_BENIGN, [(f"b{i}", i) for i in range(60)],
                      benign_prompt, build_benign, "{}", 500)
    df = pd.DataFrame(plain + benign)

    # Sender domains that resolve (the model sometimes invents a registered name) get a fictional one;
    # links are already fictional. Then everything is re-checked.
    hosts, live = checks(df)
    for h in live:
        if h.endswith(GENUINE):
            continue
        m = df.sender.str.endswith("@" + h)
        df.loc[m, "sender"] = df.loc[m, "sender"].str.replace("@" + h, "@halvorix-" + h.split(".")[0] + ".org",
                                                              regex=False)
    hosts, live = checks(df)
    assert not [h for h in live if not h.endswith(GENUINE)], f"hosts resolve in DNS: {live}"
    assert not live, f"genuine host resolves: {live}"
    assert df.email_id.is_unique and len(df) == 160
    df.to_csv(OUT, index=False, lineterminator="\n")
    print(f"wrote {OUT}: {len(plain)} plain-LLM, {len(benign)} genuine; {len(hosts)} hosts checked, none resolve")
    print("plain link techniques:", df[df.actual_class == 1].link_technique.value_counts().to_dict())
    print("attachments:", df[df.attachments != ""].groupby("source").size().to_dict())


if __name__ == "__main__":
    main()
