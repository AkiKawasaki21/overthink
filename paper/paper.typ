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
    subgame solving is worth, and when it backfires, in #n("games") games that are small enough to
    compute exploitability exactly. Blueprints have up to #n("most-training") iterations of CFR+, and
    most solves too: safe and unsafe, once per hand and nested. For a weak blueprint, which here has
    had only #n("weak-anywhere") iterations, an unsafe solve of #n("most-steps") iterations once per hand
    is worth #n("unsafe-once") times its training, and a safe one (resolving) #n("resolving-once")
    times. These are averages over random starts. From the usual start of CFR+ the unsafe solve is
    worth #n("usual-unsafe-once") times, so it can hurt. And within a single hand, solves this long
    already cost more compute than the training that they replace.

    Two regularities appear in Leduc poker when CFR+ both trains the blueprint and solves the
    subgames. We saw them in finished results, stored them as predictions, and then ran
    #n("new-decks") new deck sizes between the known ones. First, resolving has to keep up with
    training. It helps only up to about #n("rate") training iterations for each iteration of a solve
    (#n("usual-rate") from the usual start). Of the new rates, #n("new-rates-near") of #n("new-rates")
    were within a factor of #n("rate-within") of #n("rate"), and in #n("new-decks-near") decks all were.
    Second, unsafe nested solving helps a weak blueprint most with about #n("few") iterations per
    solve, and with #n("most-steps") it is worse than no solving. All #n("new-turns") new decks agreed.
    There the loss turns into a gain if the agent keeps the blueprint at one decision, its last
    choice between folding and calling.

    Much else failed. In Liar's Dice and Goofspiel only #n("other-rates-near") of #n("other-rates")
    rates fit, and only #n("others-turn-real") of #n("other-games") games shows the second regularity.
    After sampled training the rates do not fit, and long unsafe solves mostly help. Of
    #n("questions") questions with pass marks fixed in advance, only #n("yeses") got a yes. Curves
    fitted to small decks passed their test on a larger one, but one hit is close to a coin toss, and
    in the new decks copying a neighbour did better.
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
many times. Each time it plays every action in proportion to its regret, which is how much better
that action would have done so far. We use CFR+ @tammelin2014. It sets negative regrets to zero,
updates the players in turn and gives later iterations more weight. One _iteration_ updates both
players once. The averaged strategy is the _blueprint_.

*Subgame solving.* When play reaches a _subgame_, here all that can still happen after the opening
moves, the agent can solve it afresh and play the new strategy. _Unsafe_ solving assumes that both
players reached the subgame by playing the blueprint. It has no guarantee, because an opponent may
have played differently @brown2017. _Safe_ solving has one: a subgame that is solved exactly cannot
make the agent more exploitable than its blueprint. _Resolving_ @burch2014 gets this by offering
the opponent, for each private hand, the value that this hand had against the blueprint. The opponent
may take that value instead of playing the subgame. _Max-margin_ solving @moravcik2016 makes the
smallest improvement over all opponent hands as large as possible.

*Once or nested.* The agent can solve once, when the subgame begins, and then follow that strategy.
In _nested_ solving it solves again as play goes on. Our agent does so right before each of its own
decisions, like DeepStack @moravcik2017, and its subgame starts after the opponent's move. (Brown and
Sandholm @brown2017 solve again only after a move that the blueprint does not cover, and start an
unsafe solve before that move. @sec-last shows why this matters.) An agent that acts second waits for
the opponent's action before its first solve. That solve starts from the blueprint's beliefs about
the hidden cards, and each later one from the beliefs of the solve before it. Later resolving solves
also offer the opponent the values of the solve before.

= Setup <sec-setup>

*Games.* Leduc poker @southey2005 has two betting rounds, one private card for each player and one
public card. Each round allows two raises, of #n("bet-one") chips in the first round and
#n("bet-two") in the second. We vary the number of card ranks from #n("leduc-low") to
#n("leduc-high"), with two suits. We add Liar's Dice with #n("liars-low") to #n("liars-high") sides
and one die each, and Goofspiel with hidden bids and #n("goofspiel-low") or #n("goofspiel-high")
cards. The rules are those of OpenSpiel @lanctot2019. The games have #n("smallest") to #n("largest")
positions. The opening, which is the first betting round, bid or card, is always played from the
blueprint.

