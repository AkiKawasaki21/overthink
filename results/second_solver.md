# A second solver, written separately

Made by `scripts/second_solver.py`. Another instance of Claude, the AI model that wrote our solver, wrote [second_solver](../second_solver) in a separate conversation with the author. It shares no code with ours, and it uses other random starts. It is not a check by a human: the same model could make the same mistake twice. This page reads its saved runs with the measures of the plan. 95% intervals in brackets.

## Does it work here?

**Yes.** Compiled on this computer, it made some of its saved runs again. Those came from another kind of computer, which rounds a little differently. With up to 48 passes of training, every loss without thinking is the same to the last digit. Later the rounding errors slowly grow, as in [rounding.md](rounding.md). With thinking most losses are the same, but a single one can differ. Its README says why: after a long plan many answers are almost equally good, and rounding decides between them.

| Command | Deck | Starts | Largest difference without thinking, up to 48 passes | With any training | With thinking: middle difference | Largest |
|---|---|---|---|---|---|---|
| `once` | Leduc, 15 ranks | 2 | none | 0.71% | under 0.001% | 4.4% |
| `moves` | Leduc, 20 ranks | 1 | none | none | under 0.001% | 0.0027% |
| `repair` | Leduc, 6 ranks | 3 | none | none | under 0.001% | 11% |
| `starts` | Leduc, 6 ranks | 3 | none | 1.1% |  |  |

## The eight numbers for 20 ranks

**5 of the 8 agree.** The intervals overlap, and with its value the prediction would still count as right. The sixth number that it measured is the shaky one: thinking once stops helping after 102 (88.9 to 117) passes. There the intervals overlap too, but question 6 would get a no, see [more_starts.md](more_starts.md).

| Number | Thinking | Ours, 20 starts | Second solver | Its starts | Agrees? |
|---|---|---|---|---|---|
| Passes after which simple thinking stops helping | once | 117 (88.0 to 155) | 102 (88.9 to 117) | 105 | **no** |
| Worth of simple thinking for a weak bot | once | 1.48 (1.42 to 1.54) | 1.48 (1.45 to 1.50) | 105 | yes |
| Break-even hands for a weak bot, simple thinking | once | 23.6 (21.4 to 26.0) | not measured |  |  |
| Worth of resolving for a weak bot | once | 1.16 (1.14 to 1.17) | 1.16 (1.14 to 1.18) | 16 | yes |
| Passes after which simple thinking stops helping | every move | 5.07 (4.85 to 5.29) | 5.10 (4.83 to 5.38) | 16 | yes |
| Worth of simple thinking for a weak bot | every move | 0.893 (0.865 to 0.921) | 0.897 (0.862 to 0.934) | 16 | yes |
| Break-even hands for a weak bot, simple thinking | every move | 30.0 (26.0 to 34.7) | not measured |  |  |
| Worth of resolving for a weak bot | every move | 1.19 (1.17 to 1.21) | 1.18 (1.16 to 1.20) | 16 | yes |

## The repair at the last fold or call

**It agrees in all 5 decks.** A weak bot thinks the simple way before every move, with 1,024 steps. Its loss, divided by its loss without thinking, as in [last_call.md](last_call.md):

| Deck | Thinks everywhere, ours | Second solver | Its last fold or call is the trained one, ours | Second solver | Its starts |
|---|---|---|---|---|---|
| Leduc, 6 ranks | 1.24 (1.16 to 1.32) | 1.17 (1.10 to 1.24) | 0.666 (0.627 to 0.707) | 0.664 (0.640 to 0.689) | 20 |
| Leduc, 10 ranks | 1.07 (1.01 to 1.13) | 1.07 (1.03 to 1.12) | 0.627 (0.594 to 0.662) | 0.640 (0.617 to 0.664) | 20 |
| Leduc, 14 ranks | 1.13 (1.07 to 1.19) | 1.16 (1.12 to 1.19) | 0.647 (0.624 to 0.669) | 0.647 (0.611 to 0.684) | 16 |
| Leduc, 15 ranks | 1.15 (1.09 to 1.21) | 1.13 (1.07 to 1.19) | 0.685 (0.657 to 0.714) | 0.674 (0.638 to 0.712) | 12 |
| Leduc, 18 ranks | 1.20 (1.15 to 1.25) | 1.14 (1.08 to 1.20) | 0.686 (0.660 to 0.714) | 0.671 (0.637 to 0.707) | 12 |

From the usual start there is no luck, so the two solvers can be compared directly. They train the same bots, to the last digit, and the ratios of the table differ by at most 0.0049%.

## The curve that fails

**It fails there too.** Passes of training after which simple thinking once stops helping:

| Deck | The curve says | Ours, 200 new starts | Second solver |
|---|---|---|---|
| Leduc, 15 ranks | 115 | 54.3 (52.7 to 55.9) | 52.4 (48.5 to 56.7) |
| Leduc, 18 ranks | 121 | 76.2 (73.0 to 79.5) | 78.9 (70.6 to 88.3) |

## The usual start

**It is worse there too**, and about as much of the gain is gone if all hands of a spot share one random first mix. As in [in_step.md](in_step.md):

| Deck | Loss, usual start ÷ random starts, ours | Second solver | Share that is gone with a shared mix, ours | Second solver |
|---|---|---|---|---|
| Leduc, 6 ranks | 1.57 (1.47 to 1.68) | 1.68 (1.59 to 1.78) | 40% (24% to 56%) | 49% (34% to 64%) |
| Leduc, 10 ranks | 1.59 (1.49 to 1.70) | 1.57 (1.45 to 1.71) | 71% (60% to 83%) | 67% (53% to 81%) |
| Leduc, 14 ranks | 1.85 (1.75 to 1.96) | 1.79 (1.67 to 1.91) | 64% (51% to 76%) | 64% (53% to 75%) |
