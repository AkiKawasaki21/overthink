# The locked games: was the prediction right?

Made by `scripts/locked_games.py`. [PREDICTION.md](../PREDICTION.md) was on GitHub before anyone trained or thought on these games. Full training passes, 20 random starts, 95% intervals in brackets. In brackets after an answer: how many of its numbers were right.

| # | Question | Thinking once | Thinking every move |
|---|---|---|---|
| 6 | Does a simple rule predict the locked game? | **yes** (3 of 3) | **yes** (3 of 3) |
| 9 | Does the safe rate hold in a bigger game? | **yes** (1 of 1) | **yes** (1 of 1) |

**Question 6, thinking once, measured again.** This yes leans on a number that 20 random starts cannot pin down. With 200 new starts, thinking once stops helping after 109 (94.7 to 126) passes with 20 ranks, not 117. The frozen rule still says yes, but only just: below 107 it says no. If the new starts are drawn again, it is a yes in 61.4% of the draws, so it is close to a coin toss. The answer stays as the plan scored it. See [more_starts.md](more_starts.md).

## Leduc, 20 ranks: every predicted number

"Right" is what the plan asks for. For test 6, the first three numbers: within a factor of 1.25, and the prediction from small decks must beat copying the 8-rank value, or be within 1.25 if copying is too. For test 9, the worth of resolving: within a factor of 1.1. † means that the ratio crosses 1 more than once, so the interval is too narrow.

| Number | Thinking | Predicted | The truth | Off by a factor of | Right? |
|---|---|---|---|---|---|
| Passes after which simple thinking stops helping | once | 124 | 117 (88.0 to 155) | 1.06 (too high) | **yes** |
| Passes after which simple thinking stops helping | every move | 4.97 | 5.07 (4.85 to 5.29) | 1.02 (too low) | **yes** |
| Worth of simple thinking for a weak bot | once | 1.44 | 1.48 (1.42 to 1.54) | 1.03 (too low) | **yes** |
| Worth of simple thinking for a weak bot | every move | 0.928 | 0.893 (0.865 to 0.921) | 1.04 (too high) | **yes** |
| Break-even hands for a weak bot, simple thinking | once | 20.0 | 23.6 (21.4 to 26.0) | 1.18 (too low) | **yes** |
| Break-even hands for a weak bot, simple thinking | every move | 29.3 | 30.0 (26.0 to 34.7) | 1.03 (too low) | **yes** |
| Worth of resolving for a weak bot | once | 1.20 | 1.16 (1.14 to 1.17) | 1.04 (too high) | **yes** |
| Worth of resolving for a weak bot | every move | 1.19 | 1.19 (1.17 to 1.21) | 1.00 | **yes** |

Right does not mean exact: 3 of 8 predictions lie outside the 95% interval of the truth.

**A stricter reading.** The plan does not say whether the middle value or the whole 95% interval must be within the factor. The frozen code takes the middle value. With the whole interval, 6 of 8 numbers would be right, and test 6 would be a no for thinking once.

**How much of this was luck?** The truth is also measured, with 20 random starts. So I drew the starts again 1,000 times, with repeats, and asked the same frozen code. Thinking once, test 6 then says yes in 70.1% of the draws and test 9 in 100.0%. The number that fails most often: passes after which simple thinking stops helping. Thinking every move, test 6 then says yes in 99.9% of the draws and test 9 in 100.0%. The number that fails most often: break-even hands for a weak bot, simple thinking. This check was not in the plan.

**The other set of predictions, and simple copies.** From 16 to 20 ranks is a small step, so the value of 16 ranks is a fair rival. Copying 16 ranks is closer than the rule for 3 of 8 numbers.

