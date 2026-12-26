# Five new decks: which guesses were right?

Made by `scripts/score_guesses.py`. [GUESSES.md](../GUESSES.md) and the rules that judge it were on GitHub before anyone trained or thought on these decks. Full training passes, 20 random starts, 95% intervals in brackets. None of the nine answers depends on this.

| Guess | In short | Parts right | Right with the whole 95% interval | Holds? |
|---|---|---|---|---|
| (a) | The curves in PREDICTION.md also hold here | 36 of 40 | 35 of 40 | **yes** |
| (b) | Resolving stops helping after about 0.8 passes of training per step | 69 of 70 | 67 of 70 | **yes** |
| (c) | With simple thinking before every move, a few steps are best, many are worse than none | 5 of 5 | 5 of 5 | **yes** |

A guess holds if at least 90% of its parts are right.

## (a) The curves in PREDICTION.md

The guess, then the truth. Bold: the guess was wrong. Passes after which simple thinking once stops helping: from 200 new random starts.

| Number | Thinking | 14 ranks | 15 ranks | 17 ranks | 18 ranks | 19 ranks | Right |
|---|---|---|---|---|---|---|---|
| Passes after which simple thinking stops helping | once | 112 → 118 (112 to 124) | 115 → **54.3 (52.7 to 55.9)**, off by 2.11 (too high) | 119 → **79.9 (76.4 to 83.6)**, off by 1.49 (too high) | 121 → **76.2 (73.0 to 79.5)**, off by 1.59 (too high) | 123 → **90.6 (85.9 to 95.6)**, off by 1.35 (too high) | 1 of 5 |
| Passes after which simple thinking stops helping | every move | 5.18 → 5.24 (5.00 to 5.49) | 5.13 → 5.25 (4.97 to 5.54) | 5.05 → 5.26 (5.05 to 5.46) | 5.02 → 5.11 (4.88 to 5.35) | 5.00 → 5.20 (4.89 to 5.53) | 5 of 5 |
| Worth of simple thinking for a weak bot | once | 1.48 → 1.51 (1.46 to 1.56) | 1.47 → 1.42 (1.36 to 1.49) | 1.46 → 1.47 (1.40 to 1.55) | 1.45 → 1.44 (1.39 to 1.49) | 1.44 → 1.42 (1.36 to 1.48) | 5 of 5 |
| Worth of simple thinking for a weak bot | every move | 0.928 → 0.915 (0.877 to 0.954) | 0.928 → 0.901 (0.866 to 0.937) | 0.928 → 0.892 (0.866 to 0.918) | 0.928 → 0.868 (0.836 to 0.901) | 0.928 → 0.886 (0.852 to 0.922) | 5 of 5 |
| Break-even hands for a weak bot, simple thinking | once | 16.7 → 18.2 (16.7 to 19.8) | 17.3 → 16.8 (14.4 to 19.7) | 18.4 → 19.1 (16.0 to 22.9) | 18.9 → 19.5 (16.8 to 22.7) | 19.5 → 20.3 (17.9 to 23.1) | 5 of 5 |
| Break-even hands for a weak bot, simple thinking | every move | 24.8 → 24.2 (22.2 to 26.3) | 25.7 → 23.4 (21.5 to 25.5) | 27.3 → 28.8 (25.0 to 33.2) | 28.0 → 29.5 (25.0 to 34.9) | 28.7 → 25.8 (21.5 to 30.8) | 5 of 5 |
| Worth of resolving for a weak bot | once | 1.20 → 1.17 (1.15 to 1.18) | 1.20 → 1.15 (1.14 to 1.17) | 1.20 → 1.16 (1.14 to 1.18) | 1.20 → 1.16 (1.15 to 1.18) | 1.20 → 1.14 (1.13 to 1.16) | 5 of 5 |
| Worth of resolving for a weak bot | every move | 1.20 → 1.20 (1.19 to 1.22) | 1.20 → 1.19 (1.17 to 1.21) | 1.19 → 1.19 (1.17 to 1.20) | 1.19 → 1.20 (1.18 to 1.22) | 1.18 → 1.18 (1.17 to 1.19) | 5 of 5 |

**The rival.** Copying the nearest smaller deck of the plan gets 38 of 40 right, and the curves 36.

## (b) Passes of training per step at which resolving stops helping

