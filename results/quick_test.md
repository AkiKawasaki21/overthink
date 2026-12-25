# Quick test: brief versus our reproduction

Made by `scripts/quick_test.py`. No randomness, so no intervals.

Random play, 3 ranks: brief 2.3736, ours 2.3736.

## Loss per hand, 3 ranks

| Passes | Trained: brief | ours | With thinking: brief | ours | Worth x training: brief | ours | Match |
|---|---|---|---|---|---|---|---|
| 1 | 2.374 | 2.374 | 0.852 | 0.852 | 8.1 | 8.1 | yes |
| 4 | 1.610 | 1.610 | 0.326 | 0.326 | 3.7 | 3.7 | yes |
| 16 | 0.276 | 0.276 | 0.070 | 0.070 | 2.0 | 2.0 | yes |
| 24 | 0.131 | 0.131 | 0.139 | 0.139 | none | none | yes |
| 64 | 0.023 | 0.023 | 0.118 | 0.118 | none | none | yes |

## Where thinking stops helping

Each cell is loss with the best thinking budget divided by loss without thinking. Above 1 means thinking hurts.

| Ranks | Brief says | 1 | 2 | 4 | 8 | 16 | 24 | 32 | 48 | 64 | 96 | 128 | 192 | 256 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 3 | 24 | 0.36 | 0.27 | 0.20 | 0.21 | 0.25 | 1.06 | 1.70 | 3.23 | 5.18 | 8.63 | 11.82 | 23.24 | 36.32 |
| 5 | 96 | 0.39 | 0.36 | 0.37 | 0.49 | 0.41 | 0.64 | 0.52 | 0.65 | 0.73 | 1.03 | 2.08 | 2.67 | 4.71 |
| 8 | 128 to 192 | 0.40 | 0.40 | 0.37 | 0.49 | 0.50 | 0.50 | 0.65 | 0.57 | 0.68 | 0.89 | 1.00 | 0.95 | 1.27 |
| 13 | 192 | 0.41 | 0.42 | 0.36 | 0.49 | 0.57 | 0.78 | 0.71 | 0.68 | 0.61 | 0.89 | 0.78 | 1.02 | 1.39 |
