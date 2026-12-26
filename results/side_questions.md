# The side questions

Made by `scripts/side_questions.py`. Reported, not scored. Full training passes, 20 random starts, 95% intervals in brackets. The plan scores the games with a star. The locked games were run last, after the prediction was on GitHub.

## What does safety cost?

Worth for weak bots after 1,024 steps. The share is how much of the *extra* training that simple thinking is worth the safe kind keeps. There is no share where simple thinking is not clearly worth extra training (its interval reaches 1).

| Game | Simple | Resolving, share kept | Max-margin, share kept | Resolving with prior, share kept |
|---|---|---|---|---|
| Leduc, 3 ranks | 2.19 (2.06 to 2.33) | 1.22 (1.19 to 1.25), 19% (15% to 22%) | 1.30 (1.26 to 1.33), 25% (21% to 29%) | 1.64 (1.58 to 1.70), 54% (47% to 61%) |
| Leduc, 4 ranks * | 1.84 (1.74 to 1.95) | 1.23 (1.21 to 1.25), 27% (25% to 29%) | 1.35 (1.31 to 1.38), 42% (37% to 46%) | 1.64 (1.58 to 1.71), 77% (70% to 84%) |
| Leduc, 5 ranks | 1.79 (1.70 to 1.90) | 1.24 (1.22 to 1.26), 30% (27% to 33%) | 1.38 (1.36 to 1.41), 48% (44% to 53%) | 1.65 (1.59 to 1.71), 82% (77% to 87%) |
| Leduc, 6 ranks * | 1.70 (1.60 to 1.81) | 1.20 (1.18 to 1.23), 29% (26% to 32%) | 1.35 (1.33 to 1.38), 50% (44% to 57%) | 1.57 (1.51 to 1.64), 82% (74% to 90%) |
| Leduc, 8 ranks | 1.61 (1.54 to 1.68) | 1.19 (1.18 to 1.21), 32% (28% to 35%) | 1.35 (1.33 to 1.37), 58% (51% to 64%) | 1.51 (1.48 to 1.54), 83% (75% to 91%) |
| Leduc, 10 ranks * | 1.57 (1.51 to 1.63) | 1.18 (1.16 to 1.21), 32% (28% to 36%) | 1.34 (1.32 to 1.36), 60% (53% to 67%) | 1.48 (1.44 to 1.52), 84% (74% to 94%) |
| Leduc, 13 ranks | 1.46 (1.39 to 1.52) | 1.16 (1.14 to 1.17), 34% (30% to 39%) | 1.31 (1.29 to 1.33), 67% (57% to 77%) | 1.42 (1.38 to 1.46), 92% (80% to 103%) |
| Leduc, 16 ranks * | 1.48 (1.39 to 1.57) | 1.17 (1.14 to 1.20), 35% (32% to 39%) | 1.33 (1.29 to 1.36), 68% (59% to 76%) | 1.42 (1.36 to 1.48), 88% (80% to 96%) |
| Leduc, 20 ranks (locked) | 1.48 (1.42 to 1.54) | 1.16 (1.14 to 1.17), 33% (29% to 36%) | 1.31 (1.28 to 1.34), 65% (55% to 75%) | 1.39 (1.36 to 1.43), 82% (73% to 92%) |
| Liar's Dice, 3 sides * | 1.28 (1.16 to 1.41) | 1.22 (1.18 to 1.25), 78% (45% to 111%) | 1.37 (1.32 to 1.42), 132% (76% to 189%) | 1.40 (1.33 to 1.46), 141% (84% to 199%) |
| Liar's Dice, 4 sides * | 1.04 (0.929 to 1.17) | 1.14 (1.12 to 1.16), no share | 1.66 (1.59 to 1.74), no share | 1.56 (1.52 to 1.60), no share |
| Liar's Dice, 5 sides * | 1.23 (1.15 to 1.31) | 1.10 (1.09 to 1.11), 44% (27% to 62%) | 1.56 (1.51 to 1.61), 245% (151% to 340%) | 1.55 (1.50 to 1.60), 240% (149% to 332%) |
| Liar's Dice, 6 sides (locked) | 1.27 (1.22 to 1.33) | 1.10 (1.09 to 1.11), 38% (30% to 45%) | 1.42 (1.39 to 1.44), 151% (120% to 182%) | 1.53 (1.50 to 1.56), 193% (156% to 230%) |
| Goofspiel, 4 cards * | 1.32 (1.16 to 1.50) | 1.17 (1.09 to 1.25), 53% (37% to 69%) | 1.16 (1.08 to 1.24), 50% (34% to 66%) | 1.36 (1.23 to 1.51), 114% (85% to 144%) |
| Goofspiel, 5 cards (locked) | 1.96 (1.83 to 2.09) | 1.02 (1.01 to 1.02), 2% (1% to 2%) | 1.23 (1.19 to 1.27), 24% (20% to 28%) | 1.78 (1.69 to 1.88), 82% (81% to 84%) |

