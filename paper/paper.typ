// The paper. No result is typed here: #n("name") reads it from numbers.json. Build it with
// ./run python scripts/paper.py

#import "style.typ": *

#show: paper.with(
  title: "How Much Training Is Thinking Worth?",
  subtitle: "Pricing Subgame Solving in Small Games with Hidden Information",
  author: "[Name of the author]",
  notice: [An AI model wrote the code, ran the experiments and drafted this text, except for the
    introduction. See @sec-ai. Not peer reviewed.],
  abstract: [
    Programs for games with hidden information spend compute twice: on training a blueprint
    strategy before play, and on solving subgames during play. We measure how much extra training
    subgame solving is worth, and when it backfires. We use #n("games") games that are small enough
    to compute exploitability exactly, blueprints with up to #n("most-training") iterations of CFR+,
    and unsafe and safe solves with up to #n("most-steps") iterations, once per hand and nested.

    Two regularities hold in Leduc poker. First, resolving, a safe kind, lowers exploitability only
    while the blueprint has had fewer than about #n("rate") training iterations for each iteration
    of a solve. Second, for a weak blueprint, unsafe nested solving is best with about #n("few")
    iterations per solve, and with #n("most-steps") it is worse than no solving. That harm comes
    from one decision, the last choice between folding and calling. We saw these patterns in
    finished results, so we wrote them down as predictions and then ran #n("new-decks") new deck
    sizes: #n("new-rates-near") of #n("new-rates") rates and #n("new-turns") of #n("new-decks")
    decks agreed.

    Much else failed. The regularities do not carry over to Liar's Dice and Goofspiel, where only
    #n("other-rates-near") of #n("other-rates") rates and #n("others-turn") of #n("other-games")
    games agree. Of #n("questions") questions with pass marks fixed in advance, only #n("yeses") got
    a yes. Curves fitted to small decks did predict a larger one, but copying the nearest deck does
    almost as well, and one of the hits is close to a coin toss.
  ],
)

= Introduction

#include "introduction.typ"

= Background

*Exploitability.* We study two-player zero-sum games with hidden information. The _exploitability_
of a strategy is what it loses per game to a _best response_, an opponent that knows the strategy
and plays as well as possible against it, averaged over the two seats. It is zero only in a Nash
equilibrium. In our poker games it is measured in chips per hand.

*Blueprints.* Counterfactual regret minimization (CFR) @zinkevich2007 walks through the whole game
many times. Each time it moves every decision towards the actions that it regrets not having taken.
We use CFR+ @tammelin2014, which updates the players in turn and gives later iterations more weight.
One _iteration_ updates both players once. The averaged strategy is the _blueprint_.

*Subgame solving.* When play reaches a _subgame_, here all that can still happen after the opening
moves, the agent can solve it afresh and play the new strategy. _Unsafe_ solving assumes that both
players reached the subgame by playing the blueprint. It has no guarantee, because an opponent may
have played differently @brown2017. _Safe_ solving has one: a subgame that is solved exactly cannot
make the agent more exploitable than its blueprint. _Resolving_ @burch2014 gets this by offering
the opponent, for each private hand, the value that this hand had against the blueprint. The opponent
may take that value instead of playing the subgame. _Max-margin_ solving @moravcik2016 makes the
smallest improvement over all opponent hands as large as possible.

*Once or nested.* The agent can solve once, when the subgame begins, and then follow that strategy.
In _nested_ solving @brown2017 it solves again right before each of its later decisions, starting
from the beliefs of its last solve. DeepStack plays in this way @moravcik2017.

= Setup <sec-setup>

*Games.* Leduc poker @southey2005 has two betting rounds, one private card for each player and one
public card. We vary its number of card ranks from #n("leduc-low") to #n("leduc-high"), with two
suits. We add Liar's Dice with #n("liars-low") to #n("liars-high") sides and one die each, and
Goofspiel with hidden bids and #n("goofspiel-low") or #n("goofspiel-high") cards. The rules are
those of OpenSpiel @lanctot2019. The games have #n("smallest") to #n("largest") positions. The
opening, which is the first betting round, bid or card, is always played from the blueprint.

