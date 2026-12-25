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
- **Thinking again before every move is far worse.** It stops helping after 6 to 8 rounds, in
  every deck we tried. Bigger decks do not delay it at all.
- **Thinking is expensive.** You train once, but you think again every hand. In these tiny
  games, long thinking costs more than the training it replaces after a hand or two. Short
  thinking is better value.

**Why would thinking ever hurt?** The simple kind guesses what the opponent is holding by
asking "how would a trained player have bet to get here?" Then it finds a great answer to
that guess. A perfect opponent does not have to bet that way. A weak bot gains more from the
extra work than it loses from the bad guess. A strong bot has little to gain, so the bad guess
wins.

**Why is every move worse?** Take the last decision: fold or call. Good players mix the two,
so nobody can read them. A bot that thinks again right there has nothing left to plan. It
works out which choice looks better and always makes it. A perfect opponent learns that habit.

**What is new here.** Others have shown that thinking can hurt. We measure the price: how
much training it is worth, for how many hands, where it starts to hurt, and how that changes
as the game grows. We also measure thinking once against thinking every move. Experts have
warned about that choice, but I found no one who measured it. Then we try to predict a bigger
game before running it.

**What happens next.** Build a fast solver and check it against two outside methods. Test
safer kinds of thinking, other kinds of training and other games. Find a rule on the small
games, lock in its prediction, and only then run the biggest one.

---

## The five hardest interview questions

**1. Isn't this already known?**
Partly, and we say so. Papers from 2014, 2017 and 2026 show that this kind of thinking can
backfire, and one from 2023 shows deck size matters. Nobody had put training and thinking on
one scale, counted the cost per hand, compared once with every move, or predicted a bigger
game from smaller ones.

**2. How can doing more work make a bot worse?**
Because the extra work answers a question built on an assumption: that the opponent got here
the way a trained player would. More thinking makes the bot surer of that answer, not more
right. With 3 ranks and 64 rounds of training, going from 256 to 1,024 steps changes almost
nothing. The assumption is the problem, not the effort.

**3. Real poker bots think during play and beat professionals. Doesn't that contradict you?**
No, it fits. DeepStack thinks before every move, but with a safer kind that limits what the
opponent can win. Pluribus uses the simple kind, but always plans from the start of the betting
round, because its makers knew that planning from the latest move is risky. We measure how
risky, in games small enough to score exactly, and we test safer kinds next.

**4. In a tiny game the bot could remember its thinking. Isn't your comparison rigged?**
It would be if we hid that. If the bot remembers everything, training was cheaper in every
case we tried. Thinking pays only when a bot sees a small share of the game's situations.
That is false in our smallest games and true in real poker, and we report both.

**5. An AI wrote the code. How do you know it is right, and what did you do?**
It is checked against tools the AI did not write: OpenSpiel gives the same losses, and a
standard linear programming solver gives the same game values. The pass marks and locked
games were fixed before the full runs, so the results could not be tuned to look good. I
chose the question and the rules, decide at each stop, and write the introduction. I say
openly that the AI wrote the code.
