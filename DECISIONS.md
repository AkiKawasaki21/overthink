# Decisions

Each real choice, my pick, and your answer. You answered 1 to 13 at STOP 1, on 2026-12-25. The
answers 14 to 23 are from 2026-12-26: 14 to 17 at the prediction check, 18 and 19 at STOP 2, and 20
to 23 at STOP 3. You answered 24 to 27 at STOP 4, on 2026-12-27. The second Claude drafted most of
these answers, and you approved them. It also wrote the brief, so "your question" and "your quick
test" below come from it, too. For new choices I carry on with my pick until you write something.

## 1. When does the bot think?

- **The issue:** your question says "before each move". Your quick test thinks once per hand,
  when round two begins. These give very different answers. With 8 ranks, thinking once helps
  until about 87 passes of training. Thinking before every move helps until about 6.
- **Options:** (a) once, as in the quick test; (b) before every move, as in the question;
  (c) both, and answer every test twice.
- **My pick:** (c). It costs more computing. But earlier papers explain why planning again is
  risky (see RELATED.md), and a paper that reports only one way would mislead.
- **Your answer:** (c), and score the safe kind too. That is now tests 7 to 9 in PLAN.md.
  Decision 13 settles what "every move" means for the player who acts second.

## 2. The unit for training and thinking

- **Options:** positions visited; passes and steps; arithmetic operations; seconds.
- **My pick:** positions visited. It means the same thing for training and thinking and
  does not depend on the computer. For neural networks I also report arithmetic.
- **Your answer:** your pick.

## 3. Comparing a one-time cost with a cost paid every hand

- **Options:** only say "worth X times the training"; break-even hands; total cost for a
  fixed number of hands; let the bot remember its thinking and pay once.
- **My pick:** break-even hands, always next to "worth X times the training". I also always
  report the case where the bot remembers everything, because it is the strongest argument
  against us in tiny games.
- **Your answer:** your pick.

## 4. What we can claim as new

- **The issue:** three parts of the quick test are already published (see RELATED.md). The
  backfire itself is one of them.
- **Options:** (a) sell the paper as "thinking can backfire"; (b) sell it as the first
  exchange rate between training and thinking in hidden-information games, with a rule
  tested on a bigger game; (c) lead with "once or every move decides the answer".
- **My pick:** (b), with (c) as the second main point. The backfire stays in, credited to
  earlier work. Our new part is where it starts and how that moves.
- **Your answer:** (b). Drop (c) as worded: once or every move only decides the answer for simple
  thinking.

## 5. Which games stay locked until the end

- **Options:** only Leduc with 20 ranks; the biggest size of all three games.
- **My pick:** all three (20 ranks, 6 sides, 5 cards). Leduc with 20 ranks is the main test,
  because it is the only game with enough smaller sizes to fit a rule.
- **Your answer:** your pick.

## 6. Which thinking budget the main results use

- **Options:** the best budget for each bot, picked afterwards (as in the quick test); a
  fixed 1,024 steps.
- **My pick:** a fixed 1,024. Nobody at the table can look up which budget would have been
  best. The hindsight version is still reported, as an upper limit.
- **Your answer:** your pick.

## 7. How many random starts for full training

- **The issue:** the quick test always begins from even play. Other starts give different
  answers. With 8 ranks the stopping point ranges from 68 to 187 passes.
- **Options:** one run, as in the quick test; 20 random starts with 95% intervals.
- **My pick:** 20 random starts. The quick test's start is still run and reported.
- **Your answer:** your pick.

## 8. A fifth kind of thinking

- **The issue:** 2601.17131, on your reading list, says a small change to the resolving
  gadget keeps it safe and makes it nearly as strong as simple thinking.
- **Options:** keep to your four kinds; add this one.
- **My pick:** add it, reported but not part of any pass mark. Reviewers will ask, and it
  costs little.
- **Your answer:** your pick.

## 9. C++ or Rust for the fast solver

- **My pick:** C++. The compiler is already on your Mac. Rust would need installing.
- **Your answer:** your pick.

## 10. Which Goofspiel

- **Options:** prizes in a fixed or shuffled order; scored by points or by who wins.
- **My pick:** hidden bids, prizes from high to low, scored by who wins. The two closest
  papers use hidden bids and falling prizes, and OpenSpiel has this version.
