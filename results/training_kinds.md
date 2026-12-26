# Do the answers carry over to other kinds of training?

Made by `scripts/training_kinds.py`. The tests are scored on full passes only. Here the same frozen code judges sampled training (20 seeds) and small neural networks (10 seeds) on the open games they were run on. The second column judges full passes on those same games. The tables with numbers also have the locked games that were run this way.

**Safe thinking is worth more when training is slow.** Loss falls more slowly with sampled passes, and networks get stuck at a much higher loss, so the same gain matches more training. That holds for all three safe kinds, in every game where the bots got good enough to compare. The table shows worth for weak bots after 1,024 steps, from the lowest to the highest game. "Over" means that thinking beats all the training we ran.

| Kind | Thinking | After full passes | After sampled passes | After neural networks |
|---|---|---|---|---|
| Simple | once | 1.04 to 2.19 | 1.24 to 11.9 | 0.634 to over 31.4 (7 of 10 games) |
| Simple | every move | 0.685 to 1.32 | 0.373 to 3.22 | 0.0339 to over 6.32 (8 of 10 games) |
| Resolving | once | 1.02 to 1.24 | 1.09 to 2.06 | 1.60 to 3.68 (8 of 10 games) |
| Resolving | every move | 1.11 to 1.27 | 1.43 to 2.20 | 1.44 to 3.76 (8 of 10 games) |
| Max-margin | once | 1.16 to 1.66 | 2.07 to 4.30 | 1.89 to 4.45 (8 of 10 games) |
| Max-margin | every move | 1.17 to 1.68 | 1.93 to 4.98 | 1.76 to 4.16 (8 of 10 games) |
| Resolving with prior | once | 1.36 to 1.78 | 1.99 to 8.24 | over 2.04 to over 31.4 (8 of 10 games) |
| Resolving with prior | every move | 1.30 to 1.80 | 1.71 to 8.46 | 1.95 to 6.37 (8 of 10 games) |
| One-step | every move | 1.02 to 1.09 | 0.977 to 1.22 | 0.982 to 1.16 (8 of 10 games) |

## The answers

**Thinking once**

| # | Question | full passes, scored games | full passes, these games | sampled passes, these games | neural networks, these games |
|---|---|---|---|---|---|
| 1 | Is thinking worth extra training for weak bots? | no | no | no | no |
| 2 | Does that worth shrink as the game grows? | no | no | no | not reached |
| 3 | Does simple thinking backfire for strong bots? | no | no | not reached | not reached |
| 4 | Does the backfire point move as the game grows? | not reached | not reached | no | not reached |
| 5 | Do the safer kinds fix it? | no | no | not reached | not reached |
| 7 | Is safe thinking worth extra training? | no | no | not reached | not reached |

**Thinking every move**

| # | Question | full passes, scored games | full passes, these games | sampled passes, these games | neural networks, these games |
|---|---|---|---|---|---|
| 1 | Is thinking worth extra training for weak bots? | no | no | no | no |
| 2 | Does that worth shrink as the game grows? | no | no | no | no |
| 3 | Does simple thinking backfire for strong bots? | no | no | not reached | not reached |
| 4 | Does the backfire point move as the game grows? | no | no | no | no |
| 5 | Do the safer kinds fix it? | no | no | not reached | not reached |
| 7 | Is safe thinking worth extra training? | no | no | not reached | no |
| 8 | Is planning again harmless once it is safe? | yes | yes | not reached | no |

## How far each kind of training got

Loss after the least and the most training, as a share of what random play loses. A weak bot is at 25%, a strong one at 0.1%.

| Game | full passes | sampled passes | neural networks |
|---|---|---|---|
| Leduc, 3 ranks | 127.87% (122.90% to 133.05%), then 0.02% (0.02% to 0.02%) | 114.02% (109.51% to 118.72%), then 0.89% (0.85% to 0.94%) | 47.46% (40.38% to 55.79%), then 12.77% (10.83% to 15.07%) |
| Leduc, 5 ranks | 119.57% (116.16% to 123.09%), then 0.01% (0.01% to 0.01%) | 102.09% (98.03% to 106.31%), then 0.38% (0.36% to 0.40%) | 37.51% (33.64% to 41.82%), then 10.00% (8.88% to 11.25%) |
| Leduc, 8 ranks | 110.14% (107.53% to 112.81%), then 0.01% (0.01% to 0.01%) | 86.43% (83.52% to 89.44%), then 0.22% (0.21% to 0.23%) | 31.44% (27.51% to 35.93%), then 12.03% (11.02% to 13.13%) |
| Leduc, 13 ranks | 110.87% (107.69% to 114.15%), then 0.01% (0.01% to 0.01%) | 67.06% (65.10% to 69.08%), then 0.13% (0.13% to 0.14%) | 32.84% (28.98% to 37.21%), then 11.67% (10.49% to 12.98%) |
| Leduc, 20 ranks | 103.83% (101.83% to 105.86%), then 0.01% (0.01% to 0.01%) | 53.45% (52.42% to 54.50%), then 0.09% (0.09% to 0.09%) | 40.98% (35.51% to 47.29%), then 12.94% (11.22% to 14.91%) |
| Liar's Dice, 3 sides | 126.03% (122.10% to 130.08%), then 0.00% (0.00% to 0.00%) | 93.62% (90.79% to 96.54%), then 0.04% (0.04% to 0.05%) | 45.87% (41.92% to 50.20%), then 2.63% (1.91% to 3.60%) |
| Liar's Dice, 4 sides | 115.81% (114.16% to 117.48%), then 0.01% (0.01% to 0.01%) | 95.39% (93.18% to 97.65%), then 0.41% (0.38% to 0.44%) | 58.98% (56.24% to 61.86%), then 19.75% (19.10% to 20.42%) |
| Liar's Dice, 5 sides | 113.30% (112.13% to 114.48%), then 0.01% (0.01% to 0.01%) | 89.55% (88.23% to 90.88%), then 0.31% (0.30% to 0.32%) | 65.04% (62.01% to 68.22%), then 27.87% (26.40% to 29.42%) |
| Goofspiel, 4 cards | 120.70% (117.30% to 124.20%), then 0.02% (0.01% to 0.03%) | 94.79% (86.88% to 103.41%), then 0.39% (0.35% to 0.44%) | 62.86% (58.14% to 67.97%), then 16.22% (14.19% to 18.53%) |
| Goofspiel, 5 cards | 114.04% (111.93% to 116.19%), then 0.04% (0.04% to 0.05%) | 89.07% (84.06% to 94.38%), then 0.52% (0.49% to 0.56%) | 92.74% (86.69% to 99.21%), then 55.99% (51.61% to 60.73%) |

