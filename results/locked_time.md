# How long should the locked games take?

Made by `scripts/locked_time.py`, which counts the work of the locked games but does not run them. Speeds were measured on the biggest open size of each game, with all 4 cores busy.

| Runs | Training, core hours | Thinking, core hours | Together |
|---|---|---|---|
| Leduc, 20 ranks, full | 0.00163 | 0.974 | 0.976 |
| Liar's Dice, 6 sides, full | 0.00210 | 2.97 | 2.97 |
| Goofspiel, 5 cards, full | 0.00148 | 1.01 | 1.01 |
| Leduc, 20 ranks, sampled | 0.713 | 0.469 | 1.18 |
| Goofspiel, 5 cards, sampled | 0.0287 | 0.484 | 0.512 |
| Leduc, 20 ranks, network | 0.112 | 0.117 | 0.229 |
| Goofspiel, 5 cards, network | 0.0454 | 0.121 | 0.166 |

**Between 1.8 and 3.1 hours on 4 cores.** The first number is for a cool Mac with nothing else to do. The full-training runs on the open games took 125 core minutes, and this method says 71, because the Mac was warm and busy with other work. The second number supposes the same again.