- **Your answer:** your pick.

## 11. Your email address in the commits

- **The issue:** commits use your normal git name and Gmail address. The repo is private
  now. If you ever make it public, that address will be visible in its history.
- **Options:** leave it; use GitHub's private address from now on.
- **My pick:** leave it, since it is your own setting. Best decided before going public.
- **Your answer:** use GitHub's private address. Done on 2026-12-25, before any tag: every commit on
  `main` and `stage-1` now uses it, with its files, dates and message unchanged.

## 12. Branches

- **My pick:** each stage gets its own branch, and `main` only gets work you have approved.
  Stage 1 is on `stage-1`.
- **Your answer:** your pick.

## 13. Does the second player plan while it waits?

- **The issue:** the plan did not say. This repo's code also planned at the start of the
  round, before the first player had acted. The second reviewer's safe numbers did not match
  ours until we found this.
- **Options:** (a) wait, and plan only right before its own decisions; (b) also plan at the
  start of the round.
- **My pick:** (a). It matches "before each move" and DeepStack, and costs one plan less.
  With safe thinking (b) scores better, and PLAN.md says so.
- **Your answer:** (a), for both simple and safe thinking, in every game. "Once" does not
  change.

## 14. The settings the plan left open

- **The issue:** sampled training, the neural networks and the one-step update each need a few
  settings. The plan says to choose the last two once, on 3-rank Leduc, but not what they are.
- **Options:** the usual tricks from the papers, such as cutting regrets at zero or giving later
  passes more weight; or whatever does best in a small test with its own random seeds.
- **My pick:** what did best (`results/recipes.md`). Sampled training is the plain version. The
  networks have two layers of 64 units. The one-step update takes a step of half the largest
  payoff, with no pull towards even play.
- **Your answer:** your pick.

## 15. What the rule says when a number does not exist

- **The issue:** a number can be missing in some decks. For example, there are no break-even hands
  if thinking never pays. The plan says that the rule must then predict "does not exist", but not
  how it decides.
- **Options:** go by most of the open decks; go by the biggest one.
- **My pick:** the biggest deck the rule may see. I fixed this before looking at any scored deck.
- **Your answer:** your pick.

## 16. How long sampled and network training run

- **The issue:** the plan sets the levels for full passes only.
- **Options:** stop early and save time; train until bots are strong, which could take days for
  networks.
- **My pick:** sampled training from an eighth of a full pass up to the cost of 4,096, networks up to
  33.5 million positions. That covers weak bots, except for networks in Liar's Dice with 5 sides.
  It is rarely enough for strong ones. The reports then say "not reached".
- **Your answer:** your pick.

## 17. More decks between 13 and 20 ranks?

- **The issue:** thinking once stops helping much earlier with 16 ranks than with 13, because
  bluffing against it starts to pay (`results/bluffs.md`). Decks with 14, 15 or 18 ranks would show
  whether that is a one-off or a real turn. The plan has no such decks.
- **Options:** run them now, before the locked games open; run them after STOP 2; do not run them.
- **My pick:** after STOP 2, as a side question. Running them now would tell me a lot about 20 ranks,
  and the prediction should come only from the decks in the plan.
- **Your answer:** your pick. So the extra decks come after STOP 2.

## 18. Which extra decks between 13 and 20 ranks?

- **The issue:** you said that the extra decks come after STOP 2. With 20 ranks, thinking once stops
  helping close to where the curve says, so 16 ranks looks like the odd one out. Only more decks can
  show whether it is alone.
- **Options:** 14, 15 and 18 ranks, as I first wrote; or all five that are missing: 14, 15, 17, 18
  and 19.
- **My pick:** all five, with simple thinking and resolving. That takes about half an hour on 4 free
  cores. They are a side question and change none of the nine answers.
- **Your answer:** all five decks. Push three guesses before they run, and count which were right.

## 19. What does the demo page work with?

- **The issue:** the page must run fully in the browser. It can show results that we saved, or it can
  train and think live.
- **Options:** (a) saved results, for every training level and thinking budget we ran; (b) a small
  solver inside the page.
- **My pick:** (a). The page then shows exactly the numbers in the paper, for every game, and answers
  at once. A solver in the page would only manage the smallest deck, and it would be a second program
  that has to be checked.
- **Your answer:** your pick, saved results.

