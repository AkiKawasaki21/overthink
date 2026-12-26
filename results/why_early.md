# Do the new decks stop early for the same reason as 16 ranks?

Made by `scripts/why_early.py`. Leduc, simple thinking, once per hand, 1,024 steps, bots with 96 passes of training, 20 random starts, 95% intervals in brackets. The first column of numbers comes from 200 new random starts ([more_starts.md](more_starts.md)). A side question, asked after the new decks were in: it changes no answer and no guess.

**Not one odd deck, but a stretch.** With 15, 16, 17, 18 and 19 ranks, thinking once stops helping before 96 passes. [bluffs.md](bluffs.md) had looked at 16 ranks alone and blamed one spot: round two, after a raise, a re-raise and a call. There the thinking bot folds too often, and a perfect opponent bluffs.

**The reason holds only in part.** Of the 5 decks that stop early, 4 behave as expected (16, 17, 18 and 19). The spot changes the loss by a factor of 1.13 at least in the early decks and 1.08 at most in the others.

| Deck | Passes after which thinking once stops helping | Loss with thinking ÷ loss without | The same, with the old plan at that spot | Bluffs of a perfect opponent, % | Bluffs of the trained bot, % | Folds of the thinking bot, % | Folds of the trained bot, % |
|---|---|---|---|---|---|---|---|
| 10 ranks | 120 (110 to 131) | 0.914 (0.820 to 1.02) | 0.941 (0.847 to 1.04) | 17.5 (0.0627 to 34.9) | 4.84 (4.31 to 5.38) | 36.8 (36.1 to 37.5) | 37.6 (37.5 to 37.8) |
| 13 ranks | 145 (140 to 149) | 0.819 (0.768 to 0.873) | 0.798 (0.747 to 0.852) | 53.3 (32.2 to 74.4) | 4.58 (4.19 to 4.97) | 40.9 (39.8 to 42.0) | 38.9 (38.7 to 39.1) |
| 14 ranks | 118 (112 to 124) | 0.949 (0.870 to 1.04) | 0.880 (0.819 to 0.945) | 68.3 (46.6 to 90.1) | 3.77 (3.52 to 4.01) | 42.0 (40.2 to 43.8) | 39.0 (38.9 to 39.2) |
| 15 ranks | 54.3 (52.7 to 55.9) | 1.20 (1.09 to 1.31) | 1.06 (0.986 to 1.14) | 86.7 (72.0 to 100) | 3.76 (3.48 to 4.05) | 45.0 (43.4 to 46.7) | 39.1 (38.9 to 39.3) |
| 16 ranks | 69.6 (65.4 to 74.0) | 1.17 (1.09 to 1.25) | 0.898 (0.845 to 0.954) | 98.8 (96.1 to 100) | 3.54 (3.23 to 3.85) | 48.0 (45.9 to 50.1) | 39.3 (39.1 to 39.5) |
| 17 ranks | 79.9 (76.4 to 83.6) | 1.14 (1.08 to 1.22) | 0.846 (0.808 to 0.886) | 97.5 (93.9 to 100) | 3.52 (3.12 to 3.93) | 48.6 (46.8 to 50.3) | 39.5 (39.3 to 39.8) |
| 18 ranks | 76.2 (73.0 to 79.5) | 1.10 (1.03 to 1.18) | 0.895 (0.854 to 0.937) | 96.2 (90.5 to 100) | 3.24 (2.87 to 3.60) | 46.8 (45.5 to 48.2) | 39.7 (39.4 to 39.9) |
| 19 ranks | 90.6 (85.9 to 95.6) | 1.06 (0.973 to 1.15) | 0.900 (0.846 to 0.958) | 88.8 (74.3 to 100) | 3.36 (3.14 to 3.58) | 46.8 (45.3 to 48.3) | 39.6 (39.3 to 39.9) |
| 20 ranks | 109 (94.7 to 126) | 0.945 (0.856 to 1.04) | 0.894 (0.821 to 0.974) | 64.0 (43.7 to 84.3) | 3.27 (3.05 to 3.50) | 43.6 (41.8 to 45.4) | 39.6 (39.3 to 40.0) |

Bluffs: how often the weakest quarter of the hands raises in round one and then calls a re-raise. Folds: how often the bot gives up when such a hand raises again in round two.
