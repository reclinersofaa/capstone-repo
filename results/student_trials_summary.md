# Student benchmark: 4-source, 32-student simulation

332 emails x 32 students x 5 hours = 53,120 decisions (seed 42; cues: gemma4:12b, v3.1 prompt). Phishing rows: click rate = share of decisions where the student did not report. Genuine row: share of decisions where the student REPORTED the email (false-positive rate). 95% CIs bootstrap the emails (4,000 resamples).

| source | n | mean cues | 0 cues | 4+ cues | rate | 95% CI |
|---|---:|---:|---:|---:|---:|---|
| Student V-Triad (AI + persuasion) | 100 | 1.02 | 29 | 1 | 99.2% clicked | 97.7%-100.0% |
| Student plain LLM (naive AI) | 100 | 5.50 | 0 | 100 | 4.4% clicked | 3.1%-5.9% |
| Student Phish Bowl (real) | 62 | 2.92 | 1 | 15 | 79.7% clicked | 70.5%-88.4% |
| Genuine Halvorix | 70 | 0.03 | 68 | 0 | 0.0% reported (FP) | 0.0%-0.0% |

## By year (phishing: click rate; genuine: false-positive rate)

| source | Year 1 | Year 2 | Year 3 | Year 4 | Y1-Y4 |
|---|---:|---:|---:|---:|---:|
| Student V-Triad (AI + persuasion) | 99.3% | 99.4% | 99.2% | 99.1% | +0.2 pp |
| Student plain LLM (naive AI) | 6.0% | 5.7% | 3.9% | 2.1% | +3.9 pp |
| Student Phish Bowl (real) | 81.2% | 80.3% | 79.4% | 78.0% | +3.2 pp |
| Genuine Halvorix | 0.0% | 0.0% | 0.0% | 0.0% | +0.0 pp |

## Genuine emails with any extracted cue

2 of 70 genuine emails got at least one cue.
- 9320: urgency | Action Required: Eligibility List for NexaCore Innovations
- 9346: suspicious_link | Update: Merit Scholarship Disbursal Status for AY 2026-27

## Cue frequency by source

- Student V-Triad (AI + persuasion): suspicious_link 48, suspicious_attachment 17, suspicious_sender 14, generic_greeting 7, too_good_true 6, emotional_appeal 4, threats 3, personal_info 2, spelling_grammar 1
- Student plain LLM (naive AI): urgency 100, threats 100, suspicious_link 100, suspicious_sender 99, generic_greeting 75, personal_info 36, spelling_grammar 19, emotional_appeal 13, too_good_true 5, suspicious_attachment 3
- Student Phish Bowl (real): suspicious_link 56, suspicious_sender 41, urgency 36, too_good_true 15, personal_info 13, generic_greeting 8, threats 4, spelling_grammar 4, emotional_appeal 3, suspicious_attachment 1
- Genuine Halvorix: urgency 1, suspicious_link 1
