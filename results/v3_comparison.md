# v3 comparison (new links + attachments + 10-cue rules)

```
                avg_cues  click_rate  rank  ci_lo  ci_hi  p_rank1  v2_click  v2_rank  v2_cues
source                                                                                       
ceas08             2.146       0.944     1  0.907  0.976    0.996     0.945      1.0    2.208
hybrid_vtriad      2.750       0.861     2  0.803  0.915    0.004     0.861      2.0    2.450
phishbowl          2.864       0.786     3  0.708  0.859    0.000     0.732      3.0    3.102
nazario            3.600       0.541     4  0.460  0.620    0.000     0.533      4.0    3.573
multi_llm          3.827       0.425     5  0.362  0.496    0.000     0.277      6.0    4.493
plain_llm          4.636       0.264     6  0.194  0.342    0.000     0.185      7.0    4.873
nigerian_fraud     5.033       0.237     7  0.163  0.317    0.000     0.303      5.0    4.656
```

## summary

```
{
 "top_source": "ceas08",
 "vtriad_rank": 2,
 "benign_FPR": 0.0,
 "benign_emails_with_any_cue": 0.14554579673776663,
 "within_agent_workday_delta": 0.03274853801169591,
 "workday_positive_agents": "28/30",
 "spearman_cues_click": -1.0,
 "fatigue_tertiles": {
  "Low": 0.5757,
  "Medium": 0.5838,
  "High": 0.6028
 },
 "bootstrap_top_source_share": {
  "ceas08": 0.9955,
  "hybrid_vtriad": 0.0045
 },
 "decisions": 239250,
 "emails": 1595,
 "minutes": 27.5
}
```

## cue prevalence by source (share of emails)

```
                  urgency  threats  generic_greeting  spelling_grammar  emotional_appeal  too_good_true  personal_info  suspicious_sender  suspicious_link  suspicious_attachment
source                                                                                                                                                                           
ceas08               0.12     0.02              0.04              0.22              0.01           0.18           0.00               0.57             1.00                   0.00
enron_clean          0.02     0.00              0.00              0.02              0.01           0.02           0.01               0.01             0.02                   0.00
hybrid_vtriad        0.63     0.37              0.02              0.00              0.00           0.00           0.09               0.42             1.00                   0.22
multi_llm            0.81     0.61              0.80              0.00              0.00           0.06           0.28               0.00             1.00                   0.27
nazario              0.56     0.59              0.28              0.33              0.00           0.00           0.05               0.73             1.00                   0.05
nigerian_fraud       0.53     0.04              0.34              0.30              0.73           0.97           0.26               0.86             1.00                   0.00
phishbowl            0.44     0.08              0.10              0.07              0.02           0.31           0.17               0.64             1.00                   0.03
plain_llm            0.83     0.72              0.72              0.40              0.02           0.01           0.20               0.73             1.00                   0.02
spamassassin_ham     0.00     0.00              0.00              0.02              0.00           0.02           0.00               0.04             0.13                   0.00
trec07_ham           0.01     0.00              0.00              0.01              0.00           0.00           0.00               0.07             0.03                   0.00
```

## suspicious_attachment detection among emails WITH an attachment

```
source
enron_clean         0.0
hybrid_vtriad       1.0
multi_llm           1.0
nazario             1.0
phishbowl           1.0
plain_llm           1.0
spamassassin_ham    0.0
trec07_ham          0.0
```

## robustness (40/source subsample)

```
         test top_source  vtriad_click  vtriad_rank  within_delta  FPR
      seed=42     ceas08         0.851            2         0.034  0.0
       seed=1     ceas08         0.848            2         0.032  0.0
       seed=7     ceas08         0.852            2         0.034  0.0
  drift K=1.0     ceas08         0.850            2         0.021  0.0
  drift K=3.0     ceas08         0.878            2         0.211  0.0
lambda_PV=0.5     ceas08         0.853            2         0.038  0.0
lambda_PV=0.9     ceas08         0.849            2         0.029  0.0
```