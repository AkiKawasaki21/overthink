"""Print every number of the second reviewer from the saved runs.   python report.py"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import measure as m  # noqa: E402

SAVED = Path(__file__).parent / "saved"
WEAK = 0.25  # a weak bot loses this share of what random play loses


def random_loss(ranks):
    """What random play loses: a bot after one pass from zero regrets still plays at random on average."""
    d = pd.read_csv(SAVED / f"{'repair' if (SAVED / f'repair_{ranks}.csv').exists() else 'once'}_{ranks}.csv")
    d = d[(d.seed == 0) & (d.passes == 1)]
    return float(d.trained.iloc[0]) if len(d) else RANDOM_20


RANDOM_20 = 2.439091318  # 20 ranks, seed 0, one pass


def cube(d, column):
    p = d.pivot(index="seed", columns="passes", values=column)
    return p.to_numpy(float), p.columns.to_numpy(float)


def text(x):
    return f"{x[0]:.3g} ({x[1]:.3g} to {x[2]:.3g})"


def main():
    print("| Leduc | What | Starts | Second solver |\n|---|---|---|---|")
    for ranks in (15, 18, 20):
        d = pd.read_csv(SAVED / f"once_{ranks}.csv")
        d = d[d.seed > 0]
        (trained, passes), (once, _) = cube(d, "trained"), cube(d, "once")
        x = m.with_interval(lambda t, k: m.stopping(passes, t, k), trained, once)
        print(f"| {ranks} ranks | simple thinking once stops helping after this many passes | {len(trained)} | {text(x)} |")
    d = pd.read_csv(SAVED / "moves_20.csv")
    trained, passes = cube(d, "trained")
    for column, name in (("every_move", "simple, every move"), ("resolving_once", "resolving, once"), ("resolving_every_move", "resolving, every move")):
        x = m.with_interval(lambda t, k: m.worth(passes, t, k, WEAK, RANDOM_20), trained, cube(d, column)[0])
        print(f"| 20 ranks | worth for a weak bot: {name} | {len(trained)} | {text(x)} |")
    for ranks in (6, 10, 14, 15, 18):
        d = pd.read_csv(SAVED / f"repair_{ranks}.csv")
        usual, d = d[d.seed == 0], d[d.seed > 0]
        trained, passes = cube(d, "trained")
        for column, name in (("every_move", "plans before every move"), ("keeps_last_fold_or_call", "the same, but keeps its trained answer at the last fold or call")):
            get = lambda t, k: m.ratio(passes, t, k, WEAK, random_loss(ranks))
            x, one = m.with_interval(get, trained, cube(d, column)[0]), get(usual.trained.to_numpy(), usual[column].to_numpy())
            print(f"| {ranks} ranks | loss of a weak bot, with ÷ without thinking: {name} | {len(trained)} | {text(x)}, from the usual start {one:.3g} |")
    kinds = {1: "every hand its own random mix", 2: "one random mix for all hands of a spot", 3: "every hand its own random move"}
    for ranks in (6, 10, 14):
        d = pd.read_csv(SAVED / f"starts_{ranks}.csv")
        usual = d[d.kind == 0].set_index("passes").trained
        for kind, name in kinds.items():
            typical = np.exp(np.log(d[d.kind == kind].set_index("passes").trained).groupby(level=0).mean())
            r = (usual / typical)[lambda s: s.index >= 8]
            print(f"| {ranks} ranks | the usual start is this many times as exploitable as a random first pass, {name} (8 to 1,024 passes) | 20 | {r.min():.2f} to {r.max():.2f}, on average {np.exp(np.log(r).mean()):.2f} |")


if __name__ == "__main__":
    main()
