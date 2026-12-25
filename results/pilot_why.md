# Why re-thinking every move goes wrong

Made by `scripts/pilot_why.py`. Leduc, simple thinking, bots with 256 passes of training, 512 steps per solve, average of 3 random starts. Too few starts for an interval: this only looks for the cause.

**Loss with thinking divided by loss without it**, when the bot thinks once and then re-thinks only...

| Re-thought | 3 ranks | 5 ranks | 8 ranks | 13 ranks |
|---|---|---|---|---|
| nothing | 13 | 6 | 2 | 1 |
| the first reply | 59 | 37 | 39 | 87 |
| the reply to a check-raise | 21 | 47 | 35 | 45 |
| the last decision (fold or call) | 79 | 107 | 127 | 312 |
| every decision | 105 | 187 | 221 | 476 |

**How much of its last fold-or-call play is a real mix**, not always the same choice

| Bot | 3 ranks | 5 ranks | 8 ranks | 13 ranks |
|---|---|---|---|---|
| trained | 21% | 21% | 27% | 33% |
| once | 20% | 24% | 29% | 38% |
| every move | 0% | 0% | 0% | 0% |

At the last decision there is nothing left to plan. A fresh solve only asks which choice is better against the hands it expects, and then always makes that choice. Good play there is often a mix, and a perfect opponent punishes a bot that never mixes.
