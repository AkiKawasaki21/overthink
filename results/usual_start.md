# What changes if training begins in the usual way?

Made by `scripts/usual_start.py`. CFR+ usually begins with every move equally likely. Our 20 random starts begin with random moves in the first pass, to show how much luck there is. The usual start is one run for each game, so it has no interval. It is in every results file and never in an average. A strict AI reviewer of the paper asked for this after the results were in, so it describes and does not test. For the two poker patterns see also [other_training.md](other_training.md).

## Which start trains better bots?

**In Leduc with 4 or more ranks, ours.** From 8 passes on, the bot from the usual start loses 1.08 to 2.28 times as much as our average (middle value 1.65). In 173 of 195 cases it loses more than every one of our 20 bots. Part of the reason is that from the usual start all hands begin alike, see [in_step.md](in_step.md). In the other games there is no such rule.

| Game | Loss, usual start ÷ our average | Levels where it is worse than all ours |
|---|---|---|
| Leduc, 3 ranks | 0.572 to 1.18 | 0 of 15 |
| Leduc, 4 ranks | 1.08 to 1.58 | 6 of 15 |
| Leduc, 5 ranks | 1.27 to 1.55 | 9 of 15 |
| Leduc, 6 ranks | 1.43 to 1.84 | 13 of 15 |
| Leduc, 8 ranks | 1.45 to 2.22 | 15 of 15 |
| Leduc, 10 ranks | 1.44 to 1.76 | 10 of 15 |
| Leduc, 13 ranks | 1.39 to 2.07 | 15 of 15 |
| Leduc, 14 ranks | 1.50 to 2.28 | 15 of 15 |
| Leduc, 15 ranks | 1.47 to 2.22 | 15 of 15 |
| Leduc, 16 ranks | 1.44 to 2.11 | 15 of 15 |
| Leduc, 17 ranks | 1.39 to 1.88 | 15 of 15 |
| Leduc, 18 ranks | 1.46 to 2.19 | 15 of 15 |
| Leduc, 19 ranks | 1.47 to 2.23 | 15 of 15 |
| Leduc, 20 ranks | 1.44 to 2.25 | 15 of 15 |
| Liar's Dice, 3 sides | 0.827 to 0.941 | 0 of 15 |
| Liar's Dice, 4 sides | 0.919 to 1.13 | 0 of 15 |
| Liar's Dice, 5 sides | 0.942 to 1.26 | 0 of 15 |
| Liar's Dice, 6 sides | 1.03 to 1.43 | 3 of 15 |
| Goofspiel, 4 cards | 0.489 to 4.13 | 7 of 15 |
| Goofspiel, 5 cards | 0.895 to 1.56 | 0 of 15 |

## What is thinking worth to a weak bot?

Worth with 1,024 steps, from the lowest to the highest of the 15 games of the plan:

| Kind | Thinking | Our starts | The usual start |
|---|---|---|---|
| Simple | once | 1.04 to 2.19 | 0.860 to 2.33 |
| Simple | every move | 0.685 to 1.32 | 0.497 to 1.85 |
| Resolving | once | 1.02 to 1.24 | 1.07 to 1.37 |
| Resolving | every move | 1.11 to 1.27 | 1.10 to 1.31 |
| Max-margin | once | 1.16 to 1.66 | 1.19 to 1.76 |
| Max-margin | every move | 1.17 to 1.68 | 1.21 to 1.80 |
| Resolving with prior | once | 1.36 to 1.78 | 1.31 to 2.17 |
| Resolving with prior | every move | 1.30 to 1.80 | 1.20 to 2.17 |
| One-step | every move | 1.02 to 1.09 | 0.989 to 1.07 |

**Simple thinking once does not always help from the usual start.** In Liar's Dice with 3 and 4 sides it is worth less than nothing.

**A few steps of simple thinking before every move help and many hurt** in 13 of 14 decks, and in 0 of 6 other games.

