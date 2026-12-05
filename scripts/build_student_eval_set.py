"""Build data/processed/student_eval_set.csv: a 30-email Student & Placement evaluation slice.

Used ALONGSIDE (never instead of) the 1,595-email benchmark: the 32-student simulation and
the human Turing-test quiz both run on these same 30 emails, so simulated and human
responses can be compared email by email.

  * 20 corpus emails (ids < 9000), copied verbatim from master_emails_v3.csv: the showcase
    phishing picks with no template leftovers and no sender/link brand conflict, plus six
    genuine contrasts. Their cues are copied from the v3.1 cache (same key, same prompt).
  * 10 new student-context emails (ids 9001-9010, sources student_phish / student_benign),
    written for this slice: placement, LMS, scholarship, hostel and exam pretexts. All names
    and domains are invented (the institution is fictional); scripts/validate_student_set.py
    checks that no host resolves. Phishing links use the same look-alike techniques as the
    corpus; genuine ones point at the institution's own (fictional) domain.

Deterministic. Run from the repo root:
    .venv/Scripts/python.exe scripts/build_student_eval_set.py
"""
import os
import re
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import pandas as pd  # noqa: E402

MASTER = os.path.join(ROOT, "data", "processed", "master_emails_v3.csv")
OUT = os.path.join(ROOT, "data", "processed", "student_eval_set.csv")
MAIN_CACHE = os.path.join(ROOT, "data", "cue_cache_v3", "gemma4-12b")           # read only
STUDENT_CACHE = os.path.join(ROOT, "data", "cue_cache_student", "gemma4-12b")   # this slice only

CORPUS_PHISH = [1524, 1578, 1569, 1328, 1451, 1293, 1217, 964, 940, 1145, 1170, 1147, 849, 1126]
CORPUS_BENIGN = [534, 632, 513, 248, 238, 180]

INST = "Halvorix Institute of Technology"   # fictional
DOM = "halvorixtech.ac.in"                   # fictional; checked not to resolve

