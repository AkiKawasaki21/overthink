"""A slow, separate scorer that deals real cards one by one.

It shares no payoff, betting or suit-merging code with the package. It exists only to
catch mistakes in the fast scorer, above all for decks OpenSpiel does not offer.
"""

RAISE = {1: 2, 2: 4}
MAX_RAISES = 2
PAIR = 100
# How the package numbers decisions and round endings, keyed by the betting so far.
# k = check, r = raise, c = call, f = fold.
NODE = {"": 0, "k": 1, "r": 2, "kr": 3, "rr": 4, "krr": 5}
OUTCOME = {"kk": 0, "rc": 1, "krc": 2, "rrc": 3, "krrc": 4}


def _strength(card, public):
    return PAIR if card // 2 == public // 2 else card // 2


class CardLevelScorer:
    """Best response against `strategy`, by plain recursion over real cards."""

    def __init__(self, ranks, strategy, seat):
        self.cards = range(2 * ranks)
        self.strategy = strategy
        self.seat = seat

    def value(self):
        """What a perfect opponent in `seat` wins per hand."""
        total = 0.0
        size = len(self.cards)
        for mine in self.cards:
            likely = {c: 1 / (size * (size - 1)) for c in self.cards if c != mine}
            total += self.play("", (1, 1), mine, None, None, likely)
        return total

    def play(self, betting, paid, mine, public, first_round, likely):
        """Value when `betting` has happened. `likely` weighs the other hand's cards."""
        player = len(betting) % 2
        facing = paid[player] < paid[1 - player]
        actions = "fc" if facing else "k"
        if betting.count("r") < MAX_RAISES:
            actions += "r"
        results = []
        for position, action in enumerate(actions):
            weights = likely
            if player != self.seat:
                chance = self.probabilities(betting, first_round, public, position)
                weights = {card: w * chance(card) for card, w in likely.items()}
            results.append(
                self.after(betting + action, player, paid, mine, public, first_round, weights)
            )
        return max(results) if player == self.seat else sum(results)

    def probabilities(self, betting, first_round, public, position):
        node = NODE[betting]
        if public is None:
            return lambda card: self.strategy.round1[node][position, card // 2]
        table = self.strategy.round2[node]
        return lambda card: table[position, OUTCOME[first_round], public // 2, card // 2]

    def after(self, betting, player, paid, mine, public, first_round, likely):
        action = betting[-1]
        if action == "f":
            won = -paid[player] if player == self.seat else paid[player]
            return won * sum(likely.values())
        if action == "r":
            bet = RAISE[1 if public is None else 2]
            level = paid[1 - player] + bet
            paid = (level, paid[1]) if player == 0 else (paid[0], level)
        if action == "c":
            paid = (max(paid), max(paid))
        if betting in OUTCOME:
            if public is None:
                return self.deal_public(betting, paid, mine, likely)
            return self.showdown(paid[0], mine, public, likely)
        return self.play(betting, paid, mine, public, first_round, likely)

    def deal_public(self, betting, paid, mine, likely):
        total = 0.0
        for public in self.cards:
            if public == mine:
                continue
            left = {c: w / (len(self.cards) - 2) for c, w in likely.items() if c != public}
            total += self.play("", paid, mine, public, betting, left)
        return total

    def showdown(self, stake, mine, public, likely):
        strength = _strength(mine, public)
        total = 0.0
        for card, weight in likely.items():
            other = _strength(card, public)
            total += weight * stake * ((strength > other) - (strength < other))
        return total


def card_level_loss(ranks, strategy):
    """Loss per hand to a perfect opponent, averaged over both seats."""
    return sum(CardLevelScorer(ranks, strategy, seat).value() for seat in (0, 1)) / 2
