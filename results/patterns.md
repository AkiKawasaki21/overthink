# Two patterns that nobody predicted

Made by `scripts/patterns.py`. The author's second Claude saw both in the poker results after the locked games had opened, so these tables only look back. The real test is on five new decks. Full training passes, 20 random starts, 95% intervals in brackets.

## (b) Safe thinking needs about as many steps as the bot had training

Passes of training after which resolving stops helping, divided by the number of steps.

| Game | Thinking | 16 steps | 32 steps | 64 steps | 128 steps | 256 steps | 512 steps | 1,024 steps |
|---|---|---|---|---|---|---|---|---|
| Leduc, 3 ranks | once | 1.01 | 1.06 | 1.14 | 1.09 | 0.913 | 0.676 | **0.516** |
| Leduc, 3 ranks | every move | 1.10 | 1.13 | 1.17 | 1.13 | 1.07 | 0.832 | 0.612 |
| Leduc, 4 ranks | once | 0.860 | 1.04 | **1.21** | **1.23** | **1.25** | 1.07 | 0.887 |
| Leduc, 4 ranks | every move | 1.06 | **1.21** | **1.46** | **1.36** | **1.31** | 1.15 | 0.955 |
| Leduc, 5 ranks | once | 0.884 | 0.905 | 1.02 | 1.09 | 1.04 | 0.967 | 0.796 |
| Leduc, 5 ranks | every move | 1.00 | 0.951 | 1.06 | 1.07 | 0.989 | 0.893 | 0.757 |
| Leduc, 6 ranks | once | 0.751 | 0.773 | 0.729 | 0.761 | 0.873 | 0.886 | 0.784 |
| Leduc, 6 ranks | every move | 0.852 | 0.817 | 0.816 | 0.790 | 0.844 | 0.867 | 0.798 |
| Leduc, 8 ranks | once | 0.672 | 0.659 | 0.724 | 0.829 | 0.893 | 0.801 | 0.635 |
| Leduc, 8 ranks | every move | 0.807 | 0.748 | 0.822 | 0.896 | 0.994 | 0.889 | 0.742 |
| Leduc, 10 ranks | once | 0.608 | 0.599 | 0.610 | 0.746 | 0.785 | 0.821 | 0.794 |
| Leduc, 10 ranks | every move | 0.762 | 0.645 | 0.655 | 0.784 | 0.854 | 0.849 | 0.819 |
| Leduc, 13 ranks | once | 0.551 | 0.576 | 0.680 | 0.737 | 0.706 | 0.657 | 0.577 |
| Leduc, 13 ranks | every move | 0.698 | 0.637 | 0.734 | 0.787 | 0.791 | 0.754 | 0.643 |
| Leduc, 16 ranks | once | 0.539 | 0.591 | 0.686 | 0.788 | 0.835 | 0.767 | 0.637 |
| Leduc, 16 ranks | every move | 0.687 | 0.635 | 0.760 | 0.842 | 0.863 | 0.750 | 0.614 |
| Leduc, 20 ranks | once | 0.537 | 0.570 | 0.714 | 0.804 | 0.877 | 0.820 | 0.751 |
| Leduc, 20 ranks | every move | 0.673 | 0.606 | 0.781 | 0.838 | 0.931 | 0.870 | 0.741 |

In the nine poker decks 118 of 126 rates are within a factor of 1.5 of 0.8 (0.533 to 1.20), and 111 with their whole 95% interval. The usual rate is 0.820. Bold marks a rate outside.

**Only in poker.** In Liar's Dice and Goofspiel 38 of 84 rates are that close to 0.8.

