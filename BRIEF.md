You're building a research project called overthink in this folder. Work only here. Don't open other folders on this drive.

QUESTION
In poker-like games, how much extra training is thinking before each move worth? When does thinking backfire? How do both change as the game grows?
We use games small enough to score exactly, by the loss per hand to a perfect opponent.

WHAT A QUICK TEST SHOWED (reproduce this first)
- Game: Leduc poker with 3 card ranks, 2 suits, bets of 2 then 4, at most 2 raises a round.
- Training: passes of CFR+ over the whole game, with alternating updates and linear averaging.
- Thinking: a fresh CFR+ solve of the second betting round before playing it, up to 1,024 steps, using both players' card odds from the trained strategy. This is the simplest kind and has no safety guarantee.
- Loss per hand, training only -> with the best thinking budget:
  1 pass: 2.374 -> 0.852 (same as 8.1 times the training)
  4 passes: 1.610 -> 0.326 (3.7 times)
  16 passes: 0.276 -> 0.070 (2.0 times)
  24 passes: 0.131 -> 0.139 (stops helping)
  64 passes: 0.023 -> 0.118 (5 times worse)
- Thinking stopped helping at about 24 passes with 3 card ranks, 96 with 5, 128 to 192 with 8, and 192 with 13.
- Random play loses 2.3736 with 3 ranks, which matches OpenSpiel.
If you can't reproduce this, tell me before going on.

READ FIRST
- arXiv 2608.30635 (closest work: it tested three training levels), 2104.03113 (training versus thinking in a board game), 2304.13138, 2601.17131, 1705.02955
- "Opponent-Limited Online Search for Imperfect Information Games", ICML 2023
Write RELATED.md: what each did and what we add. If someone already mapped this trade across training levels and game sizes, stop and tell me.

STAGES
1. RELATED.md, the reproduced test, and PLAN.md. Propose one unit for both training and thinking, such as game positions visited, and a fair way to compare a one-time training cost with a cost paid every hand. Show me the options and recommend one. STOP 1.
2. A fast solver in C++ or Rust with exact scoring. Leduc with 3 to 20 ranks, Liar's Dice with 3 to 6 sides, Goofspiel with 4 and 5 cards. Match OpenSpiel where it has the game. Check bigger decks with a second method, such as linear programming.
3. Kinds of thinking: the simple one above, the resolving gadget, max-margin, and the one-step update from 2304.13138. Test each across many budgets.
4. Kinds of training: full passes, sampled passes, and small neural networks. Use at least 10 random seeds wherever there's randomness.
5. The main sweep across training, thinking, kind and game size. Answer three things: what thinking is worth, where it backfires, and whether the safer kinds fix that.
6. Find a rule. Fit it on the smaller games only, commit its prediction for the biggest game, then run that game and compare. STOP 2.
7. Paper (8 pages at most) and a demo page with two sliders, training and thinking, that shows which bot wins. The page runs fully in the browser. STOP 3.

HOW TO WORK
- First run git init here and create a private GitHub repo, AkiKawasaki21/overthink. Commit and push after every step, because this drive sometimes disconnects. No co-author lines in commits.
- Between stops, work on your own. Don't ask me about small things.
- At each stop, show me the results in plain English and wait for my OK. At STOP 1 and STOP 2, also give me one line starting with /goal that I can paste to run the next stages without me. Its condition must be something your own output can prove.
- This is an M4 MacBook Air with 16 GB of memory and a nearly full internal drive. Use Python 3.12 with uv. Keep Python, the environment and all caches inside this folder, and gitignore them. open_spiel has Apple Silicon builds.
- Another agent is running too, so use at most 4 CPU cores and 5 GB of memory.
- Write the paper with Typst or Tectonic, not a full LaTeX install.

SCIENCE RULES
- Commit PLAN.md before the full runs. It names the exact tests, what counts as a yes, and which game size stays locked until the end.
- Every number in the README and paper comes from a script. Give 95% intervals wherever there's randomness.
- Report what you find, even if the answer is no or the quick test was wrong.

FILES FOR ME
- DECISIONS.md: each real choice, the options, your pick, and a blank line for my answer. Carry on with your pick until I answer.
- EXPLAIN.md: one page in simple English, updated at each stop, plus the 5 hardest interview questions about this work with short answers.
- LOG.md: everything you tried, including what failed.
- I write the paper's introduction. Leave bullet points for it.

DON'T
- Publish, deploy, post, email or spend anything without my OK.
- Install anything outside this folder without asking.
- Reword a request to get around a safety filter. If one moves you to another model, note it in LOG.md and carry on.
- Hide the AI help. The README says plainly how AI was used.
