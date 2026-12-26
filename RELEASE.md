# Before this goes public

Nothing here has been published. This file says what strangers would learn about you, and lists the
steps to publish. You decide if and when (questions 24 to 26 in [DECISIONS.md](DECISIONS.md)).

## What strangers would see about you

A script reads every version of every file in all branches, and the message of every commit and tag.
It is part of the last proof (`scripts/prove_stop_4.py`), which fails if a place is missing in this
table.

| What | In words | Where |
|---|---|---|
| **Your name** | Aleksa Vujosevic | README.md, DECISIONS.md, RELEASE.md, LICENSE, page/LICENSE.md, page/index.html, site/index.html, paper/LICENSE.md, paper/paper.typ, and both PDFs (page 1 and their author field): paper/paper.pdf, site/paper.pdf |
| **Your university** | Long Island University, Brooklyn | DECISIONS.md, RELEASE.md, paper/paper.typ, paper/paper.pdf, site/paper.pdf |
| **Your GitHub name** | AkiKawasaki21 | BRIEF.md, RELEASE.md, the address of the code on the page and in the paper: page/index.html, site/index.html, paper/numbers.json, paper/paper.pdf, site/paper.pdf, scripts/paper_release.py |
| **Your computer** | An M4 MacBook Air with 16 GB of memory and a nearly full internal drive. The work lies on another drive that sometimes disconnects. Once the battery was at 4% | BRIEF.md, LOG.md, PLAN.md, RELEASE.md, results/locked_time.md, scripts/last_call_control.py, scripts/locked_time.py, and scripts/strong_last_call.py, which was deleted later |
| **Your other work** | Another AI agent, an iOS simulator and a second project ran at the same time | BRIEF.md, LOG.md, PLAN.md, RELEASE.md, results/locked_time.md, scripts/locked_time.py |
| **Interviews** | You asked for the hardest interview questions about this work, with answers that the AI drafted | BRIEF.md, DECISIONS.md, RELEASE.md, and the older versions of README.md and EXPLAIN.md |

**Every commit shows** your first name, GitHub's private address with the number of your account,
and the day, the time and the time zone. The first one is from 2026-12-25, 02:08 at night. So
strangers can see that the work went on over Christmas and at night.

**How you worked** is all there:

- [DECISIONS.md](DECISIONS.md): your answers. Most of them are "your pick", and the second Claude
  drafted most of them.
- [BRIEF.md](BRIEF.md) and [CLAUDE.md](CLAUDE.md): the rules that the AI got.
- [LOG.md](LOG.md): everything that went wrong, day by day.
- The branches `stage-1` to `stage-7`: every older version, also sentences that were wrong and were
  corrected later, and two files that were deleted.

**GitHub itself adds**

- your profile, which is public already: "Aleksa", "New York", a member since 2021, and your other
  public repositories.
- the time of every push.
- **the 16 oldest commits, in the version that still carries your private email address.** They are
  in no branch any more, but GitHub keeps them. Settle this first (question 24).

**Not found** in any version of any file, or in any message: your private email address, a password
or key, a phone number, your home folder, or the name of your drive.

## Steps to publish

1. **Write the introduction.** Replace the points in `paper/introduction.typ`. About 450 words fit.
   Write numbers as words, or take them from the results like the rest of the paper does. Then build
   the paper and the folder `site/`:

   ```bash
   ./run python scripts/paper.py pdf && ./run python scripts/site.py
   ```

   Also delete the line that begins with "Status" in README.md, and commit.
2. **Ask a person who knows this field to read the paper.** So far only copies of Claude have
   reviewed it.
3. **Settle the old commits.** Write to [GitHub Support](https://support.github.com). The text is
   ready in the file `for-github-support.txt` in this folder. Git ignores that file, so it is only
   on your Mac. Wait for the answer before you go on.
4. **Run the proof once more.** One line has to fail now, because the introduction is no longer only
   bullet points:

   ```bash
   ./run python scripts/prove_stop_4.py
   ```

5. **Make the repository public.** On GitHub: Settings, then "Danger Zone", then "Change repository
   visibility". From then on everyone can read and copy everything in the list above.
6. **Put the page on a website.** Any website will do: copy the two files of `site/` into one folder
   there. With GitHub Pages, this line makes a branch that holds only these two files. It changes no
   commit:

   ```bash
   git subtree push --prefix site origin gh-pages
   ```

   Then on GitHub: Settings, "Pages", "Deploy from a branch", branch `gh-pages`, folder `/ (root)`,
   "Save". The address will be `https://akikawasaki21.github.io/overthink/`.
7. **Tell people where the page is.** Put its address into README.md instead of `site/index.html`,
   and into the "About" box on GitHub. Commit and push.
8. **Look at it like a stranger.** Open the repository, the page and the paper in a private browser
   window, and click every link once.
9. **Later, if you want: arXiv or a workshop.** arXiv asks new authors for an
   [endorsement](https://info.arxiv.org/help/endorsement.html). It does not accept an AI as an
   author and [wants its use reported](https://info.arxiv.org/help/moderation/index.html). The paper
   does that on page 1 and in Section 8. A [license](https://info.arxiv.org/help/license/index.html)
   cannot be changed afterwards.

**Never rewrite the history.** The commit IDs and GitHub's list of pushes show that the prediction
and the guesses came before the runs.