| Game | Thinking | 16 steps | 32 steps | 64 steps | 128 steps | 256 steps | 512 steps | 1,024 steps |
|---|---|---|---|---|---|---|---|---|
| Liar's Dice, 3 sides | once | 0.887 | 0.918 | 0.873 | 0.946 | 0.936 | 0.929 | 0.931 |
| Liar's Dice, 3 sides | every move | 0.888 | 0.962 | 0.897 | 1.00 | 0.985 | 0.979 | 0.982 |
| Liar's Dice, 4 sides | once | **0.501** | **0.417** | **0.509** | **0.476** | **0.458** | **0.375** | **0.367** |
| Liar's Dice, 4 sides | every move | 0.707 | 0.757 | 0.751 | 0.642 | **0.408** | **0.376** | **0.301** |
| Liar's Dice, 5 sides | once | **0.490** | **0.328** | **0.294** | **0.330** | **0.312** | **0.284** | **0.213** |
| Liar's Dice, 5 sides | every move | 0.712 | 0.632 | 0.811 | 0.682 | 0.574 | **0.500** | **0.372** |
| Liar's Dice, 6 sides | once | **0.523** | **0.361** | **0.310** | **0.270** | **0.291** | **0.281** | **0.224** |
| Liar's Dice, 6 sides | every move | 0.645 | 0.724 | 0.745 | 0.810 | 0.772 | 0.965 | 0.814 |
| Goofspiel, 4 cards | once | 0.752 | 0.588 | 0.581 | 0.854 | **1.43** | **1.55** | **none** |
| Goofspiel, 4 cards | every move | 0.748 | 0.580 | 0.576 | 0.848 | **1.66** | **1.55** | **none** |
| Goofspiel, 5 cards | once | **0.342** | **0.233** | **0.167** | **0.106** | **0.0702** | **0.0453** | **0.0279** |
| Goofspiel, 5 cards | every move | **0.480** | **0.467** | **0.366** | **0.271** | **0.179** | **0.113** | **0.101** |

## (c) Simple thinking before every move: a few steps help weak bots, many hurt them

What thinking is worth to a weak bot, as a multiple of its training, by the number of steps. Below 1 the bot loses more than without thinking. (c) holds if the best number of steps is 8 to 32 and 1,024 steps are worth less than 1.

| Game | 1 | 4 | 8 | 16 | 32 | 64 | 256 | 1,024 | Best number of steps | (c) holds |
|---|---|---|---|---|---|---|---|---|---|---|
| Leduc, 3 ranks | 0.314 (0.285 to 0.345) | 0.805 (0.777 to 0.834) | 0.984 (0.947 to 1.02) | 1.16 (1.10 to 1.23) | 1.07 (1.01 to 1.14) | 1.03 (0.975 to 1.09) | 0.999 (0.939 to 1.06) | 0.965 (0.896 to 1.04) | 16 | yes |
| Leduc, 4 ranks | 0.342 (0.330 to 0.355) | 1.02 (0.994 to 1.05) | 1.19 (1.15 to 1.24) | 1.23 (1.17 to 1.29) | 1.21 (1.15 to 1.28) | 1.20 (1.14 to 1.27) | 1.11 (1.04 to 1.19) | 0.983 (0.913 to 1.06) | 16 | yes |
| Leduc, 5 ranks | 0.349 (0.327 to 0.372) | 0.948 (0.932 to 0.964) | 1.24 (1.21 to 1.27) | 1.28 (1.25 to 1.31) | 1.25 (1.19 to 1.31) | 1.11 (1.04 to 1.19) | 0.965 (0.912 to 1.02) | 0.907 (0.846 to 0.973) | 16 | yes |
| Leduc, 6 ranks | 0.341 (0.324 to 0.359) | 0.961 (0.944 to 0.978) | 1.18 (1.14 to 1.22) | 1.29 (1.25 to 1.34) | 1.20 (1.15 to 1.25) | 1.10 (1.05 to 1.15) | 0.945 (0.895 to 0.998) | 0.856 (0.811 to 0.902) | 16 | yes |
| Leduc, 8 ranks | 0.333 (0.312 to 0.357) | 0.963 (0.944 to 0.982) | 1.22 (1.19 to 1.25) | 1.32 (1.27 to 1.36) | 1.13 (1.07 to 1.19) | 1.07 (1.01 to 1.12) | 0.993 (0.941 to 1.05) | 0.955 (0.909 to 1.00) | 16 | yes |
| Leduc, 10 ranks | 0.324 (0.293 to 0.358) | 0.950 (0.926 to 0.974) | 1.24 (1.21 to 1.27) | 1.27 (1.22 to 1.31) | 1.04 (1.01 to 1.08) | 0.984 (0.945 to 1.02) | 0.949 (0.909 to 0.989) | 0.953 (0.912 to 0.996) | 16 | yes |
| Leduc, 13 ranks | 0.322 (0.295 to 0.352) | 0.963 (0.944 to 0.982) | 1.22 (1.19 to 1.26) | 1.27 (1.22 to 1.31) | 1.01 (0.987 to 1.04) | 0.953 (0.919 to 0.988) | 0.920 (0.888 to 0.954) | 0.910 (0.878 to 0.944) | 16 | yes |
| Leduc, 16 ranks | 0.279 (0.259 to 0.300) | 0.944 (0.919 to 0.969) | 1.22 (1.17 to 1.27) | 1.28 (1.22 to 1.35) | 0.996 (0.968 to 1.03) | 0.918 (0.889 to 0.949) | 0.868 (0.843 to 0.894) | 0.897 (0.867 to 0.928) | 16 | yes |
| Leduc, 20 ranks | 0.280 (0.257 to 0.305) | 0.950 (0.933 to 0.968) | 1.20 (1.17 to 1.24) | 1.29 (1.24 to 1.34) | 0.972 (0.948 to 0.996) | 0.943 (0.912 to 0.974) | 0.872 (0.841 to 0.904) | 0.893 (0.865 to 0.921) | 16 | yes |

