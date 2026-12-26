# What does long thinking cost?

Made by `scripts/price.py`. Thinking costs something in every hand, and training only once. So for each number of steps there is a number of hands over which thinking is the cheaper way to the same loss. After that, more training would have been cheaper. Full training passes, 20 random starts, 95% intervals in brackets. The tables are for weak bots. The new decks were run with two kinds of thinking only.

**For a weak bot, 1,024 steps do not pay for even one hand,** with any kind of thinking that solves something. The most is 0.442 hands. So the worth of 1,024 steps in the other tables says how good long thinking is, and not that it is cheap. Thinking pays for longer with fewer steps.

For a strong bot, which loses 0.1% of what random play loses, 1,024 steps can pay for some hands: at most 6.25 (5.97 to 6.54) (max-margin, every move, Leduc, 20 ranks).

On the demo page 1,024 steps pay for 2.59 hands at most, for any training that the page offers.

A weak bot, which loses 25% of what random play loses, has had very little training: 5 to 13 passes in all 20 games (6 to 9 in Leduc, 5 to 7 in Liar's Dice, 8 to 13 in Goofspiel).

## Hands with 1,024 steps

0 means that thinking makes the bot worse. The steps of the one-step update are playouts for each legal move.

| Game | Simple, once | Simple, every move | Resolving, once | Resolving, every move | Max-margin, once | Max-margin, every move | Resolving with prior, once | Resolving with prior, every move | One-step, every move |
|---|---|---|---|---|---|---|---|---|---|
| Leduc, 3 ranks | 0.249 (0.217 to 0.285) | 0 | 0.0409 (0.0357 to 0.0470) | 0.0582 (0.0525 to 0.0645) | 0.0548 (0.0483 to 0.0620) | 0.0663 (0.0589 to 0.0746) | 0.118 (0.107 to 0.131) | 0.119 (0.107 to 0.132) | 0.312 (0.272 to 0.358) |
| Leduc, 4 ranks | 0.221 (0.196 to 0.249) | 0 | 0.0526 (0.0484 to 0.0572) | 0.0709 (0.0657 to 0.0765) | 0.0810 (0.0726 to 0.0903) | 0.0953 (0.0864 to 0.105) | 0.150 (0.135 to 0.166) | 0.147 (0.134 to 0.162) | 0.637 (0.573 to 0.708) |
| Leduc, 5 ranks | 0.247 (0.217 to 0.282) | 0 | 0.0653 (0.0590 to 0.0723) | 0.0855 (0.0781 to 0.0937) | 0.106 (0.0967 to 0.115) | 0.122 (0.112 to 0.133) | 0.178 (0.161 to 0.197) | 0.167 (0.152 to 0.183) | 1.01 (0.904 to 1.12) |
| Leduc, 6 ranks | 0.247 (0.213 to 0.287) | 0 | 0.0636 (0.0559 to 0.0724) | 0.0863 (0.0793 to 0.0939) | 0.110 (0.100 to 0.120) | 0.129 (0.116 to 0.142) | 0.179 (0.160 to 0.199) | 0.168 (0.153 to 0.184) | 1.68 (1.55 to 1.82) |
| Leduc, 8 ranks | 0.262 (0.234 to 0.294) | 0 | 0.0735 (0.0661 to 0.0816) | 0.102 (0.0927 to 0.112) | 0.133 (0.122 to 0.146) | 0.155 (0.142 to 0.169) | 0.193 (0.181 to 0.206) | 0.192 (0.178 to 0.206) | 3.98 (3.72 to 4.26) |
| Leduc, 10 ranks | 0.289 (0.257 to 0.325) | 0 | 0.0826 (0.0733 to 0.0930) | 0.114 (0.105 to 0.123) | 0.152 (0.140 to 0.165) | 0.177 (0.162 to 0.193) | 0.214 (0.196 to 0.233) | 0.210 (0.195 to 0.227) | 7.60 (6.77 to 8.54) |
| Leduc, 13 ranks | 0.300 (0.261 to 0.346) | 0 | 0.0908 (0.0839 to 0.0981) | 0.133 (0.124 to 0.141) | 0.178 (0.168 to 0.190) | 0.208 (0.194 to 0.223) | 0.243 (0.223 to 0.266) | 0.242 (0.222 to 0.263) | 15.3 (13.4 to 17.4) |
| Leduc, 14 ranks | 0.339 (0.308 to 0.373) | 0 | 0.0983 (0.0916 to 0.105) | 0.142 (0.134 to 0.150) | not run | not run | not run | not run | not run |
| Leduc, 15 ranks | 0.307 (0.271 to 0.348) | 0 | 0.0984 (0.0894 to 0.108) | 0.143 (0.132 to 0.154) | not run | not run | not run | not run | not run |
| Leduc, 16 ranks | 0.372 (0.318 to 0.435) | 0 | 0.116 (0.103 to 0.130) | 0.165 (0.153 to 0.178) | 0.222 (0.208 to 0.238) | 0.258 (0.240 to 0.278) | 0.287 (0.257 to 0.321) | 0.287 (0.259 to 0.317) | 27.9 (22.9 to 34.0) |
| Leduc, 17 ranks | 0.397 (0.335 to 0.469) | 0 | 0.118 (0.106 to 0.132) | 0.163 (0.152 to 0.175) | not run | not run | not run | not run | not run |
| Leduc, 18 ranks | 0.394 (0.349 to 0.445) | 0 | 0.131 (0.118 to 0.147) | 0.185 (0.168 to 0.205) | not run | not run | not run | not run | not run |
| Leduc, 19 ranks | 0.401 (0.340 to 0.474) | 0 | 0.122 (0.110 to 0.136) | 0.182 (0.168 to 0.197) | not run | not run | not run | not run | not run |
| Leduc, 20 ranks | 0.442 (0.392 to 0.499) | 0 | 0.128 (0.118 to 0.139) | 0.182 (0.170 to 0.195) | 0.254 (0.235 to 0.274) | 0.292 (0.269 to 0.316) | 0.320 (0.296 to 0.346) | 0.321 (0.296 to 0.349) | 55.3 (48.0 to 63.7) |
| Liar's Dice, 3 sides | 0.00982 (0.00639 to 0.0151) | 0.00298 (0.000442 to 0.0201) | 0.00683 (0.00592 to 0.00789) | 0.00944 (0.00800 to 0.0111) | 0.0116 (0.0101 to 0.0134) | 0.0175 (0.0152 to 0.0202) | 0.0125 (0.0108 to 0.0144) | 0.0155 (0.0135 to 0.0179) | 0.230 (0.192 to 0.275) |
| Liar's Dice, 4 sides | 0.00181 (0.000049 to 0.0662) | 0 | 0.00551 (0.00471 to 0.00646) | 0.0137 (0.0124 to 0.0152) | 0.0267 (0.0242 to 0.0294) | 0.0395 (0.0363 to 0.0430) | 0.0224 (0.0209 to 0.0239) | 0.0284 (0.0264 to 0.0305) | 0.560 (0.481 to 0.651) |
| Liar's Dice, 5 sides | 0.0107 (0.00740 to 0.0155) | 0 | 0.00472 (0.00413 to 0.00539) | 0.0123 (0.0111 to 0.0136) | 0.0261 (0.0239 to 0.0285) | 0.0479 (0.0437 to 0.0525) | 0.0256 (0.0236 to 0.0277) | 0.0318 (0.0292 to 0.0346) | 3.33 (2.97 to 3.73) |
| Liar's Dice, 6 sides | 0.0155 (0.0128 to 0.0189) | 0 | 0.00581 (0.00518 to 0.00653) | 0.0139 (0.0126 to 0.0153) | 0.0235 (0.0220 to 0.0250) | 0.0477 (0.0450 to 0.0507) | 0.0299 (0.0284 to 0.0315) | 0.0367 (0.0346 to 0.0389) | 21.0 (18.6 to 23.8) |
| Goofspiel, 4 cards | 0.00817 (0.00461 to 0.0145) | 0.00597 (0.00338 to 0.0105) | 0.00413 (0.00251 to 0.00678) | 0.00277 (0.00168 to 0.00456) | 0.00392 (0.00228 to 0.00674) | 0.00276 (0.00162 to 0.00471) | 0.00896 (0.00604 to 0.0133) | 0.00599 (0.00405 to 0.00887) | 0.0416 (0.0211 to 0.0821) |
| Goofspiel, 5 cards | 0.0376 (0.0327 to 0.0433) | 0.00523 (0.00440 to 0.00620) | 0.000688 (0.000489 to 0.000967) | 0.00280 (0.00242 to 0.00323) | 0.00907 (0.00752 to 0.0109) | 0.00800 (0.00660 to 0.00969) | 0.0308 (0.0271 to 0.0351) | 0.0199 (0.0175 to 0.0227) | 0.425 (0.235 to 0.770) |

## Hands with the best number of steps

The number of steps is in brackets. For the games of the plan these are the hands of [thinking_kinds.md](thinking_kinds.md), which has their intervals.

| Game | Simple, once | Simple, every move | Resolving, once | Resolving, every move | Max-margin, once | Max-margin, every move | Resolving with prior, once | Resolving with prior, every move | One-step, every move |
|---|---|---|---|---|---|---|---|---|---|
| Leduc, 3 ranks | 8.17 (16) | 2.63 (16) | 1.59 (16) | 2.53 (16) | 3.42 (16) | 3.87 (16) | 2.16 (16) | 2.89 (16) | 306 (1) |
| Leduc, 4 ranks | 9.05 (16) | 8.14 (8) | 2.26 (16) | 3.04 (16) | 4.31 (16) | 4.94 (16) | 2.83 (16) | 3.35 (16) | 639 (1) |
| Leduc, 5 ranks | 9.89 (16) | 12.0 (8) | 2.64 (16) | 3.53 (16) | 5.36 (16) | 6.24 (16) | 3.17 (16) | 3.82 (16) | 1,015 (1) |
| Leduc, 6 ranks | 10.4 (16) | 10.3 (8) | 2.49 (16) | 3.44 (16) | 5.63 (16) | 6.56 (16) | 3.00 (16) | 3.72 (16) | 1,662 (1) |
| Leduc, 8 ranks | 12.2 (8) | 14.9 (8) | 2.59 (16) | 4.01 (16) | 6.72 (16) | 8.02 (16) | 3.41 (16) | 4.42 (16) | 3,893 (1) |
| Leduc, 10 ranks | 14.0 (8) | 19.2 (8) | 2.77 (16) | 4.31 (16) | 7.37 (16) | 8.61 (16) | 3.67 (16) | 4.64 (16) | 7,394 (1) |
| Leduc, 13 ranks | 16.3 (8) | 23.3 (8) | 2.69 (16) | 4.95 (16) | 8.82 (16) | 10.1 (16) | 3.86 (16) | 5.40 (16) | 14,656 (1) |
| Leduc, 14 ranks | 18.2 (8) | 24.2 (8) | 2.85 (16) | 5.26 (16) | not run | not run | not run | not run | not run |
| Leduc, 15 ranks | 16.8 (8) | 23.4 (8) | 2.80 (16) | 5.23 (16) | not run | not run | not run | not run | not run |
| Leduc, 16 ranks | 18.7 (8) | 26.9 (8) | 3.51 (16) | 6.20 (16) | 10.7 (16) | 12.1 (16) | 4.89 (16) | 6.75 (16) | 26,744 (1) |
| Leduc, 17 ranks | 19.1 (8) | 28.8 (8) | 3.35 (16) | 5.86 (16) | not run | not run | not run | not run | not run |
| Leduc, 18 ranks | 19.5 (8) | 29.5 (8) | 3.79 (16) | 7.00 (16) | not run | not run | not run | not run | not run |
| Leduc, 19 ranks | 20.3 (8) | 25.8 (8) | 3.24 (16) | 6.55 (16) | not run | not run | not run | not run | not run |
| Leduc, 20 ranks | 23.6 (8) | 30.0 (8) | 3.63 (16) | 6.61 (16) | 12.4 (16) | 13.7 (16) | 5.40 (16) | 7.26 (16) | 53,796 (1) |
| Liar's Dice, 3 sides | 0.715 (8) | 0.264 (16) | 0.383 (16) | 0.511 (16) | 0.677 (8) | 0.872 (16) | 0.438 (16) | 0.525 (16) | 215 (1) |
| Liar's Dice, 4 sides | 0.223 (16) | none | 0.147 (16) | 0.641 (16) | 1.17 (16) | 1.69 (16) | 0.207 (32) | 0.651 (16) | 763 (1) |
| Liar's Dice, 5 sides | 0.717 (16) | none | 0.146 (16) | 0.637 (16) | 1.03 (16) | 1.38 (16) | 0.213 (32) | 0.695 (16) | 3,098 (1) |
| Liar's Dice, 6 sides | 1.17 (16) | 0.628 (16) | 0.170 (16) | 0.555 (16) | 0.969 (16) | 1.17 (16) | 0.257 (32) | 0.575 (16) | 17,785 (1) |
| Goofspiel, 4 cards | 0.418 (16) | 0.280 (16) | 0.116 (16) | 0.0733 (32) | 0.145 (16) | 0.0965 (16) | 0.201 (16) | 0.137 (16) | 51.1 (1) |
| Goofspiel, 5 cards | 0.707 (32) | 0.587 (16) | 0.00203 (256) | 0.0297 (64) | 0.200 (32) | 0.159 (32) | 0.137 (64) | 0.111 (64) | 520 (1) |