**Thinking every move**

| Game | Simple | Resolving, share kept | Max-margin, share kept | Resolving with prior, share kept |
|---|---|---|---|---|
| Leduc, 3 ranks | 0.965 (0.896 to 1.04) | 1.27 (1.24 to 1.30), no share | 1.30 (1.27 to 1.34), no share | 1.55 (1.50 to 1.60), no share |
| Leduc, 4 ranks * | 0.983 (0.913 to 1.06) | 1.26 (1.24 to 1.28), no share | 1.34 (1.31 to 1.37), no share | 1.54 (1.49 to 1.58), no share |
| Leduc, 5 ranks | 0.907 (0.846 to 0.973) | 1.26 (1.24 to 1.28), no share | 1.37 (1.34 to 1.39), no share | 1.51 (1.47 to 1.56), no share |
| Leduc, 6 ranks * | 0.856 (0.811 to 0.902) | 1.23 (1.22 to 1.25), no share | 1.34 (1.32 to 1.37), no share | 1.46 (1.42 to 1.49), no share |
| Leduc, 8 ranks | 0.955 (0.909 to 1.00) | 1.23 (1.21 to 1.24), no share | 1.34 (1.32 to 1.36), no share | 1.43 (1.40 to 1.46), no share |
| Leduc, 10 ranks * | 0.953 (0.912 to 0.996) | 1.22 (1.20 to 1.23), no share | 1.33 (1.31 to 1.35), no share | 1.40 (1.37 to 1.43), no share |
| Leduc, 13 ranks | 0.910 (0.878 to 0.944) | 1.19 (1.18 to 1.21), no share | 1.30 (1.28 to 1.32), no share | 1.36 (1.33 to 1.38), no share |
| Leduc, 16 ranks * | 0.897 (0.867 to 0.928) | 1.20 (1.18 to 1.23), no share | 1.32 (1.28 to 1.35), no share | 1.36 (1.31 to 1.41), no share |
| Leduc, 20 ranks (locked) | 0.893 (0.865 to 0.921) | 1.19 (1.17 to 1.21), no share | 1.30 (1.27 to 1.33), no share | 1.34 (1.30 to 1.37), no share |
| Liar's Dice, 3 sides * | 1.05 (0.961 to 1.15) | 1.19 (1.15 to 1.22), no share | 1.33 (1.28 to 1.37), no share | 1.30 (1.25 to 1.35), no share |
| Liar's Dice, 4 sides * | 0.685 (0.632 to 0.742) | 1.21 (1.19 to 1.23), no share | 1.68 (1.61 to 1.74), no share | 1.44 (1.41 to 1.47), no share |
| Liar's Dice, 5 sides * | 0.900 (0.849 to 0.954) | 1.16 (1.14 to 1.17), no share | 1.63 (1.57 to 1.69), no share | 1.41 (1.37 to 1.44), no share |
| Liar's Dice, 6 sides (locked) | 0.919 (0.891 to 0.948) | 1.14 (1.13 to 1.15), no share | 1.49 (1.46 to 1.52), no share | 1.37 (1.35 to 1.39), no share |
| Goofspiel, 4 cards * | 1.32 (1.16 to 1.50) | 1.17 (1.09 to 1.25), 53% (37% to 69%) | 1.17 (1.09 to 1.26), 53% (37% to 69%) | 1.36 (1.23 to 1.51), 115% (85% to 144%) |
| Goofspiel, 5 cards (locked) | 1.20 (1.16 to 1.23) | 1.11 (1.10 to 1.13), 57% (51% to 63%) | 1.32 (1.27 to 1.38), 162% (142% to 181%) | 1.80 (1.70 to 1.90), 402% (359% to 445%) |

## Where does safe thinking start to raise the loss?

