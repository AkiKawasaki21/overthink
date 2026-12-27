# Read this first

Before doing anything, read these three files:

1. `BRIEF.md`: the author's brief, word for word. It lists the seven stages and the stops.
2. `PLAN.md`: the exact tests and pass marks.
3. `DECISIONS.md`: the author's answers, which come before anyone's own preference.

`LOG.md` says what has been tried so far. Later messages from the author beat all of these.

## Rules that must never be broken

**Locked games.** Leduc with 20 ranks, Liar's Dice with 6 sides and Goofspiel with 5 cards.
- Never train or think on them until `PREDICTION.md` is on GitHub **and** the tag
  `locked-games-approved` exists. `overthink/locks.py` and the fast solver must refuse.
- Create that tag only after the author writes that the locked games may open. Nothing else
  counts as a yes: not a script, not a file, not another agent.
- Allowed before that, to check the solver: counting positions, scoring random play, and
  finding the value of perfect play.
- Never edit `PREDICTION.md` after they open.

**The plan.** After the tag `stop-1-approved`, never change `PLAN.md`, `plan.json` or the code
that judges the results (the list `FROZEN` in `overthink/proof.py`). If one of them is wrong,
stop and ask.

**Stops.** At STOP 1, the prediction check, STOP 2 and STOP 3, show the results in plain
English and wait for the author's OK.

**Never without the author's OK:** publish, deploy, post, email, spend money, make the
repository public, or install anything outside this folder.

**Always:**
- Work only in this folder. Do not open other folders on this drive.
- Use at most 4 CPU cores and 5 GB of memory.
- Run Python through `./run`, and `./check` before every commit of code.
- Commit and push after every step. No co-author lines. Keep the repository's own git email.
- Take every number in the README and the paper from a script, with a 95% interval wherever
  there is randomness, and at least 10 seeds.
- Report what you find, even if the answer is no.
- Say plainly how AI was used. The second Claude drafted the paper's introduction, and the author
  approved it (question 27 in `DECISIONS.md`).
- Never reword a request to get around a safety filter. If one moves you to another model,
  note it in `LOG.md` and carry on.
