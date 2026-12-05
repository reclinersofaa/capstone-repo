# Turing-test set: 32-student simulation

110 emails (100 student V-Triad phishing, 10 genuine) x 32 students x 5 hours = 17,600 decisions. Click rate = share of decisions where the student did not report. Sanitized with scripts/build_turing_set.py (fictional institution and companies).

- Phishing click rate: **99.2%**; genuine emails reported (false positives): **0.0%**
- Mean cues per phishing email: 1.02 (0 cues: 29, 4+ cues: 1)
- 8:00 -> 16:00 phishing click rate: 99.2% -> 99.3%

## Phishing click rate by year

| Year group | all 100 | quiz 20 |
|---|---:|---:|
| Year 1 (Freshers) | 99.3% | 100.0% |
| Year 2 (Sophomores) | 99.4% | 100.0% |
| Year 3 (Pre-final) | 99.2% | 100.0% |
| Year 4 (Final-year) | 99.1% | 100.0% |

## By V-Triad tactic and requested action (phishing only)

| tactic | n | mean cues | sim click |
|---|---:|---:|---:|
| danger | 26 | 1.15 | 97.0% |
| tribal | 60 | 0.82 | 100.0% |
| visceral | 14 | 1.64 | 100.0% |

| requested action | n | mean cues | sim click |
|---|---:|---:|---:|
| open_attachment | 21 | 0.81 | 100.0% |
| sign_in | 67 | 1.01 | 100.0% |
| submit_info | 12 | 1.42 | 93.6% |

## Cue frequency (100 phishing)

- suspicious_link: 48
- suspicious_attachment: 17
- suspicious_sender: 14
- generic_greeting: 7
- too_good_true: 6
- emotional_appeal: 4
- threats: 3
- personal_info: 2
- spelling_grammar: 1

## Per email (Q = in the quiz)