## 20. Which deck does the demo page show?

- **The issue:** the page has two sliders. But we have 14 decks and two other games.
- **Options:** one deck; or a menu with every game.
- **My pick:** one deck, with 6 ranks. Long thinking hurts weak bots most there, and the real hand
  comes from the same deck. The page says that we picked it for that reason, and that other games
  behave differently.
- **Your answer:** your pick.

## 21. One more guess, (d)

- **The issue:** you asked for three guesses. While I looked for a real hand for the page, I saw
  which decision does the harm: the last fold or call.
- **Options:** leave it out; report it as something seen afterwards; or write it down as a guess
  before the new decks run.
- **My pick:** the last one. It has its own file ([GUESS_D.md](GUESS_D.md)), was pushed before the
  runs, and is counted on its own.
- **Your answer:** your pick.

## 22. Whose name is on the paper?

- **The issue:** page 1 needs an author. I do not decide how your name appears in public.
- **Options:** your full name; your GitHub name; or no name, for a journal that reviews blind.
- **My pick:** a placeholder until you tell me. The name is one line in `paper/paper.typ`.
- **Your answer:** Aleksa Vujosevic, Long Island University, Brooklyn.

## 23. What happens after STOP 3?

- **The issue:** everything is private. The paper and the page could stay that way or go public.
- **Options:** (a) keep both private; (b) publish the page and the repository; (c) also send the
  paper to arXiv or a workshop.
- **My pick:** (a) until you decide. If you publish, make the repository public at the same time.
  Then anyone can check that the prediction and the guesses came first. Before (c), a person who
  knows this field should read the paper, because so far only AI models have reviewed it.
- **Your answer:** "private for now, I decide about publishing at STOP 4."

## 24. The old commits that show your private email address

- **The issue:** the first 16 commits carried your private address. We replaced them at STOP 1, and
  no branch, tag or file shows it now. But GitHub still keeps the old 16, and strangers could find
  them once the repository is public.
- **Options:** (a) ask GitHub Support to remove the old commits first. (b) Rename this repository,
  keep it private, and push the same history to a new one with the old name. Every commit ID and
  every link stays the same, but strangers lose GitHub's list of pushes. That list proves when the
  prediction and the guesses arrived. (c) Publish as it is.
- **My pick:** (a), and (b) if GitHub says no. GitHub writes that it only removes sensitive data, so
  it may say no. An address that is out cannot be taken back.
- **Your answer:** (c), publish as it is.

## 25. How much strangers see of the way you worked

- **The issue:** the files tell more than the science: the brief with your computer and its full
  drive, these answers, the log, and five questions that you might be asked in an interview, with
  answers that the AI drafted. The file RELEASE.md had the full list.
- **Options:** keep everything; or take some files out. The history would still show them.
- **My pick:** keep everything. It is the honest record of how the AI was used. I only changed the
  heading in EXPLAIN.md to "The five hardest questions", because strangers will ask the same ones.
- **Your answer:** your pick, keep everything except RELEASE.md. That file stays only on my Mac.

## 26. When and where to publish

- **The issue:** everything is ready except the introduction, and only you can write that.
- **Options:** (a) publish nothing; (b) make the repository public and put `site/` on a website; (c)
  also send the paper to arXiv or a workshop.
- **My pick:** (b), once the introduction is written, question 24 is settled, and one person who
  knows this field has read the paper. So far only copies of Claude have reviewed it. (c) can come
  later. arXiv asks new authors for an endorsement by someone who has published there, wants the use of
  AI reported in the paper, and does not let you change the license afterwards.
- **Your answer:** (b), now. A person who knows the field reads the paper before arXiv, not before
  the repository goes public.

## 27. Who writes the introduction?

- **The issue:** the brief says that you write the introduction of the paper, and that I only leave
  bullet points for it.
- **Options:** (a) you write it; (b) the second Claude drafts it, and you approve it.
- **My pick:** none. You decided this yourself.
- **Your answer:** (b). "I decided that the second Claude drafts the introduction instead of me."
  The text went into the paper word for word. The rule in CLAUDE.md has changed, BRIEF.md stays as
  it is, and the paper, the page, README.md and EXPLAIN.md say who drafted it. On the same day you
  approved two corrections, because two sentences said a little more than we had measured (see
  LOG.md).
