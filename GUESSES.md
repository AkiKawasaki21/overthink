# Three guesses for five new decks

Made by `scripts/guess.py`, and pushed before anyone trained or thought on Leduc with 14, 15, 17, 18 and 19 ranks. After that neither this file nor the code that judges it may change (the list `RULES` in `overthink/guesses.py`). The answers to the nine questions of the plan ([PLAN.md](PLAN.md)) do not depend on it.

These decks lie between decks that we already know. So this tests whether the patterns are more than luck and noise. It does not test them on another game.

**Words.** Training is counted in passes over the whole game, thinking in steps of solving the rest of the hand. Simple thinking guesses the opponent's cards and has no safety promise. Resolving is a safe kind: solved fully, it cannot make the bot worse. The bot thinks once, when round two begins, or before every move of its own in round two. A weak bot loses 25% of what random play loses. Worth 1.5 means that thinking is as good as 1.5 times the training. Break-even hands: play fewer hands than this and thinking is the cheaper way. If no number of steps is named, it is 1,024.

The guesses as numbers, for the code:

```json
{
  "a": {
    "leduc-14": {
      "once": {
        "stopping_point": 112.1,
        "worth": 1.482,
        "break_even_hands": 16.71,
        "safe_worth": 1.2
      },
      "every_move": {
        "stopping_point": 5.18,
        "worth": 0.928,
        "break_even_hands": 24.81,
        "safe_worth": 1.198
      }
    },
    "leduc-15": {
      "once": {
        "stopping_point": 114.7,
        "worth": 1.472,
        "break_even_hands": 17.3,
        "safe_worth": 1.2
      },
      "every_move": {
        "stopping_point": 5.133,
        "worth": 0.928,
        "break_even_hands": 25.74,
        "safe_worth": 1.195
      }
    },
    "leduc-17": {
      "once": {
        "stopping_point": 119.1,
        "worth": 1.456,
        "break_even_hands": 18.41,
        "safe_worth": 1.2
      },
      "every_move": {
        "stopping_point": 5.055,
        "worth": 0.928,
        "break_even_hands": 27.34,
        "safe_worth": 1.189
      }
    },
    "leduc-18": {
      "once": {
        "stopping_point": 120.9,
        "worth": 1.449,
        "break_even_hands": 18.94,
        "safe_worth": 1.2
      },
      "every_move": {
        "stopping_point": 5.023,
        "worth": 0.928,
        "break_even_hands": 28.03,
        "safe_worth": 1.187
      }
    },
    "leduc-19": {
      "once": {
        "stopping_point": 122.7,
        "worth": 1.443,
        "break_even_hands": 19.46,
        "safe_worth": 1.2
      },
      "every_move": {
        "stopping_point": 4.995,
        "worth": 0.928,
        "break_even_hands": 28.67,
        "safe_worth": 1.184
      }
    }
  },
  "b": {
    "thinking": "resolving",
    "timings": [
      "once",
      "every_move"
    ],
    "steps": [
      16,
      32,
      64,
      128,
      256,
      512,
      1024
    ],
    "passes_per_step": 0.8,
    "within_a_factor_of": 1.5
  },
  "c": {
    "thinking": "simple",
    "timing": "every_move",
    "best_steps": [
      8,
      16,
      32
    ],
    "worse_than_no_thinking": 1024
  }
}
```

## (a) The curves in PREDICTION.md also hold here

| Number | Thinking | Curve | 14 ranks | 15 ranks | 17 ranks | 18 ranks | 19 ranks |
|---|---|---|---|---|---|---|---|
| Passes after which simple thinking stops helping | once | 158 * e^(-4.81/n) | 112 | 115 | 119 | 121 | 123 |
| Passes after which simple thinking stops helping | every move | 4.51 * e^(1.94/n) | 5.18 | 5.13 | 5.05 | 5.02 | 5.00 |
| Worth of simple thinking for a weak bot | once | 1.34 * e^(1.41/n) | 1.48 | 1.47 | 1.46 | 1.45 | 1.44 |
| Worth of simple thinking for a weak bot | every move | 0.928 | 0.928 | 0.928 | 0.928 | 0.928 | 0.928 |
| Break-even hands for a weak bot, simple thinking | once | 4.49 * n^0.498 | 16.7 | 17.3 | 18.4 | 18.9 | 19.5 |
| Break-even hands for a weak bot, simple thinking | every move | 43.0 * e^(-7.7/n) | 24.8 | 25.7 | 27.3 | 28.0 | 28.7 |
| Worth of resolving for a weak bot | once | 1.20 | 1.20 | 1.20 | 1.20 | 1.20 | 1.20 |
| Worth of resolving for a weak bot | every move | 1.32 * n^-0.0368 | 1.20 | 1.20 | 1.19 | 1.19 | 1.18 |

**Right:** the middle value of the truth is within a factor of 1.25, or of 1.1 for the worth of resolving, as in the plan. The training after which simple thinking once stops helping is measured with 200 new random starts, everything else with 20. A number that does not exist counts as wrong. That makes 40 numbers.

I trust the first row least. With 16 ranks its curve is off by a factor of 1.91, as PREDICTION.md says, although that truth came from only 20 random starts. As a rival I also count what copying the nearest smaller deck of the plan gets right: 13 ranks for 14, 13 ranks for 15, 16 ranks for 17, 16 ranks for 18 and 16 ranks for 19. The rival's first row also comes from 200 new starts.

## (b) Resolving stops helping after about 0.8 passes of training per step

For 16 to 1,024 steps, thinking once and every move: the passes of training after which resolving stops helping, divided by the number of steps.

**Right:** the middle value is within a factor of 1.5 of 0.8, so from 0.533 to 1.20. If there is no such point, the rate counts as wrong. That makes 70 rates. In the nine known poker decks 118 of 126 rates were that close. The risk I see: thinking once with 16 steps. With 13, 16 and 20 ranks that rate was 0.551, 0.539 and 0.537, just above the lower limit.

## (c) With simple thinking before every move, a few steps are best and many hurt

**Right**, for one deck: a weak bot does best with 8, 16 or 32 steps, and with 1,024 steps it loses more than without thinking. That makes 5 decks. In the nine known poker decks this was right in 9 of 9.

## How they are counted

A guess holds if at least 90% of its parts are right. For (c) that means every deck. I count middle values, as the plan does for questions 6 and 9, and also report how many parts are right with their whole 95% interval. For (c) that interval is about the loss with 1,024 steps. Which number of steps is best has none. If (b) and (c) hold, they become the main figures of the paper.