*Grid.* Blueprints have #n("least-training") to #n("most-training") iterations, at #n("levels")
levels. Each solve has #n("least-steps") to #n("most-steps") iterations of CFR+, in powers of two.
Training starts from random regrets. We average #n("starts") random starts on a log scale and give
#n("confidence") jackknife intervals over the starts in brackets.

*Measures.* The _worth_ of solving is the factor by which training would have to grow to reach the
same exploitability without solving. Below one, solving hurts. The _break-even training_ is the
number of training iterations after which solving no longer lowers exploitability. A blueprint is
_weak_ when its exploitability has fallen to #n("weak") of that of uniformly random play, and
_strong_ at #n("strong"). This compares equally good blueprints across games. Compute is counted in
game positions visited. The _break-even hands_ are the number of hands up to which solving, at its
best length, costs less than the training that would match it.

*Solver.* We wrote a solver in C++. In #n("checks") comparisons with OpenSpiel, with linear
programming and with a separate Python version, it always agreed.

*What was fixed in advance.* We fixed #n("questions") yes-or-no questions and their pass marks before
the full runs, and kept the largest size of each game locked until predictions for it were stored on
GitHub (@sec-advance). The regularities in @sec-two were not among these questions. A second AI
model noticed the first two while reviewing the finished results. We then stored them as predictions,
together with the code that judges them, and only after that ran Leduc poker with #n("new-list")
ranks. These decks lie between decks that we knew. So they test whether the patterns are more than
noise, and not whether they reach other games.

= Regularities in Leduc poker <sec-two>

@fig-map shows the whole trade for the largest deck. Unsafe nested solving helps only blueprints with
little training, and for these it reaches furthest with about #n("few") iterations per solve.
Resolving helps up to a line that rises with the length of the solve. The next two sections measure
both shapes in all decks.

#drawing(
  "map",
  "Two maps, one for unsafe solving and one for resolving. With unsafe solving, only the left edge, "
    + "with little training, is blue, and it reaches furthest right at " + n("few") + " iterations. "
    + "With resolving, everything above a rising diagonal is blue.",
  [Exploitability with nested solving, compared with the same blueprint without solving, for Leduc
    poker with #n("leduc-high") ranks. Blue: solving helps. Red: it hurts. On the black line both are
    equal.],
) <fig-map>

== Safe solves have to grow with training <sec-rate>

@fig-rate shows the break-even training of resolving, divided by the number of iterations per solve.
In the #n("known-decks") known decks, #n("known-rates-near") of #n("known-rates") of these rates are
within a factor of #n("rate-within") of #n("rate"). In the #n("new-decks") new decks,
#n("new-rates-near") of #n("new-rates") are, and #n("new-rates-wholly") with their whole interval. So
in this family, a solve needs about #n("steps-per-training") iterations for each training iteration
of the blueprint before it stops doing harm.

#drawing(
  "rate",
  "Four line charts. In Leduc poker, for solving once and for nested solving, the lines stay near "
    + n("rate") + " training iterations for each solving iteration. In the other games most lines "
    + "move away from it as solves get longer.",
  [Break-even training of resolving, in training iterations for each iteration of a solve. Below its
    line, a blueprint gains from resolving. The band is a factor of #n("rate-within") around
    #n("rate"). LD: Liar's Dice, by number of sides. GS: Goofspiel, by number of cards. Lines stop
    where resolving helped at every training level.],
) <fig-rate>

The direction is expected. The guarantee of safe solving needs an exact solve, and the bound for
DeepStack has a term that shrinks only as the number of iterations grows @moravcik2017. If the errors
of blueprints and of solves shrink equally fast as their iterations grow, break-even training grows
in proportion to the length of a solve. This does not explain the constant, or why it hardly moves
across #n("all-decks") decks. It also fails elsewhere. In Liar's Dice and Goofspiel only
#n("other-rates-near") of #n("other-rates") rates are as close to #n("rate"). In Goofspiel with
#n("goofspiel-high") cards, solved once, the rate falls from #n("goofspiel-rate-few") at #n("few")
iterations to #n("goofspiel-rate-many") at #n("most-steps"), so there longer solves help far less.

== A few unsafe iterations help, many hurt <sec-turn>

