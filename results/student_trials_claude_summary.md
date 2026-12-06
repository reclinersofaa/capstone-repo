# Student benchmark with Claude Sonnet 5.5 as extractor (vs gemma4:12b)

Same 332 emails, v3.1 prompt, 32 students, seed 42; only the cue extractor differs. Phishing: click rate. Genuine: share of decisions where the email was reported (false positive). 95% CIs bootstrap the emails.

| source | n | mean cues gemma | mean cues Claude | 4+ cues gemma | 4+ cues Claude | rate gemma | rate Claude | 95% CI Claude |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Student V-Triad (AI + persuasion) | 100 | 1.02 | 1.27 | 1 | 0 | 99.2% | 100.0% | 100.0%-100.0% |
| Student plain LLM (naive AI) | 100 | 5.50 | 6.17 | 100 | 100 | 4.4% | 0.6% | 0.4%-0.9% |
| Student Phish Bowl (real) | 62 | 2.92 | 4.47 | 15 | 49 | 79.7% | 28.8% | 20.0%-38.5% |
| Genuine Halvorix | 70 | 0.03 | 0.06 | 0 | 0 | 0.0% | 0.0% | 0.0%-0.0% |

## By year, Claude extractor (gemma in brackets)

| source | Year 1 | Year 2 | Year 3 | Year 4 |
|---|---:|---:|---:|---:|
| Student V-Triad (AI + persuasion) | 100.0% (99.3%) | 100.0% (99.4%) | 100.0% (99.2%) | 100.0% (99.1%) |
| Student plain LLM (naive AI) | 0.8% (6.0%) | 0.8% (5.7%) | 0.7% (3.9%) | 0.2% (2.1%) |
| Student Phish Bowl (real) | 31.7% (81.2%) | 29.8% (80.3%) | 28.3% (79.4%) | 25.3% (78.0%) |
| Genuine Halvorix | 0.0% (0.0%) | 0.0% (0.0%) | 0.0% (0.0%) | 0.0% (0.0%) |

## Cue frequency by source (Claude | gemma)

- Student V-Triad (AI + persuasion): suspicious_link 70|48, generic_greeting 20|7, suspicious_attachment 20|17, personal_info 6|2, threats 5|3, suspicious_sender 3|14, emotional_appeal 2|4, urgency 1|0, too_good_true 0|6, spelling_grammar 0|1
- Student plain LLM (naive AI): urgency 100|100, suspicious_link 100|100, threats 100|100, generic_greeting 99|75, suspicious_sender 97|99, personal_info 78|36, spelling_grammar 22|19, emotional_appeal 13|13, too_good_true 5|5, suspicious_attachment 3|3
- Student Phish Bowl (real): suspicious_sender 58|41, suspicious_link 56|56, spelling_grammar 38|4, urgency 33|36, too_good_true 32|15, personal_info 29|13, emotional_appeal 11|3, generic_greeting 10|8, threats 9|4, suspicious_attachment 1|1
- Genuine Halvorix: threats 3|0, urgency 1|1, suspicious_link 0|1

## Genuine emails with any Claude cue

- 9316: threats | Action Required: Mini-Project Team Registration for CS402
- 9320: urgency | Action Required: Eligibility List for NexaCore Innovations
- 9324: threats | Action Required: Summer 2027 Internship NOC Process
- 9345: threats | Reminder: Semester Fee Payment Deadline for AY 2026-27
