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
| 6 | Does a simple rule predict the locked game? | **yes** (3 of 3) † | **yes** (3 of 3) |
| 7 | Is safe thinking worth extra training? | **no** (6 of 8) | **no** (7 of 8) |
| 8 | Is planning again harmless once it is safe? |  | **yes** (8 of 8) |
| 9 | Does the safe rate hold in a bigger game? | **yes** (1 of 1) | **yes** (1 of 1) |

† Question 6, thinking once: this yes needed some luck. With the random starts drawn again, it is a yes in 70.1% of the draws. If the whole 95% interval had to be close to the prediction, and not just its middle, it would be a no. See [locked_games.md](locked_games.md).

**Question 6, thinking once, measured again.** This yes leans on a number that 20 random starts cannot pin down. With 200 new starts, thinking once stops helping after 109 (94.7 to 126) passes with 20 ranks, not 117. The frozen rule still says yes, but only just: below 107 it says no. If the new starts are drawn again, it is a yes in 61.4% of the draws, so it is close to a coin toss. The answer stays as the plan scored it. See [more_starts.md](more_starts.md).

**Simply copying 16 ranks would get 6 of the 8 numbers right**, by the same factors of 1.25 and 1.1. The rule gets all 8. So most of these numbers are easy to guess from a neighbouring deck.

**What each kind of thinking does**, from the lowest to the highest of all 15 games, the locked ones too. 1,024 steps per plan, the best budget for break-even hands, and 4,096 steps in the last column. It counts the games where thinking clearly makes strong bots better: worth above 1, with the whole 95% interval.

| Kind | Thinking | Weak bots: worth, times the training | Weak bots: break-even hands | Strong bots: loss with thinking ÷ loss without | Strong bots: thinking for longer helps in |
|---|---|---|---|---|---|
| Simple | once | 1.04 to 2.19 | 0.223 to 23.6 | 0.254 to 102 | 1 of 15 |
| Simple | every move | 0.685 to 1.32 | never to 30.0 | 1.21 to 336 | 0 of 15 |
| Resolving | once | 1.02 to 1.24 | 0.00203 to 3.63 | 0.706 to 1.96 | 14 of 15 |
| Resolving | every move | 1.11 to 1.27 | 0.0297 to 6.61 | 0.682 to 2.24 | 14 of 15 |
| Max-margin | once | 1.16 to 1.66 | 0.145 to 12.4 | 0.439 to 0.911 | 15 of 15 |
| Max-margin | every move | 1.17 to 1.68 | 0.0965 to 13.7 | 0.438 to 1.35 | 15 of 15 |
| Resolving with prior | once | 1.36 to 1.78 | 0.137 to 5.40 | 0.445 to 1.67 | 15 of 15 |
| Resolving with prior | every move | 1.30 to 1.80 | 0.111 to 7.26 | 0.443 to 1.70 | 15 of 15 |
| One-step | every move | 1.02 to 1.09 | 51.1 to 53,796 | 0.967 to 1.54 | 5 of 15 |

A bot in such a small game could also remember every plan. With simple thinking or resolving, the matching extra training then costs at most 0.382 of what the plans cost, so training is the cheaper way in every game.
