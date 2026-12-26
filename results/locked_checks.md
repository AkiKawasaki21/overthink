# Is the fast solver right on the locked games too?

Made by `scripts/check_locked.py` for solver version `a47e4da07627`. Before the locked games were opened, only random and perfect play could be compared there ([solver_checks.md](solver_checks.md)). These checks came afterwards. The script stops if two programs disagree by more than a small limit.

**The eight numbers of tests 6 and 9.** The package's own Python shares no code with the fast solver. For all 20 random starts of Leduc with 20 ranks it repeated the training, and the thinking that these numbers are read from: every budget for the weak bot, and 1,024 steps around the stopping point. **With Python's numbers, the frozen code gives the same answers to both tests.**

| Number | Thinking | Fast solver | Python | Python, nudged | Gap |
|---|---|---|---|---|---|
| Passes after which simple thinking stops helping | once | 116.71 (88.0 to 155) | 116.22 | 116.39 | 1.5% |
| Passes after which simple thinking stops helping | every move | 5.0664 (4.85 to 5.29) | 5.0664 | 5.0664 | 9.3e-05% |
| Worth of simple thinking for a weak bot | once | 1.4782 (1.42 to 1.54) | 1.4782 | 1.4782 | 6.7e-06% |
| Worth of simple thinking for a weak bot | every move | 0.89276 (0.865 to 0.921) | 0.89276 | 0.89276 | 9.1e-05% |
| Break-even hands for a weak bot, simple thinking | once | 23.617 (21.4 to 26.0) | 23.617 | 23.617 | 5.7e-08% |
| Break-even hands for a weak bot, simple thinking | every move | 30.042 (26.0 to 34.7) | 30.042 | 30.042 | 2.4e-08% |
| Worth of resolving for a weak bot | once | 1.1569 (1.14 to 1.17) | 1.1569 | 1.1569 | 4.8e-05% |
| Worth of resolving for a weak bot | every move | 1.1892 (1.17 to 1.21) | 1.1892 | 1.1892 | 0.013% |

The two programs round differently, and such errors grow in long runs ([rounding.md](rounding.md)). So they agree closely, not exactly: single losses differ by at most 2.1%, costs by at most 0.013%. To see what rounding alone can do, Python ran twice, the second time with starts nudged by about one part in 10^15. Its single losses then moved by up to 1.5%. The last column is the gap between the programs, as a share of the way to the nearer end of the 95% interval. The script stops above 10%. My first limit was a guess, 0.1% of each number. The first row missed it, so I looked for the cause, found rounding, and tied the limit to the interval instead.

**Real bots of the other two games**, scored by OpenSpiel: the first random start, 1,024 steps per plan. The difference is a share of the loss in the results files.

| Game | Thinking | Bots with this many passes | Largest difference in loss |
|---|---|---|---|
| Liar's Dice, 6 sides | none | 4, 48, 1,024 | 2.7e-08% |
| Liar's Dice, 6 sides | simple, once | 4, 48, 1,024 | 3.5e-08% |
| Liar's Dice, 6 sides | simple, every move | 4, 48, 1,024 | 1.8e-08% |
| Liar's Dice, 6 sides | resolving, once | 4, 48, 1,024 | 2.4e-08% |
| Liar's Dice, 6 sides | resolving, every move | 4, 48, 1,024 | 3.6e-09% |
| Goofspiel, 5 cards | none | 4, 48, 1,024 | 4.9e-09% |
| Goofspiel, 5 cards | simple, once | 4, 48, 1,024 | 6.6e-09% |
| Goofspiel, 5 cards | simple, every move | 4, 48, 1,024 | 1.3e-08% |
| Goofspiel, 5 cards | resolving, once | 4, 48, 1,024 | 1.1e-08% |
| Goofspiel, 5 cards | resolving, every move | 4, 48, 1,024 | 2.9e-08% |

**Safe thinking in Goofspiel, 5 cards.** After 1,024 steps resolving makes strong bots clearly worse there. In theory a safe plan only does harm if it is not solved far enough. That is what happens here: the table shows the loss with thinking divided by the loss without it, for the first random start, thinking once. The better the bot, the more steps a safe plan needs.

| Passes of training | Kind | 1,024 steps | 4,096 steps | 16,384 steps | 65,536 steps |
|---|---|---|---|---|---|
| 64 | resolving | 1.05 | 1.01 | 1.00 | 1.000 |
| 64 | max-margin | 0.717 | 0.711 | 0.716 | 0.716 |
| 256 | resolving | 1.33 | 1.10 | 1.01 | 1.00 |
| 256 | max-margin | 0.603 | 0.457 | 0.440 | 0.432 |
| 1,024 | resolving | 2.83 | 1.59 | 1.12 | 1.01 |
| 1,024 | max-margin | 1.55 | 0.843 | 0.628 | 0.580 |