@fig-worth shows what nested solving is worth to a weak blueprint. Unsafe solving does best with
#n("few") iterations in #n("best-at-few") of #n("all-decks") decks, where it is worth #n("few-worth")
times the training. With #n("most-steps") iterations it is worth #n("many-worth") times. The agent
would then do better without solving, and in #n("surely-worse") of the #n("all-decks") decks the
whole interval says so. Neither resolving nor solving once has such a turn. Nested resolving levels
off at #n("safe-worth"), and unsafe solving once per hand at #n("once-worth"). The new decks agree
with the prediction, that #n("few-low") to #n("few-high") iterations are best and that
#n("most-steps") are worse than none, in #n("new-turns") of #n("new-decks") cases, and in
#n("new-turns-wholly") with the whole interval. In the other games this holds in only
#n("others-turn") of #n("other-games").

#drawing(
  "worth",
  "Four line charts. With unsafe solving in Leduc poker, worth peaks at " + n("few")
    + " iterations and then falls below one. In the other games the lines differ. With resolving, "
    + "worth rises and then stays level above one in every game.",
  [Worth of nested solving for a weak blueprint. Above the dashed line, solving is worth extra
    training. Below it, the agent does better without solving. Solves of one or two iterations are
    not shown. They are far worse than none.],
) <fig-worth>

The turn is a matter of strength (@tab-strengths). Our definition of a weak blueprint,
#n("weak") of random play's exploitability, was fixed before the runs, but it happens to sit where
the turn is clearest. In every deck a few iterations help and many hurt from #n("turn-to") down to
#n("turn-from"). Blueprints at #n("always-gains") or above gain from both, and blueprints at
#n("never-gains") or below lose from both. We looked at this last, so it is a description and not a
test.

