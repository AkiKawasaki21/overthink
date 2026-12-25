# Plan

Written before the full runs. After you approve it at STOP 1, this file and `plan.json`
are frozen. Any later change goes in DECISIONS.md with its reason.

## The question

In poker-like games, how much extra training is thinking before each move worth? When
does thinking backfire? How do both change as the game grows?

## Words used here

- **Loss**: chips lost per hand to a perfect opponent, averaged over both seats.
- **Random play**: every legal action equally likely. It loses about 2.4 a hand in Leduc.
- **Pass**: one round of CFR+ training over the whole game.
- **Step**: one round of CFR+ on just the situation being played.
- **Ratio**: loss with thinking divided by loss without it. Below 1 helps, above 1 hurts.
- **Worth**: the training that would match the thinking bot, divided by the training it
  had. Worth 2 means "as good as twice the training".

## What I had already seen when I wrote this

The quick test, repeated for Leduc with 3, 5, 8 and 13 ranks and simple thinking
(`results/quick_test.md`, `results/unit_options.md`). The pass marks below were set
knowing those numbers. I have seen nothing yet for other deck sizes, Liar's Dice,
Goofspiel, the safer kinds of thinking, sampled training or neural networks.

## 1. One unit for training and thinking

| Option | Good | Bad |
|---|---|---|
| **Positions visited** | Same meaning for training and thinking. Does not depend on the computer or the code. Standard in this field. | Ignores that a neural network does far more arithmetic per position. |
| Passes and steps | Simplest. | Not comparable: one pass costs as much as 16 steps with 3 ranks, but 66 with 13. |
| Arithmetic operations | Fair to neural networks. | Depends on how cleverly the code is written. |
| Seconds | What you really wait for. | Measures the code and how busy the computer is. From 3 to 13 ranks a pass visits 86 times more positions but takes less than twice as long. The same set of checks once took 7 seconds and later 87. |

**I recommend positions visited.** A position is one point in the game tree for one pair
of hands. Every visit counts once, including a visit made to train a network. For
networks I will also report arithmetic operations, as a check on the unit's weak spot.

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
reaches the thinking stage is taken from the bot playing itself.

What this looks like on the decks we know, after 16 passes:

| Ranks | Loss | With 1,024 steps | Worth | Break-even hands | Best-value steps | Break-even hands there |
|---|---|---|---|---|---|---|
| 3 | 0.276 | 0.070 | 2.03 | 0.4 | 32 | 8 |
| 5 | 0.278 | 0.114 | 1.82 | 0.6 | 32 | 16 |
| 8 | 0.242 | 0.121 | 1.80 | 1.0 | 32 | 27 |
| 13 | 0.223 | 0.127 | 1.63 | 1.2 | 32 | 28 |

So long thinking gives the lowest loss but is poor value in small games. Short thinking
gets most of the gain and pays for itself over more hands as the game grows.

**The main objection:** a bot in a tiny game could remember its thinking. I will always
report that case too. Then training was cheaper in every case so far (the matching extra
training was never more than 0.63 of the cost of thinking). Thinking earns its keep only
when a bot meets a small share of the game's situations, as in real poker.

## 3. Games

| Game | Open sizes | Locked size |
|---|---|---|
| Leduc, 2 suits | 3, 4, 5, 6, 8, 10, 13, 16 ranks | **20 ranks (main test)** |
| Liar's Dice, 1 die each | 3, 4, 5 sides | 6 sides |
| Goofspiel, hidden bids, prizes from high to low | 4 cards | 5 cards |

**What locked means.** Until the prediction is committed and pushed, nobody trains or
thinks on a locked game. Only three things are allowed there, to check the solver:
counting positions, scoring random strategies, and finding the value of perfect play. The
code refuses anything else.

## 4. Training

- **Full passes.** CFR+ as in the quick test, 1 to 1,024 passes, about four levels per
  doubling. No randomness.
- **Sampled passes.** External sampling (chance and the opponent's moves are drawn at
  random). 20 seeds. Levels double in positions visited.
- **Small neural networks.** 10 seeds. I will choose the recipe on 3-rank Leduc by its loss
  *without* thinking, before seeing any thinking result for networks.

## 5. Thinking

1. **Simple**: solve the rest of the game afresh, trusting that both players got here the
   way the trained strategy would.
2. **Resolving gadget**: let the opponent walk away for what they would win against the
   trained strategy.
3. **Max-margin**: let the opponent pick the hand where our improvement is smallest.
4. **One-step update** (2304.13138): one careful training-style update at this decision.
   Its budget is the number of sampled playouts, plus an exact version. Its two settings
   are chosen once on 3-rank Leduc, then fixed.
5. **Extra: resolving with a prior** (2601.17131): the gadget, starting from the trained
   strategy's guess about the opponent. Reported, but not part of any test below.

