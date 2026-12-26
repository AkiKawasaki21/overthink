# Is the last fold or call to blame, or thinking again there?

Made by `scripts/last_call_control.py`. Leduc, simple thinking with 1,024 steps. The numbers are the bot's loss divided by its loss without thinking, so below 1 thinking helps. "Last fold or call": the bot raised in round two, and was raised again. 20 random starts, 95% intervals in brackets. Nobody predicted this, so it describes and does not test. It adds to [last_call.md](last_call.md).

## Weak bots

They lose 25.0% of what random play loses. Thinking before every move makes that 1.02 to 1.24 times as much. With the trained answer at the last fold or call it is 0.627 to 0.771 times, and with the answer from the plan at the start of round two 0.670 to 0.736 times. Thinking once: 0.324 to 0.600 times.

| Game | thinks before every move | the same, but its last fold or call is the trained one | the same, but its last fold or call is from the plan at the start of round two | the same, but every answer to a raise is the trained one | thinks once, at the start of round two |
|---|---|---|---|---|---|
| Leduc, 3 ranks | 1.05 (0.949 to 1.16) | 0.771 (0.707 to 0.840) | 0.736 (0.676 to 0.802) | 0.983 (0.959 to 1.01) | 0.324 (0.294 to 0.358) |
| Leduc, 4 ranks | 1.02 (0.925 to 1.13) | 0.714 (0.678 to 0.753) | 0.704 (0.661 to 0.750) | 1.00 (0.982 to 1.02) | 0.435 (0.400 to 0.474) |
| Leduc, 5 ranks | 1.14 (1.04 to 1.26) | 0.672 (0.643 to 0.702) | 0.694 (0.660 to 0.730) | 0.897 (0.879 to 0.916) | 0.447 (0.415 to 0.481) |
| Leduc, 6 ranks | 1.24 (1.16 to 1.32) | 0.666 (0.627 to 0.707) | 0.683 (0.646 to 0.721) | 0.908 (0.893 to 0.924) | 0.474 (0.434 to 0.517) |
| Leduc, 8 ranks | 1.07 (0.995 to 1.14) | 0.641 (0.604 to 0.679) | 0.690 (0.650 to 0.733) | 0.887 (0.870 to 0.905) | 0.505 (0.473 to 0.539) |
| Leduc, 10 ranks | 1.07 (1.01 to 1.13) | 0.627 (0.594 to 0.662) | 0.670 (0.634 to 0.708) | 0.886 (0.875 to 0.898) | 0.527 (0.496 to 0.560) |
| Leduc, 13 ranks | 1.14 (1.09 to 1.19) | 0.669 (0.635 to 0.706) | 0.707 (0.673 to 0.743) | 0.885 (0.873 to 0.897) | 0.574 (0.537 to 0.612) |
| Leduc, 14 ranks | 1.13 (1.07 to 1.19) | 0.647 (0.624 to 0.669) | 0.670 (0.645 to 0.696) | 0.885 (0.873 to 0.897) | 0.554 (0.530 to 0.579) |
| Leduc, 15 ranks | 1.15 (1.09 to 1.21) | 0.685 (0.657 to 0.714) | 0.704 (0.676 to 0.733) | 0.883 (0.869 to 0.897) | 0.600 (0.567 to 0.634) |
| Leduc, 16 ranks | 1.15 (1.10 to 1.20) | 0.669 (0.634 to 0.706) | 0.686 (0.645 to 0.730) | 0.878 (0.865 to 0.891) | 0.572 (0.535 to 0.612) |
| Leduc, 17 ranks | 1.16 (1.12 to 1.21) | 0.660 (0.630 to 0.692) | 0.677 (0.644 to 0.711) | 0.880 (0.865 to 0.894) | 0.565 (0.526 to 0.606) |
| Leduc, 18 ranks | 1.20 (1.15 to 1.25) | 0.686 (0.660 to 0.714) | 0.700 (0.673 to 0.729) | 0.877 (0.863 to 0.892) | 0.593 (0.562 to 0.626) |
| Leduc, 19 ranks | 1.18 (1.13 to 1.23) | 0.692 (0.659 to 0.726) | 0.699 (0.666 to 0.735) | 0.870 (0.858 to 0.883) | 0.592 (0.560 to 0.626) |
| Leduc, 20 ranks | 1.16 (1.12 to 1.21) | 0.674 (0.637 to 0.714) | 0.680 (0.642 to 0.719) | 0.877 (0.865 to 0.890) | 0.570 (0.534 to 0.608) |

