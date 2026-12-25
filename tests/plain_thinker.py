"""Thinking in round two, written a second time with plain loops.

It shares nothing with the package. It plays one situation at a time (one round-one ending
and one public card), spells the betting as text such as "crr", and deals real cards.
"""

from itertools import permutations

# Betting so far -> what can be done next: f(old), c(heck or call), r(aise).
CHOICES = {"": "cr", "c": "cr", "r": "fcr", "cr": "fcr", "rr": "fc", "crr": "fc"}
ROUND_ONE_ENDINGS = ("cc", "rc", "crc", "rrc", "crrc")
ANTE, RAISE_ONE, RAISE_TWO = 1, 2, 4


def paid(betting, each, raise_size):
    """What each player has put in after this betting, starting from `each`."""
    chips = [each, each]
    for turn, action in enumerate(betting):
        me = turn % 2
        if action == "r":
            chips[me] = chips[1 - me] + raise_size
        elif action == "c":
            chips[me] = chips[1 - me]
    return chips


def chances(ranks):
    """How often each (public, first, second) triple of ranks is dealt."""
    deck = [rank for rank in range(ranks) for _suit in range(2)]
    deals = list(permutations(range(len(deck)), 3))
    table = {}
    for cards in deals:
        key = tuple(deck[card] for card in cards)
        table[key] = table.get(key, 0) + 1 / len(deals)
    return table


def even(weights):
    total = sum(weights)
    return [w / total if total > 0 else 1 / len(weights) for w in weights]


class Situation:
    """CFR+ on the betting that follows `start`, for one public card and one stake.

    With `promised`, the player `guest` may leave at the start and take what each hand was
    promised. Their range is then decided by who stays.
    """

    def __init__(self, ranks, public, each, start, ranges, table, guest=None, promised=None):
        self.hands, self.public, self.each, self.start = range(ranks), public, each, start
        self.ranges, self.table = [list(r) for r in ranges], table
        self.guest, self.promised = guest, promised
        self.leave_or_stay = [[0.0, 0.0] for _ in self.hands]
        after = [b for b in CHOICES if b.startswith(start)]
        self.regret = {(b, h): [0.0] * len(CHOICES[b]) for b in after for h in self.hands}
        self.total = {(b, h): [0.0] * len(CHOICES[b]) for b in after for h in self.hands}

    def payoff(self, betting, me, mine, theirs):
        chips = paid(betting, self.each, RAISE_TWO)
        if betting.endswith("f"):
            loser = (len(betting) - 1) % 2
            return -chips[me] if loser == me else chips[loser]
        strength = [100 if hand == self.public else hand for hand in (mine, theirs)]
        return chips[me] * ((strength[0] > strength[1]) - (strength[0] < strength[1]))

    def value(self, betting, me, mine, my_reach, their_reach, weight):
        """Value for one hand of `me`, improving that player's choices on the way."""
        if betting not in CHOICES:
            return sum(
                self.table.get(self.deal(me, mine, theirs), 0.0)
                * reach
                * self.payoff(betting, me, mine, theirs)
                for theirs, reach in enumerate(their_reach)
            )
        actions = CHOICES[betting]
        if len(betting) % 2 != me:
            plans = [self.plan[betting, hand] for hand in self.hands]
            return sum(
                self.value(
                    betting + action,
                    me,
                    mine,
                    my_reach,
                    [reach * plans[hand][i] for hand, reach in enumerate(their_reach)],
                    weight,
                )
                for i, action in enumerate(actions)
            )
        plan = self.plan[betting, mine]
        values = [
            self.value(betting + action, me, mine, my_reach * plan[i], their_reach, weight)
            for i, action in enumerate(actions)
        ]
        average = sum(p * v for p, v in zip(plan, values, strict=True))
        for i, v in enumerate(values):
            self.regret[betting, mine][i] = max(self.regret[betting, mine][i] + v - average, 0.0)
            self.total[betting, mine][i] += weight * my_reach * plan[i]
        return average

    def deal(self, me, mine, theirs):
        return (self.public, mine, theirs) if me == 0 else (self.public, theirs, mine)

    def solve(self, steps):
        for step in range(1, steps + 1):
            for me in (0, 1):
                self.plan = {key: even(regret) for key, regret in self.regret.items()}
                doors = [even(regret) for regret in self.leave_or_stay]
                if self.guest is not None:
                    self.ranges[self.guest] = [stay for _leave, stay in doors]
                for hand in self.hands:
                    playing = self.value(
                        self.start, me, hand, self.ranges[me][hand], self.ranges[1 - me], step
                    )
                    if me == self.guest:
                        self.update_door(hand, doors[hand], playing)
        return {key: even(total) for key, total in self.total.items()}

    def update_door(self, hand, door, playing):
        options = (self.promised[hand], playing)
        average = door[0] * options[0] + door[1] * options[1]
        old = self.leave_or_stay[hand]
        self.leave_or_stay[hand] = [
            max(regret + option - average, 0.0) for regret, option in zip(old, options, strict=True)
        ]

    def best(self, betting, me, mine, their_reach, plan):
        """The most one hand of `me` can win against `plan`, played from here on."""
        if betting not in CHOICES:
            return sum(
                self.table.get(self.deal(me, mine, theirs), 0.0)
                * reach
                * self.payoff(betting, me, mine, theirs)
                for theirs, reach in enumerate(their_reach)
            )
        options = []
        for i, action in enumerate(CHOICES[betting]):
            reach = their_reach
            if len(betting) % 2 != me:
                reach = [r * plan[betting, hand][i] for hand, r in enumerate(their_reach)]
            options.append(self.best(betting + action, me, mine, reach, plan))
        return max(options) if len(betting) % 2 == me else sum(options)


