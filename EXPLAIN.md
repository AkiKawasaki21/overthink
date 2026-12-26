# The project in simple English

*Updated at STOP 4.*

**The idea.** A poker bot can get better in two ways. It can train before the game, like studying
before an exam. Or it can think before each move, like working through a question during the exam.
We ask how much studying a bit of exam-time thinking is worth, and when it does more harm than good.

**How we measure.** We use games small enough to solve exactly: Leduc poker with 3 to 20 card ranks,
Liar's Dice and Goofspiel. For any bot we can compute how much it loses per hand to a perfect
opponent. There is no luck in that number. But every training run starts in a different random way,
so we repeat everything 20 times. "1.84 (1.74 to 1.95)" means a middle value and its 95% interval.
In poker these random starts even train better bots than the usual start. One reason: from the usual
start, all hands begin with the same plan. If all hands share one random plan instead, 40% to 71% of
the advantage is gone. A second test of this idea failed, so the rest is still open.

**What we found.**

- **The right amount of thinking helps a weak poker bot, too much hurts it.** This is about simple
  thinking before every move, and a weak bot has had only 6 to 9 passes of training. With 16 steps
  thinking is worth 1.16 to 1.32 times that training. With 1,024 steps the bot is worse off than
  without thinking. We saw this in nine decks, wrote it down as a guess, and then ran five new ones:
  right in 5 of 5.
- **One decision turns that harm into help.** It is the last fold or call. If a weak bot does not
  plan again there, long thinking helps, in all 14 decks. Planning only once per hand is better
  still.
- **Safe thinking must keep up with training.** In poker, a safe plan with as many steps as the bot
  had passes of training gains nothing, and a shorter one does harm. Twice as many steps helped
  every time. We had guessed how much training each number of steps can keep up with. In the new
  decks 69 of 70 parts of that guess were right.
- **We could predict a bigger deck, with some luck.** We fitted simple curves on 3 to 16 ranks,
  wrote down what they say about 20, and only then ran that deck. All eight numbers were right by
  our rule. But simply copying 16 ranks gets 6 of the 8 right as well. And one number is shaky:
  thinking once should stop helping after 124 passes, and we measured 117 (88.0 to 155). With 200
  new random starts it is 109 (94.7 to 126), and our rule needs at least 107. So that yes is close
  to a coin toss. And in 4 of the five new decks the curve for this number was wrong.
- **A second solver agrees where it looked, at 1,024 steps.** Another copy of the AI wrote it,
  without using our code. With other random starts it finds the same on five of the eight numbers,
  on the repair at the last fold or call, and on the curve that fails. For the shaky number it finds
  102 (88.9 to 117), which would be a no.
- **Much of this does not carry over.** The patterns mostly fail in Liar's Dice and Goofspiel. They
  also change if the bot trains in another way: after training on random hands, long thinking still
  helps weak bots in 4 of 5 decks. And we had promised to say yes only if every game agrees, so most
  of our nine answers are "no".
- **Strong bots should not think the simple way.** If a strong poker bot does so before every move,
  it loses 189 to 336 times as much. Safe thinking helps it, if it thinks long enough.
- **Thinking is expensive.** You train once, but you think again every hand. If a weak bot thinks
  for 1,024 steps, more training would have been cheaper already in the first hand. With the best
  number of steps, simple thinking is the cheaper way for a weak poker bot for 30.0 (26.0 to 34.7)
  hands at most, and in the other games for about one.

**Why would thinking ever hurt?** Take one real hand from our runs. The bot holds a king, and an ace
lies on the table. Only the other ace beats it. The bot raises, and the opponent raises back.
Folding costs 7 chips, calling wins or loses 11. The trained bot nearly always calls, so a perfect
opponent raises back only with the ace, which is rare. After 1,024 steps the bot always folds. In
its head, the opponent now plays almost perfectly and bluffs just so often that folding and calling
cost the same. So the bot sees no difference. But the real opponent sees a bot that always folds,
and raises back with every card.

**Why does safe thinking not have this problem?** Before planning again, the bot writes down the
most that each hand of the opponent could win against its last plan. The new plan may not give any
hand more. A plan that always folds would break that promise.

**What is new here.** Others have shown that thinking can hurt, explained why, and measured it in
tiny games. We put a price on it: how much training it is worth, for how many hands, and how that
changes with training and with the size of the game. We also found one decision that turns the harm
into help.

**Who did what.** Copies of Claude, an AI model, did nearly all of the work. One copy suggested the
question, wrote the brief and the rules, and drafted most of the author's answers at the stops. It
also checked the work with a solver of its own. Another copy, the coding agent, wrote the rest of
the code, ran the experiments and drafted the paper. The author picked the question from the
suggestions, approved every stage, and writes the introduction.

**What happens next.** The paper ([paper/paper.pdf](paper/paper.pdf)) still needs that introduction.
The demo page ([site/index.html](site/index.html)) works on its own. [RELEASE.md](RELEASE.md) has
the steps to publish both, and says what they show about the author.

---

## The five hardest questions

**1. Isn't this already known?**
Partly, and we say so. Papers from 2014, 2017 and 2026 show that simple thinking can backfire. Two
more, from 2021 and 2023, explain why planning again is risky. Even the falling part of our curve
has been seen. What we found nobody doing is pricing it: how much training thinking is worth, where
the gain turns into a loss, and which decision tips it.

**2. Most of your answers are "no". Did the project fail?**
No. Before the runs we wrote down that a "yes" needs every game to agree, with a 95% interval. Poker
alone would have given us several yeses. The other games did not agree, and that is a finding: what
holds in one small game often fails in the next.

**3. How much of this is luck or hindsight?**
We tried to measure that. The yes for thinking once is close to a coin toss, and we say so wherever
it appears. The two patterns were seen after the fact. So we pushed them as guesses to GitHub before
anyone ran five new decks, and both held. But those decks lie between decks we knew. And the first
pattern is about weak bots only: much weaker ones gain from long thinking too, and much stronger
ones lose even with a few steps.

**4. In a tiny game the bot could remember its thinking. Isn't your comparison rigged?**
It would be if we hid that. If the bot remembers everything, training was cheaper in every game, for
both kinds of thinking we checked this with (simple and the resolving gadget). Thinking pays only
when a bot sees a small share of the game's situations. That is false in our smallest games and true
in real poker, and we report both.

**5. An AI did nearly all of this. How do you know it is right, and what did you do?**
It is checked against tools the AI did not write: OpenSpiel gives the same losses, and a standard
linear programming solver finds the same perfect play. The pass marks, the prediction and the
guesses were fixed before the runs they judge. Every number in the paper is read from a results file
by a script. I picked the question from the AI's suggestions, approved every stage, and write the
introduction. Another copy of the AI, in a separate chat, wrote the brief and the rules and drafted
most of my answers. No expert has reviewed the work yet. I say all of this openly.
