"""Made-up results with known answers, in the shape of real results files."""

PLAN = {
    "games": {
        "leduc": {"open": [3, 4, 8, 16], "scored": [3, 4, 16], "locked": [20]},
        "liars_dice": {"open": [3, 4, 5], "scored": [3, 4, 5], "locked": [6]},
        "goofspiel": {"open": [4], "scored": [4], "locked": [5]},
    },
    "training": {
        "full": {
            "seeds": 3,
            "levels": [4**k for k in range(8)],
            "sizes": {"leduc": [3, 4, 8, 16, 20], "liars_dice": [3, 4, 5, 6], "goofspiel": [4, 5]},
        },
        "sampled": {"seeds": 2, "min_levels": 2, "sizes": {"leduc": [3, 20]}},
    },
    "thinking": {
        "simple": ["once", "every_move"],
        "resolving": ["once", "every_move"],
        "max_margin": ["once", "every_move"],
        "one_step": ["every_move"],
    },
    "budgets": [32, 1024],
    "long_budget": 4096,
}
RANDOM_PLAY = 2.0


def results(run, gain=0.5, floor=0.0, speed=1.0, seeds=None):
    """A results file where training is a clean power law.

    Thinking multiplies the loss by `gain`, then adds `floor` (a share of random play's
    loss) that no amount of training removes. `speed` stretches the training curve.
    """
    setup = PLAN["training"][run.training]
    seeds = seeds or list(range(setup["seeds"] + 1))
    levels = setup.get("levels", [10, 20])
    budgets = [*PLAN["budgets"], PLAN["long_budget"]]
    size = int(run.folder.split("-")[1])
    trained = [[_loss(level, seed, speed) for level in levels] for seed in seeds]
    thinking = [[[gain * x + floor * RANDOM_PLAY] * len(budgets) for x in row] for row in trained]
    costs = [[[float(b * size**2) for b in budgets] for _ in levels] for _ in seeds]
    return {
        "game": run.folder,
        "training": run.training,
        "thinking": run.thinking,
        "seeds": seeds,
        "levels": levels,
        "budgets": budgets,
        "solver": "made up",
        "random_play_loss": RANDOM_PLAY,
        "positions_per_level": 100.0 * size**3,
        "loss_trained": trained,
        "timings": {
            timing: {"loss": thinking, "positions_per_hand": costs}
            for timing in PLAN["thinking"][run.thinking]
        },
    }


def _loss(level, seed, speed):
    wobble = 1 + 0.01 * (seed - 2)  # every seed differs by a percent or so
    return RANDOM_PLAY * wobble / (1 + level / speed)
