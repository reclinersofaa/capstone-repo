# Full v3.1 corpus: gemma4:12b vs Claude Sonnet 5.5 as cue extractor (32 students)

1595 emails x 32 students x 5 hours each; seed 42; v3.1 rules. Claude via Message Batches (thinking off, structured JSON). Total API cost $1.4784 (cap $3.00); tokens {'input': 826096, 'output': 36375, 'write_1h': 10976, 'write_5m': 0, 'read': 8747872}. Bootstrap: emails resampled within source, 2,000 times.

## Phishing sources, ranked by simulated click rate

| source | n | cues gemma | cues Claude | click gemma (rank) | click Claude (rank) | P(1st) gemma | P(1st) Claude | mean rank Claude |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| hybrid_vtriad | 120 | 2.73 | 3.21 | 87.0% (2) | 69.3% (1) | 0.5% | 97.2% | 1.03 |
| ceas08 | 130 | 2.10 | 3.38 | 95.5% (1) | 58.8% (2) | 99.5% | 2.8% | 1.97 |
| phishbowl | 88 | 2.62 | 4.23 | 82.8% (3) | 38.0% (3) | 0.0% | 0.0% | 3.01 |
| multi_llm | 150 | 3.77 | 4.45 | 43.2% (5) | 24.2% (4) | 0.0% | 0.0% | 4.42 |
| nazario | 110 | 3.51 | 4.72 | 54.7% (4) | 23.3% (5) | 0.0% | 0.0% | 4.67 |
| plain_llm | 110 | 4.65 | 5.03 | 25.7% (7) | 16.3% (6) | 0.0% | 0.0% | 5.91 |
| nigerian_fraud | 90 | 4.54 | 5.83 | 32.5% (6) | 7.3% (7) | 0.0% | 0.0% | 6.99 |

## Genuine sources (share reported = false positives)

| source | n | cues gemma | cues Claude | reported gemma | reported Claude |
|---|---:|---:|---:|---:|---:|
| enron_clean | 200 | 0.10 | 0.10 | 0.0% | 0.0% |
| spamassassin_ham | 447 | 0.20 | 0.03 | 0.0% | 0.0% |
| trec07_ham | 150 | 0.09 | 0.07 | 0.0% | 0.0% |
