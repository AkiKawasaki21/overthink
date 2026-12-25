# Why planning again goes wrong with simple thinking

Made by `scripts/pilot_why.py`. Leduc, simple thinking, bots with 256 passes of training, 512 steps per plan, 10 random starts, 95% intervals.

**Loss with thinking divided by loss without it**, when the bot thinks once and then plans again only at some decisions:

| Plans again at | 3 ranks | 5 ranks | 8 ranks | 13 ranks |
|---|---|---|---|---|
| nothing (thinks once) | 13 (7 to 23) | 5.1 (3.7 to 7.0) | 2.7 (2.0 to 3.7) | 1.3 (1.1 to 1.6) |
| the first reply | 88 (71 to 110) | 95 (77 to 117) | 59 (47 to 73) | 59 (46 to 76) |
| the reply to a check-raise | 20 (13 to 31) | 43 (37 to 51) | 40 (35 to 47) | 44 (37 to 52) |
| the last decision (fold or call) | 96 (67 to 137) | 116 (87 to 154) | 149 (137 to 163) | 229 (193 to 272) |
| all but the last decision | 95 (77 to 117) | 134 (114 to 158) | 97 (81 to 116) | 103 (84 to 125) |
| every decision | 172 (141 to 209) | 217 (181 to 260) | 234 (211 to 259) | 323 (263 to 397) |

No single decision is to blame. Planning again at any of them does great harm, even when the last fold-or-call decision keeps its old plan.

Once the opponent has acted, many plans tie for best against the hands the bot expects. Only some of them hold up against a perfect opponent. The opponent's move is already in the past, so a fresh simple plan cannot see the difference and picks any of them.

**The last decision shows it most plainly.** How much of the fold-or-call play is a real mix, not always the same choice:

| Bot | 3 ranks | 5 ranks | 8 ranks | 13 ranks |
|---|---|---|---|---|
| trained | 51% | 26% | 29% | 35% |
| thinks once | 48% | 23% | 29% | 32% |
| plans before every move | 0% | 0% | 0% | 0% |

Folding and calling often tie there, and good play mixes them. A fresh plan just picks one side.
