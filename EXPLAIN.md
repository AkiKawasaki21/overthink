# The project in simple English

*Updated at STOP 1.*

**The idea.** A poker bot can get better in two ways. It can train before the game, like
studying before an exam. Or it can think before each move, like working through a question
during the exam. We ask how much studying a bit of exam-time thinking is worth, and when it
does more harm than good.

**How we measure.** We use card games small enough to solve exactly. For any bot we can
compute how many chips it loses per hand to a perfect opponent. There is no luck in that
number and no guessing.

**What we know so far**, from small versions of Leduc poker and the simplest kind of thinking:

- **Thinking once per hand helps weak bots a lot.** With 3 card ranks and 16 rounds of
  training, a bot loses 0.28 chips a hand. With thinking it loses 0.07, as good as twice the
  training.
- **It hurts strong bots.** After 64 rounds a bot loses 0.02. With the same thinking it loses
  0.12, about five times worse.
- **Bigger decks delay the harm.** With 3 card ranks, thinking once stops helping after about
  28 rounds of training. With 13 ranks it takes about 180.
- **Thinking again before every move is far worse.** It stops helping after 6 to 9 rounds, in
  every deck we tried. Bigger decks do not delay it at all.
- **A safe kind of thinking fixes this.** It is worth less, about 1.1 to 1.3 times the
  training. But it helps weak and strong bots alike, and planning again before every move does
  no harm.
- **Thinking is expensive.** You train once, but you think again every hand. In these tiny
  games, long thinking costs more than the training it replaces after a hand or two. Short
  thinking is better value.

**Why would thinking ever hurt?** The simple kind guesses what the opponent is holding by
asking "how would a trained player have bet to get here?" Then it finds a great answer to
that guess. A perfect opponent does not have to bet that way. A weak bot gains more from the
extra work than it loses from the bad guess. A strong bot has little to gain, so the bad guess
wins.

**Why is planning again so risky?** After the opponent acts, the bot makes a new plan against
the hands it now expects. Usually many plans tie for best. Most of them have a hole that only
a perfect opponent would find. The first plan had to avoid such holes, because the opponent
had not moved yet. For the new plan that move is in the past, so it sees no danger and picks
any of the tied plans. Folding or calling is the simplest case: when both look equally good, a
fresh plan just picks one, while good play mixes them.

**The safe way.** Before planning again, the bot writes down the most each hand of the opponent
could win against its last plan. The new plan may not give any hand more. With that promise
kept, planning again does no harm.

**What is new here.** Others have shown that thinking can hurt, explained why, and measured it
in tiny games. We put a price on it: how much training it is worth, for how many hands, where
it starts to hurt, and how all of that changes with training and with the size of the game.
Then we try to predict a bigger game before running it.

**What happens next.** Build a fast solver and check it against two outside methods. Test
more safe kinds of thinking, other kinds of training and other games. Find a rule on the small
games, lock in its prediction, and stop so the author can look. Only then run the biggest one.

---

## The five hardest interview questions

**1. Isn't this already known?**
Partly, and we say so. Papers from 2014, 2017 and 2026 show that simple thinking can backfire.
Two more, from 2021 and 2023, explain why planning again is risky and show it in tiny games.
What I found nobody doing is pricing it: how much training thinking is worth, across training
levels and game sizes, and whether small games predict a bigger one.

**2. How can doing more work make a bot worse?**
Because the extra work answers a question built on an assumption: that the opponent got here
the way a trained player would. More thinking makes the bot surer of that answer, not more
right. With 3 ranks and 64 rounds of training, going from 256 to 1,024 steps changes almost
nothing. The assumption is the problem, not the effort.

**3. Real poker bots think during play and beat professionals. Doesn't that contradict you?**
No, it fits. DeepStack thinks before every move, but with a safe kind that limits what the
opponent can win. Pluribus uses the simple kind, but always plans from the start of the betting
round, because its makers knew that planning from the latest move is risky. We measure how
much each choice costs, in games small enough to score exactly.

**4. In a tiny game the bot could remember its thinking. Isn't your comparison rigged?**
It would be if we hid that. If the bot remembers everything, training was cheaper in every
case we tried. Thinking pays only when a bot sees a small share of the game's situations.
That is false in our smallest games and true in real poker, and we report both.

**5. An AI wrote the code. How do you know it is right, and what did you do?**
It is checked against tools the AI did not write: OpenSpiel gives the same losses, and a
standard linear programming solver gives the same game values. The pass marks and locked
games were fixed before the full runs, so the results could not be tuned to look good. I
chose the question and the rules, decide at each stop, and write the introduction. I say
openly that the AI wrote the code, gave me the first numbers, and does the reviews.