**Short runs.** For Liar's Dice and Goofspiel a plain solver walks OpenSpiel's own games one history at a time. It is slow, so these runs are much shorter than for the open games. Differences are in chips per hand, for costs a share of the cost.

| Second opinion | Game | Largest difference | Allowed | What was compared |
|---|---|---|---|---|
| cost of thinking | liars_dice-6 | 4.4e-16 | 1e-09 | 1 bot, cost per hand (simple) |
| cost of thinking | liars_dice-6 | 4.4e-16 | 1e-09 | 1 bot, cost per hand (resolving) |
| cost of thinking | liars_dice-6 | 4.4e-16 | 1e-09 | 1 bot, cost per hand (max margin) |
| cost of thinking | liars_dice-6 | 6.7e-16 | 1e-09 | 1 bot, cost per hand (resolving with prior) |
| cost of thinking | goofspiel-5 | 5.6e-16 | 1e-09 | 2 bots, cost per hand (simple) |
| cost of thinking | goofspiel-5 | 2.0e-15 | 1e-09 | 2 bots, cost per hand (resolving) |
| cost of thinking | goofspiel-5 | 8.9e-16 | 1e-09 | 2 bots, cost per hand (max margin) |
| cost of thinking | goofspiel-5 | 2.2e-15 | 1e-09 | 2 bots, cost per hand (resolving with prior) |
| cost of thinking | leduc-20 | 3.2e-15 | 1e-09 | 3 bots, cost per hand (simple, resolving) |
| python training | liars_dice-6 | 1.1e-16 | 1e-09 | 1 bot, loss, chances to 7e-16 |
| python training | goofspiel-5 | 3.3e-16 | 1e-09 | 2 bots, loss, chances to 4e-14 |
| python training | leduc-20 | 1.1e-16 | 1e-09 | 3 bots, loss, chances to 2e-14 |
| python thinking once | liars_dice-6 | 0.0e+00 | 1e-09 | 1 bot, loss, chances to 1e-15 (simple) |
| python thinking once | liars_dice-6 | 0.0e+00 | 1e-09 | 1 bot, loss, chances to 4e-15 (resolving) |
| python thinking once | liars_dice-6 | 1.1e-16 | 1e-09 | 1 bot, loss, chances to 2e-14 (max margin) |
| python thinking once | liars_dice-6 | 2.2e-16 | 1e-09 | 1 bot, loss, chances to 4e-15 (resolving with prior) |
| python thinking once | goofspiel-5 | 8.9e-16 | 1e-09 | 2 bots, loss, chances to 5e-12 (simple) |
| python thinking once | goofspiel-5 | 3.3e-16 | 1e-09 | 2 bots, loss, chances to 1e-13 (resolving) |
| python thinking once | goofspiel-5 | 1.0e-15 | 1e-09 | 2 bots, loss, chances to 8e-12 (max margin) |
| python thinking once | goofspiel-5 | 3.3e-16 | 1e-09 | 2 bots, loss, chances to 3e-13 (resolving with prior) |
| python thinking once | leduc-20 | 6.7e-16 | 1e-09 | 3 bots, loss, chances to 3e-12 (simple, resolving) |
| python thinking every move | liars_dice-6 | 0.0e+00 | 1e-09 | 1 bot, loss, chances to 5e-16 (simple) |
| python thinking every move | liars_dice-6 | 0.0e+00 | 1e-09 | 1 bot, loss, chances to 1e-14 (resolving) |
| python thinking every move | liars_dice-6 | 0.0e+00 | 1e-09 | 1 bot, loss, chances to 4e-12 (max margin) |
| python thinking every move | liars_dice-6 | 1.1e-16 | 1e-09 | 1 bot, loss, chances to 6e-13 (resolving with prior) |
| python thinking every move | goofspiel-5 | 4.4e-16 | 1e-09 | 2 bots, loss, chances to 9e-13 (simple) |
| python thinking every move | goofspiel-5 | 8.9e-16 | 1e-09 | 2 bots, loss, chances to 7e-13 (resolving) |
| python thinking every move | goofspiel-5 | 6.1e-15 | 1e-09 | 2 bots, loss, chances to 5e-10 (max margin) |
| python thinking every move | goofspiel-5 | 2.6e-15 | 1e-09 | 2 bots, loss, chances to 8e-13 (resolving with prior) |
| python thinking every move | leduc-20 | 7.5e-11 | 1e-09 | 3 bots, loss, chances to 2e-07 (simple, resolving) |
