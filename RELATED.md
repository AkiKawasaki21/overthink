# Related work

What each paper did, what we add, and what we must not claim as ours.

## Has someone already mapped this?

**No. I found nobody who mapped training against thinking across both training levels
and game sizes, so work can go on. But three pieces of the quick test are already
published:**

1. **Simple thinking helps weak bots and hurts strong ones.** Shown at 25 training
   levels in three games by [2601.17131](https://arxiv.org/abs/2601.17131) (January
   2026). This paper is closer to our question than 2608.30635, which the brief calls
   the closest.
2. **At the same strength, simple thinking can hurt in a small deck and help in a big
   one.** Shown by the ICML 2023 paper for 3 and 13 ranks, starting from bots of equal
   strength (0.150 by their measure).
3. **Loss against training, with and without thinking, in Leduc.** Shown by Student of
   Games (2023) and by [2312.15220](https://arxiv.org/abs/2312.15220) (2024), both with
   neural networks and safe thinking.

Nobody has turned these into an exchange rate, counted the cost of thinking per hand,
or found a rule that predicts a bigger game.

**The danger of planning again before every move is known too, and so is measuring it.**
Sokota et al. (2023) call it the non-correspondence problem, and Šustr et al. (2021) measured
it in two tiny games. Both are below. The two closest papers each picked one way of thinking:
2601.17131 scores thinking once, 2608.30635 thinks at every decision. What I found nobody
doing is **putting a price on it**: how much planning again costs, for simple and for safe
thinking, across training levels and game sizes.

"Simple" means the first kind in the brief. Papers call it unsafe, or Bayesian. "Safe"
kinds promise a loss no worse than the trained bot's, if solved fully.

## Who varied what

| Paper | Training levels | Thinking budgets | Game sizes | Thinks | Exact scoring | Exchange rate |
|---|---|---|---|---|---|---|
| 2608.30635 (2026) | 3 | 3 (2, 5, 10 seconds) | 1 per game | every move | yes, small games | no |
| 2601.17131 (2026) | 25, plus 20 random bots | 1, plus curves for one bot | 1 per game | once | yes | no |
| ICML 2023 (Liu et al.) | 1 | many | 4 Leduc decks and flop hold'em | once | yes | no |
| 1705.02955 (2017) | 3 | 1 | 3 poker games | once | yes | no |
| 2304.13138 (2023) | 1 for scoring | 1 | 2 games | every move | approximate | no |
| 2104.03113 (2021) | up to 21 per run | several (1 to 512 nodes) | 7 boards | every move | no, uses ratings | **yes** |
| Student of Games (2023) | many | several | 1 per game | every move | yes, small games | no |
| 2312.15220 (2024) | 150 | 3 depths | 1 per game | every move | yes, small games | no |
| **This project** | many | many | up to 9 per family | **both** | yes | **yes** |

"Thinks" is about the exactly scored tests. Some papers use the other way in play tests.

## The papers in the brief

**[2608.30635](https://arxiv.org/abs/2608.30635), Test-time RL in imperfect information
games (Kubíček, Lisý, Sandholm).** Thinks by continuing neural training on the current
position. Uses three trained bots each in Leduc, 5-card Goofspiel and a tiny Battleship.
Every kind of thinking helped weak bots. With the strongest bots in Leduc and Goofspiel,
even the safe kind seemed to add a little loss, which they put down to noise and too few
steps. In large games they gave thinking and extra training equal time, but scored by
head-to-head play. *We add: many training levels, many sizes, and an exchange rate.*

**[2601.17131](https://arxiv.org/abs/2601.17131), Equilibrium refinements improve
subgame solving (same authors, IJCAI 2026).** Takes 25 checkpoints of CFR in Leduc,
5-card Goofspiel and 4-sided Liar's Dice, and thinks for 5,000 steps. Simple thinking is
good with weak bots and gets worse as they improve. Their fix is to start the safe
resolving gadget from the trained strategy's own guess about the opponent. It gave gains
like simple thinking without the risk. *We add: game size, budget, cost, and the
exchange rate. We should test their fix as a fifth kind of thinking.*

**[2104.03113](https://arxiv.org/abs/2104.03113), Scaling scaling laws with board games
(Jones, 2021).** Trains about 200 AlphaZero models on Hex boards from 3x3 to 9x9. Ten
times more training buys about fifteen times less thinking at the same strength. Fits on
small boards predict bigger ones. Hex has no hidden cards, so thinking never faced the
trap we study. *We add: hidden information, where thinking can backfire, and exact
scoring instead of ratings.*

**[2304.13138](https://arxiv.org/abs/2304.13138), The update-equivalence framework
(Sokota et al., ICLR 2024).** Thinks by making one careful training-style update at the
current decision, instead of solving the rest of the game. For games with opponents, the
loss was scored only on top of a random bot, and only approximately. *We add: exact
scoring on top of many trained bots.*

**[1705.02955](https://arxiv.org/abs/1705.02955), Safe and nested subgame solving (Brown
and Sandholm, 2017).** Compares simple and safe thinking in three poker games, each with
bots at three levels of detail. Simple thinking was often best, but in the large flop
game with the most detailed bot it raised the loss from 41 to 397 (thousandths of a big
blind per hand). The safe kinds lowered it to about 20. *We add: a map of where this
flips.*

**[Opponent-limited online search](https://proceedings.mlr.press/v202/liu23k.html) (Liu
et al., ICML 2023).** Makes thinking cheaper by limiting what the opponent may do.
Starting from a loss of 0.150, simple thinking gave 0.195 with 3 ranks but 0.044 with 13.
(Their table has a second row with the same 3-rank label, at 0.142. They define total loss
as the sum over both seats, ours is the average, so do not compare the numbers directly.)
Also shows safe thinking needs more steps as games grow. *We add: this comparison at every
training level, not one.*

## Others that matter

- **[Burch, Johanson and Bowling](https://arxiv.org/abs/1303.4441) (2014)** invented the
  resolving gadget and first showed the gap between safe and simple thinking in Leduc.
- **[Student of Games](https://arxiv.org/abs/2112.03178) (Schmid et al., 2023)** plots
  exact loss in Leduc against training steps, one line per thinking budget. More of
  either helped. An exchange rate could be read off that plot, but they do not do it.
- **[Look-ahead search on policy networks](https://arxiv.org/abs/2312.15220) (Kubíček,
  Burch, Lisý, 2024)** scores ten networks in Leduc and 5-card Goofspiel every 500
  training steps, with and without thinking. Deeper thinking kept its lead throughout.
- **[ReBeL](https://arxiv.org/abs/2007.13544) (Brown et al., 2020)** describes its poker
  bot's strength as equal to about 125 passes of full-game training. That is our
  "worth X times the training" idea, used once, for a whole bot.
- **[Subgame solving without common knowledge](https://arxiv.org/abs/2106.06068) (Zhang
  and Sandholm, 2021)** starts from perfect play in about ten small games and finds safe
  thinking does not spoil it.
- **[Monte Carlo continual resolving](https://arxiv.org/abs/1812.07351) (Šustr, Kovařík,
  Lisý, 2018)** fixes the time before play, varies the time per move, and sees loss fall.
- **[Scalable decision making for games of imperfect
  information](https://arxiv.org/abs/2511.07312) (Sokota et al., 2025)** beats the best
  human at Stratego. Its thinking helps, but plays far worse than no thinking when the
  pull towards the trained strategy is removed. This is backfiring at full scale.

- **[Abstracting imperfect information away](https://arxiv.org/abs/2301.09159) (Sokota et al.,
  ICML 2023)** explains why planning again fails, and calls it the non-correspondence problem.
  Once a player has moved, the player who moves later can pick any best reply to what is
  expected. Many replies tie, and some of them can be exploited as badly as possible. It lists
  three ways out: give the opponent an opt-out value (the resolving gadget and max-margin),
  follow one search to the end of the hand (ReBeL), or, their own idea, add a small preference
  for mixed play so that only one answer is best. It shows the problem in a version of
  rock-paper-scissors and in Kuhn poker.
- **[Sound algorithms](https://arxiv.org/abs/2006.08740) (Šustr et al., 2021)** shows what goes
  wrong when a bot plans each spot separately. In a tiny coin-matching game each single plan
  was within about 0.001 of perfect. The bot stitched together from them still lost 0.17, even
  after a million steps. They saw the same in Kuhn poker. Keeping every plan in line with one
  overall strategy, as DeepStack does, avoids it.
- **[Pluribus](https://www.science.org/doi/10.1126/science.aay2400) (Brown and Sandholm,
  2019)** beat professionals at six-player poker with simple thinking. Its supplement says
  that planning from the latest decision can go badly wrong. So Pluribus always planned from
  the start of the betting round and kept its own earlier moves fixed. It also says simple
  thinking is usually fine when many cards could come just before, citing 1705.02955. That
  fits our finding that the harm fades with more ranks. I found no measurement of either point
  in the paper or its supplement.
- **[DeepStack](https://arxiv.org/abs/1701.01724) (Moravčík et al., 2017)** plans before every
  move and keeps a limit on what the opponent can win, which is the resolving idea.
- **Bots for games too big to score exactly.** Simple or unsafe search clearly helped in a
  collectible card game ([2609.06816](https://arxiv.org/abs/2609.06816), 2026), and thinking
  gave most of the strength in competitive Pokémon
  ([2608.29197](https://arxiv.org/abs/2608.29197), 2026). Both report win rates and losses to
  approximate attackers, in one game each. Neither says how much training the thinking is worth.
- **[Safe subgame resolving in multiplayer games](https://arxiv.org/abs/2611.25981) (Li and
  Huang, November 2026)** shows that thinking can raise the loss with three or more players,
  and gives a check for it. We only study two players.

**Thinking backfires elsewhere too.** Deeper search can give worse moves in chess-like
games ([Nau, 1982](https://www.cs.umd.edu/~nau/papers/nau1982investigation.pdf);
[Nguyen and Ramanujan, 2024](https://arxiv.org/abs/2212.05208)), and longer reasoning can
lower a language model's accuracy ([Gema et al., 2025](https://arxiv.org/abs/2507.14417)).
Those have different causes from ours.

## Have others shown the two patterns that the author's second Claude saw?

Both were seen after the locked games had opened ([results/patterns.md](results/patterns.md)). So
on 26 December 2026 I searched for each of them, and read the pages and figures themselves.

**(b) Safe thinking stops helping after about 0.8 passes of training per step (1.0 from the usual
start of CFR+). The direction is known. I found nobody who measured the rate.**
- [Burch's thesis (2017)](https://poker.cs.ualberta.ca/publications/Burch_Neil_E_201712_PhD.pdf)
  comes closest in theory. Its theorem 12 bounds the loss of planning again before every move. There,
  the training and every plan get the same number of passes. That is a rate of 1. It measures no
  rate. I had missed this until a strict AI reviewer of the paper pointed
  to it.
- [DeepStack](https://arxiv.org/abs/1701.01724) proves a bound on the loss with two parts: one from
  what was trained, and one that shrinks as the steps grow (its Theorem 1). So a better bot must
  need more steps.
- [Schmid's thesis (2021)](https://arxiv.org/abs/2111.05884), figure 20.12, varies both in Leduc:
  10, 20 or 40 passes behind the trained values, and up to 150 steps. More of either lowers the
  loss towards a limit. It has no bot that does not think, so no point where thinking stops paying.
- [Opponent-limited online search](https://proceedings.mlr.press/v202/liu23k.html), figures 4 to 6:
  safe kinds first lose more than the trained bot and need many steps to beat it. Bigger games need
  more. Each game has one trained bot.
- [Burch, Johanson and Bowling](https://arxiv.org/abs/1303.4441), figure 5, do the same for one bot.
  Their figure 4 varies two things inside the training: passes over the first part of the game, and
  steps for each later part. Every line flattens out, so too few in one place cannot be made up for
  in the other.
- [2608.30635](https://arxiv.org/abs/2608.30635) saw safe thinking add a little loss for its best
  bots in Goofspiel and Leduc, and suspects that the time was too short.

**(c) With simple thinking before every move, a few steps are best for a weak bot and many are
worse than none. Half of this has been shown: more simple thinking can make a bot worse and worse.
I found nobody who shows the turn from gain to loss for one weak bot, or where the harm sits.**
- [2608.30635](https://arxiv.org/abs/2608.30635) comes closest. In its figure 2, simple thinking in
  matching pennies and rock-paper-scissors makes a nearly perfect bot worse with every step. In its
  figure 3, for Battleship, thinking before every decision for 2, 5 and 10 seconds makes the middle
  and the strongest bot worse each time, and worse than no thinking. The text explains the first
  and does not mention the second. Their weakest bot gains more with more time.
- [Lisý, Lanctot and Bowling (2015)](https://mlanctot.info/files/papers/aamas15-iioos.pdf) show the
  turn for tree search with hidden cards. In three small games the plan first gets better and then
  always starts to get worse. In Goofspiel, more time per move also makes the bot worse. In Liar's
  Dice it does not.
- In figure 20.12 of Schmid's thesis the bot with the weakest trained values is best at about 20
  steps and then slowly gets worse. The text does not mention it.
- In figure 3 of [2601.17131](https://arxiv.org/abs/2601.17131) simple thinking, once per hand, is
  best after about ten steps in Goofspiel and Liar's Dice and then slightly worse. It stays far
  better than no thinking. The text does not mention that either.

So I will not call either shape a discovery. What I add is the measured rate in (b) over many
decks. For (c) I add where the gain turns into a loss, measured against not thinking at all, and
the one decision that turns the harm into a gain for weak bots
([results/last_call.md](results/last_call.md)).

## How others compare a one-time cost with a repeated one

- **[Sardana et al.](https://arxiv.org/abs/2401.00448) (2024)** add training cost to
  running cost times expected use, then minimise the total for a language model.
- **[Villalobos and Atkinson, Epoch AI](https://epoch.ai/publications/trading-off-compute-in-training-and-inference)
  (2023)** say the best split depends on how often a model is used. They also find that
  the room to trade shrinks to nothing as Hex bots near perfect play.
- **[Snell et al.](https://arxiv.org/abs/2408.03314) (2024)** compare thinking with more
  pre-training at matched arithmetic cost for language models.

Our break-even hands (see PLAN.md) follows the same idea for a game.

## What we add

1. **One unit** for training and thinking, and an exchange rate between them that counts
   the cost of every hand played.
2. **The full grid**: training level, thinking budget, kind of thinking and game size,
   under one set of rules, scored exactly.
3. **The price of planning again before every move**, for simple and for safe thinking, at
   every training level and game size.
4. **Where thinking starts to hurt**, and how that point moves as the game grows.
5. **Three kinds of training** under the same test: full passes, sampled passes and small
   neural networks.
6. **A rule** fitted on small poker decks and tested on a bigger one nobody had looked at.

## How I searched, and what I could have missed

I read the six papers in the brief and searched the web and arXiv for training against
thinking, thinking budgets, blueprint strength, game size, and when a bot thinks. I also
listed the newest arXiv papers on this kind of thinking, up to November 2026. I checked who
cites 2608.30635 (one paper, not relevant) and 2106.06068 (23 papers).

The same check failed twice for 2601.17131 and the ICML 2023 paper, because the citation
service limits how often I may ask. The author's second Claude ran it instead. The only
papers found citing 2601.17131 are 2608.30635 and 2611.25981, and both are above. No list was
available for the ICML 2023 paper, so a follow-up to that one could still be missing.

I searched again on 26 December 2026, after the locked games had been run, and found no newer
paper that maps this.