Passes of training after which resolving no longer helps. If more steps move that point, the cause is too little thinking, not the method. † means that the ratio crosses 1 more than once, so the interval is too narrow.

**Thinking once**

| Game | 256 steps | 512 steps | 1,024 steps |
|---|---|---|---|
| Leduc, 3 ranks | 234 (210 to 260) | 346 (312 to 384) | 529 (494 to 565) |
| Leduc, 4 ranks * | 320 (299 to 342) | 550 (523 to 577) | 908 (858 to 961) |
| Leduc, 5 ranks | 265 (254 to 278) | 495 (462 to 531) | 815 (780 to 852) |
| Leduc, 6 ranks * | 223 (211 to 236) | 454 (429 to 481) | 802 (761 to 846) |
| Leduc, 8 ranks | 229 (214 to 244) | 410 (385 to 437) | 650 (598 to 706) |
| Leduc, 10 ranks * | 201 (193 to 210) | 421 (402 to 440) | 813 (775 to 853) |
| Leduc, 13 ranks | 181 (169 to 194) | 336 (317 to 357) | 591 (554 to 631) |
| Leduc, 16 ranks * | 214 (205 to 223) | 393 (377 to 409) | 652 (621 to 685) |
| Leduc, 20 ranks (locked) | 225 (216 to 233) | 420 (406 to 434) | 769 (738 to 802) |
| Liar's Dice, 3 sides * | 240 (225 to 255) | 476 (444 to 509) | 954 (893 to 1,019) |
| Liar's Dice, 4 sides * | 117 (108 to 127) | 192 (150 to 247) | 376 (308 to 459) |
| Liar's Dice, 5 sides * | 79.8 (74.4 to 85.5) | 145 (135 to 156) | 218 (179 to 265) |
| Liar's Dice, 6 sides (locked) | 74.6 (66.1 to 84.2) | 144 (135 to 153) | 229 (220 to 238) |
| Goofspiel, 4 cards * | 366 (206 to 650) | 794 (380 to 1,660) | always helped |
| Goofspiel, 5 cards (locked) | 18.0 (15.4 to 20.9) | 23.2 (18.8 to 28.7) | 28.6 (24.2 to 33.8) |

**Thinking every move**

| Game | 256 steps | 512 steps | 1,024 steps |
|---|---|---|---|
| Leduc, 3 ranks | 274 (259 to 289) | 426 (387 to 469) | 626 (568 to 690) |
| Leduc, 4 ranks * | 335 (312 to 359) | 587 (558 to 618) | 978 (915 to 1,044) |
| Leduc, 5 ranks | 253 (237 to 270) | 457 (429 to 487) | 776 (734 to 819) |
| Leduc, 6 ranks * | 216 (205 to 228) | 444 (417 to 473) | 817 (761 to 878) |
| Leduc, 8 ranks | 255 (237 to 274) | 455 (424 to 489) | 760 (678 to 853) |
| Leduc, 10 ranks * | 219 (209 to 229) | 435 (413 to 457) | 839 (800 to 880) |
| Leduc, 13 ranks | 203 (194 to 212) | 386 (370 to 403) | 659 (617 to 703) |
| Leduc, 16 ranks * | 221 (211 to 231) | 384 (363 to 407) | 629 (600 to 659) |
| Leduc, 20 ranks (locked) | 238 (229 to 248) | 446 (429 to 462) | 759 (710 to 811) |
| Liar's Dice, 3 sides * | 252 (235 to 271) | 501 (464 to 541) | 1,005 (932 to 1,085) |
| Liar's Dice, 4 sides * | 105 (99.3 to 110) | 193 (165 to 225) | 308 (277 to 343) |
| Liar's Dice, 5 sides * | 147 (140 to 154) | 256 (230 to 285) | 380 (334 to 433) |
| Liar's Dice, 6 sides (locked) | 198 (190 to 206) | 494 (444 to 550) | 833 (738 to 942) |
| Goofspiel, 4 cards * | 424 (345 to 521) | 793 (407 to 1,543) | always helped |
| Goofspiel, 5 cards (locked) | 45.7 (38.4 to 54.5) | 58.0 (51.4 to 65.4) | 103 (85.9 to 124) |

## Too little thinking, or a wrong belief?

Strong bots: loss with thinking divided by loss without it. Harm from too little thinking should shrink with more steps. Harm from a wrong belief should not.

**Thinking once**