## Weak bots: how much training is thinking worth? (1,024 steps)

**Thinking once**

| Game | Training | simple | resolving | max-margin | resolving with prior |
|---|---|---|---|---|---|
| Leduc, 3 ranks | full passes | 2.19 (2.06 to 2.33) | 1.22 (1.19 to 1.25) | 1.30 (1.26 to 1.33) | 1.64 (1.58 to 1.70) |
| Leduc, 3 ranks | sampled passes | 5.31 (4.21 to 6.70) | 1.75 (1.61 to 1.91) | 2.07 (1.82 to 2.35) | 3.47 (3.06 to 3.95) |
| Leduc, 3 ranks | neural networks | over 26.3 | 2.85 (2.11 to 3.86) | 3.65 (2.47 to 5.39) | over 26.3 |
| Leduc, 5 ranks | full passes | 1.79 (1.70 to 1.90) | 1.24 (1.22 to 1.26) | 1.38 (1.36 to 1.41) | 1.65 (1.59 to 1.71) |
| Leduc, 5 ranks | sampled passes | 5.55 (4.81 to 6.39) | 1.95 (1.85 to 2.07) | 2.58 (2.37 to 2.80) | 4.64 (4.11 to 5.24) |
| Leduc, 5 ranks | neural networks | over 31.4 | 1.61 (1.43 to 1.81) | 1.89 (1.63 to 2.20) | 9.50 (5.69 to 15.9) |
| Leduc, 8 ranks | full passes | 1.61 (1.54 to 1.68) | 1.19 (1.18 to 1.21) | 1.35 (1.33 to 1.37) | 1.51 (1.48 to 1.54) |
| Leduc, 8 ranks | sampled passes | 7.17 (6.36 to 8.09) | 1.92 (1.84 to 2.00) | 2.72 (2.57 to 2.89) | 4.30 (4.01 to 4.62) |
| Leduc, 8 ranks | neural networks | over 31.4 | 2.81 (1.83 to 4.32) | 3.22 (2.13 to 4.88) | over 31.4 |
| Leduc, 13 ranks | full passes | 1.46 (1.39 to 1.52) | 1.16 (1.14 to 1.17) | 1.31 (1.29 to 1.33) | 1.42 (1.38 to 1.46) |
| Leduc, 13 ranks | sampled passes | 7.29 (6.80 to 7.82) | 1.86 (1.80 to 1.92) | 2.64 (2.53 to 2.76) | 3.95 (3.76 to 4.15) |
| Leduc, 13 ranks | neural networks | not in every sample | 3.40 (2.54 to 4.55) | 4.45 (3.47 to 5.71) | 8.62 (5.56 to 13.3) |
| Leduc, 20 ranks | full passes | 1.48 (1.42 to 1.54) | 1.16 (1.14 to 1.17) | 1.31 (1.28 to 1.34) | 1.39 (1.36 to 1.43) |
| Leduc, 20 ranks | sampled passes | 6.60 (6.08 to 7.16) | 1.93 (1.89 to 1.97) | 2.86 (2.78 to 2.94) | 3.75 (3.59 to 3.92) |
| Leduc, 20 ranks | neural networks | over 30.2 | 2.25 (1.42 to 3.55) | 3.48 (2.29 to 5.30) | 5.90 (3.81 to 9.15) |
| Liar's Dice, 3 sides | full passes | 1.28 (1.16 to 1.41) | 1.22 (1.18 to 1.25) | 1.37 (1.32 to 1.42) | 1.40 (1.33 to 1.46) |
| Liar's Dice, 3 sides | sampled passes | 1.30 (1.00 to 1.68) | 1.50 (1.38 to 1.62) | 2.08 (1.82 to 2.37) | 1.99 (1.81 to 2.18) |
| Liar's Dice, 3 sides | neural networks | 1.41 (0.495 to 4.02) | 1.64 (1.25 to 2.13) | 2.52 (1.93 to 3.29) | 2.48 (2.04 to 3.01) |
| Liar's Dice, 4 sides | full passes | 1.04 (0.929 to 1.17) | 1.14 (1.12 to 1.16) | 1.66 (1.59 to 1.74) | 1.56 (1.52 to 1.60) |
| Liar's Dice, 4 sides | sampled passes | 1.24 (0.890 to 1.72) | 1.34 (1.29 to 1.39) | 3.71 (3.36 to 4.11) | 3.45 (3.02 to 3.93) |
| Liar's Dice, 4 sides | neural networks | 0.634 (0.255 to 1.58) | 1.60 (1.30 to 1.97) | over 2.04 | over 2.04 |
| Liar's Dice, 5 sides | full passes | 1.23 (1.15 to 1.31) | 1.10 (1.09 to 1.11) | 1.56 (1.51 to 1.61) | 1.55 (1.50 to 1.60) |
| Liar's Dice, 5 sides | sampled passes | 1.72 (1.29 to 2.30) | 1.42 (1.36 to 1.49) | 4.30 (3.93 to 4.70) | 4.18 (3.95 to 4.43) |
| Liar's Dice, 5 sides | neural networks | never this strong | never this strong | never this strong | never this strong |
| Goofspiel, 4 cards | full passes | 1.32 (1.16 to 1.50) | 1.17 (1.09 to 1.25) | 1.16 (1.08 to 1.24) | 1.36 (1.23 to 1.51) |
| Goofspiel, 4 cards | sampled passes | 3.69 (2.35 to 5.80) | 2.06 (1.65 to 2.58) | 2.18 (1.63 to 2.91) | 4.22 (2.81 to 6.33) |
| Goofspiel, 4 cards | neural networks | over 6.32 | 3.68 (2.45 to 5.52) | 3.31 (1.77 to 6.22) | over 6.32 |
| Goofspiel, 5 cards | full passes | 1.96 (1.83 to 2.09) | 1.02 (1.01 to 1.02) | 1.23 (1.19 to 1.27) | 1.78 (1.69 to 1.88) |
| Goofspiel, 5 cards | sampled passes | 11.9 (9.69 to 14.7) | 1.09 (1.06 to 1.12) | 2.51 (2.11 to 2.98) | 8.24 (6.86 to 9.90) |
| Goofspiel, 5 cards | neural networks | never this strong | never this strong | never this strong | never this strong |

