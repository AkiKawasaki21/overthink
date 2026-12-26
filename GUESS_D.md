# One more guess for the five new decks

Made by `scripts/last_call.py`, and pushed before anyone trained or thought on Leduc with 14, 15, 17, 18 and 19 ranks. After that neither this file nor its rule (`overthink/last_call.py`) may change. The author asked for the three guesses in [GUESSES.md](GUESSES.md). This one is an extra from the coding agent. It is counted on its own, and none of the nine answers depends on it.

**What I saw.** The bot thinks before every move, with the simple kind. With 1,024 steps, thinking makes a weak bot worse in 9 of 9 decks. If the bot keeps its trained answer at its last fold or call, thinking makes it better in 9 of 9, and in 9 with the whole 95% interval. Every number is in [results/last_call.md](results/last_call.md).

**Why that could be.** After many steps the opponent in the bot's head plays almost perfectly. It raises again just often enough that folding and calling are equally good. So the new plan may as well always fold, and it often does. A perfect opponent then raises with everything. After a few steps the opponent in the bot's head still makes mistakes, and calling looks better.

## (d) The harm sits in the last fold or call

**Right**, for one deck: a weak bot thinks for 1,024 steps before every move, but keeps its trained answer at its last fold or call, after it raised and was raised again. Then it loses less than without thinking (middle value of 20 random starts). That makes 5 decks.

The guess holds if it is right in at least 90% of the decks, so in all of them. I also report how often the whole 95% interval agrees.
