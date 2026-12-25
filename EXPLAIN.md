# The project in simple English

*Updated at the prediction check.*

**The idea.** A poker bot can get better in two ways. It can train before the game, like
studying before an exam. Or it can think before each move, like working through a question
during the exam. We ask how much studying a bit of exam-time thinking is worth, and when it
does more harm than good.

**How we measure.** We use games small enough to solve exactly: Leduc poker with 3 to 16 card
ranks, Liar's Dice and Goofspiel. For any bot we can compute how much it loses per hand to a
perfect opponent. There is no luck in that number. Training starts from random play, so we
repeat everything 20 times. "1.84 (1.74 to 1.95)" means a middle value and its 95% interval.

**What we found.**

- **In poker, the quick test was right.** Thinking once per hand is worth 1.84 (1.74 to 1.95)
  times the training for a weak bot with 4 ranks, and 1.48 (1.39 to 1.57) times with 16. It
  makes strong bots worse in every deck.
- **Other games do not follow.** In Liar's Dice with 4 sides, simple thinking is worth almost
  nothing: 1.04 (0.929 to 1.17). A strong bot then loses 48.5 (45.3 to 52.0) times as much. In
  Goofspiel, thinking once even helps strong bots. We had promised to say yes only if every game
  agrees, so most of our answers are "no".
- **Thinking again before every move makes simple thinking worse.** In poker a strong bot then
  loses about 200 to 300 times as much, and weak bots gain nothing.
- **Safe thinking works in every game.** The resolving gadget is worth 1.10 to 1.26 times the
  training for weak bots. It never clearly hurts strong ones, and planning again does no harm.
  That last point is our one clear yes.
- **Two other safe kinds are often better still.** Max-margin and "resolving with a prior" are
  worth up to 1.68 times the training, and strong bots lose less with them in every game.
- **Thinking is expensive.** You train once, but you think again every hand. In poker, simple
  thinking is the cheaper choice for 27 hands at most, in the other games for less than one.
  After that, more training would have been cheaper.
- **Slow learners gain more from thinking.** The numbers above are for thorough training. We also
  trained bots by sampling, and with small neural networks. Safe thinking once is then worth 1.34
  to 3.68 times the training, instead of 1.10 to 1.24. The networks get stuck early. In poker even
  simple thinking once always helped them, and it paid off for over 100 hands.

**Why would thinking ever hurt?** The simple kind guesses what the opponent is holding by
asking "how would a trained player have bet to get here?" Then it finds a great answer to
that guess. A perfect opponent does not have to bet that way. With 16 ranks we caught it in the
act: the perfect opponent bluffs with its worst cards, the thinking bot believes they are strong,
and folds too often. A weak bot gains more from the extra work than it loses this way. A strong
bot has little to gain, so the bad guess wins.

**Why is planning again so risky?** After the opponent acts, the bot makes a new plan against
the hands it now expects. Usually many plans tie for best. Most of them have a hole that only
a perfect opponent would find. The first plan had to avoid such holes, because the opponent
had not moved yet. For the new plan that move is in the past, so it sees no danger and picks
any of the tied plans.

**The safe way.** Before planning again, the bot writes down the most each hand of the opponent
could win against its last plan. The new plan may not give any hand more. With that promise
kept, planning again does no harm.

**What is new here.** Others have shown that thinking can hurt, explained why, and measured it
in tiny games. We put a price on it: how much training it is worth, for how many hands, where
it starts to hurt, and how all of that changes with training and with the size of the game.
Then we try to predict a bigger game before running it.

**What happens next.** The prediction for 20 card ranks is written down in
[PREDICTION.md](PREDICTION.md), and nobody has trained a bot on that game yet. If the author
agrees, we open it and see whether we were right.

---

## The five hardest interview questions

**1. Isn't this already known?**
Partly, and we say so. Papers from 2014, 2017 and 2026 show that simple thinking can backfire.
Two more, from 2021 and 2023, explain why planning again is risky and show it in tiny games.
What I found nobody doing is pricing it: how much training thinking is worth, across training
levels and game sizes, and whether small games predict a bigger one.

**2. Most of your answers are "no". Did the project fail?**
No. Before the runs we wrote down that a "yes" needs every game to agree, with a 95% interval.
Poker alone would have given us several yeses. The other games did not agree, and that is a
finding: what holds in one small game often fails in the next. The safe kinds are the ones that
work everywhere.

**3. In a tiny game the bot could remember its thinking. Isn't your comparison rigged?**
It would be if we hid that. If the bot remembers everything, training was cheaper in every
case we tried. Thinking pays only when a bot sees a small share of the game's situations.
That is false in our smallest games and true in real poker, and we report both.

**4. Real poker bots think during play and beat professionals. Doesn't that contradict you?**
No, it fits. DeepStack thinks before every move, but with a safe kind that limits what the
opponent can win. Pluribus uses the simple kind, but always plans from the start of the betting
round, because its makers knew that planning from the latest move is risky. We measure how
much each choice costs, in games small enough to score exactly.

**5. An AI wrote the code. How do you know it is right, and what did you do?**
It is checked against tools the AI did not write: OpenSpiel gives the same losses, and a
standard linear programming solver finds the same perfect play. The pass marks and locked
games were fixed before the full runs, so the results could not be tuned to look good. I
chose the question and the rules, decide at each stop, and write the introduction. I say
openly that the AI wrote the code, gave me the first numbers, and does the reviews.