*Grid.* Blueprints have #n("least-training") to #n("most-training") iterations, at #n("levels")
levels. Each solve starts from zero regrets and runs #n("least-steps") to #n("most-steps")
iterations of CFR+, in powers of two. For strong blueprints we also ran solves of #n("long-steps").

*Random starts.* Training usually starts from zero regrets too. To see how much the results vary, we
start it from random regrets, so small that they decide only the first iteration. We average
#n("starts") such starts on a log scale and give #n("confidence") jackknife intervals in brackets.
Without brackets, "a to b" runs from the lowest to the highest average over games. The usual start is
not just one more draw. In Leduc poker with #n("start-ranks") or more ranks, after at least
#n("start-from") iterations, its blueprint is #n("start-worse") times as exploitable as our average,
and worse than all #n("starts") of ours in #n("start-worse-cases") of #n("start-cases") cases. We do
not know why, and report it wherever it changes the picture.

*Measures.* The _worth_ of solving is the factor by which training would have to grow to reach the
same exploitability without solving. Below one, solving hurts. The _break-even training_ is the
number of training iterations after which solving no longer lowers exploitability. We read both off
the averaged curves, on log scales. For break-even training we first fit a ratio that can only rise
with training, so that there is one crossing. A blueprint is _weak_ when its exploitability has
fallen to #n("weak") of that of uniformly random play, which takes only #n("weak-anywhere")
iterations, and _strong_ at #n("strong"). This compares equally good blueprints across games. Compute
is counted in game positions visited. In Leduc poker, one training iteration costs as much as
#n("pass-cost") iterations of resolving once, on average over hands, of which some end before any
solve. The
_break-even hands_ are the number of hands up to which solving costs less than the training that
would match it. We give them for the length of a solve where they are highest.

*Solver.* We wrote a solver in C++. In #n("checks") comparisons with OpenSpiel, with linear
programming and, on short runs, with a separate Python version, it always agreed. It also kept the
guarantee of safe solving in #n("guarantees") tests.

*What was fixed in advance.* We fixed #n("questions") yes-or-no questions and their pass marks before
the full runs, but after pilot runs with #n("pilot-decks") ranks, and the last three after we had
seen resolving in these pilots. So we score them only on games without pilot results: Leduc poker
with #n("scored-decks") ranks, Liar's Dice with #n("scored-liars") sides, and Goofspiel with
#n("goofspiel-low") cards. The largest size of each game stayed locked until predictions for it were
stored (commit #n("commit-prediction") of the project's repository, which is private for now). The
regularities of @sec-two were not among the questions. A second instance of the same AI model noticed
the first two while reviewing the finished results. We stored them as predictions, with the code that
judges them (commit #n("commit-guesses")), and only then ran Leduc poker with #n("new-list") ranks.
These decks lie between decks that we knew. So they test whether the patterns are more than noise,
and not whether they reach other games.

= Regularities in Leduc poker <sec-two>

@fig-map shows the whole trade for the largest deck. Unsafe nested solving helps only blueprints with
little training, and for these it reaches furthest with about #n("few") iterations per solve.
Resolving helps up to a line that rises with the length of the solve. The next sections measure both
shapes in all decks.

#drawing(
  "map",
  "Two maps, one for unsafe solving and one for resolving. With unsafe solving, only the left edge, "
    + "with little training, is blue, and it reaches furthest right at " + n("few") + " iterations. "
    + "With resolving, everything above a rising diagonal is blue.",
  [Exploitability with nested solving, compared with the same blueprint without solving, for Leduc
    poker with #n("leduc-high") ranks. Blue: solving helps. Red: it hurts. On the black line both are
    equal.],
) <fig-map>

== Safe solves have to keep up with training <sec-rate>

@fig-rate shows the break-even training of resolving, divided by the number of iterations per solve,
for solves of #n("rate-steps") iterations. Break-even training grows almost in proportion to the
length of a solve, with a power of #n("growth") in all #n("all-decks") decks. So one rate can
describe it. In the #n("known-decks") known decks, #n("known-rates-near") of #n("known-rates") rates
are within a factor of #n("rate-within") of #n("rate"). We stored this band as a prediction. In the
#n("new-decks") new decks, #n("new-rates-near") of #n("new-rates") rates are in it, and
#n("new-rates-wholly") with their whole interval. The rates of one deck move together, so it is
fairer to count decks. All #n("rates-per-deck") rates lie in the band in #n("known-decks-near") of
the known and #n("new-decks-near") of the new decks. This was an easy test all the same: the rates of
the nearest smaller known deck are within the same factor of the truth in #n("copied-near") of
#n("new-rates") cases, and closer to it than #n("rate") in #n("copied-closer").

This rate depends on where training starts. From zero regrets, the usual start, it is
#n("usual-rate") on (geometric) average over decks and lengths, against #n("random-rate") from our
random starts. Of the #n("new-rates") rates of the new decks, #n("usual-new-near") stay in the band,
but all #n("rates-per-deck") rates of a deck only in #n("usual-decks-new") new and
#n("usual-decks-known") known decks. (The average leaves out
#n("usual-missing") of #n("usual-asked") cases in which resolving helped after all our training.)

*A rule of thumb.* So a solve that is as long as the training of its blueprint is no gain. In Leduc
poker, after #n("solve-passes") training iterations, it leaves #n("solve-same-usual") times the
exploitability on average from the usual start, and #n("solve-same-ours") times from ours. Twice as
long helped in all #n("solve-twice-cases") cases (#n("all-decks") decks, #n("solve-levels") levels of
training, both timings and both kinds of start), but in the other games only in
#n("solve-twice-elsewhere") of #n("solve-twice-elsewhere-cases"). In Leduc poker, four times as long
leaves #n("solve-four-usual") and #n("solve-four-ours") times, hardly more than our longest solves (#n("solve-longest-usual") and
#n("solve-longest-ours")).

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