| Game | Simple, 256 steps | Simple, 1,024 steps | Simple, 4,096 steps | Resolving, 256 steps | Resolving, 1,024 steps | Resolving, 4,096 steps |
|---|---|---|---|---|---|---|
| Leduc, 3 ranks | 21.7 (15.9 to 29.5) | 24.3 (18.1 to 32.6) | 25.1 (18.6 to 33.8) | 1.37 (1.29 to 1.45) | 0.899 (0.866 to 0.934) | 0.863 (0.834 to 0.893) |
| Leduc, 4 ranks * | 14.9 (13.1 to 17.0) | 9.86 (8.10 to 12.0) | 8.41 (6.90 to 10.3) | 0.933 (0.907 to 0.959) | 0.706 (0.676 to 0.738) | 0.699 (0.664 to 0.735) |
| Leduc, 5 ranks | 5.56 (5.00 to 6.18) | 5.38 (4.68 to 6.20) | 6.79 (6.24 to 7.40) | 0.924 (0.906 to 0.943) | 0.707 (0.685 to 0.730) | 0.702 (0.682 to 0.724) |
| Leduc, 6 ranks * | 2.25 (2.12 to 2.40) | 2.50 (2.32 to 2.70) | 2.78 (2.57 to 3.02) | 1.09 (1.06 to 1.12) | 0.789 (0.768 to 0.811) | 0.777 (0.759 to 0.796) |
| Leduc, 8 ranks | 2.71 (2.42 to 3.04) | 2.68 (2.32 to 3.09) | 3.00 (2.60 to 3.44) | 1.07 (1.05 to 1.09) | 0.797 (0.778 to 0.816) | 0.794 (0.776 to 0.812) |
| Leduc, 10 ranks * | 1.85 (1.71 to 2.01) | 1.62 (1.50 to 1.75) | 1.86 (1.70 to 2.03) | 1.17 (1.14 to 1.20) | 0.829 (0.817 to 0.841) | 0.837 (0.826 to 0.847) |
| Leduc, 13 ranks | 2.63 (2.31 to 3.00) | 1.36 (1.25 to 1.47) | 1.63 (1.50 to 1.77) | 1.17 (1.15 to 1.19) | 0.811 (0.798 to 0.823) | 0.809 (0.801 to 0.818) |
| Leduc, 16 ranks * | 2.58 (2.40 to 2.78) | 2.03 (1.90 to 2.17) | 2.16 (2.03 to 2.31) | 1.03 (1.01 to 1.05) | 0.794 (0.781 to 0.807) | 0.804 (0.793 to 0.815) |
| Leduc, 20 ranks (locked) | 3.90 (3.61 to 4.21) | 1.67 (1.54 to 1.82) | 1.85 (1.76 to 1.95) | 0.993 (0.975 to 1.01) | 0.771 (0.759 to 0.784) | 0.782 (0.771 to 0.792) |
| Liar's Dice, 3 sides * | 0.956 (0.531 to 1.72) | 0.938 (0.519 to 1.69) | 0.911 (0.503 to 1.65) | 0.756 (0.730 to 0.783) | 0.755 (0.727 to 0.784) | 0.768 (0.736 to 0.800) |
| Liar's Dice, 4 sides * | 47.2 (43.9 to 50.7) | 48.5 (45.3 to 52.0) | 48.5 (45.1 to 52.3) | 1.35 (1.29 to 1.41) | 0.852 (0.828 to 0.877) | 0.886 (0.864 to 0.908) |
| Liar's Dice, 5 sides * | 48.2 (37.9 to 61.4) | 31.8 (20.4 to 49.4) | 34.8 (24.7 to 48.9) | 1.81 (1.73 to 1.90) | 0.996 (0.976 to 1.02) | 0.916 (0.905 to 0.928) |
| Liar's Dice, 6 sides (locked) | 106 (95.7 to 118) | 102 (87.2 to 119) | 110 (96.0 to 126) | 1.90 (1.86 to 1.93) | 1.06 (1.04 to 1.08) | 0.985 (0.974 to 0.996) |
| Goofspiel, 4 cards * | 0.638 (0.303 to 1.34) | 0.254 (0.157 to 0.409) | 0.240 (0.146 to 0.396) | 0.688 (0.480 to 0.985) | 1.01 (0.865 to 1.19) | 0.850 (0.763 to 0.948) |
| Goofspiel, 5 cards (locked) | 80.4 (74.0 to 87.3) | 3.43 (2.50 to 4.70) | 3.43 (3.21 to 3.66) | 6.41 (6.19 to 6.64) | 1.96 (1.86 to 2.07) | 1.26 (1.22 to 1.29) |

