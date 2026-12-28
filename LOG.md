# Log

Everything tried, including what failed. Newest entries at the bottom.

## 2026-12-25

- Started the project. Folder was empty. Machine: M4 MacBook Air, 16 GB memory.
- Found on this machine: git, gh, uv, Apple clang 21, cmake, ninja, node.
  Not found: Python 3.12, Rust, Typst, Tectonic.
- C++ will need nothing installed. Rust would need a toolchain, so C++ is the
  likely choice for the fast solver.
- Installed Python 3.12.13, numpy 2.5.5, scipy 1.18.1 and open_spiel 2.0.2 with uv.
  Checked `~/.local/bin`, `~/.local/share` and `~/.cache` before and after: nothing
  was written outside this folder. OpenSpiel includes `universal_poker`, a possible
  second check for Leduc with more ranks.
- Read the six papers in the brief, plus eleven more found by searching (see RELATED.md).
- Wrote a small reference solver in Python (`overthink/`), tests first. It matches
  OpenSpiel on 3 ranks: random strategies and CFR+ training agree to nine decimals.
- **Quick test reproduced.** All five loss rows in the brief match to three decimals,
  and the 8.1, 3.7 and 2.0 times-the-training figures match to one decimal. Stopping
  points match too: 24 passes (3 ranks), 96 (5), a tie at 128 then 5% better at 192
  and worse at 256 (8), and 192 (13). Script: `scripts/quick_test.py`.
- Semantic Scholar refused two of three citation lookups (rate limit), so the check of
  who cites the closest papers is partial. arXiv title and abstract searches worked.
- Had an independent reviewer check the solver. It wrote its own scorer that deals real
  cards one by one: same losses to 1e-15 for 2 to 5 ranks. No correctness bug found.
  I added a card-by-card check of my own to the tests.
- The review changed how results are reported:
  - One pass of CFR+ still plays at random, so the brief's 8.1 times figure compares
    thinking with an untrained bot.
  - Picking the best budget in hindsight flatters thinking. With a fixed 1,024 steps,
    thinking stops helping for 8 ranks between 96 and 128 passes, not 128 to 192.
  - A curve can cross more than once, so every crossing is now listed.
- Wrote RELATED.md. Nobody found who maps training against thinking across training
  levels and game sizes, so I did not stop. But three parts of the quick test are already
  published, and 2601.17131 is closer to this project than 2608.30635.
- The drive disconnected once and came back in seconds under a new device name. Nothing
  was lost: repo, environment and tests all checked. Long runs will save each result as
  it finishes and carry on from where they stopped.
- Tested units on the four known decks (`scripts/unit_options.py`). Findings:
  - 1,024 steps gives the lowest loss but pays for itself for only about 0.3 to 2 hands.
    Short thinking (8 to 128 steps) pays for up to 38 hands with 13 ranks.
  - If the bot could remember all its thinking, extra training would have been cheaper in
    every case tried.
  - Time is a poor unit: 86 times more positions took only 1.4 times longer.
- OpenSpiel's `universal_poker` plays Leduc with up to 13 ranks. It agrees with our code
  on random play (3, 5 and 8 ranks) and on CFR+ training (5 ranks).
- Linear programming works as a second check: 13 ranks solved in about 7 seconds, and the
  3-rank value is the known -0.0856064. The values fall inside our own bounds for 3, 5, 8
  and 13 ranks. This was a throwaway test; the real check comes in Stage 2.
- Wrote `scripts/prove.py`, which defines "done" for STOP 1 and STOP 2 before the work.
- The same checks took 7 seconds, then 87 seconds an hour later, because other programs on
  the Mac were busy. Nothing in this project was at fault. One more reason not to measure
  cost in seconds.
- Asked a second independent reviewer to attack PLAN.md before any full run.
- Defined the stopping point in code (`overthink/stopping.py`): fit a curve that can only
  rise, then read where it crosses 1. On the quick-test decks with 1,024 steps it gives 24,
  84, 105 and 160 passes for 3, 5, 8 and 13 ranks. As a share of random play's loss, the
  trained bot is then at 5.7%, 0.82%, 0.73% and 0.33%.
- Split the tests over two processes (36 to 15 seconds on a busy machine).
- Froze the proof script together with the plan, so neither can be softened later.
- A code review showed the proof script could be fooled: empty results files, one game's data
  copied into another's folder, or answers without evidence all passed. Fixed, with a test
  for each. It found no errors in the reported numbers. It also cannot catch deliberate
  faking, which is why the commit order on GitHub matters.
- The time per pass moved from 1.4 to 1.1 times between two runs of the same script. Position
  counts did not move at all.
- **A second reviewer found that the plan hid the most important choice: when the bot thinks.**
  The quick test thinks once per hand. The question says "before each move". I checked with my
  own code, and the reviewer was right. Thinking once stops helping after 28, 57, 87 and 180
  passes (3, 5, 8, 13 ranks). Thinking before every move stops helping after 6 to 8 passes in
  every deck *(old timing, see "Changes at STOP 1")*. The plan now runs both ways everywhere
  (`scripts/pilot.py`).
- Found the main cause (`scripts/pilot_why.py`) *(wrong, see "Changes at STOP 1")*. At the last
  fold-or-call decision a fresh solve always picks the same side. The trained bots mix 21% to
  33% of that play, the bot that re-thinks every move mixes none of it.
- The quick test is right, but it is one run. Ten random starts moved the 8-rank stopping
  point between 68 and 187 passes. Full training now gets 20 random starts and intervals.
- My first check of re-thinking and the package gave slightly different answers (23.14 and
  22.76). Not a bug: a nudge of one part in 10^15 moves such results just as much
  (`scripts/rounding.py`). So solvers can only be compared to nine decimals on short runs.
  The tests now include a second thinking solver written with plain loops. It agrees to nine
  decimals for all three ways of thinking.
- Wrote the six tests as code (`overthink/answers.py`) and froze it with the plan. Asked for a
  review before freezing. It found real holes, which I reproduced and fixed:
  - Thinking that always hurts could pass test 4, because "hurts from the first level" was
    treated as a stopping point.
  - Worth that ran off the end of the training curve was treated as exact, which could fake a
    trend in test 2.
  - A bot that was already strong at our first level was judged anyway in test 3.
  - Results with the same numbers for every seed, or a loss of zero, were accepted.
  - None of the numbers reported so far changed.