| Game | Simple once, ours | Usual start | Resolving once, ours | Usual start | Simple, every move, usual start: best number of steps | Worth there | Worth with 1,024 | Help, then harm? |
|---|---|---|---|---|---|---|---|---|
| Leduc, 3 ranks | 2.19 | 2.33 | 1.22 | 1.16 | 32 | 1.23 | 1.01 | no |
| Leduc, 4 ranks | 1.84 | 1.73 | 1.23 | 1.21 | 32 | 1.29 | 0.790 | yes |
| Leduc, 5 ranks | 1.79 | 1.59 | 1.24 | 1.18 | 32 | 1.24 | 0.961 | yes |
| Leduc, 6 ranks | 1.70 | 1.66 | 1.20 | 1.22 | 8 | 1.15 | 0.775 | yes |
| Leduc, 8 ranks | 1.61 | 1.63 | 1.19 | 1.13 | 16 | 1.25 | 0.974 | yes |
| Leduc, 10 ranks | 1.57 | 1.63 | 1.18 | 1.16 | 16 | 1.31 | 0.809 | yes |
| Leduc, 13 ranks | 1.46 | 1.59 | 1.16 | 1.14 | 16 | 1.27 | 0.814 | yes |
| Leduc, 14 ranks | 1.51 | 1.64 | 1.17 | 1.14 | 16 | 1.29 | 0.874 | yes |
| Leduc, 15 ranks | 1.42 | 1.60 | 1.15 | 1.13 | 16 | 1.32 | 0.844 | yes |
| Leduc, 16 ranks | 1.48 | 1.60 | 1.17 | 1.13 | 16 | 1.32 | 0.874 | yes |
| Leduc, 17 ranks | 1.47 | 1.61 | 1.16 | 1.14 | 16 | 1.29 | 0.856 | yes |
| Leduc, 18 ranks | 1.44 | 1.60 | 1.16 | 1.16 | 16 | 1.33 | 0.807 | yes |
| Leduc, 19 ranks | 1.42 | 1.57 | 1.14 | 1.14 | 16 | 1.29 | 0.831 | yes |
| Leduc, 20 ranks | 1.48 | 1.60 | 1.16 | 1.15 | 16 | 1.26 | 0.832 | yes |
| Liar's Dice, 3 sides | 1.28 | 0.963 | 1.22 | 1.37 | 16 | 0.760 | 0.753 | no |
| Liar's Dice, 4 sides | 1.04 | 0.860 | 1.14 | 1.23 | 8 | 0.609 | 0.497 | no |
| Liar's Dice, 5 sides | 1.23 | 1.45 | 1.10 | 1.13 | 128 | 0.834 | 0.748 | no |
| Liar's Dice, 6 sides | 1.27 | 1.24 | 1.10 | 1.07 | 16 | 0.876 | 0.615 | no |
| Goofspiel, 4 cards | 1.32 | 1.85 | 1.17 | 1.16 | 1024 | 1.85 | 1.85 | no |
| Goofspiel, 5 cards | 1.96 | 2.33 | 1.02 | 1.08 | 32 | 1.89 | 1.27 | no |

## When does simple thinking once stop helping?

Passes of training, with 1,024 steps. Our starts are the 200 new ones where there are any, and else the 20 of the plan. The last column counts new starts that stop at least as late as the usual start. The usual start mostly stops later, but it is one run for each deck.

| Deck | The usual start | Our starts | Ours that stop as late |
|---|---|---|---|
| Leduc, 3 ranks | 23.6 | 30.9 |  |
| Leduc, 4 ranks | 78.0 | 43.3 |  |
| Leduc, 5 ranks | 83.8 | 56.5 |  |
| Leduc, 6 ranks | 122 | 82.6 |  |
| Leduc, 8 ranks | 105 | 86.7 |  |
| Leduc, 10 ranks | 149 | 120 | 48 of 200 |
| Leduc, 13 ranks | 160 | 145 | 59 of 200 |
| Leduc, 14 ranks | 88.6 | 118 | 124 of 200 |
| Leduc, 15 ranks | 89.3 | 54.3 | 27 of 200 |
| Leduc, 16 ranks | 95.6 | 69.6 | 43 of 200 |
| Leduc, 17 ranks | 115 | 79.9 | 62 of 200 |
| Leduc, 18 ranks | 142 | 76.2 | 10 of 200 |
| Leduc, 19 ranks | 194 | 90.6 | 2 of 200 |
| Leduc, 20 ranks | 126 | 109 | 76 of 200 |