| Game | Thinking | 16 steps | 32 steps | 64 steps | 128 steps | 256 steps | 512 steps | 1,024 steps |
|---|---|---|---|---|---|---|---|---|
| Leduc, 14 ranks | once | 0.551 | 0.589 | 0.677 | 0.778 | 0.773 | 0.700 | 0.602 |
| Leduc, 14 ranks | every move | 0.688 | 0.639 | 0.732 | 0.832 | 0.835 | 0.754 | 0.632 |
| Leduc, 15 ranks | once | 0.538 | 0.584 | 0.682 | 0.817 | 0.851 | 0.796 | 0.675 |
| Leduc, 15 ranks | every move | 0.689 | 0.639 | 0.757 | 0.876 | 0.911 | 0.815 | 0.695 |
| Leduc, 17 ranks | once | 0.563 | 0.587 | 0.719 | 0.786 | 0.788 | 0.780 | 0.718 |
| Leduc, 17 ranks | every move | 0.689 | 0.627 | 0.783 | 0.830 | 0.829 | 0.787 | 0.707 |
| Leduc, 18 ranks | once | 0.548 | 0.582 | 0.757 | 0.813 | 0.854 | 0.852 | 0.748 |
| Leduc, 18 ranks | every move | 0.680 | 0.622 | 0.812 | 0.860 | 0.913 | 0.863 | 0.726 |
| Leduc, 19 ranks | once | **0.533** | 0.566 | 0.750 | 0.791 | 0.862 | 0.792 | 0.672 |
| Leduc, 19 ranks | every move | 0.667 | 0.607 | 0.800 | 0.829 | 0.906 | 0.846 | 0.706 |

Bold: more than a factor of 1.5 away from 0.8.

**Two warnings.** The rates of one deck go up and down together, so they are not 70 separate tests. Counted by decks, all rates are right in 4 of 5. And the new decks lie between known ones: copying the nearest smaller deck of the plan gets 70 of 70 right, and it is closer to the truth than 0.8 in 42.

## (c) Worth of simple thinking before every move for a weak bot, by number of steps

(c) holds if the best number of steps is 8 to 32 and the bot loses more with 1,024 steps than without thinking, so that they are worth less than 1.

| Game | 1 | 4 | 8 | 16 | 32 | 64 | 256 | 1,024 | Best number of steps | (c) holds |
|---|---|---|---|---|---|---|---|---|---|---|
| Leduc, 14 ranks | 0.301 (0.282 to 0.322) | 0.965 (0.949 to 0.981) | 1.23 (1.21 to 1.25) | 1.32 (1.29 to 1.36) | 1.03 (1.01 to 1.06) | 0.946 (0.913 to 0.980) | 0.912 (0.877 to 0.949) | 0.915 (0.877 to 0.954) | 16 | yes |
| Leduc, 15 ranks | 0.289 (0.267 to 0.314) | 0.938 (0.921 to 0.956) | 1.20 (1.18 to 1.23) | 1.23 (1.19 to 1.28) | 0.992 (0.954 to 1.03) | 0.936 (0.903 to 0.969) | 0.893 (0.857 to 0.931) | 0.901 (0.866 to 0.937) | 16 | yes |
| Leduc, 17 ranks | 0.288 (0.267 to 0.311) | 0.951 (0.932 to 0.970) | 1.22 (1.18 to 1.25) | 1.27 (1.23 to 1.32) | 1.01 (0.963 to 1.05) | 0.955 (0.917 to 0.995) | 0.893 (0.859 to 0.928) | 0.892 (0.866 to 0.918) | 16 | yes |
| Leduc, 18 ranks | 0.292 (0.267 to 0.320) | 0.943 (0.923 to 0.964) | 1.21 (1.17 to 1.24) | 1.26 (1.22 to 1.29) | 0.975 (0.936 to 1.01) | 0.944 (0.912 to 0.976) | 0.865 (0.833 to 0.898) | 0.868 (0.836 to 0.901) | 16 | yes |
| Leduc, 19 ranks | 0.272 (0.256 to 0.290) | 0.925 (0.910 to 0.941) | 1.17 (1.14 to 1.20) | 1.23 (1.18 to 1.27) | 0.975 (0.944 to 1.01) | 0.941 (0.906 to 0.978) | 0.887 (0.851 to 0.925) | 0.886 (0.852 to 0.922) | 16 | yes |
