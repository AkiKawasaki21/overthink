# overthink

In small poker games, a bot with little training loses less to a perfect opponent if it thinks a
little before each move (16 steps), and more if it thinks a lot (1,024 steps). One decision turns
that around: if the bot keeps its trained answer at its last fold or call, long thinking helps too.

![Line chart for 14 deck sizes. With 16 steps of thinking before each move, a weak poker bot loses 18% to 33% fewer chips than without thinking. With 1,024 steps it loses 2% to 24% more. If it keeps its trained answer at the last fold or call, 1,024 steps make it lose 23% to 37% fewer.](results/finding.svg)

- **Try it:** the demo page, [site/index.html](site/index.html). Two sliders, training and thinking,
  show which bot wins. Download the file and open it in a browser. It needs no internet.
- **Read it:** the paper, [paper/paper.pdf](paper/paper.pdf), eight pages for researchers.
- **In simple English:** [EXPLAIN.md](EXPLAIN.md), with the five hardest questions about this work.

**Status:** the research is finished. The paper still needs its introduction, which the author
writes.

## The question

In poker-like games, how much extra training is thinking before each move worth? When does thinking
backfire? How do both change as the game grows?

We use games small enough to score exactly, by the loss per hand to a perfect opponent. That is the
hardest test, and it does not say how a bot does against ordinary players. Most results are about
Leduc poker: two betting rounds, one card for each player and one on the table. We vary the number
of card ranks from 3 to 20.

*Training* is what a bot does before the game, here with CFR+. One pass goes through the whole game
once. *Thinking* means that the bot works out a new plan for the rest of the hand during the game.
One step goes through that rest once. Researchers call this subgame solving. The picture shows
*simple* thinking: the bot plans as if both players had followed its trained plan so far ("unsafe"
solving). *Safe* thinking also has to make sure that the opponent cannot win more against the new
plan than against the old one. The best-known way to do that is the resolving gadget.

## What we found in poker

A weak bot here loses 25% of what random play loses. It takes little to get there: 6 to 9 passes of
training in poker, and 5 to 13 in all our games ([results/price.md](results/price.md)).

- **The right amount of simple thinking helps a weak bot, too much hurts it.** The bot thinks before
  every move. In our 14 decks, 16 steps are worth 1.16 to 1.32 times the training. 1,024 steps are
  worth 0.856 to 0.983 times, so the bot would do better without thinking. In 11 decks the whole 95%
  interval says so. With only 1 or 2 steps the new plan is too rough, and that hurts as well.
- **One decision turns the harm into help: the last fold or call.** If a weak bot keeps its trained
  answer there and thinks everywhere else, 1,024 steps help it in all 14 decks
  ([results/last_call.md](results/last_call.md)). What hurts there is thinking *again*: with the
  answer from the first plan of the round, the harm is gone too. Thinking only once is better still.
  Its loss is 0.324 to 0.600 times the loss without thinking
  ([results/last_call_control.md](results/last_call_control.md)).
- **That repair is for weak bots only.** For bots that lose 10% of what random play loses, it works
  in 3 of 14 decks ([results/last_call_strengths.md](results/last_call_strengths.md)). Strong bots,
  which lose 0.1% of what random play loses, then lose 189 to 336 times as much with long thinking,
  and still 85.5 to 203 times with the repair.
- **Safe thinking has to keep up with training.** The resolving gadget stops helping after 0.994
  passes of training for each step on average if training starts the usual way, and after 0.789 from
  our random starts ([results/other_training.md](results/other_training.md)). So a plan with as many
  steps as the bot had passes gains nothing. Twice as many steps helped every time, and four times
  as many give nearly all there is to gain ([results/usual_start.md](results/usual_start.md)). A
  simple formula describes this well in poker ([results/speeds.md](results/speeds.md)).

Four limits belong to these patterns:

- **They need full training passes.** After sampled passes, 1,024 steps still help weak bots in 4 of
  5 decks, and with small neural networks the resolving gadget never stopped helping
  ([results/other_training.md](results/other_training.md)).
