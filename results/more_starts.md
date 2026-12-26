# One number, measured again with 200 new random starts

Made by `scripts/more_starts_report.py`. After how many passes of training does simple thinking once stop helping, with 1,024 steps? The plan used 20 random starts for each deck, seeds 1 to 20. These are 200 others, seeds 1001 to 1200. 95% intervals in brackets. None of the nine answers changes.

| Game | 20 starts | 200 new starts | All 220 | Curve in PREDICTION.md |
|---|---|---|---|---|
| Leduc, 10 ranks | 135 (118 to 154) | 120 (110 to 131) | 122 (112 to 133) | 97.7 |
| Leduc, 13 ranks | 154 (139 to 172) | 145 (140 to 149) | 146 (141 to 150) | 109 |
| Leduc, 14 ranks | 106 (89.7 to 124) | 118 (112 to 124) | 117 (111 to 122) | 112 |
| Leduc, 15 ranks | 53.2 (49.7 to 56.9) | 54.3 (52.7 to 55.9) | 54.2 (52.7 to 55.6) | 115 |
| Leduc, 16 ranks | 61.1 (55.5 to 67.3) | 69.6 (65.4 to 74.0) | 68.6 (64.5 to 72.9) | 117 |
| Leduc, 17 ranks | 73.3 (63.1 to 85.2) | 79.9 (76.4 to 83.6) | 79.3 (76.0 to 82.7) | 119 |
| Leduc, 18 ranks | 75.0 (63.0 to 89.4) | 76.2 (73.0 to 79.5) | 76.1 (73.0 to 79.3) | 121 |
| Leduc, 19 ranks | 82.1 (69.5 to 97.0) | 90.6 (85.9 to 95.6) | 89.8 (85.3 to 94.6) | 123 |
| Leduc, 20 ranks | 117 (88.0 to 155) | 109 (94.7 to 126) | 110 (97.3 to 125) | 124 |

## What question 6 says for thinking once (Leduc, 20 ranks)

| The truth from | Passes | Curve from all decks: 124 | Curve from small decks: 134 | Copy of 8 ranks: 86.7 | Question 6, thinking once |
|---|---|---|---|---|---|
| The plan's 20 starts | 117 (88.0 to 155) | 1.06 (too high) | 1.15 (too high) | 1.35 (too low) | **yes** |
| 200 new starts | 109 (94.7 to 126) | 1.13 (too high) | 1.23 (too high) | 1.26 (too low) | **yes** |
| All 220 starts | 110 (97.3 to 125) | 1.12 (too high) | 1.21 (too high) | 1.27 (too low) | **yes** |
| The second reviewer's own solver, 105 other starts | 102 (88.9 to 117) | 1.22 (too high) | 1.32 (too high) | 1.18 (too low) | **no** |

**This yes is close to a coin toss.** The frozen rule says yes if the number lies between 107 and 155. The new starts put it at 109, just above that limit, and their interval lies on both sides of it. If the 200 new starts are drawn again, with repeats, the rule says yes in 61.4% of 1,000 draws. The answer stays, because the plan scored it that way.

Below 107, copying 8 ranks is good enough (within 1.25), and the curve from small decks no longer is. The curve from all decks is close in every row of the table.

With only 20 starts, drawn from all 220, the rule says yes in 53.1% of the draws. In all draws only this number changes. The other two numbers of question 6 stay as they were.

## Can we trust an interval from 20 starts?

I drew 20 of the 200 new starts 200 times, and made an interval from each draw. It should hold the value from all 200 starts in about 95% of the draws. **With 20 ranks it does so in only 68%.** So for this number the intervals from 20 starts are too narrow in some decks. A ratio that crosses 1 more than once is not the main reason: the last column shows how often that happens.

| Game | The interval holds the value | Crosses 1 more than once |
|---|---|---|
| Leduc, 10 ranks | 90% | 0% |
| Leduc, 13 ranks | 93% | 0% |
| Leduc, 14 ranks | 92% | 1% |
| Leduc, 15 ranks | 98% | 0% |
| Leduc, 16 ranks | 88% | 0% |
| Leduc, 17 ranks | 98% | 2% |
| Leduc, 18 ranks | 98% | 0% |
| Leduc, 19 ranks | 91% | 0% |
| Leduc, 20 ranks | 68% | 6% |

## Why this number is so hard to measure

Loss with thinking divided by loss without it, for all starts together. The number is where this crosses 1. It crosses slowly, so a small change in the curve moves it far.

| Game | 32 passes | 48 passes | 64 passes | 96 passes | 128 passes | 192 passes | 256 passes | 384 passes |
|---|---|---|---|---|---|---|---|---|
| Leduc, 10 ranks | 0.698 | 0.767 | 0.815 | 0.937 | 1.013 | 1.298 | 1.679 | 2.395 |
| Leduc, 13 ranks | 0.682 | 0.764 | 0.784 | 0.838 | 0.919 | 1.199 | 1.521 | 2.266 |
| Leduc, 14 ranks | 0.737 | 0.912 | 0.919 | 0.920 | 1.041 | 1.414 | 2.010 | 4.333 |
| Leduc, 15 ranks | 0.706 | 0.909 | 1.140 | 1.170 | 1.258 | 1.673 | 2.357 | 7.023 |
| Leduc, 16 ranks | 0.718 | 0.807 | 0.974 | 1.139 | 1.259 | 1.728 | 2.330 | 4.081 |
| Leduc, 17 ranks | 0.712 | 0.799 | 0.908 | 1.094 | 1.084 | 1.101 | 1.327 | 2.128 |
| Leduc, 18 ranks | 0.711 | 0.817 | 0.928 | 1.105 | 1.233 | 1.378 | 1.593 | 2.518 |
| Leduc, 19 ranks | 0.672 | 0.772 | 0.881 | 1.025 | 1.196 | 1.643 | 2.235 | 2.983 |
| Leduc, 20 ranks | 0.682 | 0.699 | 0.773 | 0.976 | 1.026 | 1.424 | 1.916 | 4.759 |