def follow(ranges, plan, start, end):
    """Both players' ranges after the betting goes from `start` to `end`."""
    new = [list(ranges[0]), list(ranges[1])]
    for turn in range(len(start), len(end)):
        action = CHOICES[end[:turn]].index(end[turn])
        me = turn % 2
        new[me] = [reach * plan[end[:turn], h][action] for h, reach in enumerate(new[me])]
    return new


def as_plan(nodes, ranks, *place):
    """One betting round of a package strategy as {(betting, hand): probabilities}."""
    return {
        (betting, hand): [float(node[(action, *place, hand)]) for action in range(len(node))]
        for betting, node in zip(CHOICES, nodes, strict=True)
        for hand in range(ranks)
    }


def think(bot, ranks, steps, when):
    """The bot's round-two play: {(ending, public, betting, hand): probabilities}.

    `when` is "once", "carried" or "trained", as in the package.
    """
    table, played = chances(ranks), {}
    everyone = [[1.0] * ranks, [1.0] * ranks]
    for number, ending in enumerate(ROUND_ONE_ENDINGS):
        first = follow(everyone, as_plan(bot.round1, ranks), "", ending)
        each = paid(ending, ANTE, RAISE_ONE)[0]
        for public in range(ranks):
            trained = as_plan(bot.round2, ranks, number, public)
            ranges = {"": first}
            plans = {"": Situation(ranks, public, each, "", first, table).solve(steps)}
            for betting in list(CHOICES)[1:]:
                source, start = trained, ""
                if when == "carried" and len(betting) > 1:  # this player has had a turn
                    start = betting[:-2]
                    source = plans[start]
                ranges[betting] = follow(ranges[start], source, start, betting)
                plans[betting] = Situation(
                    ranks, public, each, betting, ranges[betting], table
                ).solve(steps)
            for betting in CHOICES:
                plan = plans["" if when == "once" else betting]
                for hand in range(ranks):
                    played[number, public, betting, hand] = plan[betting, hand]
    return played


def think_safely(bot, ranks, steps, when):
    """The same for the resolving gadget. `when` is "once" or "carried"."""
    table, played = chances(ranks), {}
    everyone = [[1.0] * ranks, [1.0] * ranks]
    for number, ending in enumerate(ROUND_ONE_ENDINGS):
        first = follow(everyone, as_plan(bot.round1, ranks), "", ending)
        each = paid(ending, ANTE, RAISE_ONE)[0]
        for public in range(ranks):
            trained = as_plan(bot.round2, ranks, number, public)
            for seat in (0, 1):
                place = (ranks, public, each)
                plans = plan_seat(place, seat, first, trained, table, steps, when)
                for betting in CHOICES:
                    if len(betting) % 2 != seat:
                        continue
                    for hand in range(ranks):
                        played[number, public, betting, hand] = plans[betting][betting, hand]
    return played


def plan_seat(place, seat, first, trained, table, steps, when):
    """One seat's plan at each of its decisions, keeping the promises of its last plan."""

    def safe_plan(start, ranges, last_plan):
        guest = 1 - seat
        look = Situation(*place, start, ranges, table)
        promised = [look.best(start, guest, h, ranges[seat], last_plan) for h in look.hands]
        return Situation(*place, start, ranges, table, guest, promised).solve(steps)

    if when == "once":
        return dict.fromkeys(CHOICES, safe_plan("", first, trained))
    ranges, plans = {}, {}
    for betting in CHOICES:
        if len(betting) % 2 != seat:
            continue  # the other player's turn, so this one waits
        before, reached, last_plan = "", first, trained
        if len(betting) > 1:  # this player has had a turn
            before = betting[:-2]
            reached, last_plan = ranges[before], plans[before]
        ranges[betting] = follow(reached, last_plan, before, betting)
        plans[betting] = safe_plan(betting, ranges[betting], last_plan)
    return plans
