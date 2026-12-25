# overthink

In poker-like games, how much extra training is thinking before each move worth? When does
thinking backfire? How do both change as the game grows?

We use games small enough to score exactly, by the loss per hand to a perfect opponent.

**Status:** Stage 1 of 7 is done and waiting for approval. The full experiments have not
started, so there are no final results yet.

## Where to look

| File | What it is |
|---|---|
| [EXPLAIN.md](EXPLAIN.md) | The project in one page of simple English |
| [PLAN.md](PLAN.md) | The exact tests and pass marks, written before the full runs |
| [DECISIONS.md](DECISIONS.md) | Choices that need the author's answer |
| [RELATED.md](RELATED.md) | What others did and what is new here |
| [results/quick_test.md](results/quick_test.md) | The first test, reproduced |
| [results/pilot.md](results/pilot.md) | Thinking once against before every move, with random starts |
| [results/pilot_why.md](results/pilot_why.md) | Why thinking before every move goes wrong |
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

The code, experiments, analysis and drafts in this repository are produced by an AI coding
agent (Claude, run through Claude Code), working from a brief given by the project's author.
The author chose the question, set the rules, supplied the quick-test numbers to reproduce,
approves the work at three fixed stops, and writes the paper's introduction. The code is
checked against OpenSpiel, and the pass marks were set before the full experiments.
