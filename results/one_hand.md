# One real hand

Made by `scripts/one_hand.py`. Leduc with 6 ranks: two each of 9, 10, J, Q, K, A. The bot had 8 passes of training and thinks before every move, with the simple kind. Of the 20 bots, this is the one whose harm from 1,024 steps is closest to the average: 1.53 times the loss (average 1.52). The hand is the one where the new answer costs it the most.

**The hand.** The bot holds K. In round one the opponent checked, the bot raised, the opponent called. The table card is A. Now the opponent checks, the bot raises, and the opponent raises again. Folding costs 7 chips. Calling wins or loses 11.

|  | No thinking | 16 steps | 1,024 steps |
|---|---|---|---|
| The bot calls | 91% | 100% | 0% |
| It thinks: the opponent has 9 | 9% | 3% | 0% |
| It thinks: the opponent has 10 | 20% | 5% | 2% |
| It thinks: the opponent has J | 20% | 16% | 7% |
| It thinks: the opponent has Q | 11% | 19% | 9% |
| It thinks: the opponent has K | 37% | 35% | 0% |
| It thinks: the opponent has A | 3% | 23% | 82% |
| So calling is worth, in chips | 6.33 | 2.19 | -7.02 |
| Folding is worth | -7 | -7 | -7 |
| A perfect opponent raises here with | A | A | every card |
| Loss per hand of the whole bot | 0.463 | 0.353 | 0.709 |

With its trained answer in this one spot, the bot that thinks for 1,024 steps would lose 0.0679 less per hand.

**It is not a rare case.** In 20 of the 20 bots the most harmful answer is a last fold or call. In 20 of them the bot now folds a hand that it called before thinking and after 16 steps.
