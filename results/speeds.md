# Why does safe thinking have to keep up with training?

Made by `scripts/speeds.py`. Loss falls like a power of the work. A power of 1 means that twice the work halves the loss. Training: loss of the bot without thinking, from 16 to 1,024 passes. Thinking: loss after resolving, from 16 to 1,024 steps, for the bot with 1,024 passes. Share left: loss with resolving divided by loss without, for bots at 25% (weak), 5% and 1% of random play's loss. The stopping point is the training after which resolving no longer helps. If it grows with a power of 1, twice the steps work for twice the training. 20 random starts, 95% intervals in brackets. I looked at this after the fact, so it describes and does not test.

**When should it grow in proportion?** If training and thinking get better equally fast, and if even perfect thinking takes away a fixed share of the loss.

- **Leduc has both, nearly:** training 1.52 to 1.72, thinking 1.34 to 1.63, share left 0.655 to 0.815, and the stopping point grows with a power of 0.839 to 1.10.

- **Liar's Dice:** training 1.48 to 1.99, thinking 1.23 to 1.77, share left 0.773 to 0.923, and the stopping point grows with a power of 0.764 to 1.07.

- **Goofspiel, 5 cards:** training 1.49 to 1.49, thinking 1.15 to 1.23, share left 0.838 to 1.08, and the stopping point grows with a power of 0.399 to 0.576.

If nearly all of the loss is left, as in Goofspiel with 5 cards, there is little to win, and longer thinking cannot make up for more training.

