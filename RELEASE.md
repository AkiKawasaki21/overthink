# Before this goes public

Written before anything was published. This file says what strangers would learn about you, and
lists the steps to publish. You decide if and when (questions 24 to 26 in
[DECISIONS.md](DECISIONS.md)).

## What strangers would see about you

A script reads every version of every file in all branches, and the message of every commit and tag.
It is part of the last proof (`scripts/prove_stop_4.py`), which fails if a place is missing in this
table.

| What | In words | Where |
|---|---|---|
| **Your name** | Aleksa Vujosevic | README.md, DECISIONS.md, RELEASE.md, LICENSE, page/LICENSE.md, page/index.html, site/index.html, paper/LICENSE.md, paper/paper.typ, both PDFs (page 1 and their author field): paper/paper.pdf, site/paper.pdf, and two files that check this list: overthink/stop_4.py, tests/test_prove_stop_4.py |
| **Your university** | Long Island University, Brooklyn | DECISIONS.md, RELEASE.md, paper/paper.typ, paper/paper.pdf, site/paper.pdf, overthink/stop_4.py |
| **Your email provider** | Gmail. The address itself is in no file | DECISIONS.md (question 11), RELEASE.md, overthink/stop_4.py |
| **Your GitHub name** | AkiKawasaki21 | BRIEF.md, RELEASE.md, the address of the code on the page and in the paper: page/index.html, site/index.html, paper/numbers.json, paper/paper.pdf, site/paper.pdf, scripts/paper_release.py, overthink/stop_4.py |
| **Your computer** | An M4 MacBook Air with 16 GB of memory and a nearly full internal drive. The work lies on another drive that sometimes disconnects. LOG.md also says which programs are installed, and that the battery was once at 4% | BRIEF.md, CLAUDE.md, DECISIONS.md, LOG.md, PLAN.md, RELEASE.md, results/locked_time.md, scripts/last_call_control.py, scripts/locked_time.py, scripts/strong_last_call.py (deleted later), and one of the messages of commits and tags |
| **Your other work** | Another AI agent, an iOS simulator and a second project ran at the same time | BRIEF.md, LOG.md, PLAN.md, RELEASE.md, results/locked_time.md, scripts/locked_time.py, and older versions of the file run |
| **Interviews** | You asked for the hardest interview questions about this work, with answers that the AI drafted | BRIEF.md, DECISIONS.md, RELEASE.md, EXPLAIN.md (now called "the five hardest questions"), older versions of README.md, and overthink/stop_4.py, which looks for the word |

**Every commit shows** your first name, GitHub's private address with the number of your account,
and the day, the time and the time zone. The first one is from 2026-12-25, 02:08 at night. So
strangers can see that the work went on over Christmas and at night. The four tags also show when
you approved the stops, two of them at 00:22 and 04:23.

**How you worked** is all there:

- [DECISIONS.md](DECISIONS.md): your answers. Most of them are "your pick", and the second Claude
  drafted most of them.
- [BRIEF.md](BRIEF.md) and [CLAUDE.md](CLAUDE.md): the rules that the AI got.
- [LOG.md](LOG.md): everything that went wrong, day by day.
- The branches `stage-1` to `stage-7`: every older version, also sentences that were wrong and were
  corrected later, and two files that were deleted.
- **Older versions give you more credit than was right.** README.md, EXPLAIN.md, the page and the
  paper said that you chose or asked the question and set the rules. The newest versions say exactly
  who did what, and LOG.md says that this was corrected, and when.

**GitHub itself adds**

- your profile, which is public already: "Aleksa", "New York", a member since 2021, and your other
  public repositories.
- the time of every push.
- **the 16 oldest commits, in the version that still carries your private email address.** They are
  in no branch any more, but GitHub keeps them. Settle this first (question 24).

**Not found** in any version of any file, in any message, or in the name of any file or branch: your
private email address, a password or key, a phone number, your home folder, or the name of your
drive.

**Never share this folder as a zip.** Its hidden folder `.git` still holds the old commits with your
private address. A push does not send them.

## Steps to publish

1. **Approve STOP 4.** Then the branch `release` is merged into `main` and gets a tag, like after
   the other stops. Strangers see `main` first, and the links in the paper point there. Do all later
   steps on `main`:

   ```bash
   git switch main
   ```

2. **Settle the old commits first,** because the answer can take days. Write to [GitHub
   Support](https://support.github.com). The text is ready in the file `for-github-support.txt` in
   this folder. Git ignores that file, so it is only on your Mac. If GitHub says no, never make this
   repository public. Rename it, make a new one with the old name, and push the same history there,
   as that file explains. All links in the paper stay right. But strangers then cannot see when the
   predictions arrived on GitHub, only the order of the commits. Do not take step 7 before GitHub
   has answered, and take it only with a repository in which the old commits cannot be opened. The
   file says how to check that.
3. **Read the whole paper yourself,** sentence by sentence. Your name is on it, so you answer for
   it.
4. **Write the introduction.** Put your text into `paper/introduction.typ` instead of the points.
   About 450 words fit. Begin the file with the line `// Written by the author.`, so that the tests
   know that the text is yours. Write numbers as words, or let the paper read them from the results:
   `#n("few")` prints 16, and `paper/numbers.json` has all names. Then build the paper and the
   folder `site/`:

   ```bash
   ./run python scripts/paper.py pdf && ./run python scripts/site.py
   ```

   Also take out what says that the introduction is missing: "Status" in README.md and "What happens
   next" in EXPLAIN.md. Then save it:

   ```bash
   git add -A && git commit -m "docs: add the introduction" && git push
   ```

5. **Ask a person who knows this field to read the paper.** So far only copies of Claude have
   reviewed it. Afterwards change the sentences that say so, in README.md, EXPLAIN.md, and Section 8
   of the paper (`paper/paper.typ`), and build and save again.
6. **Run the proof once more.** One line has to fail now, because the introduction is no longer only
   bullet points. (In a new repository, the line about when the guesses were pushed fails, too.)

   ```bash
   ./run python scripts/prove_stop_4.py
   ```

7. **Make the repository public.** On GitHub: Settings, then "Danger Zone", then "Change repository
   visibility". From then on everyone can read and copy everything in the list above.
8. **Put the page on a website.** Any website will do: copy the two files of `site/` into one folder
   there. With GitHub Pages, this line makes a branch that holds only these two files. It changes no
   commit:

   ```bash
   git subtree push --prefix site origin gh-pages
   ```

   Then on GitHub: Settings, "Pages", "Deploy from a branch", branch `gh-pages`, folder `/ (root)`,
   "Save". The address will be `https://akikawasaki21.github.io/overthink/`.
9. **Tell people where the page is.** Put its address into README.md instead of `site/index.html`,
   and into the "About" box on GitHub. A description for that box: "How much training is thinking
   worth in small poker games? Paper, demo page, code and all results." Commit and push.
10. **Look at it like a stranger.** Open the repository, the page and the paper in a private browser
    window, and click every link once.
11. **Later, if you want: arXiv or a workshop.** arXiv asks new authors for an
    [endorsement](https://info.arxiv.org/help/endorsement.html). It does not accept an AI as an
    author and [wants its use reported](https://info.arxiv.org/help/moderation/index.html). The
    paper does that on page 1 and in Section 8. A
    [license](https://info.arxiv.org/help/license/index.html) cannot be changed afterwards.

**Never rewrite the history, and never delete this repository.** The commit IDs and GitHub's list of
pushes show that the prediction and the guesses came before the runs. A new repository would not
have that list.