- Checked the 95% interval by simulation. It holds the truth 93% to 97% of the time in normal
  cases, but less often when the ratio hovers around 1. The plan says so.
- Nearly wrote that real poker bots avoid the simple kind. Checked first: Pluribus used it, but
  always planned from the start of the betting round, because its makers knew the danger. So
  the danger is not our discovery. Measuring it is *(also wrong, see "Changes at STOP 1")*.
- Seconds are an even worse unit than I thought: the same script gave time ratios of 1.4, 1.1
  and 3.1 for the same work.
- Split slow work into even jobs. The test that made 340 git commits now makes 2. The four
  biggest test files went from 91 to 14 seconds.

### Changes at STOP 1

- The author answered every decision and asked for changes before approving. Nothing was tagged
  or frozen until they were in.
- Rewrote every commit on `main` and `stage-1` to use GitHub's private email address. Files,
  dates and messages are identical, and both branches were force-pushed once.
- My tests ran thinking on 4 ranks, a size the plan scores. I never looked at the results. The
  tests now use only 3, 5, 8 and 13 ranks, and one test checks that.
- **Two things I had written were wrong.** The last fold-or-call decision is not the main cause
  of the harm: keep the old plan there, and planning again at the other moves still loses 95 to
  134 times as much as not thinking (256 passes, 512 steps, new timing). And neither the danger
  nor measuring it is ours: Sokota et al. (2023) named it, and Šustr et al. (2021) measured it
  in tiny games. Read both papers and fixed this everywhere.
- Built the resolving gadget and measured safe thinking on the four known decks
  (`scripts/pilot_safe.py`). Rule set before the run: a number agrees with the second reviewer
  if its 95% interval reaches the reviewer's range. **32 of 40 agree, 8 do not.** Seven misses
  are safe thinking before every move with weak bots, one is simple thinking with 13 ranks.
- Looked for the cause by trying other timings (throwaway script, same decks and starts). In
  this repo the second player also plans at the start of the round, before the first player
  has acted. If it makes its first plan only when it has to act, all 24 numbers I rechecked
  reach the reviewer's ranges (16 safe, 8 simple). Not rechecked with that timing: where safe
  thinking before every move starts to raise the loss.
- Also tried keeping only the trained bot's promises at every new plan. That is not safe: strong
  bots then lose 1.4 to 8.5 times as much as when thinking once (3, 5 and 8 ranks).
- DeepStack plans only when it has to act (arXiv 1701.01724). The plan did not say which timing
  we use. That is the author's choice, so I stopped and asked.
- **The author chose waiting, for simple and safe thinking and in every game.** The second
  reviewer had used waiting for the safe kind only, and has now run both kinds both ways. Its
  numbers agree with ours for both timings. Every "every move" number above this line is from
  the old timing.
- Changed the code and the costs, and ran all four pilots again. "Once" gave exactly the same
  numbers as before, as it should. **39 of 40 safe-pilot numbers now agree with the second
  reviewer's.** The last one (simple thinking, strong bots, 13 ranks) is 186 (167 to 206) here
  and at most 164 there. The reviewer gave no interval for this timing. For the other timing its
  interval was about 13% wide on each side, and that much would close the gap.
- Planning again everywhere, with 256 passes and 512 steps, loses 172 to 323 times as much as
  not thinking. Keeping the old plan at the last fold-or-call decision still loses 95 to 134
  times as much (`results/pilot_why.md`). The second reviewer got 167 to 358 and 88 to 131.
- Asked for a review of the judging code before freezing it. The pass marks were right. It
  found gaps in the proof, all fixed with tests:
  - If thinking beats all our training, its worth has a provable lower limit. The code threw
    small limits away without the plan saying so. Now a limit counts if it proves a yes, and
    otherwise the answer is "not reached".
  - A tiny game trained to perfect play could round to a loss of 0 and be called impossible.
  - One line could stand for several solver checks. Training, thinking once, thinking every
    move, resolving and max-margin must now each be checked.
  - The lock accepted a prediction that was only on another local branch, not on GitHub.
  - Results files of one game could disagree about what random play loses, which decides which
    bots count as weak or strong.
  - No test pinned the pass marks. I added tests and then moved every mark by 2% in a copy of
    the code to see if they notice. My first version missed five things, such as whether a trend
    must show in both games. Now all 32 changes tried make a test fail.
- A last reviewer with fresh eyes read the judging code before the freeze and found nothing that
  must change. It tried the approval steps in a scratch repository, and they work. Its advice
  for later: never commit a results file whose name holds a locked game before they open, not
  even an allowed one. The proof looks at all history, so STOP 2 could then never pass.

### Stage 2: the fast solver

- STOP 1 approved. Merged `stage-1` into `main` and tagged it `stop-1-approved` (4a18d73).
- Wrote the solver in C++ (`solver/`). All three games share one tree of what everyone at the
  table can see, so training, thinking and scoring are written once. The locks are written twice,
  in Python and in the C++, and the C++ refuses even if Python forgets to ask.
- Wrote a third, very plain solver in Python that walks OpenSpiel's own games one history at a
  time (`overthink/plain_games.py`, `plain_thinking.py`). It shares no rules with the C++. It
  found one real mistake in the fast solver: resolving with a prior was scaled by hands that
  cannot occur in Goofspiel. The plain solver had a mistake too: its perfect opponent could see
  the bot's cards. Both are fixed.
- **Exact ties make two right programs play differently.** If a hand wins whatever it does, a
  rounding error of 1 in 10^17 picks the move. To compare two solvers I break such ties the same
  way in both. No experiment uses that.
- The first version of `scripts/check_solver.py` failed on 3-rank Leduc. It compared every single
  chance, starting from random numbers of about a billionth, and some chances differed by
  0.0000002. Starting from numbers of about 0.01 instead, so that rounding cannot decide a tie,
  the same chances agree to 11 decimals. The plan's limit is in chips per hand, so the check now
  compares losses. The report still shows how far any two chances are apart (at most 0.0000002).
