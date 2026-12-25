# Plan

Written before the full runs. Once you approve it at STOP 1, this file, `plan.json` and the
code that judges the results are frozen. Changing them later needs your OK.

## The question

In poker-like games, how much extra training is thinking before each move worth? When
does thinking backfire? How do both change as the game grows?

## Words used here

- **Loss**: chips lost per hand to a perfect opponent, averaged over both seats.
- **Random play**: every legal action equally likely. It loses about 2.4 a hand in Leduc.
- **Pass**: one round of CFR+ training over the whole game.
- **Step**: one round of CFR+ on just the part of the game being thought about.
- **Ratio**: loss with thinking divided by loss without it. Below 1 helps, above 1 hurts.
- **Worth**: the training that would match the thinking bot, divided by the training it
  had. Worth 2 means "as good as twice the training".
- **Weak bot** and **strong bot**: a bot at the moment its loss falls to 25% (weak) or 0.1%
  (strong) of random play's loss. This compares equally good bots, whatever the game.
- **Stopping point**: the amount of training at which thinking stops helping.

## What I had already seen when I wrote this

- Leduc with 3, 5, 8 and 13 ranks and simple thinking, in `results/quick_test.md`,
  `unit_options.md`, `pilot.md` and `pilot_why.md`. The pass marks were set knowing these.
- An AI reviewer attacked an earlier version of this plan. It ran its own checks on the same
  four decks, safer kinds included, and told me what it found. It also saw how fast Liar's
  Dice (3 and 4 sides) and Goofspiel (4 cards) train. I have not looked at those curves.
- 2601.17131 reports how thinking once behaves in 5-card Goofspiel and 4-sided Liar's Dice.

So **tests 1 to 5 are scored only on sizes nobody here has seen thinking results for.**

## 1. One unit for training and thinking

| Option | Good | Bad |
|---|---|---|
| **Positions visited** | Same meaning for training and thinking. Does not depend on the computer or the code. Standard in this field. | Ignores that a neural network does far more arithmetic per position. |
| Passes and steps | Simplest. | Not comparable: one pass costs as much as 16 steps with 3 ranks, but 66 with 13. |
| Arithmetic operations | Fair to neural networks. | Depends on how cleverly the code is written. |
| Seconds | What you really wait for. | Measures the code and how busy the computer is. From 3 to 13 ranks a pass visits 86 times more positions. The time went up 1.1, 1.4 and 3.1 times in three runs of the same script. |

**I recommend positions visited.** A position is one point in the game tree for one pair
of hands. Every visit counts, including visits made to train a network. For networks I
will also report arithmetic operations, as a check on the unit's weak spot.

What a thinking bot is charged for: every plan it makes during a hand, averaged over both
seats. Safer kinds also pay for the extra choice they give the opponent, and half a step per
plan for working out what the opponent was promised.

## 2. Comparing a one-time cost with a cost paid every hand

| Option | Good | Bad |
|---|---|---|
| Worth only ("2 times the training") | Easy to say. | Hides the price. 1,024 steps can be worth 2 times the training and still be a bad deal. |
| **Break-even hands** | One number that includes the price. Says when to think and when to train. | Assumes the bot forgets its thinking after each hand. |
| Total cost for a fixed number of hands | Closest to real use. | The answer depends on the number you pick. |
| Pay once, remember everything | Fair to tiny games, where the same spots come up again and again. | Impossible in big games, which are the reason to think at all. |

**I recommend break-even hands, always shown next to worth.**

> Break-even hands = (extra training that gives the same loss) ÷ (average thinking per hand)

If you will play fewer hands than this, think. If more, train instead. How often a hand
reaches the thinking stage is taken from the bot playing itself. The number uses whichever
budget up to 1,024 steps gives the best value, so it is an upper limit: the most hands for
which thinking can ever be the cheaper choice.

What this looks like after 16 passes, thinking once (one run each, from
`results/unit_options.md`):

| Ranks | Loss | With 1,024 steps | Worth | Break-even hands | Best-value steps | Break-even hands there |
|---|---|---|---|---|---|---|
| 3 | 0.276 | 0.070 | 2.03 | 0.4 | 32 | 8 |
| 5 | 0.278 | 0.114 | 1.82 | 0.6 | 32 | 16 |
| 8 | 0.242 | 0.121 | 1.80 | 1.0 | 32 | 27 |
| 13 | 0.223 | 0.127 | 1.63 | 1.2 | 32 | 28 |

So long thinking gives the lowest loss but is poor value in small games. Short thinking
gets most of the gain and pays for itself over more hands as the game grows.

**Two warnings that go with this number.**
- *A bot in a tiny game could remember its thinking.* I will always report that case too.
  Then training was cheaper in every case so far (the matching extra training was never more
  than 0.63 of the cost of thinking). Thinking earns its keep only when a bot meets a small
  share of the game's situations, as in real poker.