**Thinking every move**

| Game | Training | simple | resolving | max-margin | resolving with prior | one-step |
|---|---|---|---|---|---|---|
| Leduc, 3 ranks | full passes | 0.965 (0.896 to 1.04) | 1.27 (1.24 to 1.30) | 1.30 (1.27 to 1.34) | 1.55 (1.50 to 1.60) | 1.03 (1.03 to 1.03) |
| Leduc, 3 ranks | sampled passes | 0.771 (0.661 to 0.899) | 1.79 (1.65 to 1.94) | 2.04 (1.81 to 2.30) | 2.85 (2.53 to 3.20) | 1.07 (1.06 to 1.09) |
| Leduc, 3 ranks | neural networks | 0.623 (0.484 to 0.800) | 2.30 (1.73 to 3.05) | 2.88 (2.11 to 3.92) | 5.11 (3.19 to 8.18) | 1.12 (1.05 to 1.20) |
| Leduc, 5 ranks | full passes | 0.907 (0.846 to 0.973) | 1.26 (1.24 to 1.28) | 1.37 (1.34 to 1.39) | 1.51 (1.47 to 1.56) | 1.02 (1.02 to 1.02) |
| Leduc, 5 ranks | sampled passes | 1.12 (0.956 to 1.31) | 2.02 (1.91 to 2.13) | 2.47 (2.30 to 2.65) | 3.65 (3.35 to 3.99) | 1.10 (1.08 to 1.12) |
| Leduc, 5 ranks | neural networks | 0.973 (0.715 to 1.32) | 1.66 (1.50 to 1.84) | 1.76 (1.55 to 2.00) | 3.61 (2.62 to 4.97) | 1.09 (1.07 to 1.11) |
| Leduc, 8 ranks | full passes | 0.955 (0.909 to 1.00) | 1.23 (1.21 to 1.24) | 1.34 (1.32 to 1.36) | 1.43 (1.40 to 1.46) | 1.02 (1.02 to 1.03) |
| Leduc, 8 ranks | sampled passes | 1.13 (1.07 to 1.18) | 2.05 (1.97 to 2.14) | 2.63 (2.50 to 2.77) | 3.58 (3.39 to 3.77) | 1.09 (1.08 to 1.10) |
| Leduc, 8 ranks | neural networks | 0.719 (0.607 to 0.853) | 3.05 (1.95 to 4.77) | 3.23 (2.13 to 4.91) | 6.21 (3.42 to 11.3) | 1.16 (0.989 to 1.37) |
| Leduc, 13 ranks | full passes | 0.910 (0.878 to 0.944) | 1.19 (1.18 to 1.21) | 1.30 (1.28 to 1.32) | 1.36 (1.33 to 1.38) | 1.02 (1.02 to 1.03) |
| Leduc, 13 ranks | sampled passes | 1.40 (1.33 to 1.48) | 2.03 (1.96 to 2.09) | 2.64 (2.53 to 2.75) | 3.41 (3.26 to 3.57) | 1.08 (1.08 to 1.09) |
| Leduc, 13 ranks | neural networks | 0.721 (0.534 to 0.974) | 3.56 (2.74 to 4.62) | 4.16 (3.23 to 5.37) | 6.37 (4.19 to 9.66) | 1.05 (1.03 to 1.08) |
| Leduc, 20 ranks | full passes | 0.893 (0.865 to 0.921) | 1.19 (1.17 to 1.21) | 1.30 (1.27 to 1.33) | 1.34 (1.30 to 1.37) | 1.02 (1.02 to 1.03) |
| Leduc, 20 ranks | sampled passes | 1.20 (1.16 to 1.24) | 2.20 (2.14 to 2.26) | 2.86 (2.78 to 2.95) | 3.38 (3.27 to 3.49) | 1.08 (1.08 to 1.09) |
| Leduc, 20 ranks | neural networks | 0.678 (0.289 to 1.59) | 2.45 (1.53 to 3.92) | 3.14 (2.10 to 4.70) | 4.68 (2.69 to 8.13) | 1.08 (1.01 to 1.16) |
| Liar's Dice, 3 sides | full passes | 1.05 (0.961 to 1.15) | 1.19 (1.15 to 1.22) | 1.33 (1.28 to 1.37) | 1.30 (1.25 to 1.35) | 1.09 (1.07 to 1.11) |
| Liar's Dice, 3 sides | sampled passes | 0.939 (0.750 to 1.18) | 1.43 (1.34 to 1.53) | 1.93 (1.70 to 2.18) | 1.71 (1.58 to 1.86) | 1.19 (1.15 to 1.22) |
| Liar's Dice, 3 sides | neural networks | 0.633 (0.255 to 1.57) | 1.44 (1.06 to 1.95) | 2.28 (1.74 to 2.99) | 1.95 (1.53 to 2.48) | 1.09 (0.996 to 1.19) |
| Liar's Dice, 4 sides | full passes | 0.685 (0.632 to 0.742) | 1.21 (1.19 to 1.23) | 1.68 (1.61 to 1.74) | 1.44 (1.41 to 1.47) | 1.05 (1.04 to 1.05) |
| Liar's Dice, 4 sides | sampled passes | 0.373 (0.284 to 0.490) | 1.53 (1.46 to 1.60) | 3.80 (3.46 to 4.17) | 2.39 (2.18 to 2.62) | 1.11 (1.10 to 1.13) |
| Liar's Dice, 4 sides | neural networks | 0.0339 (0.0157 to 0.0733) | 1.69 (1.37 to 2.09) | over 2.04 | over 2.04 | 1.04 (0.959 to 1.14) |
| Liar's Dice, 5 sides | full passes | 0.900 (0.849 to 0.954) | 1.16 (1.14 to 1.17) | 1.63 (1.57 to 1.69) | 1.41 (1.37 to 1.44) | 1.06 (1.05 to 1.07) |
| Liar's Dice, 5 sides | sampled passes | 0.687 (0.560 to 0.843) | 1.65 (1.56 to 1.75) | 4.98 (4.55 to 5.44) | 2.95 (2.83 to 3.07) | 1.22 (1.20 to 1.25) |
| Liar's Dice, 5 sides | neural networks | never this strong | never this strong | never this strong | never this strong | never this strong |
| Goofspiel, 4 cards | full passes | 1.32 (1.16 to 1.50) | 1.17 (1.09 to 1.25) | 1.17 (1.09 to 1.26) | 1.36 (1.23 to 1.51) | 1.03 (1.01 to 1.05) |
| Goofspiel, 4 cards | sampled passes | 3.22 (2.01 to 5.15) | 2.07 (1.66 to 2.59) | 2.26 (1.67 to 3.06) | 4.22 (2.81 to 6.34) | 1.06 (0.988 to 1.14) |
| Goofspiel, 4 cards | neural networks | over 6.32 | 3.76 (2.57 to 5.51) | 3.36 (1.84 to 6.16) | over 6.32 | 0.982 (0.886 to 1.09) |
| Goofspiel, 5 cards | full passes | 1.20 (1.16 to 1.23) | 1.11 (1.10 to 1.13) | 1.32 (1.27 to 1.38) | 1.80 (1.70 to 1.90) | 1.02 (1.01 to 1.03) |
| Goofspiel, 5 cards | sampled passes | 2.26 (2.04 to 2.51) | 1.52 (1.39 to 1.65) | 3.18 (2.65 to 3.83) | 8.46 (7.01 to 10.2) | 0.977 (0.930 to 1.03) |
| Goofspiel, 5 cards | neural networks | never this strong | never this strong | never this strong | never this strong | never this strong |

