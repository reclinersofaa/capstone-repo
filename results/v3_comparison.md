# v3 comparison (new links + attachments + 10-cue rules)

```
                avg_cues  click_rate  rank  ci_lo  ci_hi  p_rank1  v2_click  v2_rank  v2_cues
source                                                                                       
ceas08             2.100       0.958     1  0.925  0.986    0.998     0.945      1.0    2.208
hybrid_vtriad      2.733       0.876     2  0.824  0.926    0.002     0.861      2.0    2.450
phishbowl          2.625       0.837     3  0.768  0.903    0.000     0.732      3.0    3.102
nazario            3.509       0.567     4  0.487  0.646    0.000     0.533      4.0    3.573
multi_llm          3.773       0.447     5  0.381  0.518    0.000     0.277      6.0    4.493
nigerian_fraud     4.544       0.334     6  0.245  0.423    0.000     0.303      5.0    4.656
plain_llm          4.645       0.271     7  0.201  0.348    0.000     0.185      7.0    4.873
```

## summary

```
{
 "top_source": "ceas08",
 "vtriad_rank": 2,
 "benign_FPR": 0.0,
 "benign_emails_with_any_cue": 0.13676286072772897,
 "within_agent_workday_delta": 0.033918128654970764,
 "workday_positive_agents": "30/30",
 "spearman_cues_click": -0.9642857142857145,
 "fatigue_tertiles": {
  "Low": 0.6061,
  "Medium": 0.6125,
  "High": 0.6331
 },
 "bootstrap_top_source_share": {
  "ceas08": 0.9975,
  "hybrid_vtriad": 0.0025
 },
 "decisions": 239250,
 "emails": 1595,
 "minutes": 26.4
}
```

## cue prevalence by source (share of emails)

```
                  urgency  threats  generic_greeting  spelling_grammar  emotional_appeal  too_good_true  personal_info  suspicious_sender  suspicious_link  suspicious_attachment
source                                                                                                                                                                           
ceas08               0.12     0.02              0.05              0.19              0.00           0.17           0.00               0.55             1.00                   0.00
enron_clean          0.01     0.00              0.00              0.02              0.01           0.02           0.01               0.02             0.02                   0.00
hybrid_vtriad        0.64     0.36              0.02              0.00              0.00           0.00           0.08               0.43             0.98                   0.22
multi_llm            0.80     0.59              0.80              0.00              0.00           0.06           0.30               0.00             0.95                   0.27
nazario              0.61     0.55              0.25              0.24              0.00           0.00           0.07               0.73             1.00                   0.05
nigerian_fraud       0.53     0.00              0.33              0.31              0.76           0.97           0.24               0.83             0.57                   0.00
phishbowl            0.44     0.05              0.11              0.05              0.03           0.25           0.16               0.65             0.85                   0.03
plain_llm            0.79     0.73              0.74              0.40              0.02           0.02           0.20               0.74             1.00                   0.02
spamassassin_ham     0.00     0.00              0.00              0.02              0.00           0.02           0.00               0.04             0.13                   0.00
trec07_ham           0.01     0.00              0.00              0.01              0.00           0.00           0.00               0.05             0.03                   0.00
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
      seed=42     ceas08         0.845            2         0.038  0.0
       seed=1     ceas08         0.843            2         0.032  0.0
       seed=7     ceas08         0.849            2         0.034  0.0
  drift K=1.0     ceas08         0.843            2         0.026  0.0
  drift K=3.0     ceas08         0.871            2         0.209  0.0
lambda_PV=0.5     ceas08         0.846            2         0.039  0.0
lambda_PV=0.9     ceas08         0.843            2         0.034  0.0
```