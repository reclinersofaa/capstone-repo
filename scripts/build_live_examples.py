"""Rebuild showcase/live_examples.json: the preloaded examples on the live scorer page (showcase/live.html).

Since Dec 2026 the examples are student PLACEMENT emails at the fictional Halvorix Institute of Technology,
written in the layout of real university placement-cell mail (group mailing, shortlist and final-select
Excel sheets, a PPT + online-assessment schedule, a drive-details block that points to the placements app).
Three groups:

  * phish   - persuasion-style placement phishing that copies that layout (macro "shortlist" sheet,
              offer acceptance asking for portal credentials, drive registration on a look-alike app)
  * genuine - the genuine versions: OA shortlist with an .xlsx list, drive announcement, final selects
  * obvious - one crude scam, for contrast

Every name, company and domain is invented; the build fails if any sender or link host resolves in DNS.
Cues come from gemma4:12b with the v3.1 rules (same prompt, parser and rules as the corpus), cached in
data/cue_cache_live_placement/gemma4-12b/ (never the benchmark caches). Students: the 32-student cohort via
server/scorer.score_email, the same path /api/score uses.

    .venv/Scripts/python.exe scripts/build_live_examples.py      # needs local Ollama the first time
"""
import json
import re
import socket
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
OUT = ROOT / "showcase" / "live_examples.json"
V3_CSV = ROOT / "data" / "processed" / "master_emails_v3.csv"
CSV_OUT = ROOT / "data" / "processed" / "master_emails_v4.csv"
CACHE = ROOT / "data" / "cue_cache_live_placement" / "gemma4-12b"
XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
XLSM = "application/vnd.ms-excel.sheet.macroEnabled.12"
SIGN = "\n\nRegards,\nPlacement and Training Cell\nHalvorix Institute of Technology"

