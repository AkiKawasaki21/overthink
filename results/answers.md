# The nine answers

Made by `scripts/answers.py` with the frozen code in `overthink/answers.py`. Full training passes, 20 random starts, 95% intervals in brackets. Tests 6 and 9 compare the prediction with Leduc with 20 ranks, which stayed locked until the prediction was on GitHub. The other tests are about the open games. A weak bot loses 25% of what random play loses, a strong one 0.1%. Crossings count how often the raw ratio crosses 1. More than one means that the interval of that stopping point is too narrow.

| # | Question | Thinking once | Thinking every move | Yes means |
|---|---|---|---|---|
| 1 | Is thinking worth extra training for weak bots? | **no** | **no** | worth above 1.25 in every game |
| 2 | Does that worth shrink as the game grows? | **no** | **no** | a downward trend in both games: the whole interval below 1 |
| 3 | Does simple thinking backfire for strong bots? | **no** | **no** | ratio above 1.10 in every game, after 1,024 and after 4,096 steps |
| 4 | Does the backfire point move as the game grows? | **not reached** | **no** | a downward trend in both games: the whole interval below 1 |
| 5 | Do the safer kinds fix it? | **no** | **no** | ratio below 1.05 in every game, for both kinds |
| 6 | Does a simple rule predict the locked game? | **yes** | **yes** | all three numbers for 20 ranks within a factor of 1.25, and learned from small decks |
| 7 | Is safe thinking worth extra training? | **no** | **no** | worth above 1.10 for weak bots and above 1 for strong ones, in every game |
| 8 | Is planning again harmless once it is safe? |  | **yes** | at most 1.10 times the loss of thinking once, in every game |
| 9 | Does the safe rate hold in a bigger game? | **yes** | **yes** | the worth of resolving with 20 ranks within a factor of 1.10 |

**Question 6, thinking once, measured again.** This yes leans on a number that 20 random starts cannot pin down. With 200 new starts, thinking once stops helping after 109 (94.7 to 126) passes with 20 ranks, not 117. The frozen rule still says yes, but only just: below 107 it says no. If the new starts are drawn again, it is a yes in 61.4% of the draws, so it is close to a coin toss. The answer stays as the plan scored it. See [more_starts.md](more_starts.md).

**One game that says no makes the whole answer no.** Here is the same frozen code on one game at a time. Questions 2 and 4 compare sizes, so they look at a whole family.

| # | Thinking | Say yes | The others |
|---|---|---|---|
| 1 | once | 4 of 8 | Liar's Dice, 3 sides (no); Liar's Dice, 4 sides (no); Liar's Dice, 5 sides (no); Goofspiel, 4 cards (no) |
| 1 | every move | 0 of 8 | Leduc, 4 ranks (no); Leduc, 6 ranks (no); Leduc, 10 ranks (no); Leduc, 16 ranks (no); Liar's Dice, 3 sides (no); Liar's Dice, 4 sides (no); Liar's Dice, 5 sides (no); Goofspiel, 4 cards (no) |
| 2 | once | 1 of 2 | Liar's Dice (no) |
| 2 | every move | 1 of 2 | Leduc (no) |
| 3 | once | 6 of 8 | Liar's Dice, 3 sides (no); Goofspiel, 4 cards (no) |
| 3 | every move | 6 of 8 | Liar's Dice, 3 sides (no); Goofspiel, 4 cards (no) |
| 4 | once | 1 of 2 | Liar's Dice (not reached) |
| 4 | every move | 0 of 2 | Leduc (no); Liar's Dice (no) |
| 5 | once | 7 of 8 | Goofspiel, 4 cards (no) |
| 5 | every move | 7 of 8 | Goofspiel, 4 cards (no) |
| 7 | once | 6 of 8 | Liar's Dice, 5 sides (no); Goofspiel, 4 cards (no) |
| 7 | every move | 7 of 8 | Goofspiel, 4 cards (no) |
| 8 | every move | 8 of 8 | none |

## 1. Is thinking worth extra training for weak bots?