- *Break-even hands grow with the game mostly because training must cover more situations.*
  That is true but not a discovery. So test 2 asks about worth, which leaves this out.

## 3. Games

| Game | Open sizes | Tests 1 to 5 scored on | Locked size |
|---|---|---|---|
| Leduc, 2 suits | 3, 4, 5, 6, 8, 10, 13, 16 ranks | 4, 6, 10, 16 | **20 ranks (main test)** |
| Liar's Dice, 1 die each | 3, 4, 5 sides | 3, 4, 5 | 6 sides |
| Goofspiel, hidden bids, prizes from high to low | 4 cards | 4 | 5 cards |

**What locked means.** Until the prediction is on GitHub, nobody trains or thinks on a
locked game. Only three things are allowed there, to check the solver: counting positions,
scoring random strategies, and finding the value of perfect play. The code refuses the rest.
Goofspiel with 5 cards is a repeat of published work, so it is not a surprise test.

## 4. Training

- **Full passes.** CFR+ as in the quick test, at 20 levels from 1 to 1,024 passes. 20 random
  starts, plus the quick test's even start, which is reported but not averaged.
- **Sampled passes.** External sampling (chance and the opponent's moves are drawn at
  random). 20 seeds. Levels double in positions visited.
- **Small neural networks.** 10 seeds. I will choose the recipe on 3-rank Leduc by its loss
  *without* thinking, before seeing any thinking result for networks.

**Why random starts?** CFR+ has to begin with some strategy, and that arbitrary choice moves
the answers. With 8 ranks, thinking once stops helping after 105 passes from the quick test's
start, but anywhere from 68 to 187 passes from ten random ones (`results/pilot.md`).

## 5. Thinking

1. **Simple**: solve the rest of the game afresh, trusting a guess at how both players got here.
2. **Resolving gadget**: let the opponent walk away for what they were already promised.
3. **Max-margin**: let the opponent pick the hand where our improvement is smallest.
4. **One-step update** (2304.13138): one careful training-style update at this decision.
   Its budget is the number of sampled playouts, plus an exact version. Its two settings
   are chosen once on 3-rank Leduc, then fixed.
5. **Extra: resolving with a prior** (2601.17131): the gadget, starting from the trained
   strategy's guess about the opponent. Reported, but not part of any test below.

Budgets are 1 to 1,024 steps, doubling. Bots close to "strong" also get 4,096. Tests use a
fixed 1,024 steps per plan, never the best budget picked afterwards. The one exception is
break-even hands, which ask how long thinking can ever pay (section 2).

### When the bot thinks: both ways, everywhere

Each game opens with moves played from training: round one in Leduc, the first bid in Liar's
Dice, the first card in Goofspiel. After that there are two ways to think:

- **Once.** The bot plans the whole rest of the hand and follows that plan. This is the quick
  test's way, and how 2601.17131 does it. The poker bot Pluribus came close to it: it planned
  many times, but always from the start of the betting round.
- **Every move.** The bot plans again before each of its later decisions. Each new plan
  starts from the beliefs, and the promises to the opponent, of its last plan. This is what
  the question says ("before each move"), and how 2608.30635 does it.

**This choice decides the answer.** Simple thinking on the decks I know, 512 steps per plan,
10 random starts, 95% intervals (`results/pilot.md`):

| Ranks | Once: stops helping at | Every move: stops helping at | Once: worth, weak bot | Every move: worth, weak bot |
|---|---|---|---|---|
| 3 | 28 passes (26 to 30) | 8 (8 to 9) | 2.22 (1.99 to 2.47) | 0.85 (0.78 to 0.91) |
| 5 | 57 (50 to 65) | 7 (6 to 8) | 1.78 (1.64 to 1.94) | 0.99 (0.88 to 1.10) |
| 8 | 87 (75 to 100) | 7 (6 to 8) | 1.63 (1.54 to 1.72) | 1.08 (1.00 to 1.17) |
| 13 | 180 (151 to 215) | 6 (5 to 7) | 1.48 (1.39 to 1.58) | 0.98 (0.91 to 1.06) |

The main cause is the last fold-or-call decision (`results/pilot_why.md`). Good play there is
often a mix. A fresh plan at that point has nothing left to plan, so it always picks the same
side, and a perfect opponent punishes that. The makers of Pluribus warned about planning from
the latest decision in 2019. I found nobody who has measured how much it matters.

So every test is answered twice, once for each way. The one-step update only exists as an
every-move method.

## 6. The tests, and what counts as a yes

All six use full passes. `overthink/answers.py` works out the answers from the results files.

**How numbers are made.** For each game I average the loss curves of the 20 random starts (on
logs) and read every measure off that typical curve. The 95% interval comes from leaving out
one start at a time. The stopping point is where the ratio crosses 1, after fitting a curve
that can only rise, so there is one crossing.