- **All the comparisons are within the plan's limits** (`results/solver_checks.md`). Losses match
  OpenSpiel to 15 decimals. Linear programming finds perfect play for all nine decks, 20 ranks
  included, and the fast solver agrees that it loses nothing.
- Safe thinking really is safe once it is solved. After 1,024 steps it can still raise the loss by
  up to 0.0003 chips a hand with 3 ranks. In Goofspiel resolving needs 65,536 steps to get
  rid of the last 0.00004.
- The one-step update first used random playouts, averaged over 16 draws. That added fake loss, up
  to 2.2 times for strong bots. It now works out the average over every way the playouts can go.
  This matches brute force and is 13 times faster.
- Chose the open settings on 3-rank Leduc only, with random seeds that nothing else uses
  (`results/recipes.md`). Before the four network recipes in that table I tried about 25 by hand,
  looking only at the loss without thinking. Averaging the weights over time made it worse. Twice
  as many hidden units took almost four times the arithmetic and were no better.
- A separate Claude reviewed the C++ before the one-step rewrite, with memory checkers switched
  on, and found nothing that must change. The rewrite is checked against brute force.
- Twice I went over the limit of four cores, for up to two minutes. The second time I meant to
  pause the main runs during the tests, but the command did not work. Fixed.

### Stages 3 to 5: the main runs

- Before looking at any scored deck I settled how the rule treats a number that does not exist, for
  example break-even hands when thinking never pays (commit c9f7b2f). A number exists in a bigger
  deck if the biggest deck the rule may see has it.
- At first the runs with 4,096 steps covered one extra training level on each side of the strong
  bot. Nothing reads those, so I dropped them. That saved about an hour.
- A fresh reviewer (another Claude) read the code for the runs, the rule and the reports. It found
  no wrong result and no wrong prediction, but it did find mistakes, all fixed with tests:
  - My first report on why the backfire fades had one sentence with the wrong sign. Another one was
    false: I had written that bigger decks do not have fewer ties. I had counted how often the
    bot's *own* moves lead to a decision, not how often the decision comes up. Counted properly,
    real mixes fall from 57% to 35% of the strong bot's play between 3 and 16 ranks.
  - The STOP 1 pilot `results/pilot_why.md` had the same mistake. The trained bots mix 26% to 51%
    of their last fold-or-call play, not 21% to 34%. Its conclusion does not change: a bot that
    plans before every move mixes none of it.
  - If a solver comparison had ever produced "not a number", the check would have counted it as a
    perfect match. That never happened. Now it would fail.
  - In Goofspiel both players plan at the same moment and a simple plan serves both seats. A bot
    that remembers everything was charged for it twice.
  - "Not reached" could mean three different things. The reports now say which.
- Adding the other safe kinds in Leduc to the solver proof made it fail. **The plain solver was
  wrong, not the fast one.** After very little training and thinking, the opponent can win exactly
  what it was promised. Whether it walks away is then a perfect tie, and the plain solver let a
  rounding error of 1 in 10^17 decide it. The package's own Python agreed with the fast solver all
  along. The plain solver now treats such a tie as one, and all three agree.
- Checked the cost of the one-step update with a second count, because its cheapness stands out. It
  matches to the last digit in all three games.
- Compared the main runs with the STOP 1 pilots, which used the older Python code and the same
  random starts. On the four known decks the losses agree seed by seed. The middle difference is
  between 0.00000002% and 0.05%. After long training single losses can differ by more, because
  rounding errors grow (`results/rounding.md`).
- **The open games are answered (full training passes).** Only question 8 is a yes in every scored
  game. The plan asks for a yes everywhere, and the three games disagree: Leduc does what the quick
  test suggested, Liar's Dice and Goofspiel often do not (`results/answers.md`).
- 16 ranks breaks the pattern. Thinking once stops helping there after 61 passes, against 135 with
  10 ranks and 154 with 13. I checked that it is not a bug: the package's Python gives the same
  losses for 16 ranks. The cause is in the game (`scripts/bluffs.py`). A perfect opponent raises
  with its weakest hands and calls a re-raise. The thinking bot believes that it is strong and
  folds too often. Against bots with 96 passes, that is the best move for 0% of the weakest hands
  with 8 ranks, 17.5% with 10, 53.3% with 13 and 98.8% with 16.
- Two mistakes on the way to that. My first idea was a trap with strong hands. That is real, but
  it only hurts bots that are already strong. And my first table lost a row, because two rows had
  the same name, so I read the traps as bluffs. The check that compares each sentence with the
  numbers refused to write the report, which is how I noticed.
- I did not touch the rule after seeing this. It was fixed before (commit c9f7b2f), and
  PREDICTION.md says that it knows nothing about bluffs.
