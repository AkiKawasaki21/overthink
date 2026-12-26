# Why does the usual start train worse poker bots?

Made by `scripts/in_step.py`. CFR+ usually begins with the same even mix for every hand. Our starts give every hand its own random mix. That decides only the first pass, but in Leduc with 4 or more ranks our bots stay better for as long as we trained. The table says how many times as much the usual start loses, without thinking, on average over 8 to 1,024 passes. 20 random starts, 95% intervals in brackets.

**The idea, from the author's second Claude:** from the usual start all hands of a spot move in step. Look at its second pass: at most 2 hands open with a raise, and all others check. I wrote down two tests before I ran them. The idea needed both, so it is **only partly right**.

1. **One random mix for all hands of a spot: right in 13 of 13 decks.** 40% to 71% of the gain is gone then. So much of the gain comes from hands that begin differently from each other. But not all of it.

2. **Random amounts after a usual first pass: right in 0 of 13 decks.** Here the regrets of every hand are multiplied by a random number of its own. That changes how long a hand sticks to its choice, but not what it plays next. It does not help. In 11 decks it clearly does a little harm: without these numbers, the same start loses only 0.908 to 0.983 times as much. Even next to the plain usual start, which has one pass less, they clearly help in only 4 decks.

So a part of the reason stays open.

| Deck | Every hand its own mix (our starts) | One mix for all hands of a spot | Share of the gain that is gone | Usual first pass, then an own amount for every hand | One amount for all hands of a spot | One amount for the whole game |
|---|---|---|---|---|---|---|
| Leduc, 4 ranks | 1.35 (1.27 to 1.43) | 1.18 (1.10 to 1.28) | 44% (18% to 69%) | 0.908 (0.876 to 0.941) | 0.853 (0.818 to 0.889) | 0.858 (0.801 to 0.918) |
| Leduc, 5 ranks | 1.39 (1.30 to 1.48) | 1.18 (1.09 to 1.27) | 50% (24% to 76%) | 0.965 (0.929 to 1.00) | 0.945 (0.914 to 0.976) | 0.880 (0.814 to 0.952) |
| Leduc, 6 ranks | 1.57 (1.47 to 1.68) | 1.31 (1.24 to 1.39) | 40% (24% to 56%) | 0.983 (0.965 to 1.00) | 0.971 (0.942 to 1.00) | 0.927 (0.867 to 0.992) |
| Leduc, 8 ranks | 1.77 (1.62 to 1.92) | 1.26 (1.18 to 1.34) | 60% (48% to 71%) | 0.961 (0.946 to 0.977) | 0.960 (0.943 to 0.977) | 0.933 (0.875 to 0.994) |
| Leduc, 10 ranks | 1.59 (1.49 to 1.70) | 1.14 (1.09 to 1.20) | 71% (60% to 83%) | 0.923 (0.909 to 0.937) | 0.906 (0.890 to 0.923) | 0.891 (0.836 to 0.948) |
| Leduc, 13 ranks | 1.71 (1.57 to 1.87) | 1.25 (1.18 to 1.32) | 58% (47% to 70%) | 0.915 (0.899 to 0.931) | 0.892 (0.872 to 0.913) | 0.875 (0.818 to 0.936) |
| Leduc, 14 ranks | 1.85 (1.75 to 1.96) | 1.25 (1.16 to 1.34) | 64% (51% to 76%) | 0.922 (0.910 to 0.935) | 0.910 (0.890 to 0.930) | 0.878 (0.814 to 0.947) |
| Leduc, 15 ranks | 1.82 (1.67 to 1.99) | 1.33 (1.25 to 1.42) | 53% (39% to 66%) | 0.922 (0.907 to 0.936) | 0.910 (0.894 to 0.927) | 0.878 (0.822 to 0.939) |
| Leduc, 16 ranks | 1.80 (1.64 to 1.97) | 1.26 (1.18 to 1.36) | 60% (45% to 75%) | 0.936 (0.926 to 0.945) | 0.927 (0.905 to 0.949) | 0.897 (0.835 to 0.962) |
| Leduc, 17 ranks | 1.66 (1.56 to 1.78) | 1.19 (1.12 to 1.27) | 66% (54% to 77%) | 0.927 (0.917 to 0.937) | 0.920 (0.901 to 0.939) | 0.881 (0.819 to 0.949) |
| Leduc, 18 ranks | 1.77 (1.65 to 1.89) | 1.33 (1.25 to 1.41) | 50% (39% to 61%) | 0.938 (0.924 to 0.952) | 0.910 (0.895 to 0.925) | 0.896 (0.837 to 0.958) |
| Leduc, 19 ranks | 1.74 (1.59 to 1.90) | 1.29 (1.22 to 1.37) | 54% (42% to 66%) | 0.947 (0.937 to 0.957) | 0.917 (0.896 to 0.938) | 0.884 (0.826 to 0.945) |
| Leduc, 20 ranks | 1.77 (1.65 to 1.91) | 1.21 (1.14 to 1.28) | 67% (56% to 78%) | 0.917 (0.905 to 0.930) | 0.902 (0.885 to 0.920) | 0.870 (0.807 to 0.939) |

The last three columns compare with the usual start when it is stopped after its first pass and goes on from there. That alone changes its loss by a factor of 1.06 to 1.08, because it adds one pass.