- **They need poker.** Liar's Dice and Goofspiel mostly do not follow
  ([results/patterns.md](results/patterns.md)).
- **The first one needs weak bots.** Much weaker ones gain with 16 and with 1,024 steps, much
  stronger ones lose with both ([results/strengths.md](results/strengths.md)).
- **Our random starts are not quite normal.** We begin the training in 20 random ways, to see how
  much the results vary. In Leduc with 4 or more ranks this trains better bots than the usual start.
  One reason: from the usual start, all hands begin with the same plan, every move equally likely.
  If we let all hands at a decision share one random first plan, 40% to 71% of the advantage is
  gone. A second test of this idea failed, so the rest is still open
  ([results/in_step.md](results/in_step.md)). From the usual start long thinking hurts in 13 of 14
  decks, and the repair works in all of them. But fewer decks keep to one rate of passes per step,
  and simple thinking once per hand hurts weak bots in two sizes of Liar's Dice
  ([results/usual_start.md](results/usual_start.md)).

## Were these patterns luck?

We saw them after the runs. So we wrote them down as guesses ([GUESSES.md](GUESSES.md),
[GUESS_D.md](GUESS_D.md)), pushed them to GitHub, and only then ran five new decks with 14, 15, 17,
18 and 19 ranks. A guess holds if at least 90% of its parts are right.

| Guess | In short | Parts right | Right with the whole 95% interval | Holds? |
|---|---|---|---|---|
| (a) | The curves in PREDICTION.md also hold here | 36 of 40 | 35 of 40 | **yes** |
| (b) | Resolving stops helping after about 0.8 passes of training per step | 69 of 70 | 67 of 70 | **yes** |
| (c) | With simple thinking before every move, a few steps are best, many are worse than none | 5 of 5 | 5 of 5 | **yes** |

- **One curve of guess (a) fails.** All its misses are the same number: after how much training
  simple thinking *once* stops helping. With 15, 17, 18 and 19 ranks the curve says 115 to 123
  passes, and we measured 54.3 to 90.6. The guess as a whole still counts as right, because the
  other seven curves fit. But copying the nearest smaller deck does better: 38 of 40.
- **The fourth guess, (d), was an extra one from the coding agent:** the harm of (c) sits in the
  last fold or call. It was right in 5 of 5 decks ([results/last_call.md](results/last_call.md)).
- **What this shows:** the patterns are not noise. **What it does not show:** that they reach other
  games, or bigger ones. The new decks lie between decks that we knew, so this was an easy test: for
  (b), copying the nearest smaller deck gets 70 of 70 right.

## The nine answers

The pass marks were fixed before the full runs, after small pilots. For most questions, a "yes"
needs **every** scored game to agree, with its whole 95% interval. Questions 6 and 9 are different:
every prediction has to be close to the middle value of the truth. In brackets: how many games say
yes on their own (for questions 2 and 4: how many of the two game families, for 6 and 9: how many of
the predicted numbers were right).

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

† **Close to a coin toss.** This yes leans on one number, and 20 random starts cannot pin it down.
With 200 new starts, thinking once stops helping after 109 (94.7 to 126) passes with 20 ranks. The
rule needs at least 107. Draw the 200 starts again, and it says yes in 61.4% of the draws. The
answer stays as the plan scored it ([results/more_starts.md](results/more_starts.md)).

- **The games disagree, so most answers are "no".** In Leduc poker, simple thinking once per hand is
  worth 1.84 (1.74 to 1.95) times the training for a weak bot with 4 ranks and 1.48 (1.42 to 1.54)
  times with 20. It makes strong bots worse. In Liar's Dice it is worth less, and strong bots then
  lose up to 102 (87.2 to 119) times as much. In Goofspiel it helps strong bots with 4 cards and
  hurts them with 5.
- **Strong bots should plan again before every move only with safe thinking.** With simple thinking
  they then lose up to 336 (310 to 364) times as much. With the resolving gadget it costs almost
  nothing extra: at most 1.04 times the loss for weak bots, and 1.03 times for strong ones that
  think for 4,096 steps. With 1,024 steps, strong bots in Goofspiel with 5 cards still pay 1.14
  (1.09 to 1.19) times ([results/side_questions.md](results/side_questions.md)).