| # | Question | Yes means | My guess: once | Every move |
|---|---|---|---|---|
| 1 | Is thinking worth extra training for weak bots? | Worth is above 1.25 in **every** scored game. | yes | no |
| 2 | Does that worth shrink as the game grows? | The trend is down in **both** Leduc and Liar's Dice. | yes | no |
| 3 | Does simple thinking backfire for strong bots? | The ratio is above 1.10 in **every** scored game, after 1,024 **and** 4,096 steps, so "it needed longer" is ruled out. | not sure | yes |
| 4 | In bigger games, can a bot get stronger before thinking starts to hurt? | The trained loss at the stopping point, as a share of random play's, has a downward trend in **both** Leduc and Liar's Dice. | yes | no |
| 5 | Do the safer kinds fix it? | For the same strong bots, resolving **and** max-margin keep the ratio below 1.05 in **every** scored game. | yes | yes |
| 6 | Does a simple rule predict the locked game? | See section 7. | not sure | not sure |

**How to read an answer.**
- "Above", "below" and "trend" mean the whole 95% interval, not just the middle value. If the
  interval crosses the line, that game is a no. So "no" means "not shown".
- One game that says no makes the whole answer no.
- "Not reached" means there was nothing to measure: the bot never got weak or strong enough
  while we watched, or thinking never stopped helping, or it hurt from the very first level.
- Worth can run off either end of the training curve. Test 1 then uses the limit we can still
  prove. Test 2 says "not reached".
- If the ratio hovers around 1, or crosses it more than once, the interval for the stopping
  point is too narrow. In simulations it then held the truth as rarely as two times in three,
  not 95%. I will say so wherever that happens.

The same measurements for sampled and network training are reported with intervals, to show
whether each answer carries over. They are not scored.

**Side questions, reported but not scored.**
- What safety costs: how much of simple thinking's worth for weak bots the safer kinds keep.
- Two causes of backfiring: too little thinking (should shrink with more steps) and a wrong
  belief about the opponent (should not). Compare 256, 1,024 and 4,096 steps.
- Why the backfire fades in bigger decks when the bot thinks once.
- Repeat tests 1 to 5 on the locked games once they are open.

## 7. The rule

It must predict three numbers for Leduc with 20 ranks, for both ways of thinking: the
stopping point, the weak bot's worth, and the weak bot's break-even hands.

Candidate shapes for how each number changes with the number of ranks *n*: no change, a power
law (*a·n^b*), and a curve that levels off (*a·e^(b/n)*). The shape is chosen using **only 3
to 8 ranks**, by leaving out each size in turn. Ties go to the simpler shape. I may add
shapes before the prediction is made, and will say so.

Then I commit and push PREDICTION.md, before unlocking anything, with two sets of numbers:
fitted on all open decks, and fitted on 3 to 8 ranks only. **Yes** needs both:

- **(a)** Fitted on all open decks, each number is within a factor of 1.25 of the truth.
- **(b)** Fitted on 3 to 8 ranks only, a jump of 2.5 times, each number beats simply copying
  the 8-rank value. If copying is already within 1.25, the rule only has to be within 1.25.

If a number does not exist, for example because thinking never pays for itself, the rule must
have said so. I will also report how well copying the 16-rank values does, because 16 to 20
is a small step. PREDICTION.md also covers the other two locked games, without scoring: they
have too few sizes to fit a rule. It is never edited after unlocking.

## 8. Checking the solver

- **OpenSpiel** scores the same strategies: Leduc up to 13 ranks (already agrees at 3, 5 and
  8), Liar's Dice 3 to 6, Goofspiel 4 and 5. Losses must agree to 0.000001.
- **Linear programming** finds the value of perfect play for every Leduc size, including 16
  and 20 (13 ranks took about 7 seconds).
- **Two codebases**: C++ against the Python reference, training and both ways of thinking, to
  nine decimals. Only on runs of up to 32 passes and steps, because rounding errors grow in
  longer ones, even when both programs are right (`results/rounding.md`).
- **Costs**: the positions charged for thinking must match the Python count for Leduc.
- **Theory**: resolving and max-margin, solved fully, must never raise the loss. I will also
  report how much solving error is left after 1,024 steps.
- **One solver**: every results file names the solver version that made it, and it must be the
  version that passed these checks.

## 9. Practical limits

At most 4 cores and 5 GB. Each result is saved to its own file as it finishes, so a drive
disconnect costs minutes. My rough estimate is **6 to 14 hours of computing**, more if the
Mac is busy. The fast solver does not exist yet, so I will measure early in Stage 2 and write
a better number in LOG.md. Most of the time goes to Liar's Dice with 5 and 6 sides, so 6
sides gets full passes only.

## 10. When I will stop early and ask you

- The solver disagrees with OpenSpiel or linear programming and I cannot find out why.
- Someone publishes this same map.
- A locked game is run too soon by mistake.
- I find a mistake in the frozen plan or in the code that judges the results.
- The computing looks like taking more than 24 hours.