**Thinking every move**

| Game | Simple, 256 steps | Simple, 1,024 steps | Simple, 4,096 steps | Resolving, 256 steps | Resolving, 1,024 steps | Resolving, 4,096 steps |
|---|---|---|---|---|---|---|
| Leduc, 3 ranks | 295 (254 to 343) | 336 (310 to 364) | 367 (344 to 392) | 1.22 (1.17 to 1.28) | 0.851 (0.819 to 0.884) | 0.821 (0.792 to 0.851) |
| Leduc, 4 ranks * | 149 (138 to 160) | 266 (254 to 279) | 268 (245 to 293) | 0.902 (0.878 to 0.926) | 0.682 (0.653 to 0.713) | 0.673 (0.640 to 0.708) |
| Leduc, 5 ranks | 162 (153 to 172) | 189 (177 to 202) | 249 (233 to 266) | 0.957 (0.935 to 0.979) | 0.697 (0.673 to 0.721) | 0.683 (0.659 to 0.709) |
| Leduc, 6 ranks * | 206 (197 to 216) | 243 (228 to 259) | 266 (249 to 284) | 1.11 (1.08 to 1.14) | 0.779 (0.760 to 0.799) | 0.763 (0.744 to 0.781) |
| Leduc, 8 ranks | 227 (215 to 239) | 227 (216 to 239) | 237 (223 to 253) | 1.01 (0.983 to 1.04) | 0.765 (0.746 to 0.785) | 0.773 (0.756 to 0.790) |
| Leduc, 10 ranks * | 196 (186 to 206) | 215 (207 to 225) | 224 (215 to 232) | 1.12 (1.10 to 1.15) | 0.809 (0.796 to 0.822) | 0.813 (0.801 to 0.825) |
| Leduc, 13 ranks | 271 (259 to 284) | 231 (223 to 239) | 190 (184 to 196) | 1.09 (1.08 to 1.11) | 0.776 (0.764 to 0.787) | 0.792 (0.783 to 0.801) |
| Leduc, 16 ranks * | 231 (226 to 236) | 219 (215 to 223) | 211 (207 to 215) | 1.01 (0.994 to 1.03) | 0.778 (0.767 to 0.790) | 0.793 (0.784 to 0.802) |
| Leduc, 20 ranks (locked) | 257 (249 to 264) | 242 (237 to 247) | 229 (224 to 236) | 0.957 (0.940 to 0.973) | 0.761 (0.749 to 0.774) | 0.779 (0.767 to 0.790) |
| Liar's Dice, 3 sides * | 1.22 (0.696 to 2.15) | 1.21 (0.685 to 2.13) | 1.21 (0.685 to 2.13) | 0.777 (0.747 to 0.808) | 0.773 (0.745 to 0.803) | 0.793 (0.762 to 0.825) |
| Liar's Dice, 4 sides * | 117 (108 to 128) | 135 (121 to 150) | 141 (124 to 159) | 1.51 (1.47 to 1.56) | 0.859 (0.831 to 0.888) | 0.895 (0.874 to 0.917) |
| Liar's Dice, 5 sides * | 164 (148 to 181) | 148 (133 to 166) | 169 (153 to 186) | 1.24 (1.20 to 1.28) | 0.860 (0.830 to 0.890) | 0.852 (0.819 to 0.886) |
| Liar's Dice, 6 sides (locked) | 207 (195 to 220) | 208 (193 to 225) | 215 (201 to 229) | 1.28 (1.26 to 1.29) | 0.865 (0.845 to 0.886) | 0.908 (0.896 to 0.919) |
| Goofspiel, 4 cards * | 59.8 (44.6 to 80.1) | 11.3 (5.29 to 24.1) | 0.710 (0.396 to 1.27) | 0.655 (0.432 to 0.992) | 1.01 (0.865 to 1.18) | 0.852 (0.766 to 0.948) |
| Goofspiel, 5 cards (locked) | 121 (115 to 128) | 113 (113 to 113) | 59.4 (59.0 to 59.7) | 7.66 (7.24 to 8.10) | 2.24 (2.14 to 2.34) | 1.24 (1.20 to 1.28) |

