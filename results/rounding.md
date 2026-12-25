# How far a rounding error travels

Made by `scripts/rounding.py`. Inputs nudged by about one part in 10^15. Each cell is the largest change in the loss over 3 nudges, as a share of the loss. The bot that thinks had 64 passes of training.

| Ranks | Passes or steps | 16 | 32 | 64 | 128 | 256 | 512 |
|---|---|---|---|---|---|---|---|
| 3 | training | 4e-15 | 1e-13 | 3e-12 | 8e-06 | 2e-02 | 6e-02 |
| 3 | thinking once | 5e-15 | 6e-15 | 4e-11 | 1e-05 | 3e-04 | 1e-04 |
| 3 | thinking every move | 6e-15 | 9e-15 | 1e-05 | 3e-05 | 2e-02 | 2e-02 |
| 5 | training | 8e-16 | 6e-16 | 6e-14 | 9e-10 | 2e-04 | 4e-03 |
| 5 | thinking once | 1e-15 | 6e-15 | 5e-09 | 2e-05 | 5e-04 | 4e-04 |
| 5 | thinking every move | 6e-15 | 2e-14 | 2e-09 | 1e-06 | 1e-05 | 7e-06 |
| 8 | training | 7e-16 | 1e-15 | 1e-11 | 5e-10 | 3e-05 | 4e-05 |
| 8 | thinking once | 3e-15 | 6e-15 | 3e-14 | 5e-10 | 5e-05 | 2e-05 |
| 8 | thinking every move | 4e-15 | 7e-14 | 5e-08 | 4e-05 | 9e-05 | 4e-05 |
| 13 | training | 2e-16 | 2e-15 | 5e-13 | 3e-06 | 9e-04 | 3e-03 |
| 13 | thinking once | 4e-15 | 5e-15 | 2e-14 | 1e-11 | 2e-09 | 1e-04 |
| 13 | thinking every move | 2e-14 | 5e-12 | 1e-07 | 7e-06 | 2e-05 | 1e-04 |

Up to 32 passes or steps the error stays far below one part in a billion. After that it can grow quickly, because CFR+ cuts negative numbers to zero and a hair's breadth decides which side a number falls. So two correct solvers can be compared to nine decimals only on short runs.