*Why.* Burch's bound for continual resolving shrinks only if the blueprint and every solve both get
more iterations @burch2017. A simple model says how fast they have to grow together. Suppose that $T$
training iterations leave an exploitability of $a T^(-p)$, and that a solve of $N$ iterations keeps a
share $r$ of it and adds an error $c N^(-q)$ of its own. Then solving breaks even at #break-even,
which grows with the power $q\/p$. We fit $a$ and $p$ to the blueprints, and $r$, $c$ and $q$ to all
their solves, with #n("rate-steps") iterations each. In Leduc poker this describes an exploitability
to within #n("model-off") on average. Training and solving improve about equally fast ($p$ is
#n("power-training"), $q$ is #n("power-solving")), so the model expects a power of
#n("power-expected"). The measured #n("growth") is close, though in #n("model-differs") of
#n("model-cases") cases the difference is larger than the noise.

The other games show what breaks the pattern. In Goofspiel with #n("goofspiel-low") cards solving
improves faster than training, and the power is #n("goofspiel-low-growth"). With #n("goofspiel-high")
cards, resolving once has almost nothing to gain. After #n("most-steps") iterations, blueprints
at #n("share-left-at") of random play's exploitability keep #n("goofspiel-shares") times theirs (in
Leduc poker #n("share-left"), with little change), and even #n("goofspiel-longest") iterations leave
#n("goofspiel-limit") times (#n("goofspiel-limit-cases") blueprints of one start). So small errors
decide where solving breaks even, and the power is only #n("goofspiel-growth"). In Liar's Dice it is #n("liars-growth"), but the rate itself is often lower.
Only #n("other-rates-near") of #n("other-rates") rates of these other games are in the band.
We fitted the model after the fact, so it describes and does not predict.

== A few unsafe iterations help, many hurt <sec-turn>

@fig-worth shows what nested solving is worth to a weak blueprint, which in Leduc poker has had
only #n("weak-training") training iterations. Unsafe solving does best with #n("few") iterations in
#n("best-at-few") of #n("all-decks") decks, where it is worth #n("few-worth") times the training.
With #n("most-steps") it is worth #n("many-worth") times. The agent then does better without solving,
and in #n("surely-worse") decks the whole interval says so. Neither resolving nor solving once has
such a turn. Nested resolving levels off at #n("safe-worth"), and unsafe solving once per hand at
#n("once-worth"). We had predicted that #n("few-low") to #n("few-high") iterations are best and that
#n("most-steps") are worse than none. This holds in #n("new-turns") of #n("new-decks") new decks, each
time with the whole interval. From the usual start the turn shows in #n("usual-turns") of
#n("all-decks") decks. In the other games it is rare. The same rule holds in #n("others-turn") of
#n("other-games"), but in all but #n("others-turn-real") of these even the best solve is worse than
none, and from the usual start no other game shows the turn.