## What if the bot remembers everything?

Break-even hands suppose that the bot forgets its plans after each hand. A bot in a tiny game could keep them and pay for every plan only once. The last column of each kind is then the matching extra training divided by the cost of all plans, for the budget that looks best. Below 1, training is the cheaper way. Weak bots.

**Thinking once**

| Game | Simple: worth | Simple: break-even hands | Simple: if it remembers everything | Resolving: worth | Resolving: break-even hands | Resolving: if it remembers everything |
|---|---|---|---|---|---|---|
| Leduc, 3 ranks | 2.19 (2.06 to 2.33) | 8.17 (7.39 to 9.03) | 0.382 (0.351 to 0.416) | 1.22 (1.19 to 1.25) | 1.59 (1.36 to 1.87) | 0.0373 (0.0320 to 0.0435) |
| Leduc, 4 ranks * | 1.84 (1.74 to 1.95) | 9.05 (8.07 to 10.1) | 0.268 (0.244 to 0.294) | 1.23 (1.21 to 1.25) | 2.26 (1.98 to 2.57) | 0.0334 (0.0298 to 0.0373) |
| Leduc, 5 ranks | 1.79 (1.70 to 1.90) | 9.89 (8.65 to 11.3) | 0.230 (0.202 to 0.263) | 1.24 (1.22 to 1.26) | 2.64 (2.32 to 3.01) | 0.0307 (0.0272 to 0.0347) |
| Leduc, 6 ranks * | 1.70 (1.60 to 1.81) | 10.4 (8.89 to 12.2) | 0.201 (0.173 to 0.233) | 1.20 (1.18 to 1.23) | 2.49 (2.14 to 2.91) | 0.0240 (0.0209 to 0.0277) |
| Leduc, 8 ranks | 1.61 (1.54 to 1.68) | 12.2 (10.8 to 13.7) | 0.179 (0.159 to 0.200) | 1.19 (1.18 to 1.21) | 2.59 (2.32 to 2.89) | 0.0190 (0.0172 to 0.0210) |
| Leduc, 10 ranks * | 1.57 (1.51 to 1.63) | 14.0 (12.4 to 15.7) | 0.167 (0.150 to 0.186) | 1.18 (1.16 to 1.21) | 2.77 (2.34 to 3.28) | 0.0166 (0.0142 to 0.0193) |
| Leduc, 13 ranks | 1.46 (1.39 to 1.52) | 16.3 (14.4 to 18.4) | 0.150 (0.134 to 0.169) | 1.16 (1.14 to 1.17) | 2.69 (2.35 to 3.07) | 0.0124 (0.0109 to 0.0140) |
| Leduc, 16 ranks * | 1.48 (1.39 to 1.57) | 18.7 (15.3 to 22.9) | 0.143 (0.117 to 0.176) | 1.17 (1.14 to 1.20) | 3.51 (2.80 to 4.41) | 0.0134 (0.0107 to 0.0168) |
| Leduc, 20 ranks (locked) | 1.48 (1.42 to 1.54) | 23.6 (21.4 to 26.0) | 0.149 (0.135 to 0.164) | 1.16 (1.14 to 1.17) | 3.63 (3.04 to 4.34) | 0.0114 (0.00964 to 0.0136) |
| Liar's Dice, 3 sides * | 1.28 (1.16 to 1.41) | 0.715 (0.397 to 1.29) | 0.0996 (0.0540 to 0.184) | 1.22 (1.18 to 1.25) | 0.383 (0.321 to 0.458) | 0.0272 (0.0227 to 0.0324) |
| Liar's Dice, 4 sides * | 1.04 (0.929 to 1.17) | 0.223 (0.0875 to 0.568) | 0.0356 (0.0139 to 0.0910) | 1.14 (1.12 to 1.16) | 0.147 (0.117 to 0.185) | 0.0117 (0.00930 to 0.0147) |
| Liar's Dice, 5 sides * | 1.23 (1.15 to 1.31) | 0.717 (0.561 to 0.916) | 0.101 (0.0786 to 0.129) | 1.10 (1.09 to 1.11) | 0.146 (0.108 to 0.199) | 0.0103 (0.00768 to 0.0137) |
| Liar's Dice, 6 sides (locked) | 1.27 (1.22 to 1.33) | 1.17 (1.04 to 1.33) | 0.143 (0.127 to 0.162) | 1.10 (1.09 to 1.11) | 0.170 (0.139 to 0.208) | 0.0104 (0.00861 to 0.0125) |
| Goofspiel, 4 cards * | 1.32 (1.16 to 1.50) | 0.418 (0.281 to 0.621) | 0.130 (0.0876 to 0.193) | 1.17 (1.09 to 1.25) | 0.116 (0.0598 to 0.226) | 0.0181 (0.00936 to 0.0350) |
| Goofspiel, 5 cards (locked) | 1.96 (1.83 to 2.09) | 0.707 (0.615 to 0.811) | 0.225 (0.198 to 0.257) | 1.02 (1.01 to 1.02) | 0.00203 (0.00126 to 0.00326) | 0.000324 (0.000202 to 0.000518) |

