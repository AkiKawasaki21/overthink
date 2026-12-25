# Decisions

Each real choice, my pick, and a space for your answer. I carry on with my pick until you
write something. Numbers 1 to 4 matter most.

## 1. The unit for training and thinking

- **Options:** positions visited; passes and steps; arithmetic operations; seconds.
- **My pick:** positions visited. It means the same thing for training and thinking and
  does not depend on the computer. For neural networks I also report arithmetic.
- **Your answer:**

## 2. Comparing a one-time cost with a cost paid every hand

- **Options:** only say "worth X times the training"; break-even hands; total cost for a
  fixed number of hands; let the bot remember its thinking and pay once.
- **My pick:** break-even hands, always next to "worth X times the training". I also always
  report the case where the bot remembers everything, because it is the strongest argument
  against us in tiny games.
- **Your answer:**

## 3. What we can claim as new

- **The issue:** three parts of the quick test are already published (see RELATED.md). The
  backfire itself is one of them.
- **Options:** (a) sell the paper as "thinking can backfire"; (b) sell it as the first
  exchange rate between training and thinking in hidden-information games, with a rule
  tested on a bigger game; (c) drop the backfire part.
- **My pick:** (b). The backfire stays in, credited to earlier work, and our new part is
  where it starts and how that moves.
- **Your answer:**

## 4. Which games stay locked until the end

- **Options:** only Leduc with 20 ranks; the biggest size of all three games.
- **My pick:** all three (20 ranks, 6 sides, 5 cards). Leduc with 20 ranks is the main test,
  because it is the only game with enough smaller sizes to fit a rule.
- **Your answer:**

## 5. Which thinking budget the main results use

- **Options:** the best budget for each bot, picked afterwards (as in the quick test); a
  fixed 1,024 steps.
- **My pick:** a fixed 1,024. Nobody at the table can look up which budget would have been
  best. The hindsight version is still reported, as an upper limit.
- **Your answer:**

## 6. A fifth kind of thinking

- **The issue:** 2601.17131, on your reading list, says a small change to the resolving
  gadget keeps it safe and makes it nearly as strong as simple thinking.
- **Options:** keep to your four kinds; add this one.
- **My pick:** add it, reported but not part of any pass mark. Reviewers will ask, and it
  costs little.
- **Your answer:**

## 7. When the bot thinks in Liar's Dice and Goofspiel

- **Options:** once, at a fixed point; before each of its decisions.
- **My pick:** before each decision, once something public has happened, which matches your
  question. Leduc keeps the quick test's way: once, when round two starts.
- **Your answer:**

## 8. C++ or Rust for the fast solver

- **My pick:** C++. The compiler is already on your Mac. Rust would need installing.
- **Your answer:**

## 9. Which Goofspiel

- **Options:** prizes in a fixed or shuffled order; scored by points or by who wins.
- **My pick:** hidden bids, prizes from high to low, scored by who wins. The two closest
  papers use hidden bids and falling prizes, and OpenSpiel has this version.
- **Your answer:**

## 10. Your email address in the commits

- **The issue:** commits use your normal git name and Gmail address. The repo is private
  now. If you ever make it public, that address will be visible in its history.
- **Options:** leave it; use GitHub's private address from now on.
- **My pick:** leave it, since it is your own setting. Best decided before going public.
- **Your answer:**

## 11. Branches

- **My pick:** each stage gets its own branch, and `main` only gets work you have approved.
  Stage 1 is on `stage-1`.
- **Your answer:**