## Strong bots

They lose 0.1% of what random play loses. Thinking before every move makes that 189 to 336 times as much. With the trained answer at the last fold or call it is 85.5 to 203 times, and with the answer from the plan at the start of round two 82.4 to 204 times. Thinking once: 1.26 to 24.3 times.

| Game | thinks before every move | the same, but its last fold or call is the trained one | the same, but its last fold or call is from the plan at the start of round two | the same, but every answer to a raise is the trained one | thinks once, at the start of round two |
|---|---|---|---|---|---|
| Leduc, 3 ranks | 336 (310 to 364) | 203 (178 to 231) | 204 (179 to 232) | 80.2 (71.5 to 89.9) | 24.3 (18.1 to 32.6) |
| Leduc, 4 ranks | 266 (254 to 279) | 129 (119 to 140) | 129 (118 to 140) | 16.8 (15.0 to 18.9) | 9.86 (8.10 to 12.0) |
| Leduc, 5 ranks | 189 (177 to 202) | 112 (100 to 125) | 112 (100 to 125) | 7.50 (6.70 to 8.40) | 5.38 (4.68 to 6.20) |
| Leduc, 6 ranks | 243 (228 to 259) | 127 (122 to 133) | 127 (122 to 133) | 7.71 (6.44 to 9.22) | 2.50 (2.32 to 2.70) |
| Leduc, 8 ranks | 227 (216 to 239) | 100 (96.0 to 105) | 98.2 (94.2 to 102) | 12.0 (10.7 to 13.4) | 2.68 (2.32 to 3.09) |
| Leduc, 10 ranks | 215 (207 to 225) | 95.2 (90.5 to 100) | 94.5 (90.0 to 99.3) | 11.2 (9.92 to 12.7) | 1.62 (1.50 to 1.75) |
| Leduc, 13 ranks | 231 (223 to 239) | 92.4 (85.6 to 99.8) | 92.0 (85.1 to 99.4) | 9.35 (8.64 to 10.1) | 1.36 (1.25 to 1.47) |
| Leduc, 14 ranks | 225 (215 to 235) | 89.7 (83.3 to 96.6) | 87.0 (80.5 to 94.0) | 8.27 (7.52 to 9.10) | 1.68 (1.51 to 1.87) |
| Leduc, 15 ranks | 215 (208 to 223) | 92.9 (86.0 to 100) | 90.5 (83.7 to 97.7) | 6.98 (6.05 to 8.07) | 2.09 (1.79 to 2.43) |
| Leduc, 16 ranks | 219 (215 to 223) | 96.6 (91.7 to 102) | 94.4 (89.4 to 99.6) | 7.00 (6.38 to 7.69) | 2.03 (1.90 to 2.17) |
| Leduc, 17 ranks | 226 (219 to 233) | 95.6 (88.4 to 103) | 94.4 (87.2 to 102) | 7.01 (6.39 to 7.68) | 1.26 (1.17 to 1.36) |
| Leduc, 18 ranks | 231 (224 to 239) | 92.3 (85.1 to 100) | 90.7 (83.3 to 98.8) | 6.23 (5.82 to 6.67) | 1.46 (1.36 to 1.56) |
| Leduc, 19 ranks | 234 (227 to 241) | 89.0 (82.7 to 95.8) | 85.2 (79.1 to 91.7) | 8.46 (7.50 to 9.55) | 1.91 (1.81 to 2.02) |
| Leduc, 20 ranks | 242 (237 to 247) | 85.5 (80.5 to 90.7) | 82.4 (77.4 to 87.7) | 7.13 (6.23 to 8.16) | 1.67 (1.54 to 1.82) |