Budgets are 1 to 1,024 steps, doubling. The strongest bots also get 4,096. Tests use a
fixed 1,024 steps, never the best budget picked afterwards.

**When the bot thinks.** Leduc: once, when round two starts, as in the quick test. Liar's
Dice and Goofspiel: before each of its decisions, once something public has happened. As a
side check, Leduc with thinking before every round-two decision.

## 6. The tests, and what counts as a yes

All six use full passes. The same measurements on sampled and network training are
reported with 95% intervals, to show whether each answer carries over.

The **weak bot** is the first level that loses at most a quarter of what random play loses.
The **strong bot** is 1,024 passes. The **stopping point** is the training level where the
ratio crosses 1, after fitting a curve that can only rise (isotonic regression on logs), so
there is one crossing. The **stopping loss** is the trained loss there, as a share of random
play's loss.

| # | Question | Yes means |
|---|---|---|
| 1 | Is thinking worth extra training for weak bots? | Simple thinking is worth at least 1.25 in **every** open game. |
| 2 | Do break-even hands grow in step with the game? | For the weak bot at its best-value budget, the slope of log break-even hands against log places-to-think is between 0.7 and 1.3 over the 8 open Leduc sizes. |
| 3 | Does simple thinking backfire for strong bots? | The ratio is at least 1.10 at **both** 1,024 and 4,096 steps in **every** open game. Using both rules out "it just needed longer". |
| 4 | Does the backfire point move as the game grows? | The stopping loss falls with size: rank correlation of −0.8 or lower over the 8 Leduc sizes, **and** a fall at each step from 3 to 4 to 5 sides in Liar's Dice. |
| 5 | Do the safer kinds fix it? | Take every level where simple thinking has a ratio of 1.10 or more. The safer kind stays at 1.05 or below in at least 95% of them. Answered separately for resolving and max-margin. |
| 6 | Does a simple rule predict the locked game? | For Leduc with 20 ranks, **both**: (a) stopping point, weak-bot worth and weak-bot break-even hands are each within a factor of 1.25 of the truth; (b) the same rule fitted only on 3 to 8 ranks beats simply copying the 8-rank values, by average log error. |

**Why 6 has two parts.** Going from 16 to 20 ranks is a small step, so copying the 16-rank
values may do well. Part (b) asks for a jump of 2.5 times. I will also report how well
copying 16 ranks does.

**If something is never reached**, for example a network never gets strong enough to
backfire, the answer is "not reached". It is not counted as a yes or a no.

**Side questions, reported but not scored.**
- Two causes of backfiring: too little thinking (should shrink with more steps) and a wrong
  belief about the opponent (should not). Compare 256, 1,024 and 4,096 steps.
- Why the backfire fades as decks grow. My guess is a knife edge: a well-trained bot faces
  situations where many answers look equally good against the assumed cards, but only some
  hold up against a perfect opponent. More card ranks should blunt that edge.
- Repeat tests 1 to 5 on the locked games once they are open.

## 7. The rule

Three candidate shapes for how each number changes with size *n* (card ranks, or sides):

1. A power law, *a·n^b*.
2. A power law that levels off.
3. A two-part rule: trained loss falls as a power of training, simple thinking has a loss
   floor that falls as a power of *n*, and thinking stops helping where they meet.

I may add shapes while looking at open games only. The winner is the one with the smallest
error when each open size is left out in turn; ties go to the simpler one. Then I commit
and push PREDICTION.md, with numbers for all three locked games, before unlocking them. Only
Leduc counts for test 6. Goofspiel has a single open size, so its prediction is only a
direction.

## 8. Checking the solver

- **OpenSpiel**: Leduc up to 13 ranks (already agrees at 3, 5 and 8), Liar's Dice 3 to 6,
  Goofspiel 4 and 5. Losses must agree to 0.000001.
- **Linear programming**: the value of perfect play for every Leduc size, including 16 and
  20 (13 ranks took about 7 seconds).
- **Two codebases**: C++ against the Python reference, training and thinking, on open sizes.
- **Theory**: the resolving gadget and max-margin, solved fully, must never raise the loss.

## 9. Randomness

Only sampled training, networks and sampled playouts are random. Each seed's bot is scored
with and without thinking, so the comparison is paired. Intervals are 95% t-intervals over
seeds, on logs. Exact results have no interval and will say so.

## 10. Practical limits

At most 4 cores and 5 GB. Each result is saved to its own file as it finishes, so a drive
disconnect costs minutes. I estimate 4 to 9 hours of computing, and longer if the Mac is
busy with other work. If it runs far over, I first cut sampled training from 20 seeds to 10,
never lower, and say so.

## 11. When I will stop early and tell you

- The solver disagrees with OpenSpiel or linear programming and I cannot find out why.
- Someone publishes this same map.
- A locked game is run too soon by mistake.