#listing(
  (wide, ..rows("shares").first().map(_ => auto)),
  ([Exploitability, share of random play's], ..rows("shares").first()),
  rows("strengths").flatten().map(cell => [#cell]),
  [Unsafe nested solving for blueprints of different strength, in all #n("all-decks") decks. A solve
    helps if exploitability is lower with it than without, by the average over #n("starts") starts.],
  align: (left, ..rows("shares").first().map(_ => right)),
) <tab-strengths>

== The harm sits in the last fold or call <sec-last>

Where does the harm of long solves come from? We let the agent solve before every decision with
#n("most-steps") iterations, but keep the blueprint's action at one kind of decision. If it keeps it
at its last fold or call, after it raised and was raised again, a weak blueprint no longer suffers:
its exploitability is #n("harm-kept-last") times that of the blueprint, instead of #n("harm") times
(@fig-last). The whole interval is below one in #n("surely-undone") of #n("all-decks") decks. Keeping
the blueprint at another kind of decision instead makes matters worse (#n("harm-kept-others")
times). We found this in the known decks, stored it as a further prediction, and saw it in
#n("new-last-calls") of #n("new-decks") new ones.

#beside(
  [#drawing(
    "last_call",
    "A dot chart over deck sizes. Solving everywhere gives values above one in every deck. "
      + "Keeping the blueprint's last fold or call gives values below one in every deck.",
    [Exploitability of a weak blueprint with unsafe nested solves of #n("most-steps") iterations,
      divided by its exploitability without solving. Bars are #n("confidence") intervals. Dark: new
      decks.],
    place: none,
  ) <fig-last>],
  [#listing(
    (wide, auto, auto, auto),
    ([Iterations per solve], [none], n("few"), n("most-steps")),
    (
      [Agent calls], n("hand-before-calls"), n("hand-few-calls"), n("hand-many-calls"),
      [Belief in the other ace], n("hand-before-ace"), n("hand-few-ace"), n("hand-many-ace"),
      [Value of calling], n("hand-before-worth"), n("hand-few-worth"), n("hand-many-worth"),
      [Value of folding], [−#n("hand-fold")], [−#n("hand-fold")], [−#n("hand-fold")],
      [Best response raises with],
      n("hand-before-cards"), n("hand-few-cards"), n("hand-many-cards"),
      [Exploitability], n("hand-before-loss"), n("hand-few-loss"), n("hand-many-loss"),
    ),
    [One decision, with #n("hand-ranks") ranks and #n("hand-training") training iterations. The
      agent holds a king, the public card is an ace. The opponent checked, the agent raised, and the
      opponent raised again. Values are in chips.],
    align: (left, right, right, right),
  ) <tab-hand>],
)

@tab-hand shows one such decision. We chose it by rule: the deck with the most harm, the agent whose
harm is closest to the average of all #n("hand-bots") starts, and the decision that costs it the
most. Only the other ace beats the agent's king. After #n("few") iterations, the opponent inside the
solve still raises with too many hands, and calling pays. After #n("most-steps") iterations that
opponent bluffs just often enough that calling and folding cost the same. Nothing in the solve then
favours a mix of the two, and the agent always folds. The best response raises with every card.
All #n("hand-bots") agents make this mistake: their most costly new action is a last fold with a
hand that they called before.

This is a case of the _non-correspondence problem_ @sokota2023. When the agent solves, the raise it
faces already lies in the past, so the solve sees no price for folding too often. For strong
blueprints this one decision is not the whole story. There, unsafe nested solving with
#n("most-steps") iterations multiplies exploitability by #n("strong-harm"). It is still
#n("strong-kept-last") if the last fold or call keeps the blueprint, and #n("strong-kept-answers") if
every answer to a raise does.

= What we had asked in advance <sec-advance>

@tab-questions lists the #n("questions") questions. A yes needed every one of the scored games, with
the whole interval on the right side of the mark, so one game is enough for a no. Of the
#n("answers") answers, #n("not-yes") are not a yes. In #n("poker-alone") of these, Leduc poker alone
would have given one, but Liar's Dice or Goofspiel did not agree. The questions with a yes are these.
Nested resolving costs no more than resolving once. What resolving is worth carries over to a larger
deck. And simple curves, fitted to Leduc poker with up to #n("fit-high") ranks, predict the deck
with #n("leduc-high").

#listing(
  (auto, wide, auto, auto, auto),
  ([], [Question], [Yes needs], [Once], [Nested]),
  rows("questions").flatten().map(cell => [#cell]),
  [The questions fixed before the runs. In brackets: how many games, families or predicted numbers
    say yes on their own. Ratio: exploitability with solving divided by exploitability without, or
    of nested resolving divided by resolving once. † See the text.],
) <tab-questions>

*The prediction and its luck.* All #n("predicted") predicted numbers for #n("leduc-high") ranks count
as right (@tab-truth). Two facts weaken this. Copying the value of #n("copy-from") ranks gets
#n("copies-right") of the #n("predicted") right as well. And the † in @tab-questions rests on a number
that #n("starts") random starts cannot pin down. With #n("new-starts") new starts, unsafe solving once
stops helping after #n("stop-again") training iterations. The yes needs at least #n("stop-limit").
Redrawing these starts gives a yes in only #n("stop-luck") of the draws. The reviewer, with its own
solver and other starts, reports #n("stop-second-solver"), which would be a no. We keep the answer
that the fixed rule gave, and call it close to a coin toss.

In the #n("new-decks") new decks the same curves get #n("curves-right") of #n("curves-asked") numbers
right, and copying the nearest smaller known deck gets #n("neighbours-right"). The curves miss most
often where unsafe solving once stops helping. With #n("copy-from") ranks this point lies at
#n("odd-stop") iterations, far below its neighbours, and we do not know why.

#listing(
  (wide, auto, auto, auto, auto),
  ([Weak blueprints], [Solving], [Predicted], [Measured], [Copy of #n("copy-from") ranks]),
  rows("truth").flatten().map(cell => [#cell]),
  [What was predicted for Leduc poker with #n("leduc-high") ranks, what was measured, and what
    copying the deck with #n("copy-from") ranks would have said. Break-even hands: for fewer hands
    than this, solving costs less compute than the training that gives the same exploitability.],
  align: (left, left, right, right, right),
) <tab-truth>

*Which kinds are reliable?* @tab-kinds covers all #n("known-games") games that the plan names. Two
safe kinds improved weak blueprints in every one of them, and strong ones too when each solve had
#n("long-steps") iterations: max-margin, and resolving that starts from the blueprint
@kubicek2026a. Plain resolving failed for strong blueprints in Goofspiel with #n("goofspiel-high")
cards, where even #n("long-steps") iterations were too few. A single careful update
@sokota2024 gains little but costs almost nothing.

*What does it cost?* Training is paid once, and solving in every hand. For a weak blueprint, the
kinds that solve pay for at most #n("most-hands") hands (@tab-kinds). After that, training is the
cheaper way to the same exploitability. Only the single update pays for longer, for
#n("update-hands") hands.

#listing(
  (wide, auto, auto, auto, auto, auto),
  ([Kind], [Solving], [Weak: worth], [Weak: break-even hands], [Strong: ratio], [Strong, long: helps in]),
  rows("kinds").flatten().map(cell => [#cell]),
  [From the lowest to the highest of #n("known-games") games, with #n("most-steps") iterations per
    solve. Worth above one and ratio below one mean that solving helps. The last column gives strong
    blueprints #n("long-steps") iterations and counts games whose whole interval shows a gain.],
  align: (left, left, right, right, right, right),
) <tab-kinds>

= Related work <sec-related>

*When solving hurts.* Unsafe solving is known to raise exploitability in some cases @burch2014
@brown2017 @liu2023. Closest to us, Kubíček, Lisý and Sandholm @kubicek2026a solve once from many
CFR checkpoints in three games. Unsafe solving helps their poor blueprints and gets worse as these
improve. In a second study @kubicek2026b they think before every decision for three lengths of time.
In one of their games, longer unsafe search makes the two better blueprints worse. Tree search has
been seen to get worse with more time in Goofspiel, but not in Liar's Dice @lisy2015. So the falling
part of the curves in @fig-worth is known. We found no earlier work that follows one weak blueprint
from gain to loss, prices that loss against not solving, or names the decision behind it.

*How long to solve.* DeepStack's bound @moravcik2017 and measurements from single blueprints
@burch2014 @liu2023 show that safe solving needs enough iterations. Schmid @schmid2021 varies both
the iterations behind a value function and those of the search in Leduc poker. We found no earlier
measurement of the rate at which the two have to grow together.

*Exchange rates.* In Hex, which hides nothing, tenfold training replaces about fifteenfold search
@jones2021. Brown et al. @brown2020 state the strength of one bot as a number of CFR iterations. Others
plot exploitability against training with and without search @schmid2023 @kubicek2024.

*Why nested unsafe solving fails.* Solutions that are nearly optimal one by one can combine into an
exploitable strategy @sustr2021. Sokota et al. @sokota2023 trace this to the non-correspondence
problem and list ways around it.

= Limits <sec-limits>

- The regularities of @sec-two come from one family of small games. We saw them before we tested them,
  and the new decks lie between known ones. The second one is about weak blueprints only.
- Exploitability is about the worst case. It does not say how an agent does against ordinary
  opponents.
- In games this small, an agent could store every solve, and then training is cheaper than solving in
  every game, for the two kinds that we checked (unsafe and resolving). Solving pays when play visits
  a small part of a large game.
- The questions were scored on full CFR+ iterations. We also ran sampled training and small neural
  networks. Many of those blueprints never got strong, so many answers could not be reached. With
  networks one yes would be lost: nested resolving would no longer count as good as resolving once,
  because with #n("leduc-low") ranks the interval of their ratio, #n("network-nested"), crosses the
  mark.
- Where the ratio crosses one more than once, intervals for break-even training are too narrow.
- The same AI model wrote the solver and the analysis, and its reviewers were AI models too. They may
  share blind spots. The checks against OpenSpiel and linear programming do not depend on them.

= How AI was used <sec-ai>

Nearly all of this work was done by Claude, an AI model by Anthropic. Working as a coding agent, it
searched the literature, wrote all code, ran all experiments, made the figures and drafted every
section except the introduction. The author chose the question, set the rules, approved the plan and
the pass marks, decided at each stop whether the work could go on, and writes the introduction. A
second Claude, which the author ran in a separate conversation with its own solver, reviewed the work
between stops. It noticed the regularities of @sec-rate and @sec-turn, and that one yes in
@sec-advance was shaky. Its own measurement there is quoted as it was reported to us. We do not have
its code. All other numbers in this paper are read by a script from the results files of the project.

#bibliography("references.yml")
