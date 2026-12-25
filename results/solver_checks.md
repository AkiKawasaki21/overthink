# Is the fast solver right?

Made by `scripts/check_solver.py` for solver version `a47e4da07627`. Differences are in chips per hand, for costs a share of the cost. Python and the fast solver are compared on runs of up to 32 passes and 32 steps, because rounding errors grow in longer ones. There the last column also says how far any two chances are apart. For the safe kinds the number is the most they raise any bot's loss: below zero means they always lower it.

**57 comparisons, all within their limits.**

| Second opinion | Game | Largest difference | Allowed | What was compared |
|---|---|---|---|---|
| openspiel | goofspiel-5 | 4.4e-16 | 1e-06 | losses of random play |
| openspiel | goofspiel-4 | 1.1e-16 | 1e-06 | losses of random play and 3 other bots |
| openspiel | liars_dice-6 | 2.2e-16 | 1e-06 | losses of random play |
| openspiel | liars_dice-5 | 1.1e-16 | 1e-06 | losses of random play and 3 other bots |
| openspiel | liars_dice-4 | 6.9e-18 | 1e-06 | losses of random play and 3 other bots |
| openspiel | liars_dice-3 | 2.2e-16 | 1e-06 | losses of random play and 3 other bots |
| openspiel | leduc-13 | 8.9e-16 | 1e-06 | losses of random play and 3 other bots |
| openspiel | leduc-10 | 4.4e-16 | 1e-06 | losses of random play and 3 other bots |
| openspiel | leduc-8 | 1.5e-16 | 1e-06 | losses of random play and 3 other bots |
| openspiel | leduc-6 | 1.4e-16 | 1e-06 | losses of random play and 3 other bots |
| openspiel | leduc-5 | 8.9e-16 | 1e-06 | losses of random play and 3 other bots |
| openspiel | leduc-4 | 4.4e-16 | 1e-06 | losses of random play and 3 other bots |
| openspiel | leduc-3 | 1.1e-16 | 1e-06 | losses of random play and 3 other bots |
| linear programming | leduc-20 | 3.5e-15 | 1e-05 | perfect play wins -0.0921465 for the first player |
| linear programming | leduc-16 | 1.6e-15 | 1e-05 | perfect play wins -0.0926347 for the first player |
| linear programming | leduc-13 | 3.3e-15 | 1e-05 | perfect play wins -0.0926739 for the first player |
| linear programming | leduc-10 | 1.0e-15 | 1e-05 | perfect play wins -0.0985754 for the first player |
| linear programming | leduc-8 | 4.4e-16 | 1e-05 | perfect play wins -0.0990993 for the first player |
| linear programming | leduc-6 | 4.2e-16 | 1e-05 | perfect play wins -0.1045436 for the first player |
| linear programming | leduc-5 | 5.6e-16 | 1e-05 | perfect play wins -0.1127689 for the first player |
| linear programming | leduc-4 | 1.7e-16 | 1e-05 | perfect play wins -0.1022429 for the first player |
| linear programming | leduc-3 | 3.9e-16 | 1e-05 | perfect play wins -0.0856064 for the first player |
| cost of thinking | goofspiel-4 | 2.3e-11 | 1e-09 | 3 bots, cost per hand (simple, resolving, max margin, resolving with prior) |
| cost of thinking | liars_dice-3 | 2.3e-15 | 1e-09 | 3 bots, cost per hand (simple, resolving, max margin, resolving with prior) |
| cost of thinking | leduc-13 | 5.7e-15 | 1e-09 | 3 bots, cost per hand (simple, resolving) |
| cost of thinking | leduc-8 | 6.9e-15 | 1e-09 | 3 bots, cost per hand (simple, resolving) |
| cost of thinking | leduc-5 | 1.1e-15 | 1e-09 | 3 bots, cost per hand (simple, resolving) |
| cost of thinking | leduc-3 | 1.9e-14 | 1e-09 | 3 bots, cost per hand (simple, resolving) |
| refuses while locked | leduc-20 | 0.0e+00 | 0 | 13 attempts to train or think, all refused |
| refuses while locked | liars_dice-6 | 0.0e+00 | 0 | 13 attempts to train or think, all refused |
| refuses while locked | goofspiel-5 | 0.0e+00 | 0 | 13 attempts to train or think, all refused |
| python training | goofspiel-4 | 1.4e-16 | 1e-09 | 3 bots, loss, chances to 3e-14 |
| python training | liars_dice-3 | 2.8e-17 | 1e-09 | 3 bots, loss, chances to 2e-15 |
| python training | leduc-13 | 4.4e-16 | 1e-09 | 3 bots, loss, chances to 1e-14 |
| python training | leduc-8 | 2.2e-16 | 1e-09 | 3 bots, loss, chances to 3e-14 |
| python training | leduc-5 | 1.5e-16 | 1e-09 | 3 bots, loss, chances to 2e-14 |
| python training | leduc-3 | 1.2e-14 | 1e-09 | 3 bots, loss, chances to 7e-13 |
| python thinking once | goofspiel-4 | 4.3e-10 | 1e-09 | 3 bots, loss, chances to 4e-09 (simple, resolving, max margin, resolving with prior) |
| python thinking once | liars_dice-3 | 6.0e-15 | 1e-09 | 3 bots, loss, chances to 8e-12 (simple, resolving, max margin, resolving with prior) |
| python thinking once | leduc-13 | 2.2e-16 | 1e-09 | 3 bots, loss, chances to 5e-13 (simple, resolving) |
| python thinking once | leduc-8 | 1.4e-14 | 1e-09 | 3 bots, loss, chances to 2e-12 (simple, resolving) |
| python thinking once | leduc-5 | 1.5e-15 | 1e-09 | 3 bots, loss, chances to 9e-13 (simple, resolving) |
| python thinking once | leduc-3 | 1.5e-13 | 1e-09 | 3 bots, loss, chances to 4e-12 (simple, resolving) |
| python thinking once | leduc-3 | 1.4e-13 | 1e-09 | 3 bots, loss, chances to 3e-12 (simple, resolving, max margin, resolving with prior) |
| python thinking every move | goofspiel-4 | 2.8e-10 | 1e-09 | 3 bots, loss, chances to 1e-08 (simple, resolving, max margin, resolving with prior) |
| python thinking every move | liars_dice-3 | 1.1e-15 | 1e-09 | 3 bots, loss, chances to 2e-10 (simple, resolving, max margin, resolving with prior) |
| python thinking every move | leduc-13 | 5.8e-14 | 1e-09 | 3 bots, loss, chances to 2e-07 (simple, resolving) |
| python thinking every move | leduc-8 | 4.6e-14 | 1e-09 | 3 bots, loss, chances to 3e-10 (simple, resolving) |
| python thinking every move | leduc-5 | 1.5e-15 | 1e-09 | 3 bots, loss, chances to 5e-12 (simple, resolving) |
| python thinking every move | leduc-3 | 2.2e-13 | 1e-09 | 3 bots, loss, chances to 1e-11 (simple, resolving) |
| python thinking every move | leduc-3 | 5.7e-15 | 1e-09 | 3 bots, loss, chances to 4e-11 (simple, resolving, max margin, resolving with prior) |
| safe resolving | leduc-3 | -2.9e-05 | 1e-06 | 11 bots, both timings, 4,096 steps (+3.3e-04 after 1,024) |
| safe resolving | liars_dice-3 | 3.1e-07 | 1e-06 | 11 bots, both timings, 1,024 steps |
| safe resolving | goofspiel-4 | -2.8e-07 | 1e-06 | 11 bots, both timings, 65,536 steps (+4.0e-05 after 1,024) |
| safe max-margin | leduc-3 | -5.2e-05 | 1e-06 | 11 bots, both timings, 4,096 steps (+1.7e-04 after 1,024) |
| safe max-margin | liars_dice-3 | 2.5e-07 | 1e-06 | 11 bots, both timings, 1,024 steps |
| safe max-margin | goofspiel-4 | -7.9e-05 | 1e-06 | 11 bots, both timings, 1,024 steps |