EMAILS = {
    "phish": ("Placement phishing", [
        dict(id="P1", sender="placements@halvorixtech-edu.co",
             subject="Corvane Systems – OA Shortlist and Slot Allocation | 2027 Batch",
             attachments=f"Corvane_OA_Shortlist_2027.xlsm|{XLSM}|46",
             body=("Dear All,\n\nCorvane Systems is visiting our campus on 9th December 2026 to conduct a PPT and online "
                   "test. The shortlist and your allotted OA slot are in the attached sheet.\n\nWednesday, December 9, 2026\n"
                   "  - 9:00 AM – 9:45 AM: Pre-Placement Talk, 2B Auditorium\n"
                   "  - Followed by: 90-minute Online Assessment\n\n"
                   "Note : Open the sheet on your laptop and click Enable Content to load your slot, then confirm it "
                   "before 6 PM today. Unconfirmed slots will be released to the waitlist." + SIGN)),
        dict(id="P2", sender="placements@halvorixtech-placements.co",
             subject="Kestrova Technologies – Final Selects (2027 Batch)",
             attachments=f"Kestrova_Final_Selects_2027.xlsx|{XLSX}|31",
             body=("Dear All,\n\nWe are happy to announce the final selection list for Kestrova Technologies "
                   "(Full Time + Internship). Please find the list of selected students attached.\n\n"
                   "Selected students must accept the offer on the Kestrova onboarding portal by tomorrow 10 AM, "
                   "logging in with your SRN and placement portal password, so that the offer letter can be "
                   "released:\nhttps://kestrova-onboarding.halvorixtech-placements.co/accept\n\n"
                   "Congratulations to all the selected students!" + SIGN)),
        dict(id="P3", sender="placementsupport@halvorix-placements-app.co",
             subject="Upcoming Placement Opportunity: Brenmoor Analytics — Check Details!",
             attachments=f"Brenmoor_Eligible_Students_2027.xlsx|{XLSX}|24",
             body=("Dear Student,\n\nWe are pleased to inform you that Brenmoor Analytics is organizing a Full Time "
                   "Employment recruitment drive. The list of eligible students is attached.\n\nEvent: Brenmoor Analytics | Graduate Engineer Trainee | Drive\n"
                   "Date: 16th December 2026, 08:30\nRounds: Online assessment, Interview\n"
                   "Application Deadline: 8 Dec 2026, 09:00 pm\nRole: Graduate Engineer Trainee\nLocation: Bengaluru\n"
                   "CTC: ₹7.20 LPA\nEligibility: UG CGPA ≥ 7.0 | Active Backlogs: 0\nDepartments: B.Tech CSE, AIML\n\n"
                   "The Placements App is under maintenance this week, so please register here:\n"
                   "https://halvorix-placements-app.co/register?drive=brenmoor\n\n"
                   "Best regards,\nPlacement and Training Cell\nHalvorix Institute of Technology")),
    ]),
    "genuine": ("Genuine placement mail", [
        dict(id="G1", sender="placements@halvorixtech.ac.in",
             subject="Corvane Systems – PPT and Online Assessment | Shortlisted Students",
             attachments=f"Corvane_OA_Shortlist_2027.xlsx|{XLSX}|38;Corvane_OA_Instructions.pdf|application/pdf|212",
             body=("Dear All,\n\nCorvane Systems is visiting our campus on 9th December 2026 to conduct a PPT and online "
                   "test. All the shortlisted students (list attached) are hereby informed to assemble in the 2B "
                   "Auditorium at sharp 9 AM.\n\nNote : Carry you Laptop for the process.\n\nWednesday, December 9, 2026\n"
                   "  - 9:00 AM – 9:45 AM: Pre-Placement Talk\n"
                   "  - Followed by: 90-minute Online Assessment (Please see attached instructions)\n\n"
                   "Thursday, December 10, 2026\n  - 1:30 PM Sharp: Interviews for shortlisted students "
                   "(venue will be shared with the interview list)" + SIGN)),
        dict(id="G2", sender="placementsupport@halvorixtech.ac.in",
             subject="Upcoming Placement Opportunity: Brenmoor Analytics — Check Details!",
             attachments=f"Brenmoor_Eligible_Students_2027.xlsx|{XLSX}|24",
             body=("Dear Student,\n\nWe are pleased to inform you that Brenmoor Analytics is organizing a Full Time "
                   "Employment recruitment drive. The list of eligible students is attached.\n\nEvent: Brenmoor Analytics | Graduate Engineer Trainee | Drive\n"
                   "Date: 16th December 2026, 08:30\nRounds: Online assessment, Interview\n"
                   "Application Deadline: 8 Dec 2026, 09:00 pm\nRole: Graduate Engineer Trainee\nLocation: Bengaluru\n"
                   "CTC: ₹7.20 LPA\nEligibility: UG CGPA ≥ 7.0 | Active Backlogs: 0\nDepartments: B.Tech CSE, AIML\n\n"
                   "Please visit the Halvorix Placements App for more information.\n\nFor queries, contact Placement Cell."
                   "\n\nBest regards,\nPlacement and Training Cell\nHalvorix Institute of Technology")),
        dict(id="G3", sender="placements@halvorixtech.ac.in",
             subject="Kestrova Technologies – Final Selects (2027 Batch)",
             attachments=f"Kestrova_Final_Selects_2027.xlsx|{XLSX}|29",
             body=("Dear All,\n\nWe are happy to announce the final selection list for Kestrova Technologies "
                   "(Full Time + Internship). Please find the list of selected students attached.\n\n"
                   "Selected students will receive the offer letter from the company on their registered email ID "
                   "within two weeks. Please do not reply to this mail; for queries contact the Placement Cell.\n\n"
                   "Congratulations to all the selected students!" + SIGN)),
    ]),
    "obvious": ("Obvious scam", [
        dict(id="O1", sender="placement.desk@halvorix-placement-desk.xyz",
             subject="URGENT!!! Your placement registration will be CANCELLED",
             attachments="",
             body=("Dear Student,\n\nYour placement registeration is INCOMPLETE and will be cancelled today. You have also "
                   "been selected for a guaranteed job with ₹25 LPA package!!! Pay the ₹999 verification fee and "
                   "send your bank account number and placement portal password within 2 hours or you will be "
                   "BLOCKED from all drives.\n\nhttp://halvorix-placement-desk.xyz/verify?id=4471\n\nPlacement Desk")),
        dict(id="O2", sender="hr.offers@kestrova-careers-hiring.top",
             subject="CONGRATULATIONS!!! Offer Letter Kestrova – Accept Now",
             attachments="Offer_Letter_Kestrova.pdf.exe|application/x-msdownload|412",
             body=("Dear Candidate,\n\nCongratulation you are SELECTED in Kestrova Technologies with ₹18 LPA without "
                   "interview!!! Open the attached offer letter and pay ₹2,500 refundable onboarding deposit before "
                   "midnight. Offer will EXPIRE if not accepted today.\n\nPay here: http://kestrova-careers-hiring.top/pay\n\n"
                   "HR Team")),
        dict(id="O3", sender="scholarship.cell@halvorix-scholarship-cell.xyz",
             subject="Final Notice: Placement Scholarship ₹50,000 credited – verify bank details",
             attachments="",
             body=("Dear Student,\n\nYou have WON the Halvorix placement scholarship of ₹50,000!!! To receive the amount "
                   "reply with your bank account number, IFSC, debit card number and the OTP you receive. If you do "
                   "not verify within 1 hour the amount will be given to another student.\n\n"
                   "http://halvorix-scholarship-cell.xyz/claim?ref=88213\n\nScholarship Cell")),
    ]),
}
URL_RX = re.compile(r"https?://[^\s)>\]]+")


