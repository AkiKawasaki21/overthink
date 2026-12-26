"""How the second reviewer reads its own runs. Written from PLAN.md, without the project's measures.

A typical bot is the average of the losses on a log scale over the random starts.
Intervals leave out one start at a time (jackknife), on logs, 95%.
"""
import numpy as np
from scipy import stats
from scipy.optimize import isotonic_regression


def typical(losses):
    """[start][level] -> [level]"""
    return np.exp(np.log(np.maximum(losses, 1e-12)).mean(axis=0))


def level_for(passes, trained, target):
    """The passes after which the loss without thinking falls to target, between levels on log-log."""
    for i in range(1, len(passes)):
        if trained[i] <= target < trained[i - 1]:
            s = np.log(trained[i - 1] / target) / np.log(trained[i - 1] / trained[i])
            return np.exp((1 - s) * np.log(passes[i - 1]) + s * np.log(passes[i]))
    return np.nan


def at_level(passes, curve, x):
    return np.exp(np.interp(np.log(x), np.log(passes), np.log(np.maximum(curve, 1e-12))))


def stopping(passes, trained, thinking):
    """The passes after which thinking stops helping: a ratio that may only rise, and where it reaches 1."""
    fit = isotonic_regression(np.log(thinking / trained)).x
    if fit[0] >= 0 or fit[-1] < 0:
        return np.nan
    i = int(np.argmax(fit >= 0))
    s = -fit[i - 1] / (fit[i] - fit[i - 1])
    return np.exp((1 - s) * np.log(passes[i - 1]) + s * np.log(passes[i]))


def worth(passes, trained, thinking, share, random_loss):
    """How many times the training a thinking bot of this strength is worth."""
    x = level_for(passes, trained, share * random_loss)
    return level_for(passes, trained, at_level(passes, thinking, x)) / x


def ratio(passes, trained, thinking, share, random_loss):
    """Loss with thinking divided by loss without, for a bot of this strength."""
    x = level_for(passes, trained, share * random_loss)
    return at_level(passes, thinking, x) / at_level(passes, trained, x)


def with_interval(measure, trained, thinking):
    n, keep_all = len(trained), np.arange(len(trained))
    value = lambda keep: np.log(measure(typical(trained[keep]), typical(thinking[keep])))
    centre = value(keep_all)
    pseudo = n * centre - (n - 1) * np.array([value(np.delete(keep_all, i)) for i in range(n)])
    half = stats.t.ppf(0.975, n - 1) * pseudo.std(ddof=1) / np.sqrt(n)
    return tuple(np.exp([centre, centre - half, centre + half]))