- **Safe thinking is only safe with enough steps.** In Goofspiel with 5 cards, 1,024 steps of
  resolving, once per hand, made strong bots lose 1.96 (1.86 to 2.07) times as much. With 4,096
  steps it was still 1.26 (1.22 to 1.29) times. We let three bots think for 65,536 steps, and almost
  nothing of the harm was left ([results/locked_checks.md](results/locked_checks.md)).
- **Max-margin and resolving with a prior are the most reliable kinds.** They made weak bots better
  in all 15 games of the plan, and strong ones too once these had 4,096 steps.
- **Thinking is expensive.** For a weak bot, 1,024 steps do not pay for even one hand: more full
  passes of training would have been cheaper. For a strong bot they pay for 6.25 hands at most. With
  the best number of steps, mostly 8 to 64, thinking pays for 30.0 hands of a weak bot at most
  ([results/price.md](results/price.md)). The one-step update is the exception: it gains little, but
  it is so cheap that it pays for a long time.
- **Safe thinking is worth more when training is slow.** Thinking once with the resolving gadget is
  worth 1.09 to 2.06 times the training after sampled passes and 1.60 to 3.68 times with small
  neural networks. After full passes it is 1.02 to 1.24 times in the same games
  ([results/training_kinds.md](results/training_kinds.md)). In Liar's Dice with 5 sides and
  Goofspiel with 5 cards, the networks never got good enough to compare. With networks, question 8
  would be a "no": in the smallest deck, planning again costs 1.08 (1.02 to 1.14) times the loss,
  and that interval goes past the mark of 1.10.

## Was the prediction right?

**Yes, for poker, but most of it was easy.** We fitted a rule on Leduc with 3 to 16 ranks, pushed
what it says about 20 ranks ([PREDICTION.md](PREDICTION.md)), and only then ran that deck. All eight
numbers count as right. Worth is for 1,024 steps, break-even hands are for the best number of steps,
here 8:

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

- **Simply copying 16 ranks gets 6 of the 8 numbers right as well.** So most of them are easy to
  guess from a neighbouring deck.
- **The first number is shaky.** With 200 new random starts it is 109 (94.7 to 126), not 117. The
  second solver, with 105 other starts, finds 102 (88.9 to 117), and then the answer to question 6
  for thinking once would be a no. The interval of the first 20 starts is also too narrow: such
  intervals hold the value from all 200 in only 68% of the draws.
- **The curve for that number does not hold in between.** It fits 20 ranks, but not 16 ranks, and
  not most of the new decks above. One line of play seems to be behind it: a raise, a re-raise and a
  call in round one, then a raise in round two. There the thinking bot folds too often, and a
  perfect opponent bluffs. With the old plan in that one line, thinking helps again in 4 of the 5
  decks that stop early ([results/why_early.md](results/why_early.md)). From the usual start the
  four new ones stop later, after 89.3 to 194 passes, but that is one run for each deck.
- **For the other two games we only guessed, and many guesses were wrong.** They have too few sizes
  to fit a rule. Within a factor of 1.25 were 5 of 8 guesses for Liar's Dice with 6 sides, and 3 of
  8 for Goofspiel with 5 cards, where we had simply copied the numbers for 4 cards. The worst one:
  with simple thinking before every move, we guessed that thinking helps for 146 passes of training.
  It stopped after 17.5 (16.5 to 18.7).

Every number, and the other questions repeated on the three locked games, are in
[results/locked_games.md](results/locked_games.md).

## Does a second solver agree?

