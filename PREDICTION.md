# Prediction for the locked games

Made by `scripts/predict.py` from the open games only, and pushed before anyone trained or thought on a locked game. It is never edited after they open.

The tests read this block. `null` means the number should not exist.

```json
{
  "leduc-20": {
    "once": {
      "all_sizes": {
        "stopping_point": 124.0,
        "worth": 1.439,
        "break_even_hands": 19.98
      },
      "small_sizes": {
        "stopping_point": 134.2,
        "worth": 1.439,
        "break_even_hands": 17.16
      },
      "safe_worth": 1.199
    },
    "every_move": {
      "all_sizes": {
        "stopping_point": 4.973,
        "worth": 0.9276,
        "break_even_hands": 29.28
      },
      "small_sizes": {
        "stopping_point": 4.59,
        "worth": 0.9322,
        "break_even_hands": 30.63
      },
      "safe_worth": 1.185
    }
  },
  "liars_dice-6": {
    "once": {
      "stopping_point": 23.97,
      "worth": 1.179,
      "break_even_hands": 0.4853,
      "safe_worth": 1.071
    },
    "every_move": {
      "stopping_point": 5.241,
      "worth": 0.8648,
      "break_even_hands": null,
      "safe_worth": 1.184
    }
  },
  "goofspiel-5": {
    "once": {
      "stopping_point": 909.0,
      "worth": 1.318,
      "break_even_hands": 0.4176,
      "safe_worth": 1.168
    },
    "every_move": {
      "stopping_point": 145.5,
      "worth": 1.317,
      "break_even_hands": 0.2799,
      "safe_worth": 1.168
    }
  }
}
```

## Leduc, 20 ranks: the main test

| Number | Thinking | 20 ranks | Curve (n ranks) | From small decks only | Shape |
|---|---|---|---|---|---|
| Passes after which simple thinking stops helping | once | **124** | 158 * e^(-4.81/n) | 134 | levels off |
| Passes after which simple thinking stops helping | every move | **4.97** | 4.51 * e^(1.94/n) | 4.59 | levels off |
| Worth of simple thinking for a weak bot | once | **1.44** | 1.34 * e^(1.41/n) | 1.44 | levels off |
| Worth of simple thinking for a weak bot | every move | **0.928** | 0.928 | 0.932 | no change |
| Break-even hands for a weak bot, simple thinking | once | **20.0** | 4.49 * n^0.498 | 17.2 | power law |
| Break-even hands for a weak bot, simple thinking | every move | **29.3** | 43.0 * e^(-7.7/n) | 30.6 | levels off |
| Worth of resolving for a weak bot | once | **1.20** | 1.20 |  | no change |
| Worth of resolving for a weak bot | every move | **1.19** | 1.32 * n^-0.0368 |  | power law |

**What counts as right** (PLAN.md, section 7). Test 6: each of the first three numbers is within a factor of 1.25 of the truth, and the prediction from small decks beats copying the 8-rank value, or is within 1.25 if copying is too. Test 9: the worth of resolving is within a factor of 1.1.

**Where I trust it least.** These are the open decks that the curves fit worst, although they were fitted on them. Test 6 allows a factor of 1.25.

- Thinking once: passes after which simple thinking stops helping. With 16 ranks the curve says 117, but the truth is 61.1, a factor of 1.91. So test 6 may well be a no here.
- Thinking every move: break-even hands for a weak bot, simple thinking. With 5 ranks the curve says 9.23, but the truth is 12.0, a factor of 1.30. So test 6 may well be a no here.

**A known risk.** With 16 ranks, thinking once stops helping much earlier than with 10 or 13. Against bots with 96 passes of training, a perfect opponent there bluffs with nearly all of its weakest hands ([results/bluffs.md](results/bluffs.md)). None of the three shapes knows about that. I found it after the rule was fixed, so the rule stays as planned.

## How the rule was made

The shape was chosen on 3 to 8 ranks only: leave out each deck in turn, and see by what factor the others usually miss it. 1 would be perfect. The lowest wins, and ties go to the simpler shape. No shape was added to the three in the plan. The last column repeats this with all open decks, as a hint of how far off the prediction may be.

