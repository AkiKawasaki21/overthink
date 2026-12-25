# overthink

In poker-like games, how much extra training is thinking before each move worth? When does
thinking backfire? How do both change as the game grows?

We use games small enough to score exactly, by the loss per hand to a perfect opponent.

**Status:** Stages 1 to 5 of 7 are done, and the rule has made its prediction for the bigger
games ([PREDICTION.md](PREDICTION.md)). Those games are still locked: nobody has trained or
thought on them. They open only when the author says so.

## Results so far

These are the open games. The pass marks were fixed before the runs, and a "yes" needs **every**
scored game to agree, with its whole 95% interval. In brackets: how many games say yes on their
own (for questions 2 and 4: how many of the two game families).

| # | Question | Thinking once | Thinking every move |
|---|---|---|---|
| 1 | Is thinking worth extra training for weak bots? | **no** (4 of 8) | **no** (0 of 8) |
| 2 | Does that worth shrink as the game grows? | **no** (1 of 2) | **no** (1 of 2) |
| 3 | Does simple thinking backfire for strong bots? | **no** (6 of 8) | **no** (6 of 8) |
| 4 | Does the backfire point move as the game grows? | **not reached** (1 of 2) | **no** (0 of 2) |
| 5 | Do the safer kinds fix it? | **no** (7 of 8) | **no** (7 of 8) |
| 7 | Is safe thinking worth extra training? | **no** (6 of 8) | **no** (7 of 8) |
| 8 | Is planning again harmless once it is safe? |  | **yes** (8 of 8) |

- **The games disagree, so most answers are "no".** In Leduc poker, simple thinking once per hand
  is worth 1.84 (1.74 to 1.95) times the training for a weak bot with 4 ranks and 1.48 (1.39 to
  1.57) times with 16, and it hurts strong bots. In Liar's Dice it is worth less, and with 4 or 5
  sides it hurts strong bots far more. In Goofspiel, thinking once even helps them.
- **Planning again before every move is only a good idea with safe thinking.** With simple
  thinking, strong bots then lose up to 266 (254 to 279) times as much. With the resolving gadget
  it does no harm in any game.
- **Safe thinking helps weak and strong bots.** It fails question 7 narrowly, in Goofspiel and in
  Liar's Dice with 5 sides, where the interval reaches below the pass mark of 1.10.
- **Thinking is expensive.** After full training passes it pays only if the bot plays few hands.
  The one-step update is the exception: it gains little, but it is so cheap that it pays for a
  long time.
- **Safe thinking is worth more when training is slow.** Thinking once with the resolving gadget
  is worth 1.34 to 2.06 times the training after sampled passes and 1.60 to 3.68 times with small
  neural networks, against 1.10 to 1.24 after full passes.

This is what each kind of thinking does, from the lowest to the highest of the 8 scored games.
Worth 1.5 means "as good as 1.5 times the training". Break-even hands: play fewer hands than this
and thinking is the cheaper choice, play more and training is. If the bot could remember every
plan, training would win in every game, both with simple thinking and with resolving
([results/side_questions.md](results/side_questions.md)).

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

## Where to look

| File | What it is |
|---|---|
| [EXPLAIN.md](EXPLAIN.md) | The project in simple English, with five hard interview questions |
| [BRIEF.md](BRIEF.md) | The author's brief, word for word: stages, stops and rules |
| [PLAN.md](PLAN.md) | The exact tests and pass marks, written before the full runs |
| [PREDICTION.md](PREDICTION.md) | What the rule says about the locked games, and where it may fail |
| [DECISIONS.md](DECISIONS.md) | Choices that need the author's answer |
| [RELATED.md](RELATED.md) | What others did and what is new here |
| [LOG.md](LOG.md) | Everything tried, including what failed |

Results, all written by scripts:

| File | What it answers |
|---|---|
| [results/answers.md](results/answers.md) | Every question, with the numbers behind it |
| [results/thinking_kinds.md](results/thinking_kinds.md) | Five kinds of thinking in twelve games |
| [results/training_kinds.md](results/training_kinds.md) | Do the answers hold for sampled training and neural networks? |
| [results/side_questions.md](results/side_questions.md) | What safety costs, how many steps it needs, and bots that remember |
| [results/why_fade.md](results/why_fade.md) | Why the harm shrinks in bigger decks |
| [results/bluffs.md](results/bluffs.md) | Why 16 ranks breaks that pattern |
| [results/solver_checks.md](results/solver_checks.md) | The solver against OpenSpiel, linear programming and other code |
| [results/game_sizes.md](results/game_sizes.md) | How big each game is |
| [results/recipes.md](results/recipes.md) | How the settings of the training methods were chosen |
| [results/rounding.md](results/rounding.md) | How far rounding errors can grow |
| [results/locked_time.md](results/locked_time.md) | How long the locked games should take |

From stage 1, on four decks only: [the first test, reproduced](results/quick_test.md),
[units](results/unit_options.md), and three pilots:
[once or every move](results/pilot.md), [why planning again goes wrong](results/pilot_why.md),
[safe thinking](results/pilot_safe.md).

## Run it

You need a Mac with Apple Silicon and [uv](https://docs.astral.sh/uv/). Python, packages and
caches all stay inside this folder.

```bash
./run uv python install 3.12 && ./run uv sync
```

All checks and tests (about a minute):

```bash
./check
```

Every experiment on the open games (about an hour on 4 free cores). It carries on where it was if
you stop it:

```bash
./run python scripts/sweep.py open
```

The answers, from the results files:

```bash
./run python scripts/answers.py
```

## How AI was used

Nearly everything here was made with Claude, an AI model.

- **Code, experiments and drafts:** written and run by Claude Code, working from the author's
  brief ([BRIEF.md](BRIEF.md)).
- **The quick-test numbers in that brief:** these also came from Claude.
- **The reviews between stops:** these are Claude too. Some are helpers started by the coding
  agent. One is a second Claude, which the author runs in a separate chat with its own solver.

The author chose the question, set the rules and the stops, decides at every stop, and writes
the paper's introduction.

One AI checking another can miss the same mistake twice. So the code is also checked against
OpenSpiel and linear programming, which Claude did not write, and the pass marks were set
before the full experiments.
