# Do the two poker patterns hold for bots that start or train in another way?

Made by `scripts/other_training.py`. Leduc. The patterns are (b) and (c) of [GUESSES.md](../GUESSES.md): resolving stops helping after a fixed number of passes for each step, and simple thinking before every move helps a weak bot with a few steps and hurts it with many. Here (c) also asks that 16 steps help. A strict AI reviewer of the paper asked for this after the results were in. So it describes, and does not test.

## The usual start

CFR+ usually begins with every move equally likely. Our 20 random starts begin with random moves in the first pass, so that we can see how much luck there is. The usual start is one run for each deck, so it has no interval.

**The rate is higher: 0.994 passes per step on average, against 0.789 from the random starts.** It is higher in 174 of 185 cases. 170 of 196 rates are within a factor of 1.5 of 0.8. They run from 0.485 to 1.72. In 11 cases it always helps, for all the training that we ran.

In the new decks alone, 64 of 70 rates are that close. Guess (b) was made and counted with the random starts, so this is not its test. All rates of a deck are that close in 2 of 5 new decks, and in 3 of all 14.

| Game | Thinking | 16 steps | 32 steps | 64 steps | 128 steps | 256 steps | 512 steps | 1,024 steps |
|---|---|---|---|---|---|---|---|---|
| Leduc, 3 ranks | once | 1.14 | 1.04 | 1.01 | 1.10 | 0.888 | 0.764 | 0.513 |
| Leduc, 3 ranks | every move | 1.19 | 1.10 | 0.866 | 1.11 | 0.964 | 0.812 | 0.485 |
| Leduc, 4 ranks | once | 1.06 | 1.07 | 1.47 | 1.57 | 1.39 | 1.19 | 0.929 |
| Leduc, 4 ranks | every move | 1.17 | 1.46 | 1.71 | 1.72 | 1.51 | 1.25 | 0.942 |
| Leduc, 5 ranks | once | 1.04 | 0.927 | 1.13 | 1.13 | 1.18 | 1.13 | 0.907 |
| Leduc, 5 ranks | every move | 1.15 | 0.958 | 1.22 | 1.16 | 1.13 | 1.21 | 0.940 |
| Leduc, 6 ranks | once | 1.02 | 0.816 | 1.01 | 1.02 | 1.00 | 1.19 | 0.977 |
| Leduc, 6 ranks | every move | 1.10 | 0.969 | 1.12 | 1.04 | 0.981 | 1.09 | always helps |
| Leduc, 8 ranks | once | 0.856 | 0.886 | 0.967 | 1.13 | 1.08 | 1.03 | always helps |
| Leduc, 8 ranks | every move | 0.935 | 1.00 | 1.10 | 1.18 | 1.13 | 1.11 | 0.931 |
| Leduc, 10 ranks | once | 0.808 | 0.876 | 0.839 | 1.03 | 1.01 | 1.05 | always helps |
| Leduc, 10 ranks | every move | 0.997 | 0.902 | 0.882 | 1.06 | 1.03 | 1.01 | 0.942 |
| Leduc, 13 ranks | once | 0.706 | 0.793 | 0.911 | 0.877 | 0.880 | 0.877 | 0.909 |
| Leduc, 13 ranks | every move | 0.832 | 0.870 | 0.973 | 0.934 | 1.05 | 0.986 | 0.943 |
| Leduc, 14 ranks | once | 0.746 | 0.822 | 0.993 | 1.03 | 1.02 | 1.13 | 0.925 |
| Leduc, 14 ranks | every move | 0.856 | 0.868 | 1.02 | 1.06 | 1.12 | 1.16 | 0.983 |
| Leduc, 15 ranks | once | 0.770 | 0.832 | 0.935 | 0.968 | 1.15 | 1.08 | 0.917 |
| Leduc, 15 ranks | every move | 0.860 | 0.884 | 1.04 | 1.07 | 1.29 | 1.11 | 0.954 |
| Leduc, 16 ranks | once | 0.733 | 0.786 | 0.941 | 1.01 | 1.15 | 1.04 | always helps |
| Leduc, 16 ranks | every move | 0.864 | 0.827 | 1.03 | 1.08 | 1.26 | 1.03 | always helps |
| Leduc, 17 ranks | once | 0.759 | 0.800 | 0.898 | 1.00 | 1.03 | 1.06 | always helps |
| Leduc, 17 ranks | every move | 0.857 | 0.828 | 0.966 | 1.05 | 1.11 | 1.09 | always helps |
| Leduc, 18 ranks | once | 0.805 | 0.837 | 0.904 | 1.05 | 1.10 | 1.09 | always helps |
| Leduc, 18 ranks | every move | 0.872 | 0.872 | 0.990 | 1.13 | 1.21 | 1.17 | always helps |
| Leduc, 19 ranks | once | 0.768 | 0.802 | 0.936 | 1.03 | 1.08 | 1.05 | 0.896 |
| Leduc, 19 ranks | every move | 0.857 | 0.850 | 1.03 | 1.06 | 1.16 | 1.15 | 0.968 |
| Leduc, 20 ranks | once | 0.772 | 0.794 | 0.891 | 1.05 | 1.07 | 1.06 | always helps |
| Leduc, 20 ranks | every move | 0.862 | 0.851 | 0.981 | 1.12 | 1.19 | 1.11 | always helps |

