// The introduction. Claude drafted it, and the author approved it.

A poker program can get better in two ways. It can train before the game, and it can stop and think during the game. Strong programs do both @moravcik2017 @brown2020. But training is paid for once, and thinking is paid for again in every hand. So we wanted to know what thinking is worth. If a program solves its current situation again before it acts, how much more training would have made it just as good?

For a game without hidden information there is an answer. In the board game Hex, ten times more training can replace about fifteen times more search @jones2021. With hidden information we found none. One study gave search and further training the same extra time in large games, and search won @kubicek2026b. That shows which of the two was better there, but not how much of one replaces the other.

Hidden information also brings a danger. The simple way to solve a situation again, called unsafe solving, takes for granted that the opponent has played as the program expected. It is known to help weak programs and to hurt strong ones @kubicek2026a. Safe solving comes with a guarantee, but a known bound for it only shrinks if training and solving both get longer @burch2017.

In this paper we put a price on thinking. We use games that are small enough to compute exactly what a strategy loses to a perfect opponent: Leduc poker with up to twenty card ranks, Liar's Dice and Goofspiel. In each of them we change how long the program trains, how long it solves, and in which way.

In Leduc poker we found three things. If a program with little training solves before every decision, it gains from a few iterations of unsafe solving and loses from many. The loss turns into a gain if it leaves one decision to its training, the last choice between folding and calling. And safe solving has to keep up with training: each solve needs about as many iterations as the whole training had, or more. We saw these patterns only after the first runs, so we wrote them down as predictions before we ran new deck sizes, and they held. In the other games the first and the third mostly did not hold, and we tested the second only in poker. Most of the questions that we had fixed before the full runs got a no. We report those too.

All of this comes from small games, and we do not claim that the numbers carry over to large ones. That thinking can help or hurt was known before. What we add is its price, and the decision behind the loss.