**Thinking every move**

| Game | Simple: worth | Simple: break-even hands | Simple: if it remembers everything | Resolving: worth | Resolving: break-even hands | Resolving: if it remembers everything |
|---|---|---|---|---|---|---|
| Leduc, 3 ranks | 0.965 (0.896 to 1.04) | 2.63 (1.77 to 3.92) | 0.0371 (0.0248 to 0.0554) | 1.27 (1.24 to 1.30) | 2.53 (2.26 to 2.84) | 0.0324 (0.0290 to 0.0362) |
| Leduc, 4 ranks * | 0.983 (0.913 to 1.06) | 8.14 (6.52 to 10.2) | 0.0711 (0.0569 to 0.0888) | 1.26 (1.24 to 1.28) | 3.04 (2.76 to 3.36) | 0.0246 (0.0226 to 0.0267) |
| Leduc, 5 ranks | 0.907 (0.846 to 0.973) | 12.0 (10.6 to 13.6) | 0.0822 (0.0727 to 0.0929) | 1.26 (1.24 to 1.28) | 3.53 (3.16 to 3.96) | 0.0224 (0.0201 to 0.0248) |
| Leduc, 6 ranks * | 0.856 (0.811 to 0.902) | 10.3 (8.40 to 12.6) | 0.0586 (0.0480 to 0.0716) | 1.23 (1.22 to 1.25) | 3.44 (3.13 to 3.78) | 0.0181 (0.0167 to 0.0196) |
| Leduc, 8 ranks | 0.955 (0.909 to 1.00) | 14.9 (13.1 to 16.9) | 0.0644 (0.0567 to 0.0731) | 1.23 (1.21 to 1.24) | 4.01 (3.67 to 4.37) | 0.0161 (0.0148 to 0.0174) |
| Leduc, 10 ranks * | 0.953 (0.912 to 0.996) | 19.2 (16.9 to 21.8) | 0.0677 (0.0603 to 0.0761) | 1.22 (1.20 to 1.23) | 4.31 (3.91 to 4.76) | 0.0141 (0.0130 to 0.0153) |
| Leduc, 13 ranks | 0.910 (0.878 to 0.944) | 23.3 (20.2 to 26.8) | 0.0631 (0.0550 to 0.0725) | 1.19 (1.18 to 1.21) | 4.95 (4.55 to 5.38) | 0.0125 (0.0115 to 0.0136) |
| Leduc, 16 ranks * | 0.897 (0.867 to 0.928) | 26.9 (22.7 to 31.9) | 0.0605 (0.0508 to 0.0721) | 1.20 (1.18 to 1.23) | 6.20 (5.52 to 6.96) | 0.0130 (0.0116 to 0.0147) |
| Leduc, 20 ranks (locked) | 0.893 (0.865 to 0.921) | 30.0 (26.0 to 34.7) | 0.0557 (0.0482 to 0.0643) | 1.19 (1.17 to 1.21) | 6.61 (6.02 to 7.26) | 0.0115 (0.0104 to 0.0126) |
| Liar's Dice, 3 sides * | 1.05 (0.961 to 1.15) | 0.264 (0.0541 to 1.29) | 0.00842 (0.00166 to 0.0426) | 1.19 (1.15 to 1.22) | 0.511 (0.434 to 0.602) | 0.0162 (0.0137 to 0.0192) |
| Liar's Dice, 4 sides * | 0.685 (0.632 to 0.742) | never pays |  | 1.21 (1.19 to 1.23) | 0.641 (0.561 to 0.733) | 0.0161 (0.0141 to 0.0184) |
| Liar's Dice, 5 sides * | 0.900 (0.849 to 0.954) | never pays |  | 1.16 (1.14 to 1.17) | 0.637 (0.557 to 0.728) | 0.0106 (0.00947 to 0.0120) |
| Liar's Dice, 6 sides (locked) | 0.919 (0.891 to 0.948) | 0.628 (0.446 to 0.885) | 0.00810 (0.00576 to 0.0114) | 1.14 (1.13 to 1.15) | 0.555 (0.484 to 0.636) | 0.00645 (0.00570 to 0.00729) |
| Goofspiel, 4 cards * | 1.32 (1.16 to 1.50) | 0.280 (0.185 to 0.424) | 0.0602 (0.0398 to 0.0909) | 1.17 (1.09 to 1.25) | 0.0733 (0.0420 to 0.128) | 0.00740 (0.00424 to 0.0129) |
| Goofspiel, 5 cards (locked) | 1.20 (1.16 to 1.23) | 0.587 (0.495 to 0.696) | 0.0949 (0.0807 to 0.112) | 1.11 (1.10 to 1.13) | 0.0297 (0.0228 to 0.0387) | 0.00221 (0.00171 to 0.00286) |