#drawing(
  "worth",
  "Four line charts. With unsafe solving in Leduc poker, worth peaks at " + n("few")
    + " iterations and then falls below one. In the other games the lines differ. With resolving, "
    + "worth rises and then stays level above one in every game.",
  [Worth of nested solving for a weak blueprint. Above the dashed line, solving is worth extra
    training. Below it, the agent does better without solving. Solves of one or two iterations are
    not shown. They are far worse than none.],
) <fig-worth>

*It depends on strength.* We fixed our definition of a weak blueprint, #n("weak") of random play's
exploitability, before the runs, but it happens to sit where the turn is easy to see
(@tab-strengths). At #n("always-gains") blueprints gain from both lengths, and at #n("never-gains")
they lose from both. We looked at this last, so it is a description and not a test.

#listing(
  (wide, ..rows("shares").first().map(_ => auto)),
  ([Exploitability, share of random play's], ..rows("shares").first()),
  rows("strengths").flatten().map(cell => [#cell]),
  [Unsafe nested solving for blueprints of different strength, in all #n("all-decks") decks. A solve
    helps if exploitability is lower with it than without, by the average over #n("starts") starts.
    The last row belongs to @sec-last.],
  align: (left, ..rows("shares").first().map(_ => right)),
) <tab-strengths>

*It depends on training with CFR+.* For #n("sampled-decks") decks we also trained blueprints with
CFR that samples chance and the opponent's actions @lanctot2009, and with small neural networks in
the style of Deep CFR @brown2019deep. About #n("few") iterations are the best length there too.
But after sampled training #n("most-steps") iterations still help weak blueprints in
#n("sampled-still-help") decks (#n("sampled-many") times the exploitability), and in the smallest
deck even #n("few") hurt, so the turn shows in none. With networks it shows in #n("network-turns") by
the averages, but only with #n("network-surely") ranks do both whole intervals agree.
The rate of @sec-rate does not carry over at all: #n("sampled-rates-near") of #n("new-rates") rates
are in the band after sampled training, and #n("network-rates-near") with networks. These blueprints
improve slowly or get stuck, and then long enough resolving helps for as long as we trained.

== One decision turns the loss into a gain <sec-last>

Where does the harm of long solves come from? We let the agent solve before every decision with
#n("most-steps") iterations, but take its answer at one kind of decision from elsewhere. If its last
fold or call, after it raised and was raised again, comes from the blueprint, a weak blueprint no
longer suffers. Its exploitability is #n("harm-kept-last") times that of the blueprint, instead of
#n("harm") times (@fig-last). Keeping the blueprint at another kind of decision makes matters worse
(#n("harm-kept-others") times). We found this in the known decks, stored it as a further prediction,
and saw it in #n("new-last-calls") of #n("new-decks") new ones, each time with the whole interval.
From the usual start, which we ran last, the agent gains in every deck too (#n("usual-repair")
times). For better blueprints it soon stops working: at #n("fix-fails-at") of random play's exploitability it
gives a gain in only #n("fix-still-works") of #n("all-decks") decks (@tab-strengths).

Two comparisons that we ran afterwards show more. First, the harm comes from solving again. If the
last fold or call follows the solve from the start of the round, the result is nearly the same as
with the blueprint (#n("harm-planned-last") times). Pluribus always solves from the start of the
betting round, because solving from the latest decision can do very badly @brown2019. Second, this
decision is not the whole cost of solving again. An agent that solves only once does better still
(#n("harm-once") times). And the repair gains little over a short solve: #n("few") iterations before
every decision, without it, already give #n("harm-short") times.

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
    [One decision, with #n("hand-ranks") ranks and a blueprint of #n("hand-training") iterations at
      #n("hand-share") of random play's exploitability. The agent holds a king, the public card is an
      ace. The opponent checked, the agent raised, and the opponent raised again. The belief is the
      one that the solve starts from. Values are in chips.],
    align: (left, right, right, right),
  ) <tab-hand>],
)

@tab-hand shows one such decision. We chose it by rule: the deck with the most harm, the agent whose
harm is closest to the average of all #n("hand-bots") starts, and the decision that costs it the
most, #n("hand-part") of its harm. Only the other ace beats the agent's king. After #n("few")
iterations, the opponent inside the solve still raises with too many hands, and calling pays. After
#n("most-steps") iterations that opponent bluffs just often enough that calling and folding cost
almost the same. Nothing in the solve then favours a mix of the two, a tiny error decides, and the
agent always folds. The best response raises with every card. All #n("hand-bots") agents of this deck
make this mistake: their most costly new action is a last fold with a hand that they called before.

This is a case of the _non-correspondence problem_ @sokota2023. When the agent solves, the raise it
faces already lies in the past, so the solve sees no price for folding too often. For strong
blueprints it goes far beyond one decision. There, unsafe nested solving with #n("most-steps")
iterations multiplies exploitability by #n("strong-harm"). It is still #n("strong-kept-last") if the
last fold or call keeps the blueprint, #n("strong-kept-answers") if every answer to a raise does, and
#n("strong-once") if the agent solves only once.

= What we had asked in advance <sec-advance>

@tab-questions lists the #n("questions") questions. A yes needs every scored game, with the whole
interval on the right side of the mark, so one game is enough for a no. (The two questions about
predictions compare them with the middle value instead.) Of the #n("answers") answers, #n("not-yes")
are not a yes. In #n("poker-alone") of these, Leduc poker alone would have given one, but Liar's Dice
or Goofspiel did not agree. The #n("yeses") yeses are these. Nested resolving is at most
#n("again-most") times as exploitable as resolving once. (Among the games that were not scored,
strong blueprints in Goofspiel with #n("goofspiel-high") cards are an exception, with
#n("again-worst") times after #n("most-steps") iterations.) What resolving is worth carries over to a
larger deck. And simple curves, fitted to Leduc poker with up to #n("fit-high") ranks, predict the
deck with #n("leduc-high").

#listing(
  (auto, wide, auto, auto, auto),
  ([], [Question], [Yes needs], [Once], [Nested]),
  rows("questions").flatten().map(cell => [#cell]),
  [The questions fixed before the full runs. In brackets: how many games, families (Leduc poker and
    Liar's Dice) or predicted numbers say yes on their own. Ratio: exploitability with solving divided by exploitability
    without, or of nested resolving divided by resolving once. Long: also with #n("long-steps")
    iterations per solve. † See the text.],
  place: auto,
) <tab-questions>

*The prediction and its luck.* All #n("predicted") predicted numbers for #n("leduc-high") ranks count
as right (@tab-truth), though #n("outside") lie outside the measured interval. Two facts weaken this.
Copying the value of #n("copy-from") ranks gets #n("copies-right") of the #n("predicted") right as
well. And the † in @tab-questions rests on a number that #n("starts") random starts cannot pin down.
With #n("new-starts") new starts, unsafe solving once stops helping after #n("stop-again") training
iterations. The fixed rule also asks that curves fitted to at most #n("small-high") ranks, which say
#n("stop-small"), are within a factor of #n("close") or closer than a copy of the deck with
#n("small-high") ranks. So a yes needs at least #n("stop-limit"). Redrawing the new starts gives a
yes in only #n("stop-luck") of the draws. The AI reviewer of @sec-ai, with its own solver and other
starts, reports #n("stop-second-solver"), which would be a no. We keep the answer that the fixed rule
gave, and call it close to a coin toss.

For the other two locked games we had too few sizes to fit a curve and wrote down guesses. Of
#n("guesses-each") guesses each, #n("liars-right") were within a factor of #n("close") in Liar's Dice
with #n("liars-high") sides, and #n("goofspiel-right") in Goofspiel with #n("goofspiel-high") cards.
The worst was off by a factor of #n("worst-guess").

#beside(
  share: half,
  [*The curve that failed.* In the #n("new-decks") new decks the same curves get #n("curves-right")
    of #n("curves-asked") numbers right, and copying the nearest smaller known deck gets
    #n("neighbours-right"). All misses of the curves are the number behind the †, the training after
    which unsafe solving once stops helping (@fig-stops). With #n("stops-missed-decks") ranks the
    curve says #n("stops-guessed") iterations, and we measured #n("stops-measured"). So this curve
    passed one test and then failed #n("stops-missed") of #n("new-decks"). From the usual start the
    same decks stop later, at #n("usual-stops"), but that is one run for each. In these decks and in the
    one with #n("copy-from") ranks, the best response bluffs far more in one line of play. In the
    first round it raises and calls a re-raise with #n("early-bluffs") of the weakest quarter of its
    hands, against #n("late-bluffs") with #n("late-ranks") ranks. When it raises again in the second
    round, the agent folds #n("early-folds") of the time, and without solving #n("early-folds-before").
    After #n("early-passes") training iterations unsafe solving once hurts in all #n("early-decks") of
    them, and in #n("early-surely") the whole interval says so. If the agent keeps the blueprint in
    that one line, it helps in #n("early-explained").],
  [#drawing(
    "stops",
    "Break-even training of unsafe solving once against the number of ranks. The predicted curve "
      + "rises and levels off. The measured points follow it in small decks, lie far below it with "
      + n("early-ranks") + " ranks, and are close to it again with " + n("leduc-high") + ".",
    [Training after which unsafe solving once, with #n("most-steps") iterations, stops helping. Dark:
      the new decks. Bars: #n("confidence") intervals. With #n("again-ranks") ranks the points come
      from the #n("new-starts") new starts, so they differ from @tab-truth. Crosses: the usual start.
      Dashed: the curve, fitted to the #n("starts") starts of the plan with up to #n("fit-high")
      ranks.],
    place: none,
  ) <fig-stops>],
)

#listing(
  (wide, auto, auto, auto, auto),
  ([Number], [Solving], [Predicted], [Measured], [Copy of #n("copy-from") ranks]),
  rows("truth").flatten().map(cell => [#cell]),
  [What was predicted for Leduc poker with #n("leduc-high") ranks, what was measured, and what
    copying the deck with #n("copy-from") ranks would have said. Worth (of #n("most-steps") iterations)
    and break-even hands (at the best length, here #n("hands-length-largest") iterations) are for a
    weak blueprint.],
  align: (left, left, right, right, right),
  place: auto,
) <tab-truth>

*Which kinds are reliable?* @tab-kinds covers all #n("known-games") games that the plan names. Two
safe kinds improved weak blueprints in every one of them, and strong ones too when each solve had
#n("long-steps") iterations: max-margin, and resolving with a prior, in which the opponent always
enters the subgame a little, in proportion to the blueprint's beliefs @kubicek2026a. Plain resolving
failed for strong blueprints in Goofspiel with #n("goofspiel-high") cards, where even
#n("long-steps") iterations were too few. Unsafe solving once helped weak blueprints in every game on
average, but in Liar's Dice with #n("unsure-sides") sides the interval leaves that open
(#n("unsure-worth")). From the usual start its worth is #n("usual-unsafe-once"), and it hurts in two
sizes of Liar's Dice. A single update @sokota2024 is not a solve. It moves the blueprint a little
towards the actions that did well in sampled playouts. We used a step size of #n("update-step"), for
values divided by the largest payoff, and not the regularization that its authors advise. It gains
little but costs almost nothing.

*What does it cost?* Training is paid once, and solving in every hand. For a weak blueprint, no kind
that solves pays for even one hand with #n("most-steps") iterations (at most #n("long-hands")). For a
strong one it can pay for up to #n("long-hands-strong"). Shorter solves pay for longer. But even with
the best length (#n("hands-lengths") iterations, and #n("hands-odd-length") in one case) they pay for
at most #n("most-hands") hands of a weak blueprint (@tab-kinds). After that, training is the cheaper
way to the same exploitability. Only the single update pays for longer, for
#n("update-hands") hands, with one playout for each action. This price depends on how costly training
is. With small neural networks, unsafe solving once pays for up to #n("network-hands") hands, and for
up to #n("network-arithmetic") if we count arithmetic instead of positions.

#listing(
  (wide, auto, auto, auto, auto, auto),
  ([Kind], [Solving], [Weak: worth], [Weak: break-even hands], [Strong: ratio], [Strong, long: helps in]),
  rows("kinds").flatten().map(cell => [#cell]),
  [From the lowest to the highest of #n("known-games") games, with blueprints from CFR+. Worth and
    ratio are for #n("most-steps") iterations per solve (for one update: playouts for each action),
    break-even hands for the best length. Worth above one and ratio below one mean a gain. The last
    column counts games where strong blueprints gain from #n("long-steps") iterations, by the whole
    interval.],
  align: (left, left, right, right, right, right),
  place: auto,
) <tab-kinds>

= Related work <sec-related>

*When solving hurts.* Unsafe solving is known to raise exploitability in some cases @burch2014
@liu2023. In one large poker game it helped two coarse blueprints and hurt the finest, while in two
other games it helped every blueprint @brown2017. Closest to us, Kubíček, Lisý and Sandholm
@kubicek2026a solve once from many CFR checkpoints in three games. Unsafe solving helps their poor
blueprints and hurts the best ones. In a second study @kubicek2026b they search before every
decision for three lengths of time. Longer unsafe search makes the two better blueprints of one game
worse. In the other two games resolving seems to hurt the best blueprint slightly, which they put
down to noise or too little time. A rise and fall with longer search has been seen in tree search
@lisy2015 and shows in figures of @kubicek2026a and @schmid2021. In the first of these two the search
stays better than the blueprint, and the others show no blueprint to compare with. So neither the
rise nor the fall in @fig-worth is new. We found no earlier work that follows one blueprint from gain
to loss against not solving, prices both in training, or names the decision behind them.

*How long to solve.* The bounds of Burch @burch2017 and of DeepStack @moravcik2017 need long solves,
and measurements agree. In Leduc poker, Burch et al. @burch2014 vary the iterations of the trunk and
those of its subgames within training, and Schmid @schmid2021 those behind the value function and
those of the search. Liu et al. @liu2023 solve from one blueprint in each game. We found no earlier
measurement of the rate at which training and solving have to grow together.

*Exchange rates.* In three large games, Kubíček et al. give search and further training of the
blueprint the same extra time, and search wins head to head @kubicek2026b. Both always get the same
time, so this gives no rate. In Hex, which hides nothing, tenfold training replaces about fifteenfold
search @jones2021. Brown et al. @brown2020 state the strength of one bot as a number of CFR
iterations. Others plot exploitability against training for several amounts of search @schmid2023, or
with and without it @kubicek2024.

*Why nested unsafe solving fails.* A game called Coin Toss shows why a subgame cannot be solved alone
@brown2017. Solutions that are nearly optimal one by one can combine into an exploitable strategy
@sustr2021. Sokota et al. @sokota2023 trace this to the non-correspondence problem and list ways
around it. Search for Stratego is pulled towards the trained policy, and without that pull it falls
far below no search @sokota2025.

= Limits <sec-limits>

- The regularities of @sec-two come from one family of small games and from CFR+. We saw them before
  we tested them, and the new decks lie between known ones. The second one and the repair of
  @sec-last are about weak blueprints only.
- Our averages are over random starts, which train better blueprints in Leduc poker than the usual
  start does. From the usual start the second regularity and its repair remain. The rate of the first
  is higher, and fewer decks keep to it.
- Every solve starts from zero regrets, so the best length of about #n("few") iterations may belong to
  this start. We did not try solves that start from the blueprint, or unsafe solving with
  regularization, which is a known remedy @sokota2023.
- Exploitability is about the worst case, and not about ordinary opponents.
- In games this small, an agent could store every solve, and then training is cheaper than solving in
  every game, for the two kinds that we checked (unsafe and resolving). Solving may pay when play
  visits only a small part of a large game. We did not test that.
- The questions were scored on CFR+ blueprints. Those from sampled training and small neural networks
  often never got strong, so many answers could not be reached. With networks one yes would be lost:
  with #n("leduc-low") ranks the interval of nested resolving against resolving once,
  #n("network-nested"), crosses the mark.
- Intervals cover only the luck of the random start. For the break-even training of unsafe solving
  once they can be too narrow, because the ratio crosses one so slowly. Intervals from #n("starts") of
  the #n("new-starts") new starts, drawn again and again, hold the value of all of them in
  #n("covers-largest") of the draws with #n("leduc-high") ranks, and in #n("covers-others") with
  #n("again-smaller").
- The same AI model wrote the solver and the analysis, and its reviewers were instances of it too.
  They may share blind spots. The checks against OpenSpiel and linear programming do not depend on
  them.

= How AI was used <sec-ai>

Claude, an AI model by Anthropic, did nearly all of this work. As a coding agent it searched the
literature, wrote all code, ran all experiments, made the figures and drafted every section except
the introduction. The author chose the question, set the rules, approved the plan and
the pass marks, decided at each stop whether the work could go on, and writes the introduction. A
second instance of Claude, which the author ran in a separate conversation with its own solver,
reviewed the work between stops. It noticed the regularities of @sec-rate and @sec-turn, and that one
yes in @sec-advance was shaky. Its own measurement there is quoted as it was reported to us. We do not
have its code. Further instances attacked drafts of this paper as strict reviewers. All other
numbers are read by a script from the results files of the project.

#bibliography("references.yml")
