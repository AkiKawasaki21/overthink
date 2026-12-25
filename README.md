# overthink

In poker-like games, how much extra training is thinking before each move worth? When does
thinking backfire? How do both change as the game grows?

We use games small enough to score exactly, by the loss per hand to a perfect opponent.

**Status:** Stage 1 of 7 is done and approved. The full experiments come next, so there are no
final results yet.

## Where to look

| File | What it is |
|---|---|
| [EXPLAIN.md](EXPLAIN.md) | The project in one page of simple English |
| [BRIEF.md](BRIEF.md) | The author's brief, word for word: stages, stops and rules |
| [PLAN.md](PLAN.md) | The exact tests and pass marks, written before the full runs |
| [DECISIONS.md](DECISIONS.md) | Choices that need the author's answer |
| [RELATED.md](RELATED.md) | What others did and what is new here |
| [results/quick_test.md](results/quick_test.md) | The first test, reproduced |
| [results/pilot.md](results/pilot.md) | Thinking once against before every move, with random starts |
| [results/pilot_why.md](results/pilot_why.md) | Why planning again goes wrong with simple thinking |
| [results/pilot_safe.md](results/pilot_safe.md) | Safe thinking, next to a second reviewer's numbers |
| [results/unit_options.md](results/unit_options.md) | Ways to compare training with thinking |
| [LOG.md](LOG.md) | Everything tried, including what failed |

## Run it

You need a Mac with Apple Silicon and [uv](https://docs.astral.sh/uv/). Python, packages and
caches all stay inside this folder.

```bash
./run uv python install 3.12 && ./run uv sync
```

```bash
./check
```

```bash
./run python scripts/quick_test.py
```

```bash
./run python scripts/pilot.py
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