## What does planning again cost when it is safe?

Resolving: loss when planning before every move, divided by loss when planning once. Question 8 allows 1.10, and asks about the first and the last column. The highest middle value for weak bots, 1,024 steps: 1.04 in Liar's Dice, 3 sides; for strong bots, 1,024 steps: 1.14 in Goofspiel, 5 cards; for strong bots, 4,096 steps: 1.03 in Liar's Dice, 3 sides.

| Game | Weak bots, 1,024 steps | Strong bots, 1,024 steps | Strong bots, 4,096 steps |
|---|---|---|---|
| Leduc, 3 ranks | 0.952 (0.936 to 0.969) | 0.946 (0.930 to 0.963) | 0.951 (0.937 to 0.966) |
| Leduc, 4 ranks * | 0.968 (0.955 to 0.981) | 0.965 (0.956 to 0.975) | 0.964 (0.955 to 0.972) |
| Leduc, 5 ranks | 0.974 (0.964 to 0.984) | 0.985 (0.973 to 0.999) | 0.973 (0.961 to 0.985) |
| Leduc, 6 ranks * | 0.968 (0.954 to 0.983) | 0.987 (0.980 to 0.994) | 0.981 (0.976 to 0.986) |
| Leduc, 8 ranks | 0.963 (0.954 to 0.971) | 0.960 (0.954 to 0.967) | 0.974 (0.967 to 0.981) |
| Leduc, 10 ranks * | 0.964 (0.950 to 0.979) | 0.976 (0.972 to 0.981) | 0.971 (0.968 to 0.975) |
| Leduc, 13 ranks | 0.954 (0.943 to 0.965) | 0.956 (0.951 to 0.962) | 0.978 (0.974 to 0.982) |
| Leduc, 16 ranks * | 0.960 (0.948 to 0.973) | 0.980 (0.974 to 0.986) | 0.987 (0.981 to 0.993) |
| Leduc, 20 ranks (locked) | 0.961 (0.950 to 0.972) | 0.987 (0.984 to 0.990) | 0.996 (0.994 to 0.999) |
| Liar's Dice, 3 sides * | 1.04 (1.02 to 1.05) | 1.02 (1.01 to 1.04) | 1.03 (1.02 to 1.04) |
| Liar's Dice, 4 sides * | 0.934 (0.924 to 0.944) | 1.01 (0.981 to 1.04) | 1.01 (0.998 to 1.02) |
| Liar's Dice, 5 sides * | 0.935 (0.927 to 0.944) | 0.863 (0.826 to 0.901) | 0.930 (0.898 to 0.963) |
| Liar's Dice, 6 sides (locked) | 0.952 (0.942 to 0.963) | 0.816 (0.803 to 0.828) | 0.922 (0.914 to 0.929) |
| Goofspiel, 4 cards * | 0.999 (0.996 to 1.00) | 0.997 (0.982 to 1.01) | 1.00 (0.994 to 1.01) |
| Goofspiel, 5 cards (locked) | 0.863 (0.851 to 0.875) | 1.14 (1.09 to 1.19) | 0.984 (0.963 to 1.01) |

Why the backfire fades in bigger decks: see [why_fade.md](why_fade.md). Why 16 ranks breaks the pattern: see [bluffs.md](bluffs.md).
