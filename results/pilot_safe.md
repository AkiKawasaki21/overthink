# Safe thinking: our numbers next to a second reviewer's

Made by `scripts/pilot_safe.py`. Leduc, full passes, 10 random starts per deck, 1,024 steps per plan. Safe thinking is the resolving gadget. A bot that thinks every move plans only on its own turn. Ours show the 95% interval in brackets. The reviewer is another Claude with its own solver and other random starts, and its ranges are middle values without intervals. A weak bot loses 25% of what random play loses, a strong bot 0.1%.

| Measure | 3 ranks | 5 ranks | 8 ranks | 13 ranks | Reviewer, all decks |
|---|---|---|---|---|---|
| Safe, once: worth for a weak bot | 1.22 (1.17 to 1.28) | 1.23 (1.19 to 1.28) | 1.19 (1.18 to 1.21) | 1.15 (1.13 to 1.18) | 1.17 to 1.24 |
| Safe, once: worth for a strong bot | 1.06 (1.01 to 1.12) | 1.22 (1.19 to 1.25) | 1.17 (1.13 to 1.21) | 1.12 (1.11 to 1.13) | 1.06 to 1.22 |
| Safe, every move: worth for a weak bot | 1.27 (1.23 to 1.31) | 1.26 (1.22 to 1.30) | 1.23 (1.20 to 1.25) | 1.19 (1.17 to 1.21) | 1.19 to 1.24 |
| Safe, every move: worth for a strong bot | 1.09 (1.05 to 1.14) | 1.22 (1.19 to 1.25) | 1.20 (1.16 to 1.25) | 1.15 (1.14 to 1.16) | 1.08 to 1.22 |
| Safe: loss every move / once, weak bot | 0.95 (0.93 to 0.98) | 0.97 (0.95 to 0.99) | 0.97 (0.95 to 0.98) | 0.96 (0.94 to 0.97) | 0.95 to 0.97 |
| Safe: loss every move / once, strong bot | 0.96 (0.92 to 0.99) | 1.00 (0.98 to 1.02) | 0.96 (0.95 to 0.97) | 0.96 (0.95 to 0.96) | 0.96 to 1.00 |
| Simple: loss every move / once, weak bot | 3.2 (2.7 to 3.7) | 2.4 (2.0 to 2.9) | 2.1 (1.9 to 2.4) | 2.0 (1.8 to 2.2) | 2.1 to 3.3 |
| Simple: loss every move / once, strong bot | 12 (8 to 19) | 39 (27 to 56) | 84 (69 to 103) | 186 (167 to 206) | 11 to 164 |
| Safe, once: raises the loss after (passes) | 525 (459 to 601) | 827 (776 to 883) | 635 (571 to 707) | 612 (558 to 672) | 550 to 850 |
| Safe, every move: raises the loss after (passes) | 658 (577 to 752) | 790 (738 to 845) | 715 (620 to 825) | 696 (626 to 774) | 550 to 850 |

In 39 of 40 cells our interval reaches the reviewer's range. The rest: Simple: loss every move / once, strong bot, 13 ranks: 186 (167 to 206).

## Too little thinking, with 13 ranks

Passes of training after which safe thinking starts to raise the loss.

| Steps per plan | Once | Every move | Reviewer |
|---|---|---|---|
| 512 | 344 (316 to 376) | 396 (371 to 423) | about 350 |
| 1,024 | 612 (558 to 672) | 696 (626 to 774) | about 600 |

## A timing we tried and dropped

If the second player also makes a safe plan at the start of the round, while it waits, thinking every move is worth 1.25 to 1.35 for a weak bot over the four decks. We dropped it because the question is about thinking before each move.
