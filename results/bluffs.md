# Why does 16 ranks break the pattern?

Made by `scripts/bluffs.py`. Leduc, simple thinking, once per hand, 1,024 steps, 20 random starts, 95% intervals in brackets. A side question: reported, not scored, and looked at only after the scored results were in. 96 passes were also chosen afterwards, because they lie between the stopping points of 16 and 13 ranks. 20 ranks was a locked game and came last. Weakest and strongest mean a quarter of the hands, at least one.

**The puzzle.** In bigger decks, thinking once keeps helping for longer. Not with 16 ranks: there it stops much earlier than with 10, 13 and 20. After 96 passes of training, thinking multiplies the loss by 1.17 (1.09 to 1.25). With 10, 13 and 20 ranks the middle value is still below 1.

**After 96 passes, bluffing pays most with 16 ranks.** The thinking bot trusts what the opponent's moves say about its cards. It believes that a player who raises and then calls a re-raise is strong. With 16 ranks the trained bot does that with its weakest hands only 3.54% (3.23 to 3.85) of the time. A perfect opponent of the thinking bot does it 98.8% (96.1 to 100) of the time. That is 17.5% with 10 ranks, 53.3% with 13 ranks, 64.0% with 20 ranks, and 10.0% at most in smaller decks. It pays because the bot folds too often: when such a hand raises again, it folds 48.0% (45.9 to 50.1) of the time with thinking and 39.3% (39.1 to 39.5) without.

**With 16 ranks that one spot decides the answer.** If the bot keeps its old plan after a raise and a re-raise, thinking multiplies the loss by 0.898 (0.845 to 0.954), so it would still help. With 10, 13 and 20 ranks this makes far less difference.

**Strong bots with 16 ranks are hurt somewhere else: after two checks.** There the bot believes that the opponent is weak. A perfect opponent sets a trap: it checks its strongest hands 92.5% (87.0 to 98.0) of the time, against 37.1% (36.9 to 37.3) for the trained bot. In smaller decks that is 35.0% at most, with 20 ranks 73.0%. Keeping the old plan there takes the loss from 2.32 (2.07 to 2.59) times to 0.999 (0.948 to 1.05) times what it is without thinking.

**What we do not know:** why such lies pay most with 16 ranks. Before 20 ranks was run, this report said that bluffing pays more and more in bigger decks. That was wrong: against bots with 96 passes it pays less again there. A smooth rule cannot tell which deck is the odd one.

**Added at STOP 3: 16 ranks is not alone.** Some of the five new decks stop early too. [why_early.md](why_early.md) makes the same check on them.

## Bots with 96 passes of training

|  | 3 ranks | 4 ranks | 5 ranks | 6 ranks | 8 ranks | 10 ranks | 13 ranks | 16 ranks | 20 ranks |
|---|---|---|---|---|---|---|---|---|---|
| Passes of training | 96 | 96 | 96 | 96 | 96 | 96 | 96 | 96 | 96 |
| Loss with thinking ÷ loss without | 3.49 (2.54 to 4.78) | 2.27 (1.90 to 2.71) | 1.89 (1.67 to 2.14) | 1.11 (1.02 to 1.21) | 1.07 (0.980 to 1.17) | 0.914 (0.820 to 1.02) | 0.819 (0.768 to 0.873) | 1.17 (1.09 to 1.25) | 0.945 (0.856 to 1.04) |
| The same, but keeps its old plan after a raise and a re-raise | 2.27 (1.68 to 3.07) | 1.73 (1.45 to 2.07) | 1.94 (1.73 to 2.18) | 1.12 (1.02 to 1.22) | 0.991 (0.931 to 1.06) | 0.941 (0.847 to 1.04) | 0.798 (0.747 to 0.852) | 0.898 (0.845 to 0.954) | 0.894 (0.821 to 0.974) |
| The same, but keeps its old plan after two checks | 3.45 (2.52 to 4.72) | 2.35 (1.99 to 2.76) | 2.06 (1.83 to 2.33) | 1.21 (1.12 to 1.31) | 1.12 (1.03 to 1.22) | 0.936 (0.851 to 1.03) | 0.921 (0.867 to 0.979) | 1.14 (1.06 to 1.23) | 0.924 (0.876 to 0.975) |
| Folds to a bluff after a raise and a re-raise, %: without thinking | 32.6 (32.2 to 32.9) | 29.0 (28.8 to 29.2) | 31.3 (31.1 to 31.4) | 33.6 (33.5 to 33.8) | 36.5 (36.3 to 36.7) | 37.6 (37.5 to 37.8) | 38.9 (38.7 to 39.1) | 39.3 (39.1 to 39.5) | 39.6 (39.3 to 40.0) |
| Folds to a bluff after a raise and a re-raise, %: with thinking | 32.9 (32.6 to 33.2) | 29.0 (29.0 to 29.0) | 31.2 (31.0 to 31.4) | 32.0 (31.7 to 32.3) | 35.1 (34.4 to 35.8) | 36.8 (36.1 to 37.5) | 40.9 (39.8 to 42.0) | 48.0 (45.9 to 50.1) | 43.6 (41.8 to 45.4) |
| Bluff, trained bot itself: weakest hands that raise and call a re-raise, % | 7.82 (7.52 to 8.13) | 16.4 (15.9 to 16.9) | 4.24 (3.47 to 5.00) | 3.34 (3.02 to 3.66) | 3.20 (2.86 to 3.53) | 4.84 (4.31 to 5.38) | 4.58 (4.19 to 4.97) | 3.54 (3.23 to 3.85) | 3.27 (3.05 to 3.50) |
| Bluff, perfect opponent of the thinking bot, % | 0 (0 to 0) | 10.0 (0 to 24.4) | 0 (0 to 0) | 0 (0 to 0) | 0 (0 to 0) | 17.5 (0.0627 to 34.9) | 53.3 (32.2 to 74.4) | 98.8 (96.1 to 100) | 64.0 (43.7 to 84.3) |
| Trap, trained bot itself: strongest hands that check back, % | 0.446 (0.327 to 0.565) | 0.156 (0.108 to 0.205) | 0.158 (0.125 to 0.192) | 0.275 (0.173 to 0.377) | 21.3 (20.9 to 21.6) | 22.8 (22.4 to 23.2) | 31.6 (31.3 to 32.0) | 37.2 (36.7 to 37.6) | 40.8 (40.4 to 41.2) |
| Trap, perfect opponent of the thinking bot, % | 5.00 (0 to 15.5) | 0 (0 to 0) | 0 (0 to 0) | 20.0 (0.793 to 39.2) | 40.0 (30.4 to 49.6) | 20.0 (8.24 to 31.8) | 21.7 (11.2 to 32.1) | 71.2 (59.1 to 83.4) | 45.0 (29.0 to 61.0) |