(c) holds in 9 of 9 poker decks. In the other games it holds in 3 of 6.

| Game | 1 | 4 | 8 | 16 | 32 | 64 | 256 | 1,024 | Best number of steps | (c) holds |
|---|---|---|---|---|---|---|---|---|---|---|
| Liar's Dice, 3 sides | 0.392 (0.368 to 0.418) | 0.863 (0.814 to 0.915) | 1.03 (0.964 to 1.11) | 1.07 (0.983 to 1.16) | 1.07 (0.983 to 1.16) | 1.06 (0.974 to 1.15) | 1.05 (0.964 to 1.15) | 1.05 (0.961 to 1.15) | 32 | **no** |
| Liar's Dice, 4 sides | 0.239 (0.227 to 0.251) | 0.666 (0.641 to 0.691) | 0.768 (0.738 to 0.799) | 0.797 (0.747 to 0.850) | 0.756 (0.703 to 0.812) | 0.718 (0.663 to 0.777) | 0.695 (0.640 to 0.754) | 0.685 (0.632 to 0.742) | 16 | yes |
| Liar's Dice, 5 sides | 0.229 (0.214 to 0.245) | 0.651 (0.633 to 0.670) | 0.876 (0.841 to 0.912) | 0.969 (0.931 to 1.01) | 0.941 (0.899 to 0.985) | 0.934 (0.884 to 0.985) | 0.913 (0.861 to 0.969) | 0.900 (0.849 to 0.954) | 16 | yes |
| Liar's Dice, 6 sides | 0.201 (0.193 to 0.209) | 0.697 (0.679 to 0.716) | 0.980 (0.956 to 1.00) | 1.10 (1.07 to 1.14) | 1.06 (1.02 to 1.09) | 1.01 (0.974 to 1.04) | 0.956 (0.923 to 0.989) | 0.919 (0.891 to 0.948) | 16 | yes |
| Goofspiel, 4 cards | 0.175 (0.156 to 0.195) | 0.746 (0.712 to 0.781) | 1.01 (0.968 to 1.05) | 1.23 (1.14 to 1.33) | 1.30 (1.18 to 1.44) | 1.31 (1.17 to 1.48) | 1.32 (1.16 to 1.49) | 1.32 (1.16 to 1.50) | 128 | **no** |
| Goofspiel, 5 cards | 0.206 (0.173 to 0.247) | 0.572 (0.537 to 0.610) | 0.943 (0.920 to 0.966) | 1.35 (1.30 to 1.41) | 1.62 (1.54 to 1.70) | 1.47 (1.41 to 1.54) | 1.33 (1.28 to 1.38) | 1.20 (1.16 to 1.23) | 32 | **no** |
