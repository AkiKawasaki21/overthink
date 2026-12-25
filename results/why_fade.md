# Why the backfire fades in bigger decks

Made by `scripts/why_fade.py`. Leduc, simple thinking, once per hand, 20 random starts, 95% intervals in brackets. A side question: reported, not scored. Where the text splits the decks at 8 ranks, that was decided after seeing the numbers.

**It fades, and then it stops fading.** After 4,096 steps the strong bot loses 2.53% of what random play loses with 3 ranks and 0.219% with 6. From there to 16 ranks it stays between 0.136% and 0.290%. Without thinking the same bots lose under 0.1% in every deck.

**Ties explain the small decks only.** With fewer than 8 ranks, most of the harm is in hands where the trained bot really mixes its moves. A fresh plan finds those moves equally good and picks its own mix. Keeping the old mix there takes away 57.1% to 92.5% of the loss. With 8 ranks or more it takes away -282% to 34.4%, where a number below zero means more harm.

Bigger decks also have fewer ties, but the difference is too small to explain the fade: a real mix is 56.9% of the strong bot's play with 3 ranks and 35.3% with 16.

**Hands the bot rules out are not the main cause.** Making every hand possible takes away -77.7% to 31.5% of the loss, with no clear pattern.

So the harm shrinks quickly at first, and ties cause most of it in small decks. We did not find one reason that covers every deck.

## Strong bots

| Loss, % of random play's | 3 ranks | 4 ranks | 5 ranks | 6 ranks | 8 ranks | 10 ranks | 13 ranks | 16 ranks |
|---|---|---|---|---|---|---|---|---|
| Without thinking | 0.0948 (0.0814 to 0.110) | 0.0629 (0.0578 to 0.0684) | 0.0878 (0.0809 to 0.0953) | 0.0525 (0.0474 to 0.0583) | 0.0545 (0.0501 to 0.0594) | 0.0575 (0.0519 to 0.0636) | 0.0814 (0.0734 to 0.0903) | 0.0796 (0.0712 to 0.0890) |
| Thinks once, 1,024 steps | 2.46 (1.83 to 3.30) | 0.953 (0.781 to 1.16) | 0.516 (0.434 to 0.613) | 0.185 (0.172 to 0.199) | 0.268 (0.229 to 0.313) | 0.121 (0.101 to 0.145) | 0.122 (0.110 to 0.135) | 0.184 (0.172 to 0.198) |
| Thinks once, 4,096 steps | 2.53 (1.87 to 3.42) | 0.759 (0.615 to 0.937) | 0.674 (0.602 to 0.755) | 0.219 (0.206 to 0.232) | 0.290 (0.247 to 0.340) | 0.136 (0.119 to 0.156) | 0.149 (0.136 to 0.163) | 0.192 (0.177 to 0.209) |
| The same, but keeps its old mixes | 0.278 (0.207 to 0.372) | 0.117 (0.104 to 0.131) | 0.155 (0.139 to 0.173) | 0.0940 (0.0848 to 0.104) | 0.190 (0.160 to 0.225) | 0.190 (0.150 to 0.241) | 0.307 (0.249 to 0.379) | 0.289 (0.256 to 0.325) |
| The same, but rules out no hand | 2.22 (1.78 to 2.75) | 0.664 (0.577 to 0.763) | 0.620 (0.562 to 0.684) | 0.207 (0.190 to 0.225) | 0.287 (0.258 to 0.320) | 0.140 (0.122 to 0.160) | 0.157 (0.146 to 0.168) | 0.197 (0.183 to 0.213) |
| Passes of training | 384 | 384 | 256 | 384 | 384 | 384 | 256 | 256 |
| Share of play that is a real mix, % | 56.9 (56.4 to 57.3) | 39.7 (39.3 to 40.0) | 40.8 (40.4 to 41.1) | 38.8 (38.5 to 39.2) | 36.8 (36.5 to 37.1) | 35.6 (35.2 to 35.9) | 38.3 (38.0 to 38.6) | 35.3 (34.9 to 35.7) |