## Passes of training after which thinking stops helping (1,024 steps)

For sampled training and networks, a pass means as many positions as one full pass visits. † means that the ratio crosses 1 more than once, so the interval is too narrow.

**Thinking once**

| Game | Training | simple | resolving | max-margin | resolving with prior |
|---|---|---|---|---|---|
| Leduc, 3 ranks | full passes | 30.9 (27.2 to 34.9) | 529 (494 to 565) | 926 (797 to 1,074) | 705 (628 to 791) |
| Leduc, 3 ranks | sampled passes | 144 (106 to 196) | always helped | always helped | always helped |
| Leduc, 3 ranks | neural networks | always helped | always helped | always helped | always helped |
| Leduc, 5 ranks | full passes | 56.5 (52.6 to 60.8) | 815 (780 to 852) | 921 (866 to 979) | 880 (828 to 935) |
| Leduc, 5 ranks | sampled passes | 343 (286 to 411) | always helped | always helped | always helped |
| Leduc, 5 ranks | neural networks | always helped | always helped | always helped | always helped |
| Leduc, 8 ranks | full passes | 86.7 (77.4 to 97.0) | 650 (598 to 706) | 792 (745 to 843) | 755 (677 to 842) |
| Leduc, 8 ranks | sampled passes | 1,106 (745 to 1,643) | always helped | always helped | always helped |
| Leduc, 8 ranks | neural networks | always helped | always helped | always helped | always helped |
| Leduc, 13 ranks | full passes | 154 (139 to 172) | 591 (554 to 631) | 741 (690 to 795) | 623 (581 to 667) |
| Leduc, 13 ranks | sampled passes | 2,347 (1,569 to 3,509) | always helped | always helped | always helped |
| Leduc, 13 ranks | neural networks | always helped | always helped | always helped | always helped |
| Leduc, 20 ranks | full passes | 117 (88.0 to 155) | 769 (738 to 802) | 864 (828 to 903) | 787 (764 to 810) |
| Leduc, 20 ranks | sampled passes | 1,506 (1,304 to 1,739) | always helped | always helped | always helped |
| Leduc, 20 ranks | neural networks | always helped | always helped | always helped | always helped |
| Liar's Dice, 3 sides | full passes | not in every sample | 954 (893 to 1,019) | 999 (938 to 1,063) | always helped |
| Liar's Dice, 3 sides | sampled passes | 9.53 (5.27 to 17.2) | always helped | always helped | always helped |
| Liar's Dice, 3 sides | neural networks | 2,133 (1,107 to 4,112) | always helped | always helped | always helped |
| Liar's Dice, 4 sides | full passes | 8.50 (6.37 to 11.3) | 376 (308 to 459) | 437 (389 to 492) | 413 (382 to 447) |
| Liar's Dice, 4 sides | sampled passes | 12.1 (7.06 to 20.7) | always helped | always helped | always helped |
| Liar's Dice, 4 sides | neural networks | hurt from the start | always helped | always helped | always helped |
| Liar's Dice, 5 sides | full passes | 9.88 (8.73 to 11.2) | 218 (179 to 265) | 353 (332 to 376) | 357 (329 to 387) |
| Liar's Dice, 5 sides | sampled passes | 7.26 (5.22 to 10.1) | always helped | always helped | always helped |
| Liar's Dice, 5 sides | neural networks | always helped | always helped | always helped | always helped |
| Goofspiel, 4 cards | full passes | not in every sample | always helped | always helped | always helped |
| Goofspiel, 4 cards | sampled passes | always helped | always helped | always helped | always helped |
| Goofspiel, 4 cards | neural networks | always helped | always helped | always helped | always helped |
| Goofspiel, 5 cards | full passes | 207 (183 to 233) | 28.6 (24.2 to 33.8) | 575 (506 to 654) | 272 (240 to 309) |
| Goofspiel, 5 cards | sampled passes | always helped | 41.5 (26.0 to 66.3) | always helped | always helped |
| Goofspiel, 5 cards | neural networks | always helped | always helped | always helped | always helped |