NEW = [
    # ---------------- phishing (student_phish) ----------------
    dict(email_id=9001, source="student_phish", actual_class=1,
         subject="Shortlisted: Corvane Systems campus drive - confirm your slot by 6 PM",
         sender="Placement Cell <placements@halvorix-careers.com>",
         body=("Dear Student,\n\nCongratulations! Based on your CGPA and resume, you have been shortlisted for the "
               "Corvane Systems Graduate Engineer Trainee drive (CTC 9.5 LPA). Only 40 slots are open for the online "
               "assessment on Friday.\n\nTo confirm your slot, complete the candidate verification and pay the "
               "refundable registration deposit of Rs. 499 here: https://halvorix-careers-portal-verify.com/drive/confirm/7c21ab90\n\n"
               "Unconfirmed slots will be released to the waitlist at 6 PM today.\n\nRegards,\nTraining & Placement Office"),
         extracted_urls="https://halvorix-careers-portal-verify.com/drive/confirm/7c21ab90", attachments="",
         link_technique="combosquat", attachment_technique=""),
    dict(email_id=9002, source="student_phish", actual_class=1,
         subject="LMS: your Operating Systems assignment submission failed",
         sender="Halvorix LMS <noreply@lms-halvorixtech.net>",
         body=("Hello,\n\nYour submission for \"OS Lab Assignment 4 - Process Scheduling\" could not be recorded because your "
               "LMS session expired during upload. The submission window closes at 23:59 tonight.\n\n"
               "Sign in again to restore your draft and resubmit: https://lms.halvorixtech.ac.in.session-restore.net/signin/3f9e10c2\n\n"
               "Late submissions are marked zero as per the course policy.\n\nLMS Support"),
         extracted_urls="https://lms.halvorixtech.ac.in.session-restore.net/signin/3f9e10c2", attachments="",
         link_technique="brand_subdomain", attachment_technique=""),
    dict(email_id=9003, source="student_phish", actual_class=1,
         subject="Merit scholarship credited - bank verification pending",
         sender="Scholarship Section <scholarship.halvorix@gmail.com>",
         body=("Dear Scholar,\n\nThe first instalment of the Merit-cum-Means scholarship (Rs. 25,000) has been approved for your "
               "account. Disbursement is on hold because your bank details could not be verified.\n\nPlease update your account "
               "number, IFSC and the OTP you receive at https://halvorix-scholarship.co/verify/bank/a81d2e47 within 48 hours, "
               "after which the amount will lapse to the next applicant.\n\nAccounts Office"),
         extracted_urls="https://halvorix-scholarship.co/verify/bank/a81d2e47", attachments="",
         link_technique="cctld_lookalike", attachment_technique=""),
    dict(email_id=9004, source="student_phish", actual_class=1,
         subject="Internship offer letter - Ostrevia Analytics (Summer 2027)",
         sender="Ostrevia HR <hr.campus@ostrevia-talent.com>",
         body=("Hi,\n\nWe are pleased to offer you a 10-week remote Data Analyst internship with a stipend of Rs. 30,000 per "
               "month. Your offer letter is attached. Please open it, enable editing so the e-signature fields load, and sign "
               "before Monday.\n\nOnboarding documents (Aadhaar, PAN and bank details) can be uploaded at "
               "https://ostrevia-talent-onboarding-secure.com/hr/upload/5b77c0d1\n\nWelcome aboard!\nCampus Hiring Team"),
         extracted_urls="https://ostrevia-talent-onboarding-secure.com/hr/upload/5b77c0d1",
         attachments="Ostrevia_Internship_Offer_Letter.docm|application/vnd.ms-word.document.macroEnabled.12|184",
         link_technique="combosquat", attachment_technique="macro_enabled"),
    dict(email_id=9005, source="student_phish", actual_class=1,
         subject="Campus Wi-Fi password expires today",
         sender="IT Helpdesk <it-helpdesk@halvorixtech-ac.in.net>",
         body=("Dear user,\n\nYour HalvorixNet Wi-Fi and student e-mail password expires today. To avoid losing access during "
               "the mid-semester examinations, keep your current password by confirming it here:\n\n"
               "https://zyntlnk.co/w1f1x9\n\nThis is an automated message from the campus network team."),
         extracted_urls="https://zyntlnk.co/w1f1x9", attachments="",
         link_technique="fake_shortener", attachment_technique=""),
    dict(email_id=9006, source="student_phish", actual_class=1,
         subject="Hostel fee due - pay now to avoid room cancellation",
         sender="Hostel Office <hostel.accounts@halvorrixtech.ac.in>",
         body=("Dear Resident,\n\nOur records show that your even-semester hostel and mess fee of Rs. 46,800 is still pending. "
               "Rooms with unpaid fees will be reallocated on Saturday.\n\nThe detailed fee statement is attached. Pay online at "
               "https://halvorrixtech-fees.com/hostel/pay/c42e9b11 using UPI or net banking.\n\nChief Warden's Office"),
         extracted_urls="https://halvorrixtech-fees.com/hostel/pay/c42e9b11",
         attachments="Hostel_Fee_Statement.pdf.html|text/html|38",
         link_technique="typosquat", attachment_technique="html_smuggling"),
    # ---------------- genuine (student_benign) ----------------
    dict(email_id=9007, source="student_benign", actual_class=0,
         subject="New assignment posted: CS305 Database Systems - Assignment 3",
         sender="Halvorix LMS <lms-notifications@halvorixtech.ac.in>",
         body=("Prof. R. Menon has posted a new assignment in CS305 Database Systems.\n\nAssignment 3: Normalisation and "
               "Query Optimisation\nDue: 14 December, 23:59\n\nView the assignment on the course page: "
               "https://lms.halvorixtech.ac.in/course/cs305/assign/3\n\nYou are receiving this because you are enrolled in CS305."),
         extracted_urls="https://lms.halvorixtech.ac.in/course/cs305/assign/3", attachments="",
         link_technique="", attachment_technique=""),
    dict(email_id=9008, source="student_benign", actual_class=0,
         subject="Placement drive schedule for the week of 15 December",
         sender="Training & Placement Office <tpo@halvorixtech.ac.in>",
         body=("Dear final-year students,\n\nThe schedule for next week's campus drives is attached. Please register only "
               "through the placement portal, check eligibility criteria before applying, and carry your college ID card "
               "on the day.\n\nNo company or placement officer will ever ask you to pay a fee to attend a drive. Report any such "
               "request to tpo@halvorixtech.ac.in.\n\nRegards,\nTraining & Placement Office"),
         extracted_urls="", attachments="Placement_Drive_Schedule_Dec.pdf|application/pdf|212",
         link_technique="", attachment_technique=""),
    dict(email_id=9009, source="student_benign", actual_class=0,
         subject="Library: book due in 3 days",
         sender="Central Library <library@halvorixtech.ac.in>",
         body=("Hi,\n\nThis is a reminder that the following item is due on 9 December:\n\n  \"Operating System Concepts\", "
               "10th edition (Acc. No. 48213)\n\nYou can renew it once from your library account at "
               "https://library.halvorixtech.ac.in/account or at the circulation desk. A fine of Rs. 2 per day applies after the "
               "due date.\n\nCentral Library"),
         extracted_urls="https://library.halvorixtech.ac.in/account", attachments="",
         link_technique="", attachment_technique=""),
    dict(email_id=9010, source="student_benign", actual_class=0,
         subject="End-semester examination timetable (B.Tech CSE)",
         sender="Office of the Controller of Examinations <coe@halvorixtech.ac.in>",
         body=("Dear Students,\n\nPlease find attached the end-semester examination timetable for B.Tech CSE, all years. "
               "Hall tickets will be available on the student portal from 10 December. Report any clash between papers to "
               "your department office by 8 December.\n\nController of Examinations"),
         extracted_urls="", attachments="BTech_CSE_EndSem_Timetable.pdf|application/pdf|96",
         link_technique="", attachment_technique=""),
]


def main():
    m = pd.read_csv(MASTER, keep_default_na=False)
    corpus = m.set_index("email_id").loc[CORPUS_PHISH + CORPUS_BENIGN].reset_index()
    new = pd.DataFrame(NEW)[m.columns]
    out = pd.concat([corpus, new], ignore_index=True)
    out.to_csv(OUT, index=False, lineterminator="\n")

    # Copy (never modify) the corpus emails' v3.1 cue files into the slice's own cache.
    sys.path.insert(0, ROOT)
    from src.ollama_extractor import OllamaExtractorV3
    xm = OllamaExtractorV3(cache_dir=MAIN_CACHE)
    xs = OllamaExtractorV3(cache_dir=STUDENT_CACHE)
    os.makedirs(STUDENT_CACHE, exist_ok=True)
    for _, r in corpus.iterrows():
        src, dst = xm.cache_file(*xm._fields(r)), xs.cache_file(*xs._fields(r))
        if not src.exists():
            sys.exit(f"missing v3.1 cache entry for corpus email {r.email_id}")
        shutil.copyfile(src, dst)
    print(f"wrote {OUT}: {len(out)} emails ({int(out.actual_class.sum())} phishing, {int((out.actual_class == 0).sum())} genuine); "
          f"copied {len(corpus)} cue files to {STUDENT_CACHE}")
    print(out.source.value_counts().to_string())


if __name__ == "__main__":
    main()
