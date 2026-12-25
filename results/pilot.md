# Two checks that shaped the plan

Made by `scripts/pilot.py`. Leduc, simple thinking, 10 random starts per deck, averaged as PLAN.md says. Intervals are 95%. A weak bot loses a quarter of what random play loses. A strong bot loses a thousandth of it.

## 1. When the bot thinks

Every solve takes 512 steps. A loss ratio above 1 means thinking hurts, and worth below 1 means the same.

| Ranks | The bot thinks... | Stops helping at (passes) | Worth for a weak bot | Loss ratio for a strong bot |
|---|---|---|---|---|
| 3 | once, when round two begins | 28 (26 to 30) | 2.22 (1.99 to 2.47) | 22.9 (13.6 to 38.4) |
| 3 | before every move, trusting its own last plan | 9 (8 to 10) | 0.98 (0.88 to 1.10) | 344.1 (319.8 to 370.4) |
| 3 | before every move, trusting the trained strategy | 11 (9 to 14) | 1.15 (1.02 to 1.29) | 263.9 (239.7 to 290.6) |
| 5 | once, when round two begins | 57 (50 to 65) | 1.78 (1.64 to 1.94) | 4.8 (3.6 to 6.4) |
| 5 | before every move, trusting its own last plan | 6 (6 to 7) | 0.87 (0.81 to 0.94) | 194.8 (176.0 to 215.6) |
| 5 | before every move, trusting the trained strategy | 10 (9 to 12) | 1.16 (1.12 to 1.20) | 138.4 (116.7 to 164.1) |
| 8 | once, when round two begins | 87 (75 to 100) | 1.63 (1.54 to 1.72) | 2.6 (2.1 to 3.3) |
| 8 | before every move, trusting its own last plan | 6 (5 to 6) | 0.96 (0.89 to 1.03) | 227.6 (209.8 to 246.9) |
| 8 | before every move, trusting the trained strategy | 10 (9 to 12) | 1.20 (1.14 to 1.27) | 151.5 (133.8 to 171.5) |
| 13 | once, when round two begins | 180 (151 to 215) | 1.48 (1.39 to 1.58) | 1.2 (1.1 to 1.4) |
| 13 | before every move, trusting its own last plan | 6 (5 to 6) | 0.92 (0.87 to 0.96) | 264.7 (249.8 to 280.6) |
| 13 | before every move, trusting the trained strategy | 10 (10 to 11) | 1.18 (1.14 to 1.22) | 154.5 (132.9 to 179.5) |

## 2. How far the first strategy moves the answers

CFR+ must begin somewhere. The brief's quick test began with even play. Here the bot thinks once, for 1,024 steps. Break-even hands use the best-value budget.

| Ranks | Measure | Even start | Lowest and highest random start | Typical (95% interval) |
|---|---|---|---|---|
| 3 | Stops helping at (passes) | 24 | 22 to 37 | 28 (25 to 30) |
| 3 | Worth for a weak bot | 2.33 | 1.76 to 2.75 | 2.22 (1.99 to 2.48) |
| 3 | Break-even hands for a weak bot | 11 | 6 to 12 | 8 (7 to 10) |
| 5 | Stops helping at (passes) | 84 | 38 to 68 | 56 (50 to 64) |
| 5 | Worth for a weak bot | 1.59 | 1.49 to 2.27 | 1.78 (1.64 to 1.93) |
| 5 | Break-even hands for a weak bot | 11 | 6 to 14 | 9 (8 to 11) |
| 8 | Stops helping at (passes) | 105 | 68 to 187 | 83 (73 to 94) |
| 8 | Worth for a weak bot | 1.63 | 1.43 to 1.83 | 1.63 (1.55 to 1.72) |
| 8 | Break-even hands for a weak bot | 16 | 10 to 18 | 13 (10 to 16) |
| 13 | Stops helping at (passes) | 160 | 102 to 220 | 164 (136 to 198) |
| 13 | Worth for a weak bot | 1.59 | 1.33 to 1.72 | 1.49 (1.39 to 1.58) |
| 13 | Break-even hands for a weak bot | 26 | 10 to 24 | 17 (14 to 21) |