|  | Thinking once | Thinking every move |
|---|---|---|
| leduc-4 | 1.84 (1.74 to 1.95) | 0.983 (0.913 to 1.06) |
| leduc-6 | 1.70 (1.60 to 1.81) | 0.856 (0.811 to 0.902) |
| leduc-10 | 1.57 (1.51 to 1.63) | 0.953 (0.912 to 0.996) |
| leduc-16 | 1.48 (1.39 to 1.57) | 0.897 (0.867 to 0.928) |
| liars_dice-3 | 1.28 (1.16 to 1.41) | 1.05 (0.961 to 1.15) |
| liars_dice-4 | 1.04 (0.929 to 1.17) | 0.685 (0.632 to 0.742) |
| liars_dice-5 | 1.23 (1.15 to 1.31) | 0.900 (0.849 to 0.954) |
| goofspiel-4 | 1.32 (1.16 to 1.50) | 1.32 (1.16 to 1.50) |
| only a lower limit | none | none |

## 2. Does that worth shrink as the game grows?

|  | Thinking once | Thinking every move |
|---|---|---|
| leduc, change per tenfold bigger game | 0.887 (0.849 to 0.928) | 0.976 (0.941 to 1.01) |
| leduc-4 | 1.84 (1.74 to 1.95) | 0.983 (0.913 to 1.06) |
| leduc-6 | 1.70 (1.60 to 1.81) | 0.856 (0.811 to 0.902) |
| leduc-10 | 1.57 (1.51 to 1.63) | 0.953 (0.912 to 0.996) |
| leduc-16 | 1.48 (1.39 to 1.57) | 0.897 (0.867 to 0.928) |
| liars_dice, change per tenfold bigger game | 0.973 (0.909 to 1.04) | 0.907 (0.852 to 0.965) |
| liars_dice-3 | 1.28 (1.16 to 1.41) | 1.05 (0.961 to 1.15) |
| liars_dice-4 | 1.04 (0.929 to 1.17) | 0.685 (0.632 to 0.742) |
| liars_dice-5 | 1.23 (1.15 to 1.31) | 0.900 (0.849 to 0.954) |

## 3. Does simple thinking backfire for strong bots?

|  | Thinking once | Thinking every move |
|---|---|---|
| 1024 steps: leduc-4 | 9.86 (8.10 to 12.0) | 266 (254 to 279) |
| 1024 steps: leduc-6 | 2.50 (2.32 to 2.70) | 243 (228 to 259) |
| 1024 steps: leduc-10 | 1.62 (1.50 to 1.75) | 215 (207 to 225) |
| 1024 steps: leduc-16 | 2.03 (1.90 to 2.17) | 219 (215 to 223) |
| 1024 steps: liars_dice-3 | 0.938 (0.519 to 1.69) | 1.21 (0.685 to 2.13) |
| 1024 steps: liars_dice-4 | 48.5 (45.3 to 52.0) | 135 (121 to 150) |
| 1024 steps: liars_dice-5 | 31.8 (20.4 to 49.4) | 148 (133 to 166) |
| 1024 steps: goofspiel-4 | 0.254 (0.157 to 0.409) | 11.3 (5.29 to 24.1) |
| 4096 steps: leduc-4 | 8.41 (6.90 to 10.3) | 268 (245 to 293) |
| 4096 steps: leduc-6 | 2.78 (2.57 to 3.02) | 266 (249 to 284) |
| 4096 steps: leduc-10 | 1.86 (1.70 to 2.03) | 224 (215 to 232) |
| 4096 steps: leduc-16 | 2.16 (2.03 to 2.31) | 211 (207 to 215) |
| 4096 steps: liars_dice-3 | 0.911 (0.503 to 1.65) | 1.21 (0.685 to 2.13) |
| 4096 steps: liars_dice-4 | 48.5 (45.1 to 52.3) | 141 (124 to 159) |
| 4096 steps: liars_dice-5 | 34.8 (24.7 to 48.9) | 169 (153 to 186) |
| 4096 steps: goofspiel-4 | 0.240 (0.146 to 0.396) | 0.710 (0.396 to 1.27) |

## 4. Does the backfire point move as the game grows?