On nearly all that it measured. The copy of Claude that reviewed the work at each stop (see [How AI
was used](#how-ai-was-used)) wrote its own solver, which shares no code with ours:
[second_solver](second_solver). All its saved runs think for 1,024 steps in Leduc, so they do not
check the gain from 16 steps, or the rate of passes per step. With other random starts it agrees
with us on

- five of the eight numbers for 20 ranks. It measured six, and the last one is the shaky number
  above.
- the repair at the last fold or call, with 6, 10, 14, 15 and 18 ranks.
- the curve that fails, with 15 and 18 ranks.
- the usual start being worse than random ones, with 6, 10 and 14 ranks.

The comparison is in [results/second_solver.md](results/second_solver.md). Both solvers come from
the same AI model, so they could share a mistake. That is why ours is also checked against OpenSpiel
and linear programming ([results/solver_checks.md](results/solver_checks.md)).

## What each kind of thinking does

From the lowest to the highest of the 15 games of the plan. Worth and loss are for 1,024 steps per
plan. Worth 1.5 means "as good as 1.5 times the training", so anything above 1 makes the bot better.
Break-even hands are for the best number of steps, which is much smaller: play fewer hands than this
and thinking is the cheaper way to get there, play more and training is. The last column gives
strong bots 4,096 steps, and counts the games where thinking then clearly helps. If the bot could
remember every plan, training would be cheaper in every game, both with simple thinking and with
resolving ([results/side_questions.md](results/side_questions.md)).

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
| [paper/paper.pdf](paper/paper.pdf) | The paper. Its text is in [paper/paper.typ](paper/paper.typ), and [paper/REFERENCES.md](paper/REFERENCES.md) says how each cited work was checked |
| [site](site) | The demo page and the paper side by side, ready for any website |
| [page](page) | The parts that the demo page is built from |
| [EXPLAIN.md](EXPLAIN.md) | The project in simple English, with the five hardest questions |
| [RELEASE.md](RELEASE.md) | How to publish this, and what it shows about the author |
| [BRIEF.md](BRIEF.md) | The brief that the work began with, word for word: stages, stops and rules |
| [PLAN.md](PLAN.md) | The exact tests and pass marks, written before the full runs |
| [PREDICTION.md](PREDICTION.md) | What the rule said about the locked games, and where it might fail |
| [GUESSES.md](GUESSES.md), [GUESS_D.md](GUESS_D.md) | The guesses about the five new decks, written before their runs |
| [DECISIONS.md](DECISIONS.md) | Choices and the author's answers |
| [RELATED.md](RELATED.md) | What others did and what is new here |
| [LOG.md](LOG.md) | Everything tried, including what failed |
| [second_solver](second_solver) | The second solver with its saved runs, unchanged |

Results, all written by scripts:

| File | What it answers |
|---|---|
| [results/answers.md](results/answers.md) | Every question, with the numbers behind it |
| [results/locked_games.md](results/locked_games.md) | Was the prediction right? |
| [results/more_starts.md](results/more_starts.md) | One shaky number, measured again with 200 new random starts |
| [results/new_decks.md](results/new_decks.md) | Which guesses about the five new decks were right? |
| [results/patterns.md](results/patterns.md) | The two patterns in all games of the plan |
| [results/last_call.md](results/last_call.md) | Which decision makes long thinking harmful? |
| [results/last_call_control.md](results/last_call_control.md) | Is it that decision, or thinking again there? And for strong bots? |
| [results/last_call_strengths.md](results/last_call_strengths.md) | For which bots does that decision turn harm into help? |
| [results/strengths.md](results/strengths.md) | For which bots do a few steps help and many hurt? |
| [results/one_hand.md](results/one_hand.md) | One real hand, before and after thinking |
| [results/two_sliders.md](results/two_sliders.md) | Who wins at every setting of the demo page |
| [results/thinking_kinds.md](results/thinking_kinds.md) | Five kinds of thinking in all fifteen games |
| [results/training_kinds.md](results/training_kinds.md) | Do the answers hold for sampled training and neural networks? |
| [results/side_questions.md](results/side_questions.md) | What safety costs, how many steps it needs, and bots that remember |
| [results/why_fade.md](results/why_fade.md) | Why the harm shrinks in bigger decks |
| [results/bluffs.md](results/bluffs.md) | Why thinking once stops helping so early with 16 ranks |
| [results/why_early.md](results/why_early.md) | The same check on the new decks |
| [results/speeds.md](results/speeds.md) | Why does safe thinking have to keep up with training? |
| [results/usual_start.md](results/usual_start.md) | What changes if training begins in the usual way, and how long a safe plan has to be |
| [results/in_step.md](results/in_step.md) | Why does the usual start train worse poker bots? |
| [results/second_solver.md](results/second_solver.md) | Does the second solver agree? |
| [results/price.md](results/price.md) | What long thinking costs |
| [results/other_training.md](results/other_training.md) | Do the patterns hold for bots that start or train in another way? |
| [results/solver_checks.md](results/solver_checks.md) | The solver against OpenSpiel, linear programming and other code |
| [results/locked_checks.md](results/locked_checks.md) | The same for the locked games, once they were open |
| [results/game_sizes.md](results/game_sizes.md) | How big each game is |
| [results/recipes.md](results/recipes.md) | How the settings of the training methods were chosen |
| [results/rounding.md](results/rounding.md) | How far rounding errors can grow |
| [results/locked_time.md](results/locked_time.md) | How long the locked games should take, estimated beforehand |

From stage 1, on four decks only: [the first test, reproduced](results/quick_test.md),
[units](results/unit_options.md), and three pilots: [once or every move](results/pilot.md), [why
planning again goes wrong](results/pilot_why.md), [safe thinking](results/pilot_safe.md).

## Run it

You need a Mac with Apple Silicon and [uv](https://docs.astral.sh/uv/). Python, packages and caches
all stay inside this folder.

```bash
./run uv python install 3.12 && ./run uv sync
```

All checks and tests (one to three minutes):

```bash
./check
```

Every experiment on the open games (about an hour on 4 free cores). It carries on where it was if
you stop it:

```bash
./run python scripts/sweep.py open
```

The locked games (2 to 3 hours on 4 free cores). This refuses to run unless the approved prediction
is in place:

```bash
./run python scripts/sweep.py locked
```

The five new decks, with the 200 extra starts (about two hours). This refuses to run unless the
guesses are on GitHub:

```bash
./run python scripts/new_decks.py
```

The runs around the last fold or call (about 45 minutes for all three):

```bash
./run python scripts/last_call.py all
```

```bash
./run python scripts/last_call_control.py
```

```bash
./run python scripts/last_call_strengths.py
```

The second solver, against its saved runs and against ours (about a minute):

```bash
./run python scripts/second_solver.py
```

The answers, from the results files:

```bash
./run python scripts/answers.py
```

The paper. The first line downloads [Typst](https://typst.app/) into this folder:

```bash
paper/get_typst.sh
```

```bash
./run python scripts/paper.py
```

The demo page, and then the folder `site/`:

```bash
./run python scripts/page.py
```

```bash
./run python scripts/site.py
```

## How AI was used

Nearly everything here was made with Claude, an AI model. Several copies of it had different jobs.

- **One copy, in a separate chat with the author, suggested the question.** It also wrote the brief
  and the rules ([BRIEF.md](BRIEF.md)), and drafted most of the author's answers at the stops
  between the stages ([DECISIONS.md](DECISIONS.md)). The quick-test numbers in the brief came from
  Claude, too. This copy also reviewed the work at the stops, with its own solver, and noticed the
  first two patterns, that one number was shaky, and one reason why the usual start trains worse
  bots.
- **Another copy, the coding agent (Claude Code),** searched the literature, wrote all other code,
  ran all other experiments, made the demo page, and drafted these documents and every section of
  the paper except the introduction.
- **More copies, started by the coding agent,** reviewed its code and attacked drafts of the paper.
- **The author, Aleksa Vujosevic,** picked the question from the suggestions, approved every stage,
  and writes the paper's introduction.

So far nobody but copies of this one AI model has reviewed the work, and one copy can miss the same
mistake as another. So the solver is also checked against OpenSpiel and a standard solver for linear
programs, which Claude did not write. The pass marks were set before the full experiments.

## License

The code and the results are under the [MIT license](LICENSE). The paper and the demo page are under
CC BY 4.0 ([paper](paper/LICENSE.md), [page](page/LICENSE.md)): you may share and change them if you
name the author, link to the license and say what you changed.