| Game | Thinking | Power, training | Power, thinking | Share of the loss left after 1,024 steps, weak bot | The same, bot at 5% | The same, bot at 1% | Growth that the powers alone would give | Growth of the stopping point |
|---|---|---|---|---|---|---|---|---|
| Leduc, 3 ranks | once | 1.54 (1.49 to 1.58) | 1.34 (1.32 to 1.37) | 0.767 (0.748 to 0.786) | 0.765 (0.747 to 0.784) | 0.808 (0.792 to 0.825) | 0.874 | 0.839 (0.818 to 0.860) |
| Leduc, 3 ranks | every move | 1.54 (1.49 to 1.58) | 1.34 (1.32 to 1.36) | 0.730 (0.715 to 0.746) | 0.737 (0.718 to 0.756) | 0.781 (0.764 to 0.798) | 0.872 | 0.872 (0.854 to 0.892) |
| Leduc, 4 ranks | once | 1.59 (1.57 to 1.62) | 1.47 (1.45 to 1.48) | 0.760 (0.743 to 0.776) | 0.715 (0.695 to 0.736) | 0.720 (0.689 to 0.753) | 0.919 | 1.01 (0.995 to 1.02) |
| Leduc, 4 ranks | every move | 1.59 (1.57 to 1.62) | 1.41 (1.40 to 1.43) | 0.735 (0.721 to 0.749) | 0.667 (0.649 to 0.687) | 0.699 (0.666 to 0.734) | 0.887 | 0.973 (0.957 to 0.990) |
| Leduc, 5 ranks | once | 1.71 (1.68 to 1.74) | 1.60 (1.58 to 1.61) | 0.746 (0.730 to 0.762) | 0.721 (0.708 to 0.734) | 0.698 (0.673 to 0.723) | 0.936 | 0.991 (0.974 to 1.01) |
| Leduc, 5 ranks | every move | 1.71 (1.68 to 1.74) | 1.57 (1.55 to 1.58) | 0.727 (0.712 to 0.741) | 0.679 (0.664 to 0.694) | 0.655 (0.636 to 0.675) | 0.918 | 0.946 (0.929 to 0.964) |
| Leduc, 6 ranks | once | 1.61 (1.58 to 1.64) | 1.58 (1.56 to 1.61) | 0.768 (0.749 to 0.787) | 0.737 (0.727 to 0.748) | 0.784 (0.775 to 0.792) | 0.982 | 1.03 (1.02 to 1.04) |
| Leduc, 6 ranks | every move | 1.61 (1.58 to 1.64) | 1.56 (1.54 to 1.59) | 0.743 (0.732 to 0.754) | 0.710 (0.697 to 0.723) | 0.761 (0.750 to 0.772) | 0.970 | 0.998 (0.982 to 1.01) |
| Leduc, 8 ranks | once | 1.57 (1.55 to 1.59) | 1.56 (1.54 to 1.58) | 0.777 (0.766 to 0.788) | 0.743 (0.731 to 0.756) | 0.753 (0.739 to 0.767) | 0.995 | 1.02 (1.00 to 1.04) |
| Leduc, 8 ranks | every move | 1.57 (1.55 to 1.59) | 1.51 (1.50 to 1.53) | 0.748 (0.738 to 0.758) | 0.710 (0.697 to 0.724) | 0.723 (0.707 to 0.739) | 0.964 | 1.01 (0.996 to 1.03) |
| Leduc, 10 ranks | once | 1.52 (1.49 to 1.55) | 1.53 (1.51 to 1.55) | 0.785 (0.770 to 0.800) | 0.762 (0.756 to 0.769) | 0.764 (0.753 to 0.776) | 1.01 | 1.09 (1.07 to 1.10) |
| Leduc, 10 ranks | every move | 1.52 (1.49 to 1.55) | 1.49 (1.47 to 1.51) | 0.757 (0.749 to 0.766) | 0.729 (0.722 to 0.737) | 0.740 (0.729 to 0.752) | 0.981 | 1.05 (1.04 to 1.07) |
| Leduc, 13 ranks | once | 1.66 (1.64 to 1.68) | 1.59 (1.58 to 1.60) | 0.804 (0.794 to 0.813) | 0.781 (0.772 to 0.790) | 0.758 (0.747 to 0.769) | 0.960 | 1.02 (1.01 to 1.04) |
| Leduc, 13 ranks | every move | 1.66 (1.64 to 1.68) | 1.54 (1.53 to 1.55) | 0.767 (0.757 to 0.776) | 0.754 (0.744 to 0.765) | 0.733 (0.721 to 0.745) | 0.928 | 1.01 (0.998 to 1.02) |
| Leduc, 14 ranks | once | 1.72 (1.70 to 1.74) | 1.62 (1.61 to 1.62) | 0.802 (0.793 to 0.810) | 0.775 (0.767 to 0.783) | 0.754 (0.746 to 0.763) | 0.940 | 1.04 (1.03 to 1.05) |
| Leduc, 14 ranks | every move | 1.72 (1.70 to 1.74) | 1.57 (1.56 to 1.58) | 0.766 (0.759 to 0.773) | 0.752 (0.744 to 0.761) | 0.731 (0.721 to 0.742) | 0.913 | 1.01 (0.999 to 1.02) |
| Leduc, 15 ranks | once | 1.68 (1.66 to 1.70) | 1.61 (1.59 to 1.62) | 0.812 (0.798 to 0.825) | 0.784 (0.778 to 0.791) | 0.774 (0.764 to 0.784) | 0.959 | 1.08 (1.07 to 1.09) |
| Leduc, 15 ranks | every move | 1.68 (1.66 to 1.70) | 1.56 (1.54 to 1.57) | 0.777 (0.766 to 0.788) | 0.763 (0.755 to 0.771) | 0.748 (0.736 to 0.761) | 0.928 | 1.04 (1.03 to 1.05) |
| Leduc, 16 ranks | once | 1.66 (1.64 to 1.68) | 1.63 (1.62 to 1.65) | 0.801 (0.784 to 0.818) | 0.778 (0.771 to 0.785) | 0.771 (0.764 to 0.778) | 0.982 | 1.06 (1.05 to 1.07) |
| Leduc, 16 ranks | every move | 1.66 (1.64 to 1.68) | 1.55 (1.53 to 1.56) | 0.769 (0.758 to 0.780) | 0.756 (0.747 to 0.765) | 0.748 (0.740 to 0.756) | 0.931 | 1.01 (0.996 to 1.02) |
| Leduc, 17 ranks | once | 1.63 (1.62 to 1.65) | 1.60 (1.59 to 1.61) | 0.802 (0.787 to 0.818) | 0.785 (0.778 to 0.793) | 0.776 (0.766 to 0.785) | 0.977 | 1.07 (1.06 to 1.09) |
| Leduc, 17 ranks | every move | 1.63 (1.62 to 1.65) | 1.53 (1.52 to 1.54) | 0.776 (0.765 to 0.787) | 0.768 (0.759 to 0.777) | 0.754 (0.743 to 0.766) | 0.938 | 1.03 (1.02 to 1.04) |
| Leduc, 18 ranks | once | 1.66 (1.65 to 1.68) | 1.60 (1.59 to 1.61) | 0.804 (0.790 to 0.818) | 0.790 (0.784 to 0.795) | 0.770 (0.762 to 0.778) | 0.960 | 1.09 (1.08 to 1.11) |
| Leduc, 18 ranks | every move | 1.66 (1.65 to 1.68) | 1.53 (1.52 to 1.54) | 0.773 (0.762 to 0.784) | 0.773 (0.766 to 0.781) | 0.751 (0.743 to 0.759) | 0.920 | 1.05 (1.03 to 1.07) |
| Leduc, 19 ranks | once | 1.66 (1.64 to 1.67) | 1.59 (1.57 to 1.60) | 0.815 (0.804 to 0.826) | 0.785 (0.779 to 0.792) | 0.766 (0.754 to 0.777) | 0.959 | 1.08 (1.07 to 1.09) |
| Leduc, 19 ranks | every move | 1.66 (1.64 to 1.67) | 1.54 (1.52 to 1.55) | 0.776 (0.766 to 0.787) | 0.771 (0.764 to 0.779) | 0.747 (0.735 to 0.760) | 0.927 | 1.05 (1.03 to 1.06) |
| Leduc, 20 ranks | once | 1.66 (1.64 to 1.67) | 1.60 (1.58 to 1.61) | 0.811 (0.799 to 0.823) | 0.783 (0.776 to 0.791) | 0.765 (0.753 to 0.777) | 0.966 | 1.10 (1.09 to 1.11) |
| Leduc, 20 ranks | every move | 1.66 (1.64 to 1.67) | 1.54 (1.53 to 1.55) | 0.779 (0.770 to 0.789) | 0.772 (0.764 to 0.780) | 0.749 (0.738 to 0.761) | 0.930 | 1.06 (1.05 to 1.07) |
| Liar's Dice, 3 sides | once | 1.99 (1.99 to 1.99) | 1.77 (1.74 to 1.80) | 0.773 (0.752 to 0.795) | 0.779 (0.755 to 0.804) | 0.779 (0.752 to 0.807) | 0.890 | 1.01 (1.00 to 1.02) |
| Liar's Dice, 3 sides | every move | 1.99 (1.99 to 1.99) | 1.72 (1.69 to 1.75) | 0.802 (0.778 to 0.825) | 0.808 (0.786 to 0.831) | 0.803 (0.776 to 0.831) | 0.865 | 1.02 (1.01 to 1.03) |
| Liar's Dice, 4 sides | once | 1.75 (1.73 to 1.78) | 1.48 (1.45 to 1.51) | 0.873 (0.861 to 0.886) | 0.894 (0.878 to 0.910) | 0.909 (0.895 to 0.924) | 0.844 | 0.935 (0.893 to 0.980) |
| Liar's Dice, 4 sides | every move | 1.75 (1.73 to 1.78) | 1.23 (1.22 to 1.24) | 0.816 (0.801 to 0.830) | 0.885 (0.871 to 0.899) | 0.897 (0.882 to 0.911) | 0.703 | 0.764 (0.739 to 0.791) |
| Liar's Dice, 5 sides | once | 1.78 (1.77 to 1.80) | 1.50 (1.49 to 1.52) | 0.877 (0.864 to 0.891) | 0.904 (0.891 to 0.917) | 0.914 (0.905 to 0.922) | 0.844 | 0.860 (0.820 to 0.901) |
| Liar's Dice, 5 sides | every move | 1.78 (1.77 to 1.80) | 1.48 (1.47 to 1.49) | 0.821 (0.808 to 0.833) | 0.862 (0.847 to 0.878) | 0.893 (0.881 to 0.905) | 0.831 | 0.857 (0.830 to 0.886) |
| Liar's Dice, 6 sides | once | 1.48 (1.46 to 1.51) | 1.41 (1.40 to 1.43) | 0.867 (0.856 to 0.879) | 0.923 (0.915 to 0.930) | 0.895 (0.875 to 0.916) | 0.951 | 0.840 (0.825 to 0.855) |
| Liar's Dice, 6 sides | every move | 1.48 (1.46 to 1.51) | 1.47 (1.45 to 1.49) | 0.826 (0.812 to 0.840) | 0.864 (0.852 to 0.875) | 0.818 (0.801 to 0.836) | 0.991 | 1.07 (1.04 to 1.09) |
| Goofspiel, 4 cards | once | 1.46 (1.34 to 1.59) | 1.63 (1.51 to 1.75) | 0.785 (0.720 to 0.856) | 0.831 (0.783 to 0.882) | 0.827 (0.740 to 0.925) | 1.11 | 1.27 (1.08 to 1.51) |
| Goofspiel, 4 cards | every move | 1.46 (1.34 to 1.59) | 1.58 (1.47 to 1.71) | 0.785 (0.719 to 0.857) | 0.821 (0.772 to 0.874) | 0.822 (0.733 to 0.920) | 1.08 | 1.30 (1.15 to 1.46) |
| Goofspiel, 5 cards | once | 1.49 (1.46 to 1.52) | 1.23 (1.21 to 1.24) | 0.972 (0.961 to 0.982) | 1.01 (1.01 to 1.02) | 1.08 (1.06 to 1.11) | 0.823 | 0.399 (0.342 to 0.467) |
| Goofspiel, 5 cards | every move | 1.49 (1.46 to 1.52) | 1.15 (1.14 to 1.16) | 0.838 (0.822 to 0.855) | 0.897 (0.879 to 0.916) | 0.993 (0.963 to 1.03) | 0.769 | 0.576 (0.545 to 0.608) |
