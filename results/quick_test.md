# Quick test: brief versus our reproduction

Made by `scripts/quick_test.py`. One run per deck, from the even start the brief used, so no intervals. `pilot.md` shows how much another start moves these numbers.

Random play, 3 ranks: brief 2.3736, ours 2.3736.

## Loss per hand, 3 ranks

| Passes | Trained: brief | ours | With thinking: brief | ours | Worth x training: brief | ours | Match |
|---|---|---|---|---|---|---|---|
| 1 | 2.374 | 2.374 | 0.852 | 0.852 | 8.1 | 8.1 | yes |
| 4 | 1.610 | 1.610 | 0.326 | 0.326 | 3.7 | 3.7 | yes |
| 16 | 0.276 | 0.276 | 0.070 | 0.070 | 2.0 | 2.0 | yes |
| 24 | 0.131 | 0.131 | 0.139 | 0.139 | none | none | yes |
| 64 | 0.023 | 0.023 | 0.118 | 0.118 | none | none | yes |

After 1 pass the trained bot still plays at random, because its average has only seen the starting strategy. So the 1-pass row compares thinking with no training.

## Where thinking stops helping

Each cell is loss with thinking divided by loss without it, by passes of training. Above 1 means thinking hurts.

**Best budget, chosen in hindsight** (what the brief used). The brief says it stops helping at: 3 ranks: 24 (match), 5 ranks: 96 (match), 8 ranks: 128 to 192 (match), 13 ranks: 192 (match).

| Ranks | 1 | 2 | 4 | 8 | 16 | 24 | 32 | 48 | 64 | 96 | 128 | 192 | 256 | Flips between |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 3 | 0.36 | 0.27 | 0.20 | 0.21 | 0.25 | 1.06 | 1.70 | 3.23 | 5.18 | 8.63 | 11.82 | 23.24 | 36.32 | 16 and 24 |
| 5 | 0.39 | 0.36 | 0.37 | 0.49 | 0.41 | 0.64 | 0.52 | 0.65 | 0.73 | 1.03 | 2.08 | 2.67 | 4.71 | 64 and 96 |
| 8 | 0.40 | 0.40 | 0.37 | 0.49 | 0.50 | 0.50 | 0.65 | 0.57 | 0.68 | 0.89 | 1.01 | 0.94 | 1.27 | 96 and 128, 128 and 192, 192 and 256 |
| 13 | 0.41 | 0.42 | 0.36 | 0.49 | 0.57 | 0.78 | 0.71 | 0.68 | 0.61 | 0.89 | 0.78 | 1.02 | 1.39 | 128 and 192 |

**Always 1,024 steps** (no hindsight, so a fairer test).

| Ranks | 1 | 2 | 4 | 8 | 16 | 24 | 32 | 48 | 64 | 96 | 128 | 192 | 256 | Flips between |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 3 | 0.36 | 0.27 | 0.20 | 0.21 | 0.25 | 1.06 | 1.70 | 3.23 | 5.22 | 8.63 | 12.22 | 24.76 | 37.94 | 16 and 24 |
| 5 | 0.39 | 0.36 | 0.37 | 0.49 | 0.41 | 0.65 | 0.53 | 0.66 | 0.79 | 1.12 | 2.47 | 2.67 | 4.71 | 64 and 96 |
| 8 | 0.40 | 0.40 | 0.37 | 0.49 | 0.50 | 0.51 | 0.65 | 0.58 | 0.76 | 0.97 | 1.12 | 1.02 | 1.46 | 96 and 128 |
| 13 | 0.41 | 0.42 | 0.36 | 0.49 | 0.57 | 0.78 | 0.71 | 0.68 | 0.61 | 0.91 | 0.84 | 1.11 | 1.39 | 128 and 192 |