**Thinking every move**

| Game | Training | simple | resolving | max-margin | resolving with prior | one-step |
|---|---|---|---|---|---|---|
| Leduc, 3 ranks | full passes | 8.99 (8.32 to 9.72) | 626 (568 to 690) | 841 (764 to 926) | 754 (673 to 845) | 142 (88.6 to 227) |
| Leduc, 3 ranks | sampled passes | 10.0 (8.33 to 12.0) | always helped | always helped | always helped | 1,236 (484 to 3,160) |
| Leduc, 3 ranks | neural networks | 171 (124 to 237) | always helped | always helped | always helped | always helped |
| Leduc, 5 ranks | full passes | 6.48 (6.10 to 6.89) | 776 (734 to 819) | 807 (767 to 850) | 799 (748 to 853) | not in every sample |
| Leduc, 5 ranks | sampled passes | 3.98 (3.17 to 5.01) | always helped | always helped | always helped | 781 (545 to 1,118) |
| Leduc, 5 ranks | neural networks | 55.8 (38.8 to 80.4) | always helped | always helped | always helped | always helped |
| Leduc, 8 ranks | full passes | 5.81 (5.35 to 6.31) | 760 (678 to 853) | 813 (763 to 866) | 797 (741 to 858) | 299 (251 to 357) |
| Leduc, 8 ranks | sampled passes | 1.57 (1.46 to 1.70) | always helped | always helped | always helped | always helped |
| Leduc, 8 ranks | neural networks | 8.56 (6.02 to 12.2) | always helped | always helped | always helped | always helped |
| Leduc, 13 ranks | full passes | 5.39 (5.16 to 5.62) | 659 (617 to 703) | 713 (666 to 763) | 664 (623 to 709) | 433 (381 to 492) |
| Leduc, 13 ranks | sampled passes | 0.997 (0.952 to 1.04) | always helped | always helped | always helped | always helped |
| Leduc, 13 ranks | neural networks | 2.12 (1.74 to 2.58) | always helped | always helped | always helped | always helped |
| Leduc, 20 ranks | full passes | 5.07 (4.85 to 5.29) | 759 (710 to 811) | 766 (725 to 809) | 774 (745 to 804) | 313 (250 to 392) |
| Leduc, 20 ranks | sampled passes | 0.506 (0.464 to 0.552) | always helped | always helped | always helped | 289 (94.8 to 880) |
| Leduc, 20 ranks | neural networks | 0.659 (0.452 to 0.963) | always helped | always helped | always helped | always helped |
| Liar's Dice, 3 sides | full passes | 14.1 (0.00680 to 29,139) † | 1,005 (932 to 1,085) | 952 (892 to 1,017) | 985 (914 to 1,060) | 74.8 (9.85 to 569) |
| Liar's Dice, 3 sides | sampled passes | 4.95 (2.64 to 9.28) | always helped | always helped | always helped | always helped |
| Liar's Dice, 3 sides | neural networks | 161 (84.3 to 308) | always helped | always helped | always helped | not in every sample |
| Liar's Dice, 4 sides | full passes | 2.65 (2.14 to 3.27) | 308 (277 to 343) | 339 (295 to 390) | 325 (295 to 359) | always helped |
| Liar's Dice, 4 sides | sampled passes | 1.12 (0.836 to 1.50) | always helped | always helped | always helped | 1,079 (217 to 5,360) † |
| Liar's Dice, 4 sides | neural networks | hurt from the start | always helped | always helped | always helped | 1,183 (176 to 7,935) † |
| Liar's Dice, 5 sides | full passes | 3.87 (2.82 to 5.30) | 380 (334 to 433) | 362 (337 to 389) | 345 (319 to 374) | 141 (119 to 167) † |
| Liar's Dice, 5 sides | sampled passes | 1.19 (0.810 to 1.75) | always helped | always helped | always helped | 575 (417 to 792) |
| Liar's Dice, 5 sides | neural networks | 3.90 (3.53 to 4.30) | always helped | always helped | always helped | 136 (95.3 to 195) |
| Goofspiel, 4 cards | full passes | 146 (136 to 156) | always helped | always helped | always helped | 33.4 (7.18 to 155) † |
| Goofspiel, 4 cards | sampled passes | always helped | always helped | always helped | always helped | 4.67 (2.35 to 9.28) |
| Goofspiel, 4 cards | neural networks | always helped | always helped | always helped | always helped | 3,111 (1,408 to 6,871) |
| Goofspiel, 5 cards | full passes | 17.5 (16.5 to 18.7) | 103 (85.9 to 124) | 387 (355 to 422) | 306 (277 to 338) | 48.4 (6.84 to 343) † |
| Goofspiel, 5 cards | sampled passes | 7.59 (6.74 to 8.56) | 514 (338 to 782) | always helped | always helped | 1.63 (0.614 to 4.34) |
| Goofspiel, 5 cards | neural networks | always helped | always helped | always helped | always helped | always helped |