|  | Thinking once | Thinking every move |
|---|---|---|
| leduc, change per tenfold bigger game | 0.573 (0.508 to 0.647) | 1.05 (0.986 to 1.11) |
| leduc-4: stopping loss | 0.0200 (0.0168 to 0.0239) | 0.258 (0.227 to 0.294) |
| leduc-4: stopping point | 43.3 (37.6 to 49.9) | 7.41 (6.70 to 8.20) |
| leduc-4: crossings | 1 | 1 |
| leduc-6: stopping loss | 0.00678 (0.00595 to 0.00772) | 0.320 (0.299 to 0.342) |
| leduc-6: stopping point | 82.6 (74.4 to 91.6) | 5.58 (5.31 to 5.87) |
| leduc-6: crossings | 1 | 1 |
| leduc-10: stopping loss | 0.00277 (0.00227 to 0.00338) | 0.275 (0.254 to 0.297) |
| leduc-10: stopping point | 135 (118 to 154) | 5.65 (5.28 to 6.05) |
| leduc-10: crossings | 1 | 1 |
| leduc-16: stopping loss | 0.00843 (0.00723 to 0.00982) | 0.300 (0.287 to 0.314) |
| leduc-16: stopping point | 61.1 (55.5 to 67.3) | 5.19 (4.94 to 5.46) |
| leduc-16: crossings | 1 | 1 |
| liars_dice, change per tenfold bigger game | not reached | 4.58 (0.000399 to 52,527) |
| liars_dice-3: stopping loss | not reached | 0.0413 (0.000000 to 155,528) |
| liars_dice-3: stopping point | not reached | 14.1 (0.00680 to 29,139) |
| liars_dice-3: crossings | 1 | 3 |
| liars_dice-4: stopping loss | 0.194 (0.141 to 0.267) | 0.648 (0.524 to 0.802) |
| liars_dice-4: stopping point | 8.50 (6.37 to 11.3) | 2.65 (2.14 to 3.27) |
| liars_dice-4: crossings | 1 | 1 |
| liars_dice-5: stopping loss | 0.148 (0.124 to 0.177) | 0.492 (0.362 to 0.670) |
| liars_dice-5: stopping point | 9.88 (8.73 to 11.2) | 3.87 (2.82 to 5.30) |
| liars_dice-5: crossings | 1 | 1 |

## 5. Do the safer kinds fix it?

|  | Thinking once | Thinking every move |
|---|---|---|
| resolving: answer | no | no |
| resolving: leduc-4 | 0.706 (0.676 to 0.738) | 0.682 (0.653 to 0.713) |
| resolving: leduc-6 | 0.789 (0.768 to 0.811) | 0.779 (0.760 to 0.799) |
| resolving: leduc-10 | 0.829 (0.817 to 0.841) | 0.809 (0.796 to 0.822) |
| resolving: leduc-16 | 0.794 (0.781 to 0.807) | 0.778 (0.767 to 0.790) |
| resolving: liars_dice-3 | 0.755 (0.727 to 0.784) | 0.773 (0.745 to 0.803) |
| resolving: liars_dice-4 | 0.852 (0.828 to 0.877) | 0.859 (0.831 to 0.888) |
| resolving: liars_dice-5 | 0.996 (0.976 to 1.02) | 0.860 (0.830 to 0.890) |
| resolving: goofspiel-4 | 1.01 (0.865 to 1.19) | 1.01 (0.865 to 1.18) |
| max_margin: answer | yes | yes |
| max_margin: leduc-4 | 0.598 (0.568 to 0.629) | 0.605 (0.577 to 0.636) |
| max_margin: leduc-6 | 0.675 (0.661 to 0.689) | 0.696 (0.680 to 0.712) |
| max_margin: leduc-10 | 0.726 (0.707 to 0.745) | 0.726 (0.708 to 0.745) |
| max_margin: leduc-16 | 0.730 (0.716 to 0.744) | 0.753 (0.739 to 0.766) |
| max_margin: liars_dice-3 | 0.740 (0.707 to 0.775) | 0.763 (0.732 to 0.795) |
| max_margin: liars_dice-4 | 0.821 (0.790 to 0.855) | 0.866 (0.834 to 0.899) |
| max_margin: liars_dice-5 | 0.728 (0.692 to 0.767) | 0.715 (0.677 to 0.754) |
| max_margin: goofspiel-4 | 0.439 (0.287 to 0.672) | 0.438 (0.286 to 0.670) |

## 6. Does a simple rule predict the locked game?

Every number is in [locked_games.md](locked_games.md).

