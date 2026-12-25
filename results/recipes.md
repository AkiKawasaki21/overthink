# The settings PLAN.md left open

Made by `scripts/choose_recipes.py` on 3-rank Leduc only, with seeds no other run uses.

## Sampled training

Rule: the lowest loss without thinking at the largest level.

| Recipe, loss after this many full passes | 2 | 8 | 32 | 128 | 512 | 2,048 |
|---|---|---|---|---|---|---|
| cut at zero False, later counts more False **(chosen)** | 1.857 | 0.989 | 0.360 | 0.136 | 0.060 | 0.030 |
| cut at zero False, later counts more True | 1.706 | 1.006 | 0.410 | 0.224 | 0.158 | 0.083 |
| cut at zero True, later counts more False | 1.850 | 0.955 | 0.465 | 0.232 | 0.108 | 0.055 |
| cut at zero True, later counts more True | 1.807 | 0.843 | 0.358 | 0.172 | 0.080 | 0.043 |

## Small neural networks

The same rule. These four are the best of about 25 recipes tried by hand before (see LOG.md).

| Recipe, loss after this many positions | 131,072 | 262,144 | 524,288 | 1,048,576 | 2,097,152 | 4,194,304 | 8,388,608 | 16,777,216 |
|---|---|---|---|---|---|---|---|---|
| hidden 64, hands per round 256, batches 16, batch size 256, learning rate 0.001, memory 200000 **(chosen)** | 1.735 | 1.122 | 1.045 | 0.602 | 0.475 | 0.352 | 0.264 | 0.213 |
| hidden 64, hands per round 256, batches 16, batch size 256, learning rate 0.003, memory 200000 | 1.202 | 0.910 | 0.641 | 0.413 | 0.404 | 0.436 | 0.379 | 0.412 |
| hidden 64, hands per round 64, batches 8, batch size 64, learning rate 0.001, memory 200000 | 1.121 | 1.131 | 0.676 | 0.500 | 0.392 | 0.342 | 0.399 | 0.388 |
| hidden 64, hands per round 64, batches 8, batch size 64, learning rate 0.003, memory 200000 | 0.991 | 0.716 | 0.597 | 0.576 | 0.506 | 0.466 | 0.554 | 0.379 |

## The one-step update

Loss after one exact update divided by the loss before, averaged on logs over 20 training levels and 10 random starts. Columns are step sizes, in shares of the largest payoff. The rule picks the lowest number.

| Pull | 0.1 | 0.2 | 0.3 | 0.5 | 0.7 | 1 | 2 | 5 | 10 | 20 | 50 | 100 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 0.994 | 0.988 | 0.988 | **0.986** | 0.988 | 1.008 | 1.177 | 1.958 | 3.153 | 4.818 | 6.865 | 8.615 |
| 0.01 | 1.000 | 1.027 | 1.059 | 1.117 | 1.167 | 1.234 | 1.474 | 2.236 | 3.419 | 5.105 | 7.449 | 9.419 |
| 0.05 | 1.136 | 1.265 | 1.370 | 1.539 | 1.678 | 1.857 | 2.332 | 3.438 | 4.932 | 7.144 | 10.591 | 12.806 |
| 0.2 | 1.488 | 1.801 | 2.052 | 2.465 | 2.810 | 3.261 | 4.463 | 6.897 | 9.443 | 12.107 | 15.026 | 16.497 |