## Does one trained answer turn harm into help from the usual start too?

**Yes.** A weak bot thinks the simple way before every move, with 1,024 steps. That hurts it in 13 of 14 decks. If its last fold or call is the trained one, it gains in all 14, and more than without that. Its loss, divided by its loss without thinking, as in [last_call.md](last_call.md):

| Deck | Thinks everywhere | Its last fold or call is the trained one |
|---|---|---|
| Leduc, 3 ranks | 0.983 | 0.734 |
| Leduc, 4 ranks | 1.42 | 0.714 |
| Leduc, 5 ranks | 1.06 | 0.642 |
| Leduc, 6 ranks | 1.36 | 0.684 |
| Leduc, 8 ranks | 1.04 | 0.615 |
| Leduc, 10 ranks | 1.30 | 0.616 |
| Leduc, 13 ranks | 1.29 | 0.652 |
| Leduc, 14 ranks | 1.19 | 0.609 |
| Leduc, 15 ranks | 1.25 | 0.641 |
| Leduc, 16 ranks | 1.20 | 0.627 |
| Leduc, 17 ranks | 1.25 | 0.608 |
| Leduc, 18 ranks | 1.30 | 0.641 |
| Leduc, 19 ranks | 1.26 | 0.658 |
| Leduc, 20 ranks | 1.27 | 0.640 |

## How many steps does safe thinking need?

Resolving in all games, once per hand and before every move, for bots with 16 to 256 passes of training. Loss with thinking divided by loss without, for solves that have as many steps as the bot had passes, twice as many, four times as many, and always 1,024.

| Games | Training from | Steps | Average | Lowest to highest | Thinking helps in |
|---|---|---|---|---|---|
| Leduc | the usual start | as many | 0.993 | 0.739 to 1.14 | 74 of 140 |
| Leduc | the usual start | twice as many | 0.814 | 0.655 to 0.908 | 140 of 140 |
| Leduc | the usual start | four times as many | 0.781 | 0.646 to 0.889 | 140 of 140 |
| Leduc | the usual start | 1,024 | 0.779 | 0.644 to 0.871 | 140 of 140 |
| Leduc | our starts | as many | 1.15 | 0.828 to 1.41 | 24 of 140 |
| Leduc | our starts | twice as many | 0.825 | 0.687 to 0.947 | 140 of 140 |
| Leduc | our starts | four times as many | 0.761 | 0.643 to 0.861 | 140 of 140 |
| Leduc | our starts | 1,024 | 0.756 | 0.638 to 0.861 | 140 of 140 |
| the other games | the usual start | as many | 1.33 | 0.459 to 2.94 | 4 of 60 |
| the other games | the usual start | twice as many | 1.01 | 0.550 to 1.81 | 32 of 60 |
| the other games | the usual start | four times as many | 0.913 | 0.588 to 1.38 | 44 of 60 |
| the other games | the usual start | 1,024 | 0.884 | 0.600 to 1.35 | 50 of 60 |
| the other games | our starts | as many | 1.38 | 0.641 to 3.72 | 3 of 60 |
| the other games | our starts | twice as many | 1.01 | 0.780 to 2.02 | 33 of 60 |
| the other games | our starts | four times as many | 0.918 | 0.753 to 1.49 | 48 of 60 |
| the other games | our starts | 1,024 | 0.886 | 0.744 to 1.49 | 50 of 60 |

So in Leduc as many steps as passes only break even. Twice as many always help. Four times as many give nearly all that the longest solves give. In the other games even twice as many are often too few.