| Share of the loss that goes away, % | 3 ranks | 4 ranks | 5 ranks | 6 ranks | 8 ranks | 10 ranks | 13 ranks | 16 ranks |
|---|---|---|---|---|---|---|---|---|
| Keeps its old mixes | 89.0 (83.7 to 92.6) | 84.6 (80.6 to 87.8) | 77.0 (72.6 to 80.7) | 57.1 (52.6 to 61.1) | 34.4 (22.6 to 44.4) | -40.0 (-82.4 to -7.41) | -106 (-153 to -68.1) | -50.1 (-70.0 to -32.5) |
| Rules out no hand | 12.3 (-13.4 to 32.2) | 12.6 (-1.22 to 24.5) | 8.02 (-3.97 to 18.6) | 5.46 (-1.49 to 11.9) | 0.780 (-10.1 to 10.6) | -2.80 (-7.14 to 1.37) | -5.17 (-8.00 to -2.42) | -2.61 (-3.62 to -1.60) |

## Bots with the most training

| Loss, % of random play's | 3 ranks | 4 ranks | 5 ranks | 6 ranks | 8 ranks | 10 ranks | 13 ranks | 16 ranks |
|---|---|---|---|---|---|---|---|---|
| Without thinking | 0.0178 (0.0153 to 0.0206) | 0.0122 (0.0113 to 0.0132) | 0.00726 (0.00650 to 0.00810) | 0.00994 (0.00865 to 0.0114) | 0.00957 (0.00832 to 0.0110) | 0.0119 (0.0108 to 0.0131) | 0.00716 (0.00645 to 0.00794) | 0.00665 (0.00591 to 0.00747) |
| Thinks once, 1,024 steps | 1.88 (1.27 to 2.80) | 1.21 (1.07 to 1.37) | 0.577 (0.549 to 0.607) | 0.180 (0.163 to 0.199) | 0.212 (0.183 to 0.246) | 0.0686 (0.0612 to 0.0768) | 0.641 (0.595 to 0.690) | 0.600 (0.528 to 0.681) |
| Thinks once, 4,096 steps | 2.33 (1.64 to 3.30) | 0.836 (0.682 to 1.02) | 0.500 (0.465 to 0.537) | 0.173 (0.157 to 0.190) | 0.212 (0.183 to 0.245) | 0.0637 (0.0553 to 0.0734) | 0.112 (0.0943 to 0.132) | 0.198 (0.176 to 0.222) |
| The same, but keeps its old mixes | 0.187 (0.112 to 0.313) | 0.0800 (0.0605 to 0.106) | 0.0377 (0.0275 to 0.0517) | 0.0364 (0.0304 to 0.0438) | 0.180 (0.147 to 0.222) | 0.243 (0.193 to 0.307) | 0.392 (0.327 to 0.469) | 0.306 (0.260 to 0.361) |
| The same, but rules out no hand | 1.96 (1.85 to 2.08) | 0.572 (0.512 to 0.640) | 0.351 (0.341 to 0.362) | 0.307 (0.282 to 0.334) | 0.235 (0.212 to 0.262) | 0.0689 (0.0643 to 0.0738) | 0.0766 (0.0723 to 0.0811) | 0.156 (0.146 to 0.166) |
| Passes of training | 1,024 | 1,024 | 1,024 | 1,024 | 1,024 | 1,024 | 1,024 | 1,024 |
| Share of play that is a real mix, % | 55.7 (55.5 to 56.0) | 39.5 (39.2 to 39.7) | 39.5 (39.3 to 39.7) | 38.3 (38.1 to 38.5) | 34.8 (34.5 to 35.2) | 33.9 (33.6 to 34.1) | 35.5 (35.3 to 35.7) | 31.7 (31.5 to 31.9) |

| Share of the loss that goes away, % | 3 ranks | 4 ranks | 5 ranks | 6 ranks | 8 ranks | 10 ranks | 13 ranks | 16 ranks |
|---|---|---|---|---|---|---|---|---|
| Keeps its old mixes | 92.0 (84.7 to 95.8) | 90.4 (86.9 to 93.0) | 92.5 (89.4 to 94.6) | 78.9 (73.8 to 83.0) | 15.0 (-4.15 to 30.6) | -282 (-411 to -186) | -250 (-350 to -173) | -54.7 (-84.9 to -29.5) |
| Rules out no hand | 15.9 (-22.3 to 42.1) | 31.5 (13.9 to 45.6) | 29.8 (25.4 to 33.9) | -77.7 (-95.8 to -61.3) | -11.0 (-24.6 to 1.02) | -8.16 (-19.0 to 1.68) | 31.5 (16.2 to 44.0) | 21.2 (11.1 to 30.2) |