**Pattern (c) shows in 13 of 14 decks.** The loss of a weak bot with thinking, divided by its loss without:

| Game | Best number of steps | 16 steps | 1,024 steps | Pattern (c)? |
|---|---|---|---|---|
| Leduc, 3 ranks | 32 | 0.746 | 0.983 | no |
| Leduc, 4 ranks | 32 | 0.794 | 1.42 | yes |
| Leduc, 5 ranks | 32 | 0.738 | 1.06 | yes |
| Leduc, 6 ranks | 8 | 0.851 | 1.36 | yes |
| Leduc, 8 ranks | 16 | 0.715 | 1.04 | yes |
| Leduc, 10 ranks | 16 | 0.675 | 1.30 | yes |
| Leduc, 13 ranks | 16 | 0.695 | 1.29 | yes |
| Leduc, 14 ranks | 16 | 0.683 | 1.19 | yes |
| Leduc, 15 ranks | 16 | 0.660 | 1.25 | yes |
| Leduc, 16 ranks | 16 | 0.646 | 1.20 | yes |
| Leduc, 17 ranks | 16 | 0.661 | 1.25 | yes |
| Leduc, 18 ranks | 16 | 0.650 | 1.30 | yes |
| Leduc, 19 ranks | 16 | 0.683 | 1.26 | yes |
| Leduc, 20 ranks | 16 | 0.706 | 1.27 | yes |

## After sampled passes

**Pattern (c) shows in 0 of 5 decks.** 95% intervals in brackets:

| Game | Best number of steps | 16 steps | 1,024 steps | Pattern (c)? |
|---|---|---|---|---|
| Leduc, 3 ranks | 16 | 1.16 (1.06 to 1.26) | 1.18 (1.08 to 1.30) | no |
| Leduc, 5 ranks | 32 | 0.760 (0.700 to 0.826) | 0.933 (0.844 to 1.03) | no |
| Leduc, 8 ranks | 16 | 0.566 (0.534 to 0.600) | 0.925 (0.896 to 0.955) | no |
| Leduc, 13 ranks | 16 | 0.481 (0.462 to 0.500) | 0.778 (0.748 to 0.809) | no |
| Leduc, 20 ranks | 16 | 0.461 (0.444 to 0.479) | 0.870 (0.847 to 0.892) | no |

**Pattern (b).** Training is counted in positions, as so many full passes. 5 of 70 rates are within a factor of 1.5 of 0.8. They run from 0.135 to 35.4. In 34 cases it always helps, for all the training that we ran.

