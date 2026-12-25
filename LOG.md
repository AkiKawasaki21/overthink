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