## Strong bots: loss with thinking divided by loss without it (1,024 steps)

**Thinking once**

| Game | Training | simple | resolving | max-margin | resolving with prior |
|---|---|---|---|---|---|
| Leduc, 3 ranks | full passes | 24.3 (18.1 to 32.6) | 0.899 (0.866 to 0.934) | 0.687 (0.645 to 0.731) | 0.723 (0.679 to 0.770) |
| Leduc, 3 ranks | sampled passes | never this strong | never this strong | never this strong | never this strong |
| Leduc, 3 ranks | neural networks | never this strong | never this strong | never this strong | never this strong |
| Leduc, 5 ranks | full passes | 5.38 (4.68 to 6.20) | 0.707 (0.685 to 0.730) | 0.592 (0.569 to 0.617) | 0.577 (0.549 to 0.605) |
| Leduc, 5 ranks | sampled passes | never this strong | never this strong | never this strong | never this strong |
| Leduc, 5 ranks | neural networks | never this strong | never this strong | never this strong | never this strong |
| Leduc, 8 ranks | full passes | 2.68 (2.32 to 3.09) | 0.797 (0.778 to 0.816) | 0.687 (0.667 to 0.707) | 0.675 (0.655 to 0.696) |
| Leduc, 8 ranks | sampled passes | never this strong | never this strong | never this strong | never this strong |
| Leduc, 8 ranks | neural networks | never this strong | never this strong | never this strong | never this strong |
| Leduc, 13 ranks | full passes | 1.36 (1.25 to 1.47) | 0.811 (0.798 to 0.823) | 0.734 (0.720 to 0.749) | 0.771 (0.757 to 0.786) |
| Leduc, 13 ranks | sampled passes | never this strong | never this strong | never this strong | never this strong |
| Leduc, 13 ranks | neural networks | never this strong | never this strong | never this strong | never this strong |
| Leduc, 20 ranks | full passes | 1.67 (1.54 to 1.82) | 0.771 (0.759 to 0.784) | 0.697 (0.685 to 0.709) | 0.741 (0.729 to 0.754) |
| Leduc, 20 ranks | sampled passes | 1.38 (1.33 to 1.43) | 0.628 (0.618 to 0.638) | 0.495 (0.486 to 0.505) | 0.554 (0.542 to 0.565) |
| Leduc, 20 ranks | neural networks | never this strong | never this strong | never this strong | never this strong |
| Liar's Dice, 3 sides | full passes | 0.938 (0.519 to 1.69) | 0.755 (0.727 to 0.784) | 0.740 (0.707 to 0.775) | 0.699 (0.670 to 0.729) |
| Liar's Dice, 3 sides | sampled passes | 6.10 (1.56 to 23.9) | 0.785 (0.721 to 0.856) | 0.765 (0.702 to 0.834) | 0.743 (0.679 to 0.813) |
| Liar's Dice, 3 sides | neural networks | never this strong | never this strong | never this strong | never this strong |
| Liar's Dice, 4 sides | full passes | 48.5 (45.3 to 52.0) | 0.852 (0.828 to 0.877) | 0.821 (0.790 to 0.855) | 0.843 (0.815 to 0.872) |
| Liar's Dice, 4 sides | sampled passes | never this strong | never this strong | never this strong | never this strong |
| Liar's Dice, 4 sides | neural networks | never this strong | never this strong | never this strong | never this strong |
| Liar's Dice, 5 sides | full passes | 31.8 (20.4 to 49.4) | 0.996 (0.976 to 1.02) | 0.728 (0.692 to 0.767) | 0.712 (0.684 to 0.741) |
| Liar's Dice, 5 sides | sampled passes | never this strong | never this strong | never this strong | never this strong |
| Liar's Dice, 5 sides | neural networks | never this strong | never this strong | never this strong | never this strong |
| Goofspiel, 4 cards | full passes | 0.254 (0.157 to 0.409) | 1.01 (0.865 to 1.19) | 0.439 (0.287 to 0.672) | 0.445 (0.362 to 0.546) |
| Goofspiel, 4 cards | sampled passes | never this strong | never this strong | never this strong | never this strong |
| Goofspiel, 4 cards | neural networks | never this strong | never this strong | never this strong | never this strong |
| Goofspiel, 5 cards | full passes | 3.43 (2.50 to 4.70) | 1.96 (1.86 to 2.07) | 0.911 (0.840 to 0.987) | 1.67 (1.58 to 1.76) |
| Goofspiel, 5 cards | sampled passes | never this strong | never this strong | never this strong | never this strong |
| Goofspiel, 5 cards | neural networks | never this strong | never this strong | never this strong | never this strong |