| Game | Thinking | 16 steps | 32 steps | 64 steps | 128 steps | 256 steps | 512 steps | 1,024 steps |
|---|---|---|---|---|---|---|---|---|
| Leduc, 3 ranks | once | 2.77 | 9.26 | 35.4 | always helps | always helps | always helps | always helps |
| Leduc, 3 ranks | every move | 3.20 | 10.8 | 34.2 | always helps | always helps | always helps | always helps |
| Leduc, 5 ranks | once | 1.50 | 3.32 | 11.2 | always helps | always helps | always helps | always helps |
| Leduc, 5 ranks | every move | 1.72 | 3.52 | 12.4 | always helps | always helps | always helps | always helps |
| Leduc, 8 ranks | once | 0.565 | 1.06 | 3.13 | 13.9 | always helps | always helps | always helps |
| Leduc, 8 ranks | every move | 0.701 | 1.21 | 3.81 | 15.6 | always helps | always helps | always helps |
| Leduc, 13 ranks | once | 0.237 | 0.421 | 1.48 | 6.37 | always helps | always helps | always helps |
| Leduc, 13 ranks | every move | 0.316 | 0.469 | 1.59 | 6.30 | always helps | always helps | always helps |
| Leduc, 20 ranks | once | 0.135 | 0.244 | 1.17 | 4.55 | always helps | always helps | always helps |
| Leduc, 20 ranks | every move | 0.190 | 0.262 | 1.14 | 4.37 | always helps | always helps | always helps |

## After small neural networks

**Pattern (c) shows in 4 of 5 decks.** 95% intervals in brackets:

| Game | Best number of steps | 16 steps | 1,024 steps | Pattern (c)? |
|---|---|---|---|---|
| Leduc, 3 ranks | 16 | 1.18 (0.976 to 1.43) | 1.27 (1.10 to 1.47) | no |
| Leduc, 5 ranks | 32 | 0.795 (0.733 to 0.862) | 1.02 (0.831 to 1.25) | yes |
| Leduc, 8 ranks | 16 | 0.867 (0.732 to 1.03) | 1.16 (1.04 to 1.29) | yes |
| Leduc, 13 ranks | 16 | 0.819 (0.727 to 0.922) | 1.18 (1.05 to 1.32) | yes |
| Leduc, 20 ranks | 16 | 0.762 (0.654 to 0.888) | 1.09 (0.954 to 1.24) | yes |

**Pattern (b).** Training is counted in positions, as so many full passes. 0 of 70 rates are within a factor of 1.5 of 0.8. In 70 cases it always helps, for all the training that we ran.

| Game | Thinking | 16 steps | 32 steps | 64 steps | 128 steps | 256 steps | 512 steps | 1,024 steps |
|---|---|---|---|---|---|---|---|---|
| Leduc, 3 ranks | once | always helps | always helps | always helps | always helps | always helps | always helps | always helps |
| Leduc, 3 ranks | every move | always helps | always helps | always helps | always helps | always helps | always helps | always helps |
| Leduc, 5 ranks | once | always helps | always helps | always helps | always helps | always helps | always helps | always helps |
| Leduc, 5 ranks | every move | always helps | always helps | always helps | always helps | always helps | always helps | always helps |
| Leduc, 8 ranks | once | always helps | always helps | always helps | always helps | always helps | always helps | always helps |
| Leduc, 8 ranks | every move | always helps | always helps | always helps | always helps | always helps | always helps | always helps |
| Leduc, 13 ranks | once | always helps | always helps | always helps | always helps | always helps | always helps | always helps |
| Leduc, 13 ranks | every move | always helps | always helps | always helps | always helps | always helps | always helps | always helps |
| Leduc, 20 ranks | once | always helps | always helps | always helps | always helps | always helps | always helps | always helps |
| Leduc, 20 ranks | every move | always helps | always helps | always helps | always helps | always helps | always helps | always helps |