| Number | Thinking | no change (a) | power law (a * n^b) | levels off (a * e^(b/n)) | The chosen one, all open decks |
|---|---|---|---|---|---|
| Passes after which simple thinking stops helping | once | 1.629 | 1.186 | **1.133** | 1.491 |
| Passes after which simple thinking stops helping | every move | 1.243 | 1.139 | **1.079** | 1.064 |
| Worth of simple thinking for a weak bot | once | 1.138 | 1.066 | **1.041** | 1.029 |
| Worth of simple thinking for a weak bot | every move | **1.065** | 1.087 | 1.075 | 1.051 |
| Break-even hands for a weak bot, simple thinking | once | 1.182 | **1.028** | 1.072 | 1.052 |
| Break-even hands for a weak bot, simple thinking | every move | 2.134 | 1.760 | **1.566** | 1.307 |
| Worth of resolving for a weak bot | once | **1.016** | 1.017 | 1.020 | 1.026 |
| Worth of resolving for a weak bot | every move | 1.017 | **1.008** | 1.011 | 1.008 |

A number can fail to exist, for example break-even hands when thinking never pays. The rule then goes by the biggest deck it may see. That was fixed before any scored deck had been looked at.

**Simply copying** gives these values:

| Number | Thinking | From 8 ranks | From 16 ranks |
|---|---|---|---|
| Passes after which simple thinking stops helping | once | 86.7 | 61.1 |
| Passes after which simple thinking stops helping | every move | 5.81 | 5.19 |
| Worth of simple thinking for a weak bot | once | 1.61 | 1.48 |
| Worth of simple thinking for a weak bot | every move | 0.955 | 0.897 |
| Break-even hands for a weak bot, simple thinking | once | 12.2 | 18.7 |
| Break-even hands for a weak bot, simple thinking | every move | 14.9 | 26.9 |
| Worth of resolving for a weak bot | once | 1.19 | 1.17 |
| Worth of resolving for a weak bot | every move | 1.23 | 1.20 |

**What it was fitted on**, by number of ranks, with 95% intervals. † means that the ratio crosses 1 more than once, so the interval is too narrow. "No interval" means that the number exists for all 20 starts together, but not with every single one left out. The rule uses it all the same.

| Number | Thinking | 3 | 4 | 5 | 6 | 8 | 10 | 13 | 16 |
|---|---|---|---|---|---|---|---|---|---|
| Passes after which simple thinking stops helping | once | 30.9 (27.2 to 34.9) | 43.3 (37.6 to 49.9) | 56.5 (52.6 to 60.8) | 82.6 (74.4 to 91.6) | 86.7 (77.4 to 97.0) | 135 (118 to 154) | 154 (139 to 172) | 61.1 (55.5 to 67.3) |
| Passes after which simple thinking stops helping | every move | 8.99 (8.32 to 9.72) | 7.41 (6.70 to 8.20) | 6.48 (6.10 to 6.89) | 5.58 (5.31 to 5.87) | 5.81 (5.35 to 6.31) | 5.65 (5.28 to 6.05) | 5.39 (5.16 to 5.62) | 5.19 (4.94 to 5.46) |
| Worth of simple thinking for a weak bot | once | 2.19 (2.06 to 2.33) | 1.84 (1.74 to 1.95) | 1.79 (1.70 to 1.90) | 1.70 (1.60 to 1.81) | 1.61 (1.54 to 1.68) | 1.57 (1.51 to 1.63) | 1.46 (1.39 to 1.52) | 1.48 (1.39 to 1.57) |
| Worth of simple thinking for a weak bot | every move | 0.965 (0.896 to 1.04) | 0.983 (0.913 to 1.06) | 0.907 (0.846 to 0.973) | 0.856 (0.811 to 0.902) | 0.955 (0.909 to 1.00) | 0.953 (0.912 to 0.996) | 0.910 (0.878 to 0.944) | 0.897 (0.867 to 0.928) |
| Break-even hands for a weak bot, simple thinking | once | 8.17 (7.39 to 9.03) | 9.05 (8.07 to 10.1) | 9.89 (8.65 to 11.3) | 10.4 (8.89 to 12.2) | 12.2 (10.8 to 13.7) | 14.0 (12.4 to 15.7) | 16.3 (14.4 to 18.4) | 18.7 (15.3 to 22.9) |
| Break-even hands for a weak bot, simple thinking | every move | 2.63 (1.77 to 3.92) | 8.14 (6.52 to 10.2) | 12.0 (10.6 to 13.6) | 10.3 (8.40 to 12.6) | 14.9 (13.1 to 16.9) | 19.2 (16.9 to 21.8) | 23.3 (20.2 to 26.8) | 26.9 (22.7 to 31.9) |
| Worth of resolving for a weak bot | once | 1.22 (1.19 to 1.25) | 1.23 (1.21 to 1.25) | 1.24 (1.22 to 1.26) | 1.20 (1.18 to 1.23) | 1.19 (1.18 to 1.21) | 1.18 (1.16 to 1.21) | 1.16 (1.14 to 1.17) | 1.17 (1.14 to 1.20) |
| Worth of resolving for a weak bot | every move | 1.27 (1.24 to 1.30) | 1.26 (1.24 to 1.28) | 1.26 (1.24 to 1.28) | 1.23 (1.22 to 1.25) | 1.23 (1.21 to 1.24) | 1.22 (1.20 to 1.23) | 1.19 (1.18 to 1.21) | 1.20 (1.18 to 1.23) |

