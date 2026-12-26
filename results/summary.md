# The results in short

Made by `scripts/summary.py` from [answers.md](answers.md), [locked_games.md](locked_games.md), [thinking_kinds.md](thinking_kinds.md) and [side_questions.md](side_questions.md), which have every number with its 95% interval.

**The answers.** In brackets: how many games say yes on their own. For 2 and 4 that is how many families, for 6 and 9 how many of the predicted numbers were right. The plan asks for all of them.

| # | Question | Thinking once | Thinking every move |
|---|---|---|---|
| 1 | Is thinking worth extra training for weak bots? | **no** (4 of 8) | **no** (0 of 8) |
| 2 | Does that worth shrink as the game grows? | **no** (1 of 2) | **no** (1 of 2) |
| 3 | Does simple thinking backfire for strong bots? | **no** (6 of 8) | **no** (6 of 8) |
| 4 | Does the backfire point move as the game grows? | **not reached** (1 of 2) | **no** (0 of 2) |
| 5 | Do the safer kinds fix it? | **no** (7 of 8) | **no** (7 of 8) |
| 6 | Does a simple rule predict the locked game? | **yes** (3 of 3) | **yes** (3 of 3) |
| 7 | Is safe thinking worth extra training? | **no** (6 of 8) | **no** (7 of 8) |
| 8 | Is planning again harmless once it is safe? |  | **yes** (8 of 8) |
| 9 | Does the safe rate hold in a bigger game? | **yes** (1 of 1) | **yes** (1 of 1) |

If the random starts are drawn again, question 6 is a yes in 70.1% of the draws for thinking once and 99.9% of the draws for thinking every move ([locked_games.md](locked_games.md)).

**What each kind of thinking does**, from the lowest to the highest of the 8 scored games. 1,024 steps per plan, and the best budget for break-even hands.

| Kind | Thinking | Weak bots: worth, times the training | Weak bots: break-even hands | Strong bots: loss with thinking ÷ loss without |
|---|---|---|---|---|
| Simple | once | 1.04 to 1.84 | 0.223 to 18.7 | 0.254 to 48.5 |
| Simple | every move | 0.685 to 1.32 | never to 26.9 | 1.21 to 266 |
| Resolving | once | 1.10 to 1.23 | 0.116 to 3.51 | 0.706 to 1.01 |
| Resolving | every move | 1.16 to 1.26 | 0.0733 to 6.20 | 0.682 to 1.01 |
| Max-margin | once | 1.16 to 1.66 | 0.145 to 10.7 | 0.439 to 0.821 |
| Max-margin | every move | 1.17 to 1.68 | 0.0965 to 12.1 | 0.438 to 0.866 |
| Resolving with prior | once | 1.36 to 1.64 | 0.201 to 4.89 | 0.445 to 0.843 |
| Resolving with prior | every move | 1.30 to 1.54 | 0.137 to 6.75 | 0.443 to 0.846 |
| One-step | every move | 1.02 to 1.09 | 51.1 to 26,744 | 0.967 to 1.41 |

A bot in such a small game could also remember every plan. With simple thinking or resolving, the matching extra training then costs at most 0.382 of what the plans cost, so training is the cheaper way in every game.
