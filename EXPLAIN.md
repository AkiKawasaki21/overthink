# The project in simple English

*Updated at STOP 2.*

**The idea.** A poker bot can get better in two ways. It can train before the game, like
studying before an exam. Or it can think before each move, like working through a question
during the exam. We ask how much studying a bit of exam-time thinking is worth, and when it
does more harm than good.

**How we measure.** We use games small enough to solve exactly: Leduc poker with 3 to 20 card
ranks, Liar's Dice and Goofspiel. For any bot we can compute how much it loses per hand to a
perfect opponent. There is no luck in that number. Training starts from random play, so we
repeat everything 20 times. "1.84 (1.74 to 1.95)" means a middle value and its 95% interval.

**What we found.**

- **We could predict a bigger game.** We fitted a simple curve on poker with 3 to 16 ranks, wrote
  down what it says about 20 ranks, and only then ran that deck. All eight numbers were right by
  the rule we had fixed before. For example, thinking once should stop helping after 124 passes of
  training. It was 117 (88.0 to 155).
- **In poker, the quick test was right.** Thinking once per hand is worth 1.84 (1.74 to 1.95)
  times the training for a weak bot with 4 ranks, and 1.48 (1.42 to 1.54) times with 20. It
  makes strong bots worse in every deck.
- **Other games do not follow.** In Liar's Dice with 4 sides, simple thinking is worth almost
  nothing: 1.04 (0.929 to 1.17). In Goofspiel, thinking once helps strong bots with 4 cards and
  hurts them with 5. So for these games our guesses were often far off. We had promised to say yes
  only if every game agrees, so most of our answers are "no".
- **Thinking again before every move makes simple thinking worse.** In poker a strong bot then
  loses about 200 to 300 times as much, and weak bots gain nothing.
- **Safe thinking works if the bot thinks long enough.** The resolving gadget helped weak bots in
  all 15 games. But in Goofspiel with 5 cards, strong bots lost 1.96 (1.86 to 2.07) times as much
  with it. A safe plan is only safe once it is worked out well, and 1,024 steps were too few
  there. We let three bots think 64 times longer, and almost nothing of the harm was left.
- **Two other safe kinds are better still.** Max-margin and "resolving with a prior" made weak bots
  better in all 15 games, and with 4,096 steps strong ones too.
- **Thinking is expensive.** You train once, but you think again every hand. In poker, simple
  thinking is the cheaper choice for a weak bot for 30.0 (26.0 to 34.7) hands at most,
  in the other games for about one. After that, more training would have been cheaper.
- **Slow learners gain more from thinking.** The numbers above are for thorough training. We also
  trained bots by sampling, and with small neural networks. Thinking once with the resolving gadget
  is then worth 1.34 to 3.68 times the training, instead of 1.10 to 1.24 in the same
  games. The networks get stuck early, so in poker even simple thinking once always helped them.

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
could win against its last plan. The new plan may not give any hand more. If the bot thinks long
enough to keep that promise, planning again does almost no harm.

**What is new here.** Others have shown that thinking can hurt, explained why, and measured it
in tiny games. We put a price on it: how much training it is worth, for how many hands, where
it starts to hurt, and how all of that changes with training and with the size of the game. And
we predicted a bigger game before running it.

**What happens next.** The paper and a demo page. We will also run a few more decks between 13
and 20 ranks, because 16 does not fit the curve and we want to know if it is the only one.

---

## The five hardest interview questions

**1. Isn't this already known?**
Partly, and we say so. Papers from 2014, 2017 and 2026 show that simple thinking can backfire.
Two more, from 2021 and 2023, explain why planning again is risky. The makers of DeepStack and
Pluribus knew the danger and worked around it. What I found nobody doing is pricing it: how much
training thinking is worth, across training levels and game sizes, and whether small games
predict a bigger one.

**2. Most of your answers are "no". Did the project fail?**
No. Before the runs we wrote down that a "yes" needs every game to agree, with a 95% interval.
Poker alone would have given us several yeses. The other games did not agree, and that is a
finding: what holds in one small game often fails in the next. Two safe kinds of thinking did
work everywhere, given enough steps, and inside poker our rule predicted a bigger deck.

**3. You predicted one deck. Couldn't that be luck?**
Partly, and we measured it. One of the eight numbers, where thinking once stops helping, is hard
to measure. If we draw the random starts again, that test still says yes in 70.1% of the cases.
For thinking before every move it is 99.9%. Also, 16 ranks lies far off the same curve, and our
guesses for the other two games were often wrong. So the rule describes a trend inside poker. It
does not promise every deck, and it does not carry over to other games.

**4. In a tiny game the bot could remember its thinking. Isn't your comparison rigged?**
It would be if we hid that. If the bot remembers everything, training was cheaper in every game,
for both kinds of thinking we checked this with (simple and the resolving gadget).
Thinking pays only when a bot sees a small share of the game's situations.
That is false in our smallest games and true in real poker, and we report both.

**5. An AI wrote the code. How do you know it is right, and what did you do?**
It is checked against tools the AI did not write: OpenSpiel gives the same losses, and a
standard linear programming solver finds the same perfect play. The pass marks and the prediction
were fixed before the runs they judge, so the results could not be tuned to look good. I
chose the question and the rules, decide at each stop, and write the introduction. I say
openly that the AI wrote the code, gave me the first numbers, and does the reviews.