## The other two locked games

Reported, not scored, and only guesses. They have too few open sizes for a rule that deserves trust. For Liar's Dice the numbers in the block above come from the same steps on its three sizes, and the stopping points lean on 3 sides, where they are very uncertain. For Goofspiel they copy the 4-card value.

**Liar's Dice, 6 sides**, from these open sizes:

| Number | Thinking | 3 | 4 | 5 |
|---|---|---|---|---|
| Passes after which simple thinking stops helping | once | 164 (no interval) | 8.50 (6.37 to 11.3) | 9.88 (8.73 to 11.2) |
| Passes after which simple thinking stops helping | every move | 14.1 (0.00680 to 29,139) † | 2.65 (2.14 to 3.27) | 3.87 (2.82 to 5.30) |
| Worth of simple thinking for a weak bot | once | 1.28 (1.16 to 1.41) | 1.04 (0.929 to 1.17) | 1.23 (1.15 to 1.31) |
| Worth of simple thinking for a weak bot | every move | 1.05 (0.961 to 1.15) | 0.685 (0.632 to 0.742) | 0.900 (0.849 to 0.954) |
| Break-even hands for a weak bot, simple thinking | once | 0.715 (0.397 to 1.29) | 0.223 (0.0875 to 0.568) | 0.717 (0.561 to 0.916) |
| Break-even hands for a weak bot, simple thinking | every move | 0.264 (0.0541 to 1.29) | never pays | never pays |
| Worth of resolving for a weak bot | once | 1.22 (1.18 to 1.25) | 1.14 (1.12 to 1.16) | 1.10 (1.09 to 1.11) |
| Worth of resolving for a weak bot | every move | 1.19 (1.15 to 1.22) | 1.21 (1.19 to 1.23) | 1.16 (1.14 to 1.17) |

**Goofspiel, 5 cards**, from these open sizes:

| Number | Thinking | 4 |
|---|---|---|
| Passes after which simple thinking stops helping | once | 909 (no interval) |
| Passes after which simple thinking stops helping | every move | 146 (136 to 156) |
| Worth of simple thinking for a weak bot | once | 1.32 (1.16 to 1.50) |
| Worth of simple thinking for a weak bot | every move | 1.32 (1.16 to 1.50) |
| Break-even hands for a weak bot, simple thinking | once | 0.418 (0.281 to 0.621) |
| Break-even hands for a weak bot, simple thinking | every move | 0.280 (0.185 to 0.424) |
| Worth of resolving for a weak bot | once | 1.17 (1.09 to 1.25) |
| Worth of resolving for a weak bot | every move | 1.17 (1.09 to 1.25) |