def hosts(e):
    hs = {e["sender"].split("@")[1]}
    hs |= {re.sub(r"^https?://", "", u).split("/")[0] for u in URL_RX.findall(e["body"])}
    return hs


def main():
    for _, (_, items) in EMAILS.items():
        for e in items:
            for h in hosts(e):
                try:
                    socket.gethostbyname(h)
                    sys.exit(f"{e['id']}: host {h} resolves in DNS; use an invented domain")
                except OSError:
                    pass
    from server.scorer import score_email
    from src.ollama_extractor import OllamaExtractorV3
    ext = OllamaExtractorV3(model="gemma4:12b", cache_dir=str(CACHE))
    out = {}
    for key, (label, items) in EMAILS.items():
        examples = []
        for e in items:
            urls = ";".join(URL_RX.findall(e["body"]))
            fields = (e["subject"], e["sender"], e["body"], urls, e["attachments"])
            cues = ext.extract_v3(*fields)          # cache-first; calls the local model only on a miss
            s = score_email(cues)
            examples.append({"email_id": e["id"], "source": key, "sender": e["sender"], "subject": e["subject"],
                             "body": e["body"], "attachments": e["attachments"], "link_technique": "",
                             "cues": cues, "n_cues": len(cues), "engine": "gemma4:12b", "mode": "cached",
                             "overall_click_rate": s["overall_click_rate"], "per_hour": s["per_hour"],
                             "workday_delta": s["workday_delta"]})
            print(f"{e['id']}: {len(cues)} cues {cues} -> CTR {s['overall_click_rate']}%")
        out[key] = {"label": label, "examples": examples}
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print("wrote", OUT)
    # master_emails_v4.csv = these 9 demo emails on top (ids 9901-9909) + the untouched v3 corpus below.
    # v3 stays the research corpus; every published number comes from v3, not v4.
    import pandas as pd
    v3 = pd.read_csv(V3_CSV)
    tech = {"P1": "macro_enabled", "O2": "double_extension"}
    rows = [{"email_id": 9901 + i, "subject": e["subject"], "sender": e["sender"], "body": e["body"],
             "extracted_urls": ";".join(URL_RX.findall(e["body"])), "source": "live_demo_" + e["source"],
             "actual_class": 0 if e["source"] == "genuine" else 1, "attachments": e["attachments"],
             "link_technique": "", "attachment_technique": tech.get(e["email_id"], "")}
            for i, e in enumerate(ex for g in out.values() for ex in g["examples"])]
    v4 = pd.concat([pd.DataFrame(rows, columns=v3.columns), v3], ignore_index=True)
    assert v4.email_id.is_unique and len(v4) == len(v3) + len(rows)
    v4.to_csv(CSV_OUT, index=False, encoding="utf-8")
    print("wrote", CSV_OUT, f"({len(rows)} demo emails on top + {len(v3)} v3 emails)")


if __name__ == "__main__":
    main()