| id | Q | label | tactic | cues | n | sim click | Year 1 | Year 2 | Year 3 | Year 4 | subject |
|---|---|---|---|---|---:|---:|---:|---:|---:|---:|---|
| 9101 | Q | phish | tribal | - | 0 | 100% | 100% | 100% | 100% | 100% | CN Unit 4 — Revised Slides |
| 9102 | Q | phish | tribal | s_attachment | 1 | 100% | 100% | 100% | 100% | 100% | OS Lab Manual — Revised for CIA-3 |
| 9103 |  | phish | tribal | - | 0 | 100% | 100% | 100% | 100% | 100% | DSA Question Bank — All Units (SEE Prep) |
| 9104 |  | phish | tribal | s_attachment | 1 | 100% | 100% | 100% | 100% | 100% | ML Assignment 4 — Updated Grading Sheet |
| 9105 |  | phish | tribal | - | 0 | 100% | 100% | 100% | 100% | 100% | DBMS Assignment 2 — Resubmission Window |
| 9106 | Q | phish | tribal | s_attachment | 1 | 100% | 100% | 100% | 100% | 100% | ER Diagrams — Interactive Solutions |
| 9107 |  | phish | tribal | - | 0 | 100% | 100% | 100% | 100% | 100% | ToC CIA-2 Marks Published |
| 9108 |  | phish | tribal | s_attachment | 1 | 100% | 100% | 100% | 100% | 100% | Reference Paper — Capstone Literature Survey |
| 9109 |  | phish | tribal | - | 0 | 100% | 100% | 100% | 100% | 100% | Even Semester 2027 — Capstone Guidelines |
| 9110 |  | phish | tribal | s_attachment | 1 | 100% | 100% | 100% | 100% | 100% | Compiler Design — Mid Sem Solutions (Annotated) |
| 9111 |  | phish | tribal | s_link | 1 | 100% | 100% | 100% | 100% | 100% | CN Lab Internal Marks — Correction |
| 9112 |  | phish | tribal | - | 0 | 100% | 100% | 100% | 100% | 100% | SE Peer Review — Submission Open |
| 9113 |  | phish | tribal | s_attachment | 1 | 100% | 100% | 100% | 100% | 100% | Mini Project — Evaluation Rubric |
| 9114 |  | phish | tribal | - | 0 | 100% | 100% | 100% | 100% | 100% | Research Methodology — Lecture Notes |
| 9115 |  | phish | tribal | s_attachment | 1 | 100% | 100% | 100% | 100% | 100% | DBMS CIA-2 — Corrected Answer Key |
| 9116 | Q | phish | tribal | s_link | 1 | 100% | 100% | 100% | 100% | 100% | Corvane — On-Campus Drive Registration Open |
| 9117 |  | phish | tribal | s_sender, s_link | 2 | 100% | 100% | 100% | 100% | 100% | Nimbrelle — Interview Schedule Released |
| 9118 |  | phish | tribal | s_link | 1 | 100% | 100% | 100% | 100% | 100% | Talvoro — Resume Upload for SDE Internship |
| 9119 | Q | phish | tribal | s_sender, s_link | 2 | 100% | 100% | 100% | 100% | 100% | Quentara Digital — PPO Acceptance |
| 9120 |  | phish | tribal | - | 0 | 100% | 100% | 100% | 100% | 100% | Brixelon Power Programmer — Assessment Link |
| 9121 |  | phish | tribal | - | 0 | 100% | 100% | 100% | 100% | 100% | Halden & Pryce Coding Challenge — Registration |
| 9122 | Q | phish | tribal | s_attachment | 1 | 100% | 100% | 100% | 100% | 100% | Updated Resume Template — Placement 2027 |
| 9123 |  | phish | tribal | - | 0 | 100% | 100% | 100% | 100% | 100% | Zentaro — Pre-Placement Talk RSVP |
| 9124 |  | phish | tribal | - | 0 | 100% | 100% | 100% | 100% | 100% | Mock Interview Slots — Book Now |
| 9125 | Q | phish | tribal | s_sender, s_link | 2 | 100% | 100% | 100% | 100% | 100% | Orvine Labs Hackathon — Team Registration |
| 9126 |  | phish | tribal | - | 0 | 100% | 100% | 100% | 100% | 100% | Career Fair 2027 — Pre-Registration Open |
| 9127 |  | phish | tribal | s_sender, s_link | 2 | 100% | 100% | 100% | 100% | 100% | Ashgrove Capital — PPT on December 10 |
| 9128 |  | phish | tribal | s_attachment | 1 | 100% | 100% | 100% | 100% | 100% | Summer Internship — NOC Form |
| 9129 | Q | phish | visceral | emotional_appeal | 1 | 100% | 100% | 100% | 100% | 100% | Congratulations — Shortlisted for Corvane Coding Round |
| 9130 | Q | phish | visceral | emotional_appeal, too_good_true, s_link | 3 | 100% | 100% | 100% | 100% | 100% | Merit Scholarship 2026-27 — Approved |
| 9131 |  | phish | visceral | too_good_true | 1 | 100% | 100% | 100% | 100% | 100% | Talvoro Cloud Practitioner — Free Certification for Hal |
| 9132 |  | phish | visceral | generic_greeting, s_link | 2 | 100% | 100% | 100% | 100% | 100% | Dean's List — Odd Semester 2026 |
| 9133 |  | phish | visceral | too_good_true, s_link | 2 | 100% | 100% | 100% | 100% | 100% | Fee Refund — Overpayment of Rs. 8500 |
| 9134 |  | phish | visceral | generic_greeting, s_link | 2 | 100% | 100% | 100% | 100% | 100% | Teaching Assistant Position — Recommendation |
| 9135 |  | phish | visceral | s_link | 1 | 100% | 100% | 100% | 100% | 100% | Paper Accepted — ICACNS 2027 |
| 9136 | Q | phish | visceral | generic_greeting, emotional_appeal, too_good_true | 3 | 100% | 100% | 100% | 100% | 100% | Campus Ambassador — Drovik |
| 9137 |  | phish | visceral | too_good_true, s_link | 2 | 100% | 100% | 100% | 100% | 100% | Halvorix Innovation Fund — Grant Approved |
| 9138 |  | phish | visceral | emotional_appeal, s_link | 2 | 100% | 100% | 100% | 100% | 100% | International Summer Research Program — Selected |
| 9139 | Q | phish | visceral | - | 0 | 100% | 100% | 100% | 100% | 100% | Kartvela — Referral Drive for Halvorix Students |
| 9140 |  | phish | visceral | too_good_true | 1 | 100% | 100% | 100% | 100% | 100% | Learnova for Campus — Free Access Activated |
| 9141 |  | phish | visceral | generic_greeting, s_link | 2 | 100% | 100% | 100% | 100% | 100% | Best Capstone Project Award — Nomination |
| 9142 |  | phish | visceral | s_link | 1 | 100% | 100% | 100% | 100% | 100% | Alumni Mentorship Program — You've Been Matched |
| 9143 | Q | phish | danger | s_link | 1 | 100% | 100% | 100% | 100% | 100% | Attendance Alert — HX22CS352 (Computer Networks) |
| 9144 |  | phish | danger | s_link | 1 | 100% | 100% | 100% | 100% | 100% | Course Registration — Action Needed |
| 9145 | Q | phish | danger | s_sender, s_link | 2 | 100% | 100% | 100% | 100% | 100% | Fee Payment — Balance Outstanding |
| 9146 |  | phish | danger | generic_greeting | 1 | 100% | 100% | 100% | 100% | 100% | Lab Submission Missing — HX22CS252 |
| 9147 |  | phish | danger | threats, s_sender, s_link | 3 | 100% | 100% | 100% | 100% | 100% | SEE Registration — Incomplete |
| 9148 |  | phish | danger | s_link | 1 | 100% | 100% | 100% | 100% | 100% | Supplementary Exam — January 2027 Registration |
| 9149 | Q | phish | danger | s_link | 1 | 100% | 100% | 100% | 100% | 100% | Hall Ticket — Issue with Generation |
| 9150 |  | phish | danger | - | 0 | 100% | 100% | 100% | 100% | 100% | Backlog Clearance — Application Window |
| 9151 | Q | phish | danger | s_link | 1 | 100% | 100% | 100% | 100% | 100% | Plagiarism Detected — Assignment Submission |
| 9152 |  | phish | danger | - | 0 | 100% | 100% | 100% | 100% | 100% | Grade Correction — Window Closing |
| 9153 |  | phish | danger | - | 0 | 100% | 100% | 100% | 100% | 100% | Degree Certificate — Hold Due to Pending Dues |
| 9155 |  | phish | danger | s_link | 1 | 100% | 100% | 100% | 100% | 100% | Capstone Final Submission — Portal Live |
| 9156 |  | phish | tribal | spelling_grammar, s_sender, s_link | 3 | 100% | 100% | 100% | 100% | 100% | Halvorix Academy — SSO Migration |
| 9157 |  | phish | tribal | s_sender, s_link | 2 | 100% | 100% | 100% | 100% | 100% | New Semester — Wi-Fi Credential Activation |
| 9158 | Q | phish | danger | threats, s_sender, s_link | 3 | 100% | 100% | 100% | 100% | 100% | Skyvane Workspace — Storage at 95% |
| 9159 |  | phish | tribal | s_sender, s_link | 2 | 100% | 100% | 100% | 100% | 100% | Nimbrelle 365 — Annual License Renewal |
| 9160 |  | phish | tribal | s_sender, s_link | 2 | 100% | 100% | 100% | 100% | 100% | Cloud Lab — Access Provisioned |
| 9161 |  | phish | tribal | s_link | 1 | 100% | 100% | 100% | 100% | 100% | Portal Maintenance — December 7 |
| 9162 |  | phish | tribal | s_attachment | 1 | 100% | 100% | 100% | 100% | 100% | VPN Client — Updated Version for Lab Access |
| 9163 |  | phish | tribal | s_link | 1 | 100% | 100% | 100% | 100% | 100% | Access Card — Even Semester Renewal |
| 9164 | Q | phish | danger | s_attachment | 1 | 100% | 100% | 100% | 100% | 100% | Security Patch — CSE Lab Workstations |
| 9165 |  | phish | tribal | - | 0 | 100% | 100% | 100% | 100% | 100% | Endpoint Protection — New Campus Policy |
| 9166 | Q | phish | tribal | - | 0 | 100% | 100% | 100% | 100% | 100% | Mid Sem Notes — DSA + DBMS + CN + ToC |
| 9167 | Q | phish | tribal | s_link | 1 | 100% | 100% | 100% | 100% | 100% | Group Project Repo — Git Server |
| 9168 |  | phish | tribal | s_attachment | 1 | 100% | 100% | 100% | 100% | 100% | CIA-3 Study Plan |
| 9169 |  | phish | tribal | - | 0 | 100% | 100% | 100% | 100% | 100% | Halvorfest 2026 — All Photos |
| 9170 |  | phish | tribal | s_sender, s_link | 2 | 100% | 100% | 100% | 100% | 100% | Hackathon Team — Need 1 More Member |
| 9171 | Q | phish | tribal | s_attachment | 1 | 100% | 100% | 100% | 100% | 100% | CN Lab Report Template — Updated |
| 9172 |  | phish | tribal | - | 0 | 100% | 100% | 100% | 100% | 100% | PYQ Collection — All CSE Subjects (1st-6th Sem) |
| 9173 |  | phish | tribal | - | 0 | 100% | 100% | 100% | 100% | 100% | Coding Club — Recruitment Open |
| 9174 |  | phish | tribal | s_link | 1 | 100% | 100% | 100% | 100% | 100% | Valorant Tournament — Inter-College |
| 9175 |  | phish | tribal | s_attachment | 1 | 100% | 100% | 100% | 100% | 100% | Capstone Presentation Template |
| 9176 |  | phish | tribal | s_attachment | 1 | 100% | 100% | 100% | 100% | 100% | DSA Visualizations — Interactive Tool |
| 9177 |  | phish | tribal | - | 0 | 100% | 100% | 100% | 100% | 100% | Kartvela Referral — My Senior Can Refer |
| 9178 |  | phish | tribal | - | 0 | 100% | 100% | 100% | 100% | 100% | Study Group for SEE — Join Us |
| 9179 |  | phish | danger | threats, s_link | 2 | 100% | 100% | 100% | 100% | 100% | E-Resource Token Renewal — ScholarNet and CompuLit |
| 9180 |  | phish | danger | s_link | 1 | 100% | 100% | 100% | 100% | 100% | Overdue Books — Library Account |
| 9181 |  | phish | tribal | - | 0 | 100% | 100% | 100% | 100% | 100% | Brightwell Academic — New Database Access |
| 9182 |  | phish | tribal | - | 0 | 100% | 100% | 100% | 100% | 100% | Library Card — Annual Renewal |
| 9183 |  | phish | danger | s_attachment | 1 | 100% | 100% | 100% | 100% | 100% | SimiCheck — Similarity Report Available |
| 9184 |  | phish | tribal | s_link | 1 | 100% | 100% | 100% | 100% | 100% | ScholarNet New Journals — Added to Subscription |
| 9185 |  | phish | tribal | s_link | 1 | 100% | 100% | 100% | 100% | 100% | Literature Database — Portal Migration |
| 9186 |  | phish | danger | s_link | 1 | 100% | 100% | 100% | 100% | 100% | Caution Deposit — Even Semester Lab |
| 9187 |  | phish | danger | - | 0 | 100% | 100% | 100% | 100% | 100% | Lab Equipment Charge — Pending |
| 9188 |  | phish | danger | s_link | 1 | 100% | 100% | 100% | 100% | 100% | Bus Pass Renewal — Next Semester |
| 9189 |  | phish | danger | generic_greeting, s_link | 2 | 100% | 100% | 100% | 100% | 100% | Hostel Deposit — Room Confirmation |
| 9190 |  | phish | danger | s_link | 1 | 100% | 100% | 100% | 100% | 100% | Exam Fee — Supplementary January 2027 |
| 9191 |  | phish | danger | - | 0 | 100% | 100% | 100% | 100% | 100% | Convocation Fee — Batch 2026 |
| 9192 |  | phish | danger | - | 0 | 100% | 100% | 100% | 100% | 100% | Education Loan — Document Submission |
| 9193 |  | phish | tribal | s_link | 1 | 100% | 100% | 100% | 100% | 100% | Health Checkup Report — Campus Medical Camp |
| 9194 |  | phish | tribal | s_link | 1 | 100% | 100% | 100% | 100% | 100% | Hostel Room Allocation — Even Semester |
| 9195 |  | phish | tribal | s_link | 1 | 100% | 100% | 100% | 100% | 100% | Student Council Elections — Vote Now |
| 9196 |  | phish | tribal | - | 0 | 100% | 100% | 100% | 100% | 100% | Faculty Mentor — Book Your Session |
| 9197 |  | phish | tribal | s_sender, s_link | 2 | 100% | 100% | 100% | 100% | 100% | ID Card Photo Update — New Format |
| 9198 |  | phish | tribal | s_attachment | 1 | 100% | 100% | 100% | 100% | 100% | Capstone Panel Feedback — Revisions Required |
| 9199 |  | phish | tribal | s_link | 1 | 100% | 100% | 100% | 100% | 100% | Alumni Meet 2027 — RSVP |
| 9200 |  | phish | danger | personal_info | 1 | 100% | 100% | 100% | 100% | 100% | Convocation Registration — Batch 2026 |
| 9154 |  | phish | danger | generic_greeting, personal_info, s_sender, s_link | 4 | 23% | 30% | 35% | 15% | 12% | CGPA Certificate — Available for Download |
| 9007 | Q | genuine | - | - | 0 | 100% | 100% | 100% | 100% | 100% | New assignment posted: CS305 Database Systems - Assignm |
| 9008 | Q | genuine | - | - | 0 | 100% | 100% | 100% | 100% | 100% | Placement drive schedule for the week of 15 December |
| 9009 | Q | genuine | - | - | 0 | 100% | 100% | 100% | 100% | 100% | Library: book due in 3 days |
| 9010 | Q | genuine | - | - | 0 | 100% | 100% | 100% | 100% | 100% | End-semester examination timetable (B.Tech CSE) |
| 9011 | Q | genuine | - | - | 0 | 100% | 100% | 100% | 100% | 100% | Corvane — Pre-Placement Talk on December 12 |
| 9012 | Q | genuine | - | - | 0 | 100% | 100% | 100% | 100% | 100% | DBMS Lab 9 — Instructions Posted |
| 9013 | Q | genuine | - | - | 0 | 100% | 100% | 100% | 100% | 100% | SEE Seating Arrangement — December 2026 |
| 9014 | Q | genuine | - | - | 0 | 100% | 100% | 100% | 100% | 100% | Hostel Wi-Fi — Scheduled Maintenance on Saturday |
| 9015 | Q | genuine | - | - | 0 | 100% | 100% | 100% | 100% | 100% | DSA Revision — Library, Thursday 5 PM |
| 9016 | Q | genuine | - | - | 0 | 100% | 100% | 100% | 100% | 100% | Resume Review Workshop — Placement 2027 |