**Question 6, thinking once, measured again.** This yes leans on a number that 20 random starts cannot pin down. With 200 new starts, thinking once stops helping after 109 (94.7 to 126) passes with 20 ranks, not 117. The frozen rule still says yes, but only just: below 107 it says no. If the new starts are drawn again, it is a yes in 61.4% of the draws, so it is close to a coin toss. The answer stays as the plan scored it. See [more_starts.md](more_starts.md).

## 7. Is safe thinking worth extra training?

|  | Thinking once | Thinking every move |
|---|---|---|
| weak bots, 1024 steps: leduc-4 | 1.23 (1.21 to 1.25) | 1.26 (1.24 to 1.28) |
| weak bots, 1024 steps: leduc-6 | 1.20 (1.18 to 1.23) | 1.23 (1.22 to 1.25) |
| weak bots, 1024 steps: leduc-10 | 1.18 (1.16 to 1.21) | 1.22 (1.20 to 1.23) |
| weak bots, 1024 steps: leduc-16 | 1.17 (1.14 to 1.20) | 1.20 (1.18 to 1.23) |
| weak bots, 1024 steps: liars_dice-3 | 1.22 (1.18 to 1.25) | 1.19 (1.15 to 1.22) |
| weak bots, 1024 steps: liars_dice-4 | 1.14 (1.12 to 1.16) | 1.21 (1.19 to 1.23) |
| weak bots, 1024 steps: liars_dice-5 | 1.10 (1.09 to 1.11) | 1.16 (1.14 to 1.17) |
| weak bots, 1024 steps: goofspiel-4 | 1.17 (1.09 to 1.25) | 1.17 (1.09 to 1.25) |
| weak bots, 1024 steps: only a lower limit | none | none |
| strong bots, 4096 steps: leduc-4 | 1.25 (1.20 to 1.29) | 1.27 (1.23 to 1.32) |
| strong bots, 4096 steps: leduc-6 | 1.16 (1.15 to 1.18) | 1.18 (1.16 to 1.19) |
| strong bots, 4096 steps: leduc-10 | 1.12 (1.11 to 1.13) | 1.14 (1.13 to 1.15) |
| strong bots, 4096 steps: leduc-16 | 1.13 (1.12 to 1.14) | 1.14 (1.13 to 1.15) |
| strong bots, 4096 steps: liars_dice-3 | 1.14 (1.12 to 1.17) | 1.12 (1.10 to 1.15) |
| strong bots, 4096 steps: liars_dice-4 | 1.07 (1.06 to 1.09) | 1.07 (1.05 to 1.08) |
| strong bots, 4096 steps: liars_dice-5 | 1.04 (1.04 to 1.05) | 1.08 (1.06 to 1.10) |
| strong bots, 4096 steps: goofspiel-4 | 1.14 (1.03 to 1.25) | 1.13 (1.04 to 1.24) |
| strong bots, 4096 steps: only a lower limit | none | none |

## 8. Is planning again harmless once it is safe?

|  | Thinking every move |
|---|---|
| leduc-4, weak bots | 0.968 (0.955 to 0.981) |
| leduc-6, weak bots | 0.968 (0.954 to 0.983) |
| leduc-10, weak bots | 0.964 (0.950 to 0.979) |
| leduc-16, weak bots | 0.960 (0.948 to 0.973) |
| liars_dice-3, weak bots | 1.04 (1.02 to 1.05) |
| liars_dice-4, weak bots | 0.934 (0.924 to 0.944) |
| liars_dice-5, weak bots | 0.935 (0.927 to 0.944) |
| goofspiel-4, weak bots | 0.999 (0.996 to 1.00) |
| leduc-4, strong bots | 0.964 (0.955 to 0.972) |
| leduc-6, strong bots | 0.981 (0.976 to 0.986) |
| leduc-10, strong bots | 0.971 (0.968 to 0.975) |
| leduc-16, strong bots | 0.987 (0.981 to 0.993) |
| liars_dice-3, strong bots | 1.03 (1.02 to 1.04) |
| liars_dice-4, strong bots | 1.01 (0.998 to 1.02) |
| liars_dice-5, strong bots | 0.930 (0.898 to 0.963) |
| goofspiel-4, strong bots | 1.00 (0.994 to 1.01) |

## 9. Does the safe rate hold in a bigger game?

Every number is in [locked_games.md](locked_games.md).