| Number | Thinking | From small decks | Off by | Copy of 8 ranks | Off by | Copy of 16 ranks | Off by |
|---|---|---|---|---|---|---|---|
| Passes after which simple thinking stops helping | once | 134 | 1.15 (too high) | 86.7 | 1.35 (too low) | 61.1 | 1.91 (too low) |
| Passes after which simple thinking stops helping | every move | 4.59 | 1.10 (too low) | 5.81 | 1.15 (too high) | 5.19 | 1.02 (too high) |
| Worth of simple thinking for a weak bot | once | 1.44 | 1.03 (too low) | 1.61 | 1.09 (too high) | 1.48 | 1.00 |
| Worth of simple thinking for a weak bot | every move | 0.932 | 1.04 (too high) | 0.955 | 1.07 (too high) | 0.897 | 1.01 (too high) |
| Break-even hands for a weak bot, simple thinking | once | 17.2 | 1.38 (too low) | 12.2 | 1.94 (too low) | 18.7 | 1.26 (too low) |
| Break-even hands for a weak bot, simple thinking | every move | 30.6 | 1.02 (too high) | 14.9 | 2.02 (too low) | 26.9 | 1.12 (too low) |
| Worth of resolving for a weak bot | once |  |  | 1.19 | 1.03 (too high) | 1.17 | 1.01 (too high) |
| Worth of resolving for a weak bot | every move |  |  | 1.23 | 1.03 (too high) | 1.20 | 1.01 (too high) |

**Simply copying 16 ranks would get 6 of the 8 numbers right**, by the same factors of 1.25 and 1.1. The rule gets all 8. So most of these numbers are easy to guess from a neighbouring deck.

## The other two locked games

Guesses, reported and not scored. For Goofspiel they simply copy the 4-card values.

**Liar's Dice, 6 sides.** 5 of 8 guesses are within a factor of 1.25, or right that the number does not exist.

| Number | Thinking | Guess | The truth | Off by a factor of |
|---|---|---|---|---|
| Passes after which simple thinking stops helping | once | 24.0 | 12.0 (9.73 to 14.8) | 2.00 (too high) |
| Passes after which simple thinking stops helping | every move | 5.24 | 6.52 (6.28 to 6.78) | 1.24 (too low) |
| Worth of simple thinking for a weak bot | once | 1.18 | 1.27 (1.22 to 1.33) | 1.08 (too low) |
| Worth of simple thinking for a weak bot | every move | 0.865 | 0.919 (0.891 to 0.948) | 1.06 (too low) |
| Break-even hands for a weak bot, simple thinking | once | 0.485 | 1.17 (1.04 to 1.33) | 2.42 (too low) |
| Break-even hands for a weak bot, simple thinking | every move | does not exist | 0.628 (0.446 to 0.885) | wrong, it exists |
| Worth of resolving for a weak bot | once | 1.07 | 1.10 (1.09 to 1.11) | 1.03 (too low) |
| Worth of resolving for a weak bot | every move | 1.18 | 1.14 (1.13 to 1.15) | 1.04 (too high) |

**Goofspiel, 5 cards.** 3 of 8 guesses are within a factor of 1.25, or right that the number does not exist.

| Number | Thinking | Guess | The truth | Off by a factor of |
|---|---|---|---|---|
| Passes after which simple thinking stops helping | once | 909 | 207 (183 to 233) | 4.40 (too high) |
| Passes after which simple thinking stops helping | every move | 146 | 17.5 (16.5 to 18.7) | 8.30 (too high) |
| Worth of simple thinking for a weak bot | once | 1.32 | 1.96 (1.83 to 2.09) | 1.48 (too low) |
| Worth of simple thinking for a weak bot | every move | 1.32 | 1.20 (1.16 to 1.23) | 1.10 (too high) |
| Break-even hands for a weak bot, simple thinking | once | 0.418 | 0.707 (0.615 to 0.811) | 1.69 (too low) |
| Break-even hands for a weak bot, simple thinking | every move | 0.280 | 0.587 (0.495 to 0.696) | 2.10 (too low) |
| Worth of resolving for a weak bot | once | 1.17 | 1.02 (1.01 to 1.02) | 1.15 (too high) |
| Worth of resolving for a weak bot | every move | 1.17 | 1.11 (1.10 to 1.13) | 1.05 (too high) |

## The other tests, repeated on the locked games

Reported, not scored: these games were not part of those tests. Questions 2 and 4 are about trends, so there the locked size joins the scored ones.

