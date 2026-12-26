# Second solver

Another instance of Claude (an AI model by Anthropic) wrote this in a separate conversation with the
author, to check the overthink project from outside. It was written from the plan's words and shares
no code with the project's own solver. It knows Leduc poker with 3 to 20 card ranks, simple thinking
and the resolving gadget, once per hand and before every move.

**What it is not.** It is not an independent human check: the same AI model wrote both solvers, so
both could share a blind spot.

## What it found

Other random starts than the project's. 95% intervals in brackets. A weak bot loses 25% of what
random play loses. Thinking takes 1,024 steps. Made by `report.py` from the runs in `saved/`.

| Leduc | What | Starts | Second solver |
|---|---|---|---|
| 15 ranks | simple thinking once stops helping after this many passes | 40 | 52.4 (48.5 to 56.7) |
| 18 ranks | simple thinking once stops helping after this many passes | 40 | 78.9 (70.6 to 88.3) |
| 20 ranks | simple thinking once stops helping after this many passes | 105 | 102 (88.9 to 117) |
| 20 ranks | worth for a weak bot: simple, every move | 16 | 0.897 (0.862 to 0.934) |
| 20 ranks | worth for a weak bot: resolving, once | 16 | 1.16 (1.14 to 1.18) |
| 20 ranks | worth for a weak bot: resolving, every move | 16 | 1.18 (1.16 to 1.2) |
| 6 ranks | loss of a weak bot, with ÷ without thinking: plans before every move | 20 | 1.17 (1.1 to 1.24), from the usual start 1.36 |
| 6 ranks | loss of a weak bot, with ÷ without thinking: the same, but keeps its trained answer at the last fold or call | 20 | 0.664 (0.64 to 0.689), from the usual start 0.684 |
| 10 ranks | loss of a weak bot, with ÷ without thinking: plans before every move | 20 | 1.07 (1.03 to 1.12), from the usual start 1.3 |
| 10 ranks | loss of a weak bot, with ÷ without thinking: the same, but keeps its trained answer at the last fold or call | 20 | 0.64 (0.617 to 0.664), from the usual start 0.616 |
| 14 ranks | loss of a weak bot, with ÷ without thinking: plans before every move | 16 | 1.16 (1.12 to 1.19), from the usual start 1.19 |
| 14 ranks | loss of a weak bot, with ÷ without thinking: the same, but keeps its trained answer at the last fold or call | 16 | 0.647 (0.611 to 0.684), from the usual start 0.609 |
| 15 ranks | loss of a weak bot, with ÷ without thinking: plans before every move | 12 | 1.13 (1.07 to 1.19), from the usual start 1.25 |
| 15 ranks | loss of a weak bot, with ÷ without thinking: the same, but keeps its trained answer at the last fold or call | 12 | 0.674 (0.638 to 0.712), from the usual start 0.641 |
| 18 ranks | loss of a weak bot, with ÷ without thinking: plans before every move | 12 | 1.14 (1.08 to 1.2), from the usual start 1.3 |
| 18 ranks | loss of a weak bot, with ÷ without thinking: the same, but keeps its trained answer at the last fold or call | 12 | 0.671 (0.637 to 0.707), from the usual start 0.641 |
| 6 ranks | the usual start is this many times as exploitable as a random first pass, every hand its own random mix (8 to 1,024 passes) | 20 | 1.52 to 1.87, on average 1.68 |
| 6 ranks | the usual start is this many times as exploitable as a random first pass, one random mix for all hands of a spot (8 to 1,024 passes) | 20 | 1.19 to 1.45, on average 1.30 |
| 6 ranks | the usual start is this many times as exploitable as a random first pass, every hand its own random move (8 to 1,024 passes) | 20 | 0.96 to 1.34, on average 1.15 |
| 10 ranks | the usual start is this many times as exploitable as a random first pass, every hand its own random mix (8 to 1,024 passes) | 20 | 1.38 to 1.74, on average 1.57 |
| 10 ranks | the usual start is this many times as exploitable as a random first pass, one random mix for all hands of a spot (8 to 1,024 passes) | 20 | 1.03 to 1.31, on average 1.16 |
| 10 ranks | the usual start is this many times as exploitable as a random first pass, every hand its own random move (8 to 1,024 passes) | 20 | 1.23 to 1.53, on average 1.39 |
| 14 ranks | the usual start is this many times as exploitable as a random first pass, every hand its own random mix (8 to 1,024 passes) | 20 | 1.47 to 2.18, on average 1.79 |
| 14 ranks | the usual start is this many times as exploitable as a random first pass, one random mix for all hands of a spot (8 to 1,024 passes) | 20 | 1.04 to 1.45, on average 1.23 |
| 14 ranks | the usual start is this many times as exploitable as a random first pass, every hand its own random move (8 to 1,024 passes) | 20 | 1.33 to 1.84, on average 1.56 |

## Run it

```bash
cc -O2 -ffp-contract=off -DR=6 -o second6 second_solver.c -lm
./second6 repair 1 20 1024
python report.py
```

The top of `second_solver.c` explains the four commands. `report.py` needs numpy, pandas and scipy.

**Rounding.** When a plan is long, many answers are almost equally good, and rounding can decide
between them. So a single start can differ a little from computer to computer. Averages hardly
move: with 6 ranks, two builds of this file gave 1.172 and 1.168 for planning before every move, and
0.665 both times with the trained answer at the last fold or call. The saved runs come from a build
with `gcc -O3 -march=native` on x86-64 Linux. The files `starts_*.csv` come from the careful build
above.
