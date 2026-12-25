# Putting training and thinking on one scale

Made by `scripts/unit_options.py` from the four deck sizes in the quick test.
Simple thinking, once per hand. One run per deck, from the even start the brief used, so no intervals. `pilot.md` shows how much another start moves these numbers. Timings vary.

## What one pass and one thinking step cost

| Ranks | Thinking spots | Positions per pass | Positions per thinking step | Steps for the price of a pass | Time per pass (ms) |
|---|---|---|---|---|---|
| 3 | 15 | 3,870 | 240 | 16 | 0.61 |
| 5 | 25 | 18,750 | 720 | 26 | 0.66 |
| 8 | 40 | 77,520 | 1,890 | 41 | 1.15 |
| 13 | 65 | 332,670 | 5,040 | 66 | 1.88 |

From 3 to 13 ranks a pass visits 86 times more positions but takes only 3.1 times longer in this code, because the computer handles many hands at once. Time measures the code, not the game.

## After 4 passes of training

| Ranks | Loss trained | Loss, 1,024 steps | Worth x training | Break-even hands, 1,024 steps | Best-value steps | Loss there | Break-even hands there | If all thinking is stored |
|---|---|---|---|---|---|---|---|---|
| 3 | 1.610 | 0.326 | 3.67 | 0.3 | 8 | 0.767 | 15 | 0.63 |
| 5 | 1.477 | 0.546 | 2.61 | 0.3 | 8 | 0.747 | 25 | 0.58 |
| 8 | 1.460 | 0.543 | 2.24 | 0.3 | 8 | 0.750 | 25 | 0.41 |
| 13 | 1.564 | 0.560 | 2.17 | 0.5 | 8 | 0.751 | 38 | 0.38 |

## After 16 passes of training

| Ranks | Loss trained | Loss, 1,024 steps | Worth x training | Break-even hands, 1,024 steps | Best-value steps | Loss there | Break-even hands there | If all thinking is stored |
|---|---|---|---|---|---|---|---|---|
| 3 | 0.276 | 0.070 | 2.03 | 0.4 | 32 | 0.111 | 8 | 0.34 |
| 5 | 0.278 | 0.114 | 1.82 | 0.6 | 32 | 0.134 | 16 | 0.33 |
| 8 | 0.242 | 0.121 | 1.80 | 1.0 | 32 | 0.132 | 27 | 0.35 |
| 13 | 0.223 | 0.127 | 1.63 | 1.2 | 32 | 0.143 | 28 | 0.24 |

## After 64 passes of training

| Ranks | Loss trained | Loss, 1,024 steps | Worth x training | Break-even hands, 1,024 steps | Best-value steps | Loss there | Break-even hands there | If all thinking is stored |
|---|---|---|---|---|---|---|---|---|
| 3 | 0.023 | 0.119 | 0.39 | 0.0 | none | none | 0 | 0.00 |
| 5 | 0.032 | 0.026 | 1.13 | 0.4 | 128 | 0.024 | 4 | 0.10 |
| 8 | 0.038 | 0.029 | 1.19 | 0.8 | 128 | 0.027 | 8 | 0.13 |
| 13 | 0.035 | 0.021 | 1.36 | 2.1 | 128 | 0.023 | 15 | 0.16 |

The last column supposes the bot remembers every position it has thought about, so it pays once. It is the matching extra training divided by that total. Below 1 means training is cheaper. The highest value anywhere in this test is 0.63.
