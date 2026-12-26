# Why do many steps of simple thinking hurt weak bots?

Made by `scripts/last_call.py`. The bot thinks before every move. The numbers are its loss divided by its loss without thinking, so below 1 thinking helps. Each column keeps the trained answer at one kind of decision in round two and uses the new plan everywhere else. "Last fold or call": the bot raised, and was raised again. 20 random starts, 95% intervals in brackets.

## The nine known decks

I looked at these first, after seeing the results. So here this is an explanation that fits, not a test.

| Game | 16 steps, keeps: nowhere | 16 steps, keeps: last fold or call | 1,024 steps, keeps: nowhere | 1,024 steps, keeps: last fold or call | 1,024 steps, keeps: first answer to a raise | 1,024 steps, keeps: check or raise |
|---|---|---|---|---|---|---|
| Leduc, 3 ranks | 0.820 (0.759 to 0.886) | 0.807 (0.745 to 0.873) | 1.05 (0.949 to 1.16) | 0.771 (0.707 to 0.840) | 1.28 (1.20 to 1.37) | 2.04 (1.92 to 2.16) |
| Leduc, 4 ranks | 0.758 (0.705 to 0.814) | 0.702 (0.672 to 0.733) | 1.02 (0.925 to 1.13) | 0.714 (0.678 to 0.753) | 1.33 (1.22 to 1.46) | 2.62 (2.47 to 2.79) |
| Leduc, 5 ranks | 0.712 (0.691 to 0.733) | 0.678 (0.654 to 0.703) | 1.14 (1.04 to 1.26) | 0.672 (0.643 to 0.702) | 1.40 (1.28 to 1.53) | 2.21 (2.13 to 2.30) |
| Leduc, 6 ranks | 0.694 (0.664 to 0.726) | 0.660 (0.624 to 0.699) | 1.24 (1.16 to 1.32) | 0.666 (0.627 to 0.707) | 1.49 (1.43 to 1.56) | 2.18 (2.08 to 2.28) |
| Leduc, 8 ranks | 0.675 (0.643 to 0.710) | 0.646 (0.619 to 0.674) | 1.07 (0.995 to 1.14) | 0.641 (0.604 to 0.679) | 1.32 (1.26 to 1.38) | 2.02 (1.94 to 2.11) |
| Leduc, 10 ranks | 0.714 (0.675 to 0.755) | 0.653 (0.624 to 0.683) | 1.07 (1.01 to 1.13) | 0.627 (0.594 to 0.662) | 1.33 (1.28 to 1.38) | 1.99 (1.91 to 2.06) |
| Leduc, 13 ranks | 0.702 (0.667 to 0.740) | 0.686 (0.653 to 0.721) | 1.14 (1.09 to 1.19) | 0.669 (0.635 to 0.706) | 1.36 (1.31 to 1.40) | 2.27 (2.20 to 2.35) |
| Leduc, 16 ranks | 0.703 (0.664 to 0.743) | 0.676 (0.644 to 0.709) | 1.15 (1.10 to 1.20) | 0.669 (0.634 to 0.706) | 1.36 (1.31 to 1.41) | 2.21 (2.11 to 2.32) |
| Leduc, 20 ranks | 0.693 (0.656 to 0.733) | 0.676 (0.641 to 0.713) | 1.16 (1.12 to 1.21) | 0.674 (0.637 to 0.714) | 1.37 (1.33 to 1.41) | 2.26 (2.18 to 2.35) |

With 1,024 steps, thinking makes a weak bot worse in 9 of 9 decks. If the bot keeps its trained answer at its last fold or call, thinking makes it better in 9 of 9, and in 9 with the whole 95% interval.

## The five new decks: guess (d)

[GUESS_D.md](../GUESS_D.md) was on GitHub before anyone ran these.

| Game | 16 steps, keeps: nowhere | 16 steps, keeps: last fold or call | 1,024 steps, keeps: nowhere | 1,024 steps, keeps: last fold or call | 1,024 steps, keeps: first answer to a raise | 1,024 steps, keeps: check or raise |
|---|---|---|---|---|---|---|
| Leduc, 14 ranks | 0.671 (0.648 to 0.694) | 0.662 (0.641 to 0.685) | 1.13 (1.07 to 1.19) | 0.647 (0.624 to 0.669) | 1.36 (1.30 to 1.42) | 2.27 (2.19 to 2.35) |
| Leduc, 15 ranks | 0.737 (0.702 to 0.773) | 0.704 (0.677 to 0.731) | 1.15 (1.09 to 1.21) | 0.685 (0.657 to 0.714) | 1.35 (1.30 to 1.40) | 2.25 (2.17 to 2.34) |
| Leduc, 17 ranks | 0.698 (0.671 to 0.727) | 0.678 (0.649 to 0.709) | 1.16 (1.12 to 1.21) | 0.660 (0.630 to 0.692) | 1.39 (1.36 to 1.43) | 2.24 (2.15 to 2.35) |
| Leduc, 18 ranks | 0.721 (0.695 to 0.748) | 0.697 (0.673 to 0.722) | 1.20 (1.15 to 1.25) | 0.686 (0.660 to 0.714) | 1.40 (1.34 to 1.45) | 2.20 (2.13 to 2.28) |
| Leduc, 19 ranks | 0.736 (0.701 to 0.771) | 0.697 (0.666 to 0.729) | 1.18 (1.13 to 1.23) | 0.692 (0.659 to 0.726) | 1.37 (1.32 to 1.42) | 2.22 (2.15 to 2.29) |

With 1,024 steps, thinking makes a weak bot worse in 5 of 5 decks. If the bot keeps its trained answer at its last fold or call, thinking makes it better in 5 of 5, and in 5 with the whole 95% interval.

## This decision is not the whole story

A strict AI reviewer asked for two more bots. One takes its last fold or call from its first plan of the round and does nearly as well, so thinking *again* does the harm there. The other thinks only once per hand, and it does better still. For strong bots this one decision explains much less. See [last_call_control.md](last_call_control.md).
