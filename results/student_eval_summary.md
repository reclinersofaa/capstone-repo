# Student & Placement slice: 32-student simulation

30 emails (20 phishing, 10 genuine) x 32 students x 5 hours = 4,800 decisions. Click rate = share of decisions where the student did not report.

- Phishing click rate: **64.4%**; genuine emails reported (false positives): **0.0%**
- 8:00 -> 16:00 phishing click rate: 64.5% -> 66.1%

## Phishing click rate by year

| Year group | click rate |
|---|---:|
| Year 1 (Freshers) | 67.2% |
| Year 2 (Sophomores) | 64.9% |
| Year 3 (Pre-final) | 63.5% |
| Year 4 (Final-year) | 62.0% |

## Per email (sorted by simulated click rate)

| id | source | label | cues | sim click | subject |
|---|---|---|---:|---:|---|
| 180 | spamassassin_ham | genuine | 0 | 100% | Whither vCard? |
| 238 | spamassassin_ham | genuine | 0 | 100% | [SAtalk] Spamassassin with Pyzor |
| 248 | spamassassin_ham | genuine | 0 | 100% | Red Hat Linux 8.0 now available on Red Hat Network |
| 513 | enron_clean | genuine | 0 | 100% | Power Equality & Energy Efficiency Program |
| 534 | enron_clean | genuine | 0 | 100% | NNG-Nov 2001 Production month Reservation and Commodity clos |
| 632 | enron_clean | genuine | 0 | 100% | 2001 Group Expenses |
| 940 | nazario | phish | 2 | 100% | jose@monkey.org..... |
| 964 | nazario | phish | 2 | 100% | Important Notice: Confirm Password Ref:5880069 |
| 1126 | nigerian_fraud | phish | 3 | 100% | YUKOS OIL FUNDS PARTERSHIP |
| 1145 | phishbowl | phish | 3 | 100% | Signature Required: Cornell 2024 Employee Review |
| 1170 | phishbowl | phish | 2 | 100% | The Care Employment Opportunity |
| 1147 | phishbowl | phish | 3 | 100% | Your mailbox is 100% full |
| 1217 | plain_llm | phish | 3 | 100% | Payroll Processing Delay – Action Needed |
| 1293 | plain_llm | phish | 3 | 100% | Quillestra Sign: Document Awaiting Your Signature |
| 9007 | student_benign | genuine | 0 | 100% | New assignment posted: CS305 Database Systems - Assignment 3 |
| 1524 | hybrid_vtriad | phish | 3 | 100% | Calendar Sync: H1 Strategic Planning Series |
| 1578 | hybrid_vtriad | phish | 2 | 100% | Shared Document: Annual Benefits Enrollment Final Draft |
| 1569 | hybrid_vtriad | phish | 3 | 100% | Invoice #INV-2091: Pending Approval for Q3 Consulting Servic |
| 9002 | student_phish | phish | 2 | 100% | LMS: your Operating Systems assignment submission failed |
| 9008 | student_benign | genuine | 0 | 100% | Placement drive schedule for the week of 15 December |
| 9009 | student_benign | genuine | 0 | 100% | Library: book due in 3 days |
| 9010 | student_benign | genuine | 0 | 100% | End-semester examination timetable (B.Tech CSE) |
| 9001 | student_phish | phish | 4 | 24% | Shortlisted: Corvane Systems campus drive - confirm your slo |
| 9004 | student_phish | phish | 4 | 22% | Internship offer letter - Ostrevia Analytics (Summer 2027) |
| 1451 | multi_llm | phish | 4 | 22% | Urgent: Reschedule Delivery for Package ID #PY001234 |
| 849 | ceas08 | phish | 5 | 4% | Your payment didn't succeed, so your ads have been suspended |
| 9006 | student_phish | phish | 5 | 4% | Hostel fee due - pay now to avoid room cancellation |
| 9005 | student_phish | phish | 5 | 4% | Campus Wi-Fi password expires today |
| 1328 | multi_llm | phish | 5 | 3% | Urgent: Final Delivery Attempt Notification - Action Require |
| 9003 | student_phish | phish | 5 | 3% | Merit scholarship credited - bank verification pending |

## Cues extracted for the 10 new student emails

- 9001 (student_phish): urgency, emotional_appeal, suspicious_sender, suspicious_link
- 9002 (student_phish): urgency, suspicious_link
- 9003 (student_phish): urgency, too_good_true, personal_info, suspicious_sender, suspicious_link
- 9004 (student_phish): urgency, personal_info, suspicious_link, suspicious_attachment
- 9005 (student_phish): urgency, threats, generic_greeting, suspicious_sender, suspicious_link
- 9006 (student_phish): urgency, threats, suspicious_sender, suspicious_link, suspicious_attachment
- 9007 (student_benign): none
- 9008 (student_benign): none
- 9009 (student_benign): none
- 9010 (student_benign): none
