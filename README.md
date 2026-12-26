# overthink

In poker-like games, how much extra training is thinking before each move worth? When does
thinking backfire? How do both change as the game grows?

We use games small enough to score exactly, by the loss per hand to a perfect opponent.

**Status:** Stages 1 to 6 of 7 are done. A rule fitted on small poker decks predicted a bigger
deck, and the prediction was on GitHub before anyone ran that deck. Next come the paper and a
demo page.

## The nine answers

The pass marks were fixed before the runs. For most questions, a "yes" needs **every** scored game
to agree, with its whole 95% interval. Questions 6 and 9 are different: every prediction has to be
close to the middle value of the truth. In brackets: how many games say yes on their own (for
questions 2 and 4: how many of the two game families, for 6 and 9: how many of the predicted numbers
were right).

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

† This yes needed some luck, see [below](#was-the-prediction-right).

- **The games disagree, so most answers are "no".** In Leduc poker, simple thinking once per hand
  is worth 1.84 (1.74 to 1.95) times the training for a weak bot with 4 ranks and 1.48 (1.42 to
  1.54) times with 20. It makes strong bots worse. In Liar's Dice it is worth less, and strong
  bots then lose up to 102 (87.2 to 119) times as much. In Goofspiel it helps strong bots with 4
  cards and hurts them with 5.
- **Planning again before every move is only a good idea with safe thinking.** With simple
  thinking, strong bots then lose up to 336 (310 to 364) times as much. With the resolving gadget it
  costs almost nothing extra: at most 1.04 times the loss for weak bots, and 1.03 times for strong
  ones that think for 4,096 steps. With 1,024 steps, strong bots in Goofspiel with 5 cards still pay
  1.14 (1.09 to 1.19) times ([results/side_questions.md](results/side_questions.md)).
- **Safe thinking is only safe with enough steps.** In Goofspiel with 5 cards, 1,024 steps of
  resolving, once per hand, made strong bots lose 1.96 (1.86 to 2.07) times as much. With 4,096
  steps it was still 1.26 (1.22 to 1.29) times. We let three bots think for 65,536 steps, and almost
  nothing of the harm was left ([results/locked_checks.md](results/locked_checks.md)). The better
  the bot, the more steps a safe plan needs.
- **Max-margin and resolving with a prior are the most reliable kinds.** They made weak bots better
  in all 15 games, and strong ones too once these had 4,096 steps.
- **Thinking is expensive.** After full training passes it pays only if the bot plays few hands.
  The one-step update is the exception: it gains little, but it is so cheap that it pays for a
  long time.
- **Safe thinking is worth more when training is slow.** Thinking once with the resolving gadget
  is worth 1.09 to 2.06 times the training after sampled passes and 1.60 to 3.68 times with small
  neural networks. After full passes it is 1.02 to 1.24 times in the same games
  ([results/training_kinds.md](results/training_kinds.md)). In Liar's Dice with 5 sides and
  Goofspiel with 5 cards, the networks never got good enough to compare.

## Was the prediction right?

**Yes, for poker.** We fitted a rule on Leduc with 3 to 16 ranks, pushed what it says about 20
ranks ([PREDICTION.md](PREDICTION.md)), and only then ran that deck. All eight numbers count as
right:

| Number | Thinking | Predicted | The truth | Off by a factor of | Right? |
|---|---|---|---|---|---|
| Passes after which simple thinking stops helping | once | 124 | 117 (88.0 to 155) | 1.06 (too high) | **yes** |
| Passes after which simple thinking stops helping | every move | 4.97 | 5.07 (4.85 to 5.29) | 1.02 (too low) | **yes** |
| Worth of simple thinking for a weak bot | once | 1.44 | 1.48 (1.42 to 1.54) | 1.03 (too low) | **yes** |
| Worth of simple thinking for a weak bot | every move | 0.928 | 0.893 (0.865 to 0.921) | 1.04 (too high) | **yes** |
| Break-even hands for a weak bot, simple thinking | once | 20.0 | 23.6 (21.4 to 26.0) | 1.18 (too low) | **yes** |
| Break-even hands for a weak bot, simple thinking | every move | 29.3 | 30.0 (26.0 to 34.7) | 1.03 (too low) | **yes** |
| Worth of resolving for a weak bot | once | 1.20 | 1.16 (1.14 to 1.17) | 1.04 (too high) | **yes** |
| Worth of resolving for a weak bot | every move | 1.19 | 1.19 (1.17 to 1.21) | 1.00 | **yes** |

- **The yes for thinking once needed some luck.** Its stopping point is hard to measure. If the
  random starts are drawn again, question 6 is still a yes in 70.1% of the draws, against 99.9%
  for thinking every move. If the whole 95% interval had to be close, and not just its middle, the
  answer for thinking once would be a no.
- **16 ranks stays the odd one out.** There, thinking once stops helping after 61.1 passes, far
  below the curve. With 20 ranks it is back on the curve. Against bots with 96 passes of training, a
  perfect opponent's bluffs work best with 16 ranks ([results/bluffs.md](results/bluffs.md)), and we
  do not know why.
- **For the other two games we only guessed, and many guesses were wrong.** They have too few
  sizes to fit a rule. Within a factor of 1.25 were 5 of 8 guesses for Liar's Dice with 6 sides,
  and 3 of 8 for Goofspiel with 5 cards, where we had simply copied the numbers for 4 cards. The
  worst one: with simple thinking before every move, we guessed that thinking helps for 146 passes
  of training. It stopped after 17.5 (16.5 to 18.7).

Every number, and the other questions repeated on the three locked games, are in
[results/locked_games.md](results/locked_games.md).

## What each kind of thinking does

From the lowest to the highest of all 15 games, with 1,024 steps per plan. Worth 1.5 means "as good
as 1.5 times the training", so anything above 1 makes the bot better. Break-even hands: play fewer
hands than this and thinking is the cheaper way to get there, play more and training is. The last
column gives strong bots 4,096 steps, and counts the games where thinking then clearly helps. If the
bot could remember every plan, training would be cheaper in every game, both with simple thinking
and with resolving ([results/side_questions.md](results/side_questions.md)).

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

## Where to look

| File | What it is |
|---|---|
| [EXPLAIN.md](EXPLAIN.md) | The project in simple English, with five hard interview questions |
| [BRIEF.md](BRIEF.md) | The author's brief, word for word: stages, stops and rules |
| [PLAN.md](PLAN.md) | The exact tests and pass marks, written before the full runs |
| [PREDICTION.md](PREDICTION.md) | What the rule said about the locked games, and where it might fail |
| [DECISIONS.md](DECISIONS.md) | Choices and the author's answers |
| [RELATED.md](RELATED.md) | What others did and what is new here |
| [LOG.md](LOG.md) | Everything tried, including what failed |

Results, all written by scripts:

| File | What it answers |
|---|---|
| [results/answers.md](results/answers.md) | Every question, with the numbers behind it |
| [results/locked_games.md](results/locked_games.md) | Was the prediction right? |
| [results/thinking_kinds.md](results/thinking_kinds.md) | Five kinds of thinking in all fifteen games |
| [results/training_kinds.md](results/training_kinds.md) | Do the answers hold for sampled training and neural networks? |
| [results/side_questions.md](results/side_questions.md) | What safety costs, how many steps it needs, and bots that remember |
| [results/why_fade.md](results/why_fade.md) | Why the harm shrinks in bigger decks |
| [results/bluffs.md](results/bluffs.md) | Why 16 ranks breaks that pattern |
| [results/solver_checks.md](results/solver_checks.md) | The solver against OpenSpiel, linear programming and other code |
| [results/locked_checks.md](results/locked_checks.md) | The same for the locked games, once they were open |
| [results/game_sizes.md](results/game_sizes.md) | How big each game is |
| [results/recipes.md](results/recipes.md) | How the settings of the training methods were chosen |
| [results/rounding.md](results/rounding.md) | How far rounding errors can grow |
| [results/locked_time.md](results/locked_time.md) | How long the locked games should take, estimated beforehand |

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

The locked games (2 to 3 hours on 4 free cores). This refuses to run unless the approved
prediction is in place:

```bash
./run python scripts/sweep.py locked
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

The author chose the question, set the rules and the stops, decides at every stop, opened the
locked games, and writes the paper's introduction.

One AI checking another can miss the same mistake twice. So the code is also checked against
OpenSpiel and linear programming, which Claude did not write, and the pass marks were set
before the full experiments.