| # | Question | Thinking | Leduc, 20 ranks | Liar's Dice, 6 sides | Goofspiel, 5 cards |
|---|---|---|---|---|---|
| 1 | Is thinking worth extra training for weak bots? | once | yes | no | yes |
| 1 | Is thinking worth extra training for weak bots? | every move | no | no | no |
| 2 | Does that worth shrink as the game grows? | once | yes | no | too few sizes |
| 2 | Does that worth shrink as the game grows? | every move | no | no | too few sizes |
| 3 | Does simple thinking backfire for strong bots? | once | yes | yes | yes |
| 3 | Does simple thinking backfire for strong bots? | every move | yes | yes | yes |
| 4 | Does the backfire point move as the game grows? | once | yes | not reached | too few sizes |
| 4 | Does the backfire point move as the game grows? | every move | no | no | too few sizes |
| 5 | Do the safer kinds fix it? | once | yes | no | no |
| 5 | Do the safer kinds fix it? | every move | yes | yes | no |
| 7 | Is safe thinking worth extra training? | once | yes | no | no |
| 7 | Is safe thinking worth extra training? | every move | yes | yes | no |
| 8 | Is planning again harmless once it is safe? | every move | yes | yes | yes |

## The numbers behind them

**1. Is thinking worth extra training for weak bots?**

|  | Thinking once | Thinking every move |
|---|---|---|
| leduc-20 | 1.48 (1.42 to 1.54) | 0.893 (0.865 to 0.921) |
| liars_dice-6 | 1.27 (1.22 to 1.33) | 0.919 (0.891 to 0.948) |
| goofspiel-5 | 1.96 (1.83 to 2.09) | 1.20 (1.16 to 1.23) |
| only a lower limit | none | none |

**2. Does that worth shrink as the game grows?**

|  | Thinking once | Thinking every move |
|---|---|---|
| leduc, change per tenfold bigger game | 0.899 (0.867 to 0.932) | 0.975 (0.945 to 1.01) |
| leduc-4 | 1.84 (1.74 to 1.95) | 0.983 (0.913 to 1.06) |
| leduc-6 | 1.70 (1.60 to 1.81) | 0.856 (0.811 to 0.902) |
| leduc-10 | 1.57 (1.51 to 1.63) | 0.953 (0.912 to 0.996) |
| leduc-16 | 1.48 (1.39 to 1.57) | 0.897 (0.867 to 0.928) |
| leduc-20 | 1.48 (1.42 to 1.54) | 0.893 (0.865 to 0.921) |
| liars_dice, change per tenfold bigger game | 1.02 (0.971 to 1.06) | 0.981 (0.943 to 1.02) |
| liars_dice-3 | 1.28 (1.16 to 1.41) | 1.05 (0.961 to 1.15) |
| liars_dice-4 | 1.04 (0.929 to 1.17) | 0.685 (0.632 to 0.742) |
| liars_dice-5 | 1.23 (1.15 to 1.31) | 0.900 (0.849 to 0.954) |
| liars_dice-6 | 1.27 (1.22 to 1.33) | 0.919 (0.891 to 0.948) |

**3. Does simple thinking backfire for strong bots?**

|  | Thinking once | Thinking every move |
|---|---|---|
| 1024 steps: leduc-20 | 1.67 (1.54 to 1.82) | 242 (237 to 247) |
| 1024 steps: liars_dice-6 | 102 (87.2 to 119) | 208 (193 to 225) |
| 1024 steps: goofspiel-5 | 3.43 (2.50 to 4.70) | 113 (113 to 113) |
| 4096 steps: leduc-20 | 1.85 (1.76 to 1.95) | 229 (224 to 236) |
| 4096 steps: liars_dice-6 | 110 (96.0 to 126) | 215 (201 to 229) |
| 4096 steps: goofspiel-5 | 3.43 (3.21 to 3.66) | 59.4 (59.0 to 59.7) |

**4. Does the backfire point move as the game grows?**