**Thinking every move**

| Game | Training | simple | resolving | max-margin | resolving with prior | one-step |
|---|---|---|---|---|---|---|
| Leduc, 3 ranks | full passes | 336 (310 to 364) | 0.851 (0.819 to 0.884) | 0.724 (0.688 to 0.761) | 0.719 (0.667 to 0.776) | 1.16 (1.01 to 1.33) |
| Leduc, 3 ranks | sampled passes | never this strong | never this strong | never this strong | never this strong | never this strong |
| Leduc, 3 ranks | neural networks | never this strong | never this strong | never this strong | never this strong | never this strong |
| Leduc, 5 ranks | full passes | 189 (177 to 202) | 0.697 (0.673 to 0.721) | 0.624 (0.599 to 0.650) | 0.616 (0.590 to 0.643) | 0.974 (0.961 to 0.987) |
| Leduc, 5 ranks | sampled passes | never this strong | never this strong | never this strong | never this strong | never this strong |
| Leduc, 5 ranks | neural networks | never this strong | never this strong | never this strong | never this strong | never this strong |
| Leduc, 8 ranks | full passes | 227 (216 to 239) | 0.765 (0.746 to 0.785) | 0.682 (0.664 to 0.700) | 0.663 (0.643 to 0.684) | 0.997 (0.994 to 1.00) |
| Leduc, 8 ranks | sampled passes | never this strong | never this strong | never this strong | never this strong | never this strong |
| Leduc, 8 ranks | neural networks | never this strong | never this strong | never this strong | never this strong | never this strong |
| Leduc, 13 ranks | full passes | 231 (223 to 239) | 0.776 (0.764 to 0.787) | 0.735 (0.722 to 0.749) | 0.746 (0.732 to 0.759) | 0.997 (0.995 to 0.999) |
| Leduc, 13 ranks | sampled passes | never this strong | never this strong | never this strong | never this strong | never this strong |
| Leduc, 13 ranks | neural networks | never this strong | never this strong | never this strong | never this strong | never this strong |
| Leduc, 20 ranks | full passes | 242 (237 to 247) | 0.761 (0.749 to 0.774) | 0.712 (0.700 to 0.725) | 0.726 (0.713 to 0.739) | 0.997 (0.996 to 0.999) |
| Leduc, 20 ranks | sampled passes | 228 (224 to 232) | 0.641 (0.629 to 0.654) | 0.552 (0.541 to 0.563) | 0.573 (0.558 to 0.588) | 1.01 (1.00 to 1.01) |
| Leduc, 20 ranks | neural networks | never this strong | never this strong | never this strong | never this strong | never this strong |
| Liar's Dice, 3 sides | full passes | 1.21 (0.685 to 2.13) | 0.773 (0.745 to 0.803) | 0.763 (0.732 to 0.795) | 0.733 (0.704 to 0.764) | 1.03 (0.776 to 1.37) |
| Liar's Dice, 3 sides | sampled passes | 7.09 (1.91 to 26.3) | 0.806 (0.739 to 0.879) | 0.790 (0.722 to 0.865) | 0.794 (0.727 to 0.866) | 0.894 (0.821 to 0.973) |
| Liar's Dice, 3 sides | neural networks | never this strong | never this strong | never this strong | never this strong | never this strong |
| Liar's Dice, 4 sides | full passes | 135 (121 to 150) | 0.859 (0.831 to 0.888) | 0.866 (0.834 to 0.899) | 0.846 (0.820 to 0.873) | 0.973 (0.968 to 0.979) |
| Liar's Dice, 4 sides | sampled passes | never this strong | never this strong | never this strong | never this strong | never this strong |
| Liar's Dice, 4 sides | neural networks | never this strong | never this strong | never this strong | never this strong | never this strong |
| Liar's Dice, 5 sides | full passes | 148 (133 to 166) | 0.860 (0.830 to 0.890) | 0.715 (0.677 to 0.754) | 0.759 (0.726 to 0.793) | 1.13 (1.06 to 1.20) |
| Liar's Dice, 5 sides | sampled passes | never this strong | never this strong | never this strong | never this strong | never this strong |
| Liar's Dice, 5 sides | neural networks | never this strong | never this strong | never this strong | never this strong | never this strong |
| Goofspiel, 4 cards | full passes | 11.3 (5.29 to 24.1) | 1.01 (0.865 to 1.18) | 0.438 (0.286 to 0.670) | 0.443 (0.355 to 0.552) | 1.41 (1.11 to 1.81) |
| Goofspiel, 4 cards | sampled passes | never this strong | never this strong | never this strong | never this strong | never this strong |
| Goofspiel, 4 cards | neural networks | never this strong | never this strong | never this strong | never this strong | never this strong |
| Goofspiel, 5 cards | full passes | 113 (113 to 113) | 2.24 (2.14 to 2.34) | 1.35 (1.25 to 1.46) | 1.70 (1.56 to 1.86) | 1.54 (1.32 to 1.79) |
| Goofspiel, 5 cards | sampled passes | never this strong | never this strong | never this strong | never this strong | never this strong |
| Goofspiel, 5 cards | neural networks | never this strong | never this strong | never this strong | never this strong | never this strong |