- Another fresh reviewer (Claude too) read the prediction script and the new reports before anything
  was pushed. It fitted the curves again with its own code and got the same numbers. It found four
  sentences that claimed too much or hid something, all fixed:
  - PREDICTION.md did not show two stopping points that the rule uses, because they have no
    interval (164 passes for Liar's Dice with 3 sides, 909 for Goofspiel).
  - It warned about one way of thinking only, although both miss an open deck by more than 1.25.
  - It said that bluffing pays more in bigger decks. That is only shown for bots with 96 passes,
    a level that I picked after seeing the results. The report now says so too.
  - The summary said that a bot that remembers everything should always train instead. That was
    only measured for simple thinking and resolving.
- Sampled training was first measured from one full pass on. With 13 ranks a bot is already better
  than weak by then, so there was nothing to compare. I added an eighth, a quarter and half a pass
  and ran all sampled games again. All 160 bots and every result on the old levels came out exactly
  the same.
- **Safe thinking is worth more when training is slow** (`results/training_kinds.md`). After sampled
  passes and with small neural networks, loss falls more slowly, so the same gain matches more
  training. The networks get stuck at 3% to 28% of random play's loss and never become strong. In
  Liar's Dice with 5 sides they never even become weak bots.
- The first version of that report crashed on networks. They count training in positions, so the
  question about trends saw every game as equally big. The report now counts them in passes. The
  frozen code did not change: it only scores full passes.
- "Not reached" also hid good news: with networks, thinking often beats all the training we ran.
  The reports now say "over 31.4" instead.
- Computing time: all open games took about 4 core hours, so about 1 hour on 4 cores. My guess in
  the plan was 6 to 14 hours. The locked games should take 2 to 3 hours. My first estimate for them
  halved when I ran it again on an idle Mac, so it now measures with all 4 cores busy and gives a
  range (`results/locked_time.md`).
- Our numbers agree with 2601.17131: simple thinking gets worse as bots improve, and their fix
  (resolving with a prior) keeps most of its gain in poker without hurting strong bots.
- Generated every report once more from the committed results: all came out identical.
- **Pushed PREDICTION.md** (commit d433529, branch `stage-6`), before anyone trained or thought on a
  locked game. For 20 ranks it says that thinking once stops helping after 124 passes, and thinking
  before every move after 5. It also says that test 6 may well fail. The locked games stay closed
  until the author writes that they may open.

## 2026-12-26

### Stage 6: opening the locked games

- **The author wrote that the locked games may open**, for the prediction as it stands (commit
  d433529), and answered decisions 14 to 17: my pick each time. The extra decks between 13 and 20
  ranks come after STOP 2.
- The author passed on a check of the early stop with 16 ranks. A second solver, written
  separately, also finds it: thinking once stops helping after about 70 passes, against about 118
  with 10 ranks (10 random starts each). Ours says 61.1 (55.5 to 67.3) and 135 (118 to 154), from 20
  starts each.
- Opened them with the tag `locked-games-approved` on commit 2eaab4f. Both locks, in Python and in
  the C++, first checked that the prediction is the same here, on GitHub and in the tag.
- Wrote the report that puts the prediction next to the truth (`scripts/locked_games.py`) on
  made-up numbers, and committed it (c5a3f40) before looking at any locked result.
- **Tests 6 and 9 are a yes, for both ways of thinking** (`results/locked_games.md`). All eight
  numbers for 20 ranks count as right. In PREDICTION.md I had warned that test 6 may well fail,
  because 16 ranks lies far off the curve. 20 ranks is back on it, and 16 is still far off.
- **The yes for thinking once needed some luck.** Its stopping point is hard to measure: 117 passes
  (88.0 to 155). I drew the 20 random starts again 1,000 times and asked the same frozen code.
  Test 6 then says yes in 70.1% of the draws, against 99.9% for thinking every move. This check was
  not in the plan.
- **A stricter reading would change one answer.** The plan does not say if the middle value or the
  whole 95% interval must be within the factor. The frozen code takes the middle value. With the
  whole interval, test 6 would be a no for thinking once. The report says so.
- **The guesses for the other two games were often wrong.** Within a factor of 1.25 were 5 of 8 for
  Liar's Dice with 6 sides and 3 of 8 for Goofspiel with 5 cards. For Goofspiel I had only copied
  the 4-card numbers, and the game changes a lot: thinking once helped strong bots with 4 cards and
  hurts them with 5.
- **I had to take back "safe thinking never hurts".** In Goofspiel with 5 cards, resolving makes
  strong bots about twice as bad after 1,024 steps. In Liar's Dice with 6 sides it is 6% worse when
  thinking once. In theory only too few steps can cause that, so I let three bots think for longer:
  with more steps the harm shrinks towards nothing. Max-margin and resolving with a prior hold up
  better: with 4,096 steps they made strong bots better in all 15 games.
- The table in the README used to cover the 8 scored games only. That hid the bad case above, so it
  now covers all 15.
- Another sentence of mine was wrong. `results/bluffs.md` said that bluffing pays more and more in
  bigger decks. Against bots with 96 passes it pays most with 16 ranks and less again with 20. I
  still do not know why 16 stands out.
- A fresh reviewer (another Claude) worked out the eight numbers and their intervals from the raw
  files with its own code. They are the same, and so are the answers. It redrew the starts too and
  got a yes in 68% of the draws for thinking once. It also found mistakes in my new code and
  reports, all fixed:
  - My second opinion on 20 ranks only compared losses after 1,024 steps. Break-even hands come from
    8 steps and from the costs, and nothing checked those. The package's own Python now repeats
    everything that the eight numbers are read from, for all 20 starts.
  - The same script printed large differences without complaint. Now it stops.
  - A few sentences claimed too much, for example that the plan says to compare middle values.
- **My new check stopped, and rightly so.** With 20 ranks, the stopping point for thinking once is
  116.71 passes in the fast solver and 116.22 in the package's Python. That is 0.4% apart, more than
  the 0.1% I had guessed as a limit. The cause is rounding, which grows in long runs: the same
  Python says 116.39 when its starts are nudged by about one part in 10^15. The other seven numbers
  agree to about five digits. I changed the limit after seeing this. Now a gap may cover a tenth of
  the way to the nearer end of the 95% interval (this one covers 1.5%), and the frozen code must
  give the same answers with Python's numbers. It does (`results/locked_checks.md`).
- **The same reviewer read the new documents and found four sentences that were wrong.** All fixed:
  - "With safe thinking, planning again does no extra harm in any game." With 1,024 steps, strong
    bots in Goofspiel with 5 cards pay 1.14 times the loss. `results/side_questions.md` now has this
    for all 15 games.
  - "A yes needs the whole 95% interval." Not for questions 6 and 9, which compare middle values.
    The tables now mark the yes that needed luck.
  - "Bluffs work best with 16 ranks." Only against bots with 96 passes. Against strong bots, 20
    ranks leads.
  - "Max-margin beats extra training." It makes the bot better, which is worth some extra training.
    That does not make it cheaper than training.
- The reviewer also nudged the starts of the fast solver itself. Its stopping point for thinking
  once moved to 116.83 and 116.36. So rounding explains the gap to Python.
- One measurement used a fifth core for 19 seconds, because my script looked up the wrong process to
  pause. Fixed.
- Searched for new papers once more. Nobody has published this map.
- **Sampled training and small networks** on Leduc with 20 ranks and Goofspiel with 5 cards: safe
  thinking is again worth more when training is slow, wherever the bots got good enough to compare.
  In Goofspiel with 5 cards the networks never did.
- The locked runs took 2.9 hours, not counting the time the Mac slept. I had estimated 1.8 to 3.1.
  The Mac was busy with other work, and at 4% of battery I froze my programs until the charger was
  back.

### Stage 7: one sharper number, five new decks, the paper and the page

- **The author approved STOP 2** and answered decisions 18 and 19. Merged `stage-6` into `main` and
  tagged it `stop-2-approved` (commit 28ba2d1).
- **The author's second reviewer ran its own solver on 20 ranks with other random starts.** Five of
  the eight numbers match ours. One does not: with 105 starts, thinking once stops helping after 102
  passes (88.9 to 117) there, and we had said 117 (88.0 to 155). With our 20 starts added it is 104.
  Then the frozen code would say no to question 6 for thinking once: the curve from small decks says
  134, and copying 8 ranks would be good enough. Twenty starts are too few for this number, so I
  measure it again with 200 new ones. The answer stays as the plan scored it.
- **Checked the reviewer's two patterns** in our own results ([results/patterns.md](results/patterns.md)).
  Both are there in poker. (b) Resolving stops helping after about 0.8 passes of training for each
  step of thinking: 118 of 126 rates are within a factor of 1.5. (c) With simple thinking before
  every move, weak bots do best with 16 steps in all nine decks (worth 1.16 to 1.32) and lose more
  than without thinking after 1,024 (worth 0.856 to 0.983).
- **They do not carry over to the other games.** (b) fails in Goofspiel with 5 cards and in most of
  Liar's Dice. (c) fails in both sizes of Goofspiel and in Liar's Dice with 3 sides.
- **Searched whether others have shown them**, and read the pages and figures myself, because the
  helpers cannot see pictures (RELATED.md). The direction of (b) follows from DeepStack's theorem.
  The shape of (c) is known from other kinds of search, and three papers show a hint of it in a
  figure without saying so. Nobody we found gives the rate, or a price against not thinking.
- **Wrote three guesses for five new decks** ([GUESSES.md](GUESSES.md)) and the code that judges
  them. A helper reviewed both before the push and found ten problems, all fixed. The worst: guess (b)
  was not counted by its middle value, as the text promised. The rules were not locked together with
  the guesses. And the rival used a weaker measurement than the truth it was compared with.
- The Mac was very busy with an iOS simulator and another project (load above 300), so I ran on 2
  cores instead of 4 for a while.
- **200 new random starts** for 10, 13, 16 and 20 ranks ([results/more_starts.md](results/more_starts.md)).
  With 20 ranks, thinking once stops helping after 109 passes (94.7 to 126), not 117. The frozen
  rule says yes from 107 to 155, so the yes for question 6 stands, but only just. The second
  reviewer's 102 would be a no. If the 200 starts are drawn again, it is a yes in 61.4% of the draws.
  So I call it close to a coin toss, wherever the answer appears. I had expected a clear no and had
  first written the report that way.
- **16 ranks is really odd.** With the new starts its stopping point is 69.6 (65.4 to 74.0), between
  145 with 13 ranks and 109 with 20. It was not bad luck with 20 starts.
- **Found where the harm in (c) sits** ([results/last_call.md](results/last_call.md)). A weak bot that
  keeps its trained answer at its last fold or call, and uses the new plan everywhere else, is no
  longer hurt by 1,024 steps, in all nine known decks. I had looked for one real hand for the demo
  page and saw that in all 20 bots with 6 ranks the most harmful change was the same: they fold
  their best card after a second raise. For strong bots this decision is not the main cause, as the
  pilot showed.
- **Wrote that down as an extra guess (d)** in its own file, [GUESS_D.md](GUESS_D.md), before the new
  decks were run. The author asked for three guesses. This one is mine, and is counted on its own.
- **Drew the paper's figures with the paper's own font** and opened every cited work at its source
  ([paper/REFERENCES.md](paper/REFERENCES.md)): 20 of 20 exist and say what we say. After the reviews
  there are 25, all opened too. arXiv shortens the title of the DeepStack paper, and AAAI's web page
  shows a check for robots, which I did not work around. I link the PDF on AAAI's own server instead.
- **Ran the five new decks**, first with simple and safe thinking and 20 starts, then 200 starts for
  the shaky number, then guess (d). GitHub got the guesses at 10:09:54 UTC. Our own record says that
  the first run began at 10:10:04.
- **Counted the guesses** ([results/new_decks.md](results/new_decks.md)). All four hold by the rules
  that were pushed. (b): 69 of 70 rates. (c): 5 of 5 decks. (d): 5 of 5. (a): 36 of 40, exactly the
  90% it needed, and copying the nearest smaller deck gets 38. All four misses of (a) are the same
  curve: where thinking once stops helping.
- **I was wrong about 16 ranks.** I had called it the odd one out. With 15, 17, 18 and 19 ranks
  thinking once stops early too. So the smooth curve is wrong for that whole stretch, and its hit at 20
  ranks was partly luck.
- **Why so early?** Before STOP 2 I had blamed one line of play in the deck with 16 ranks. I wrote down
  what this reason says about the new decks, and then ran the same check there
  ([results/why_early.md](results/why_early.md)). It fits four of the five early decks. With 15 ranks it
  explains most of the harm, but not all.
- **For which bots the turn from help to harm holds** ([results/strengths.md](results/strengths.md)).
  I had only ever looked at bots at 25% of random play's loss. The turn is there from 25% down to 20%
  in every deck. Bots at 40% and 50% gain with 16 and with 1,024 steps, bots at 5% and 1% lose with
  both. So (c) is a statement about weak bots and nothing else, and the paper says so.
- **A helper reviewed all code since the last review and found 16 things**, all fixed. The worst:
  - The abstract said that neither pattern holds in the other games. In truth 3 of 6 games show the
    turn. Now it gives the counts.
  - A number for strong bots had the wrong label. It came from an early pilot in which the last
    decision keeps the *once-per-hand* plan, not the trained answer. I measured the right one with a
    new script ([results/last_call_control.md](results/last_call_control.md)).
  - The proof for STOP 3 could be fooled in many ways. For example, it never counted guess (d) again,
    and it would have accepted a results file that someone had edited. Now it works out every report
    again from the raw runs, lets the solver repeat some random starts, and has a test for each trick.
- **The demo page:** the first version had a broken button (it asked for "1,024" instead of 1024),
  found by clicking. After that I tried all 440 settings by script: no error, no empty text, no
  network request. Looked at it at 320, 375, 768, 1024 and 1440 pixels, light and dark.
- **A helper read the page as someone who never played poker** and found the hole in my story:
  folding loses 7 chips and calling 11, so why is always folding bad? Now the page says it: calling
  loses only when the ace is there, always folding loses every time. It also did not know that the two
  bots never play each other, that a shorter bar is better, or what a chip is. All of that is on the
  page now.
- **A second newcomer read the new version** and was still lost at one point: if the opponent raises
  back only with the ace, why is calling good? Because it is rare. The page says so now, and it explains
  one whole hand before the sliders. The newcomer also caught a wrong sentence. I had written that "a
  little" thinking helps, but one step is far worse than none. It is a medium amount that helps.
- **A helper attacked the paper like a strict reviewer.** It worked out nearly every number again from
  the raw runs and found them right. But it would have rejected the paper, because sentences were
  stronger than the evidence. I checked its points with my own code, and it was right. What changed:
  - **The two patterns need CFR+.** With bots from sampled passes, 1,024 steps still help in 4 of 5
    decks. The results were in our own files, and I had not told them
    ([results/other_training.md](results/other_training.md)).
  - **0.8 passes per step belongs to our random starts.** From the usual start of CFR+ it is 0.994. The
    plan had promised to report that start, and I had forgotten it.
  - **I had described the rule for a yes wrongly.** Questions 6 and 9 compare a prediction with the
    middle value, not with the whole interval, and question 6 has a second part. That part is where
    the limit of 107 passes comes from.
  - **My reason for the steady rate missed a condition**: even perfect thinking must take away a fixed
    share of the loss. In Goofspiel with 5 cards it takes away almost nothing, and that is why the
    pattern breaks there ([results/speeds.md](results/speeds.md)).
  - **The test on new decks was easy.** Copying the nearest smaller deck gets all 70 rates right. The
    paper and [results/new_decks.md](results/new_decks.md) say so now.
  - **Credit.** Burch's thesis (2017) already gives the training and every safe solve the same number
    of steps. Others had seen the rise and the fall of longer thinking. The paper cites five more
    works, all opened at their source.
  - **"The harm comes from one decision" was too strong.** The reviewer asked for two more bots, and I
    ran them in all 14 decks ([results/last_call_control.md](results/last_call_control.md)). A weak
    bot that takes its last fold or call from its first plan of the round does as well as one that
    keeps the trained answer. So it is thinking *again* there that hurts. But a bot that thinks only
    once does better still, so that decision is not the whole cost of thinking again.
- **One of my tests could never fail.** It looked for code hidden in the page, with a typing error in
  its pattern. Fixed, and the page passes it.
- **A helper reviewed the new code** and found no wrong number, but holes through which one could slip:
  - It edited raw values inside four of my side files by hand, and the proof did not notice. Now git has
    to show that no raw value was changed after the commit that first kept it, and the solver repeats
    29 random starts instead of ten. All 29 came out the same.
  - Three sentences of the paper had no check behind them, or only half of one. One of them was the
    claim that perfect safe thinking takes away a *fixed* share of the loss. I had measured that only
    for weak bots. For bots at 5% and 1% of random play's loss it holds as well: 0.655 to 0.815 of the
    loss is left ([results/speeds.md](results/speeds.md)).
- The thesis sits on a server that sends only a part of its certificate, and Python refused it. I did
  not switch the check off. The script now asks `curl`, which checks the certificate with the Mac's own
  list.
- The app's preview tool cannot start a program from this drive, so I opened the page as a file.
- **A second helper attacked the paper**, again without knowing the first review. It worked out about
  60 numbers from the raw runs with its own code, and all matched. But it found nine serious mistakes
  in what the text said about them. I checked each one with my own code first. It was right nine times:
  - **Our random starts are not just "luck".** With 4 or more ranks they train better bots than the
    usual start of CFR+: in 173 of 195 cases the usual start is worse than all 20 of ours. I do not
    know why. The paper says so now, and gives the usual start next to our averages
    ([results/usual_start.md](results/usual_start.md)).
  - **The price stood next to the wrong number of steps.** What thinking is worth was measured with
    1,024 steps, but the break-even hands with the best number of steps, mostly 8 to 64. With 1,024
    steps no kind that solves something pays for even one hand
    ([results/price.md](results/price.md)).
  - **The abstract mixed up what I had predicted.** The stored guess was 0.8 passes per step from our
    random starts, and "about one" came later, from the usual start. It also hid that the first
    pattern fails in the other games.
  - **"Weak bot" hid how little training that is:** 5 to 13 passes.
  - **I had tested my formula for the steady rate wrongly.** Its number q is the speed of the plan's own
    error, and I had measured the speed of the whole loss. Now three numbers are fitted together, for
    each deck, and the formula misses a loss by 7% to 11% on average
    ([results/speeds.md](results/speeds.md)). My reason for the failure in Goofspiel with 5 cards was
    wrong too, and so was the next one that I wrote, see below.
  - **The rule of thumb was only the break-even point.** As many steps as passes gain nothing. Twice as
    many helped in all 280 cases, and four times as many give nearly all there is to gain.
  - **Two earlier works got too little credit.** Planning again from the *latest* decision is my
    version. The paper from 2017 starts an unsafe plan earlier, and the poker bot Pluribus does so for
    exactly the reason that I had found. A study from 2026 gave thinking and training the same extra
    time in large games. That is the closest experiment to ours, and the paper had left it out.
  - **An interval from 20 starts can be too narrow.** For the shaky number with 20 ranks, such intervals
    hold the value from all 200 starts in 68% of the draws, not in 95%. In the other decks it is 88%
    to 98% ([results/more_starts.md](results/more_starts.md)).
- **The repair at the last fold or call is for weak bots only.** The second reviewer saw it in half of
  the strengths, and I ran the rest in all 14 decks. It works everywhere down to 20% of random play's
  loss, in 13 decks at 15%, in 3 at 10%, and nowhere for better bots
  ([results/last_call_strengths.md](results/last_call_strengths.md)).
- **Proofreading found one more wrong sentence, my own new one.** I had written that this repair is no
  better than a short plan without it. In every deck it is a little better.
- The new text made the paper ten pages long. I shortened every section, and it has eight again.
- **A helper reviewed the code of all this** and found no wrong number, but one false sentence and a
  hole in the proof:
  - I had written that in Goofspiel with 5 cards no length of a safe plan helps a better bot. But with
    more steps the loss was still falling at 1,024. The true reason was already in our files: even
    65,536 steps leave 1.000 to 1.01 of the loss there ([results/locked_checks.md](results/locked_checks.md)).
    So there is almost nothing to gain, and small errors decide where thinking stops helping.
  - A value of the repair at the last fold or call could have been edited by hand, and the proof would
    not have noticed. Now it compares these runs with the control runs, which share some bots, and the
    solver repeats one random start of every deck in each of the five sets: 65 instead of 34. All 65
    came out the same.
  - Three more sentences of the paper have a check now, and the price of long thinking covers the five
    new decks too.
- **The second helper read the corrected paper once more.** All 19 of its points were fixed or nearly
  fixed, and its verdict went from "major" to "minor revision". It found seven more sentences to
  correct. I checked every one, and it was right again:
  - "Long thinking does not pay for even one hand" is true for weak bots only. For a strong bot 1,024
    steps pay for up to 6.25 hands ([results/price.md](results/price.md)). The demo page said it too
    broadly as well. There it is three hands at most.
  - I had promised to report the usual start wherever it changes the picture, and had missed three
    places. The four new decks where simple thinking once stops helping early (after 54.3 to 90.6
    passes) stop later from the usual start (89.3 to 194). All rates of a deck lie in the band in only
    2 of 5 new decks, not in 4. And the repair at the last fold or call had never been run from there.
    I ran it: it works in all 14 decks ([results/usual_start.md](results/usual_start.md)).
  - "Twice as many steps always help" is true in Leduc. In the other games it is 65 of 120 cases.
  - "Simple thinking once helped every weak bot" is true on average only. In Liar's Dice with 4 sides
    it helped 10 of 20 bots.
- The abstract says now what random starts change, and it got shorter. About 400 words of introduction
  fit before the paper needs a ninth page.
- **The code reviewer looked at the newest code too.** Its own code gave the same numbers. It found
  three older result files that the proof did not protect (game sizes, training recipes and the checks
  of the locked games). Nobody had changed them since STOP 2, and now the proof makes sure of that. A
  new test asks, for every results file behind the paper and the page, that the proof makes it again or
  protects it. Four checks of single sentences became stricter.

## Getting ready for strangers (after STOP 3)

- The author approved STOP 3 and answered the open questions. `main` is at the tag `stop-3-approved`,
  and the work goes on in the branch `release`. Nothing is published.
- **The second reviewer's solver is here now**, in [second_solver](second_solver). I read all of its
  code before I ran it, and committed it unchanged. It compiles on this Mac. Training gives its saved
  runs to the last digit. With long plans a single start can differ, as its README says, because many
  answers are almost equally good and rounding decides.
- **Why does the usual start train worse poker bots?** The reviewer has an idea: from the usual start
  all hands of a spot move in step. I wrote down two tests of it and what counts as right
  (`scripts/in_step.py`), and pushed them before I ran them. While testing the code I saw one thing
  that fits: after the usual first pass every hand opens the same way in small decks, so one branch of
  the game learns nothing in the second pass.
- **The second solver agrees with ours** ([results/second_solver.md](results/second_solver.md)). I read
  its saved runs with the measures of the plan, and got the reviewer's own numbers. For 20 ranks it
  measured six of the eight numbers. Five agree. The sixth is the shaky one, 102 (88.9 to 117). It also
  agrees on the repair at the last fold or call in five decks, on the curve that fails with 15 and 18
  ranks, and on the usual start being worse. From the usual start, where there is no luck, both
  solvers train the same bots to the last digit.
- My first try to repeat its runs took too long, because one start with 20 ranks takes 45 seconds. Now
  it repeats one such start and a few small ones. I also first thought that training repeats to the
  last digit. That is true for up to 48 passes. After that rounding slowly grows, to about 1% after
  1,024 passes, because the saved runs come from another kind of computer.
- **The idea about the usual start is only partly right** ([results/in_step.md](results/in_step.md)).
  Test 1 holds in 13 of 13 decks: if all hands of a spot share one random first mix, 40% to 71% of what
  our starts gain is gone. Test 2 holds in none: random amounts of regret after a usual first pass
  bring nothing. I had written that the idea needs both. So it matters that hands begin differently
  from each other, but it is not the whole reason, and a part stays open.
- One of my commits (17734bc) went out although the linter had found missing imports, because I had not
  tied the two steps together. The next commit fixed it before the run.
- Read Lisý and Bowling (2016) at its source. It says what the author remembered: the programs that they
  tested lose at least four times as much to a perfect opponent as a player who always folds. But
  they blame mostly the coarse view of the cards, not too little training. The paper will say so.
- **Shortened the abstract** to 159 words and eight numbers. It leads with poker now: a little helps, a
  lot hurts, one decision turns that around, and safe solving has to keep up with training. Then it
  says what failed.
- **Corrected who did what.** Until now the paper, the page, README.md and EXPLAIN.md said that the
  author asked or chose the question and set the rules. In truth the second Claude suggested the
  question, wrote the brief and the rules, and drafted most of the author's answers at the stops. The
  author picked the question, approved every stage, and writes the introduction.
- **The folder `site/`** holds the page and the paper side by side. I served only that folder on this
  Mac: the page loads nothing, the link opens the paper, and all 220 settings of simple thinking show
  a winner.
- **Looked for personal things in every version of every file** (`overthink/stop_4.py`). There is no
  key, password, phone number or private address in any of them. What strangers would see is listed in
  RELEASE.md. GitHub itself still keeps the 16 commits from before STOP 1, so there is a
  new question 24 in [DECISIONS.md](DECISIONS.md).
- One of my changes broke a check of the last proof: it built the original paper instead of the changed
  copy, so it could not have noticed a difference. A test from stage 7 failed because of that, and I
  fixed it.
- **A helper reviewed the new code.** It worked out the key numbers again, and all matched. But the new
  proof was too easy to satisfy, and I wrote a failing test for each hole before I closed it:
  - The scan for personal things saw a file with the same content only once. So it never noticed that
    `site/paper.pdf` carries the author's name, because `paper/paper.pdf` is the same file. It also
    missed many ways to write a phone number or an address, links in PDFs, and names of files and
    branches.
  - The check of who did what only looked for the right words. A text that gave the author all the credit
    would have passed.
  - Nothing compared the first two sentences of README.md with the results.
  - The picture did not say how sure it is. By the 95% intervals, 1,024 steps clearly hurt in 11 of
    the 14 decks, and in the other three it could be noise. Now it says so.
  - "Random amounts bring nothing" was only true next to the same start without them. Next to the plain
    usual start they clearly help in 4 of 13 decks. The report says both now.
- **Another helper read everything as a stranger would.** It found no secret, but things that RELEASE.md
  did not list: the times at which the author approved each stop, the email provider, a file that
  mentioned another program on the Mac, and that older versions gave the author more credit than was
  right.
- **Tried a fresh copy of the repository**, as README.md says. Two tests failed because Typst was not
  there yet, and drawing the figures printed hundreds of font warnings. Then I put in a made-up
  introduction of 450 words: two tests and one check broke, only because they expected bullet points or
  a page break in a certain place. All fixed.
- Tried the line in RELEASE.md that publishes `site/`, against a made-up remote in the cache folder.
  The new branch holds the two files and nothing else, and no commit changes.
- **A third helper attacked the changed text like a strict reviewer.** It worked out the numbers
  again with its own code, and all were right. But it found twelve sentences or gaps to fix. I
  checked its main points with my own code first, and it was right:
  - The short abstract hid too much: that a weak blueprint has had fewer than ten iterations, that
    the rate is about one from the usual start, and that solving only once per hand helps even more
    (in 14 of 14 decks). All three are in it now, with 168 words.
  - "Nearly everywhere" was too strong for the second solver. All its runs think for 1,024 steps in
    Leduc. So it never checked the gain from 16 steps, or the rate of passes per step. The paper,
    README.md and EXPLAIN.md say so now.
  - The first sentence of README.md said that a bot "plays better". We only measured how much it
    loses to a perfect opponent.
  - The page did not say that the AI drafted the paper, too.
  - Several reports spoke of "a strict reviewer". They say now that it was an AI.
  - RELEASE.md did not say what to do if GitHub does not delete the old commits. Now that step comes
    first: then this repository never becomes public, and a new one with the same name takes its
    place.
- **All three helpers looked a second time,** at the corrected version. Most points were closed.
  What was still open, and is fixed now:
  - The abstract said that 1,024 steps hurt a bot with "fewer than ten iterations" of training. That
    was too broad, and it was my own new sentence. With 1 to 4 iterations they help in all 14 decks.
    They hurt from 6 iterations on (11 of 14 decks, and 13 with 8). It says "only six to nine
    iterations" now, and a guard stops the paper if that is no longer true.
  - The credits check still accepted two wrong texts, for example one that names a copy of Claude
    first and then gives its work to the author. Now nobody else may stand between the name and the
    work, and a sentence that gives the author the question or the rules is an error by itself.
  - Since the last fix, the check for the shaky number read the source of the paper. So it would
    have missed a sentence that was hidden in a comment. Now it leaves out both kinds of comments.
  - The scan for private things did not know some ways to write a phone number. It does now, and it
    still finds none.
  - RELEASE.md had lost the words "wait for the answer". They are back: the repository does not
    become public before GitHub has answered and the old commits are gone.

## Publishing (after STOP 4, on 2026-12-27)

- The author approved STOP 4. `release` is merged into `main` and tagged `stop-4-approved`. From
  here on, all work is on `main`.
- **The second Claude drafted the introduction.** The brief had left it to the author, but the
  author decided otherwise and approved this text (question 27 in [DECISIONS.md](DECISIONS.md)). It
  is in the paper word for word. A fingerprint of these words is in `scripts/prove_stop_3.py`, so
  that nobody changes them by accident.
- I compared the introduction with its six sources and with our results before I put it in. One
  sentence depends on the start: "as a rule, each solve needs more iterations than the whole
  training had". That is so in 170 of 196 cases from our random starts, but only in 87 of 196 from
  the usual start. The abstract names both rates.
- Corrected every place that said "the author writes the introduction": page 1 and Section 8 of the
  paper, the page, README.md, EXPLAIN.md, CLAUDE.md, and the checks with their tests. Two checks are
  gone, because the introduction is there now: that it holds only bullet points, and that 400 words
  still fit.
- RELEASE.md was the author's own list for publishing. It is not in git any more, only on the
  author's Mac. Older commits still have it.
- A fresh reviewer looked at the last change before anything went public. It found nothing that had
  to wait. Two small things are fixed: question 27 named a pick that I had never made, and the
  credits check did not know the sentence "the introduction was written by the author".
- It also noticed that the third pattern, the repair at the last fold or call, was only ever run in
  Leduc. So "in the other games they mostly did not" in the introduction can only be about the first
  two. The words are the author's to change.
- The whole proof passed on the last private commit (`b902d94`): 43 checks, READY FOR STOP 4. Then
  the author's OK was used: the repository is public, and GitHub Pages shows the two files of
  `site/` from the branch `gh-pages` at <https://akikawasaki21.github.io/overthink/>. That branch
  was made with `git subtree push`, which changes no commit.
- From now on `scripts/prove_stop_4.py` cannot pass any more, and should not: it also proves that
  nothing had been published yet.
- **Two sentences of the introduction are corrected, with the author's OK.** They said a little more
  than we had measured. "As a rule, each solve needs more iterations than the whole training had" is
  now "each solve needs about as many iterations as the whole training had, or more", because that
  also holds for the usual start. And "in the other games they mostly did not" now says that the
  first and the third pattern mostly did not hold there, and that we tested the second only in
  poker. The check has the fingerprint of the new words.
- **The author asked for softer words about who did what,** because the texts named him last and in
  one line. They begin with him now: he directed the project, picked the question, decided at every
  stop, and ran two copies of Claude against each other. Then they say that Claude did the work,
  with the plan, the code and the drafts. README.md, EXPLAIN.md, the page and Section 8 of the paper
  are shorter for it. The full detail is still in DECISIONS.md and in the entries above.