## Strong bots

|  | 3 ranks | 4 ranks | 5 ranks | 6 ranks | 8 ranks | 10 ranks | 13 ranks | 16 ranks | 20 ranks |
|---|---|---|---|---|---|---|---|---|---|
| Passes of training | 384 | 384 | 256 | 384 | 384 | 384 | 256 | 256 | 256 |
| Loss with thinking ÷ loss without | 25.9 (18.4 to 36.5) | 15.2 (12.0 to 19.2) | 5.88 (4.94 to 6.99) | 3.52 (3.13 to 3.97) | 4.91 (4.18 to 5.76) | 2.11 (1.85 to 2.42) | 1.50 (1.33 to 1.68) | 2.32 (2.07 to 2.59) | 1.94 (1.72 to 2.18) |
| The same, but keeps its old plan after a raise and a re-raise | 23.3 (16.5 to 33.0) | 12.8 (9.80 to 16.7) | 5.96 (5.04 to 7.05) | 3.69 (3.24 to 4.20) | 3.59 (3.10 to 4.15) | 1.85 (1.64 to 2.09) | 1.44 (1.30 to 1.61) | 2.15 (1.93 to 2.40) | 1.64 (1.43 to 1.88) |
| The same, but keeps its old plan after two checks | 22.7 (15.7 to 32.8) | 14.7 (11.6 to 18.6) | 5.98 (5.05 to 7.08) | 3.65 (3.25 to 4.10) | 4.69 (3.93 to 5.59) | 1.48 (1.34 to 1.64) | 1.16 (1.07 to 1.26) | 0.999 (0.948 to 1.05) | 1.36 (1.27 to 1.46) |
| Folds to a bluff after a raise and a re-raise, %: without thinking | 33.0 (32.9 to 33.1) | 29.8 (29.8 to 29.9) | 32.0 (31.9 to 32.1) | 34.3 (34.2 to 34.4) | 36.6 (36.5 to 36.7) | 37.6 (37.5 to 37.8) | 38.9 (38.7 to 39.1) | 39.3 (39.1 to 39.5) | 39.6 (39.2 to 40.0) |
| Folds to a bluff after a raise and a re-raise, %: with thinking | 32.9 (32.8 to 33.1) | 28.9 (28.9 to 28.9) | 31.9 (31.8 to 32.0) | 33.9 (33.6 to 34.2) | 34.5 (34.2 to 34.8) | 39.1 (38.4 to 39.9) | 41.7 (40.4 to 43.0) | 49.2 (46.8 to 51.7) | 55.1 (53.9 to 56.4) |
| Bluff, trained bot itself: weakest hands that raise and call a re-raise, % | 7.39 (7.32 to 7.46) | 17.4 (17.3 to 17.5) | 4.44 (3.35 to 5.53) | 2.78 (2.64 to 2.93) | 2.01 (1.88 to 2.15) | 4.22 (3.64 to 4.80) | 5.24 (4.79 to 5.69) | 4.11 (3.68 to 4.54) | 3.37 (3.09 to 3.65) |
| Bluff, perfect opponent of the thinking bot, % | 0 (0 to 0) | 75.0 (54.2 to 95.8) | 0 (0 to 0) | 5.00 (0 to 15.5) | 0 (0 to 0) | 62.5 (45.7 to 79.3) | 70.0 (52.5 to 87.5) | 76.2 (71.6 to 80.9) | 89.0 (81.3 to 96.7) |
| Trap, trained bot itself: strongest hands that check back, % | 0.0443 (0.0259 to 0.0628) | 0.00985 (0.00678 to 0.0129) | 0.0224 (0.0177 to 0.0271) | 0.0771 (0.0531 to 0.101) | 23.4 (23.3 to 23.5) | 23.8 (23.7 to 23.9) | 29.6 (29.5 to 29.7) | 37.1 (36.9 to 37.3) | 38.7 (38.5 to 38.9) |
| Trap, perfect opponent of the thinking bot, % | 35.0 (12.1 to 57.9) | 0 (0 to 0) | 0 (0 to 0) | 25.0 (4.21 to 45.8) | 25.0 (13.0 to 37.0) | 25.0 (13.0 to 37.0) | 1.67 (0 to 5.16) | 92.5 (87.0 to 98.0) | 73.0 (61.5 to 84.5) |