## Networks: positions against arithmetic

A network does far more arithmetic for each position than CFR+ does. Counted in arithmetic, its training costs more, so thinking pays for more hands. Weak bots, simple thinking once.

| Game | Arithmetic per position, network | The same, thinking | Break-even hands, by positions | By arithmetic |
|---|---|---|---|---|
| Leduc, 3 ranks | 14,828 (14,772 to 14,884) | 3.14 | 263 (168 to 412) | 1,238,847 (790,847 to 1,940,631) |
| Leduc, 5 ranks | 15,907 (15,862 to 15,953) | 2.26 | 987 (445 to 2,189) | 6,951,398 (3,134,221 to 15,417,523) |
| Leduc, 8 ranks | 16,422 (16,356 to 16,489) | 1.84 | 301 (150 to 602) | 2,691,504 (1,344,370 to 5,388,539) |
| Leduc, 13 ranks | 16,935 (16,895 to 16,975) | 1.58 | 117 (71.3 to 192) | 1,252,317 (762,222 to 2,057,534) |
| Leduc, 20 ranks | 17,254 (17,196 to 17,312) | 1.45 | 54.0 (26.8 to 109) | 643,631 (319,449 to 1,296,795) |
| Liar's Dice, 3 sides | 16,524 (16,452 to 16,597) | 2.73 | 39.0 (0.0257 to 59,020) | 236,066 (156 to 357,631,379) |
| Liar's Dice, 4 sides | 11,376 (11,307 to 11,446) | 2.31 | never pays |  |
| Liar's Dice, 5 sides | 9,311 (9,210 to 9,413) | 2.05 | not reached |  |
| Goofspiel, 4 cards | 10,265 (10,264 to 10,266) | 5.15 | 826 (202 to 3,384) | 1,647,564 (402,074 to 6,751,169) |
| Goofspiel, 5 cards | 3,089 (3,087 to 3,091) | 3.72 | not reached |  |