|  | Thinking once | Thinking every move |
|---|---|---|
| leduc, change per tenfold bigger game | 0.531 (0.447 to 0.631) | 1.05 (0.998 to 1.10) |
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
| leduc-20: stopping loss | 0.00299 (0.00184 to 0.00487) | 0.306 (0.293 to 0.320) |
| leduc-20: stopping point | 117 (88.0 to 155) | 5.07 (4.85 to 5.29) |
| leduc-20: crossings | 1 | 1 |
| liars_dice, change per tenfold bigger game | not reached | 2.03 (0.00626 to 658) |
| liars_dice-3: stopping loss | not reached | 0.0413 (0.000000 to 155,528) |
| liars_dice-3: stopping point | not reached | 14.1 (0.00680 to 29,139) |
| liars_dice-3: crossings | 1 | 3 |
| liars_dice-4: stopping loss | 0.194 (0.141 to 0.267) | 0.648 (0.524 to 0.802) |
| liars_dice-4: stopping point | 8.50 (6.37 to 11.3) | 2.65 (2.14 to 3.27) |
| liars_dice-4: crossings | 1 | 1 |
| liars_dice-5: stopping loss | 0.148 (0.124 to 0.177) | 0.492 (0.362 to 0.670) |
| liars_dice-5: stopping point | 9.88 (8.73 to 11.2) | 3.87 (2.82 to 5.30) |
| liars_dice-5: crossings | 1 | 1 |
| liars_dice-6: stopping loss | 0.113 (0.0828 to 0.153) | 0.282 (0.269 to 0.296) |
| liars_dice-6: stopping point | 12.0 (9.73 to 14.8) | 6.52 (6.28 to 6.78) |
| liars_dice-6: crossings | 1 | 1 |

**5. Do the safer kinds fix it?**

|  | Thinking once | Thinking every move |
|---|---|---|
| resolving: answer | no | no |
| resolving: leduc-20 | 0.771 (0.759 to 0.784) | 0.761 (0.749 to 0.774) |
| resolving: liars_dice-6 | 1.06 (1.04 to 1.08) | 0.865 (0.845 to 0.886) |
| resolving: goofspiel-5 | 1.96 (1.86 to 2.07) | 2.24 (2.14 to 2.34) |
| max_margin: answer | yes | no |
| max_margin: leduc-20 | 0.697 (0.685 to 0.709) | 0.712 (0.700 to 0.725) |
| max_margin: liars_dice-6 | 0.764 (0.752 to 0.776) | 0.795 (0.783 to 0.806) |
| max_margin: goofspiel-5 | 0.911 (0.840 to 0.987) | 1.35 (1.25 to 1.46) |

**7. Is safe thinking worth extra training?**

|  | Thinking once | Thinking every move |
|---|---|---|
| weak bots, 1024 steps: leduc-20 | 1.16 (1.14 to 1.17) | 1.19 (1.17 to 1.21) |
| weak bots, 1024 steps: liars_dice-6 | 1.10 (1.09 to 1.11) | 1.14 (1.13 to 1.15) |
| weak bots, 1024 steps: goofspiel-5 | 1.02 (1.01 to 1.02) | 1.11 (1.10 to 1.13) |
| weak bots, 1024 steps: only a lower limit | none | none |
| strong bots, 4096 steps: leduc-20 | 1.15 (1.14 to 1.16) | 1.15 (1.14 to 1.17) |
| strong bots, 4096 steps: liars_dice-6 | 1.02 (1.00 to 1.03) | 1.09 (1.06 to 1.12) |
| strong bots, 4096 steps: goofspiel-5 | 0.838 (0.803 to 0.874) | 0.848 (0.813 to 0.885) |
| strong bots, 4096 steps: only a lower limit | none | none |

**8. Is planning again harmless once it is safe?**

|  | Thinking every move |
|---|---|
| leduc-20, weak bots | 0.961 (0.950 to 0.972) |
| liars_dice-6, weak bots | 0.952 (0.942 to 0.963) |
| goofspiel-5, weak bots | 0.863 (0.851 to 0.875) |
| leduc-20, strong bots | 0.996 (0.994 to 0.999) |
| liars_dice-6, strong bots | 0.922 (0.914 to 0.929) |
| goofspiel-5, strong bots | 0.984 (0.963 to 1.01) |
