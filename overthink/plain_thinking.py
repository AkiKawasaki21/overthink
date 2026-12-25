"""CFR+ and every kind of thinking for the plain solver (see plain_games.py)."""

import itertools
import math
from collections.abc import Callable, Iterable, Mapping

from overthink.plain_games import (
    Bot,
    Spot,
    Start,
    best_values,
    even,
    find_starts,
)

LEAVE_OR_STAY = 2  # positions a safe plan adds for every pair of hands
WALKS_PER_STEP = 2
PRIOR_SHARE = PRIOR_FLOOR = 1e-3  # as in arXiv 2601.17131
ROUNDING = 1e-12  # a smaller share of a value is rounding, not a difference


class Entrance:
    """Who is at the start of a plan. The guest of a safe plan may decide that."""

    def __init__(
        self,
        starts: list[Start],
        kind: str = "simple",
        guest: int = -1,
        promised: Mapping | None = None,
        nudge: float = 0.0,
    ) -> None:
        self.starts, self.kind, self.guest = starts, kind, guest
        self.weight = {hand: 0.0 for hand in promised or {}}  # how often cards and bot make it
        self.guess: dict = {}  # how likely the guest was to play to here
        for spot, chance, *reach in starts if promised else []:
            self.weight[spot.hand[guest]] += chance * reach[1 - guest]
            self.guess[spot.hand[guest]] = reach[guest]
        # a nudge breaks exact ties, see solver/think.hpp
        self.promised = {h: v + nudge * self.weight[h] for h, v in (promised or {}).items()}
        self.leave = dict.fromkeys(self.promised, 0.0)
        self.stay = {h: nudge * self.guess[h] for h in self.promised}

    def reach(self, hand) -> float:
        """How much this hand of the guest plays on."""
        if self.kind == "max_margin":
            return self._pick().get(hand, 0.0) / self.weight[hand] if self.weight[hand] else 0.0
        stay = even([self.leave[hand], self.stay[hand]])[1]
        if self.kind != "resolving_with_prior":
            return stay
        top = max((g for h, g in self.guess.items() if self.weight[h] > 0), default=0.0)
        prior = max(PRIOR_FLOOR, self.guess[hand] / top if top > 0 else 0.0)
        return (1 - PRIOR_SHARE) * stay + PRIOR_SHARE * prior

    def _pick(self) -> dict:
        """Max-margin: how likely the guest is to pick each hand that can really be here."""
        possible = [hand for hand in self.stay if self.weight[hand] > 0]
        return dict(zip(possible, even(self.stay[h] for h in possible), strict=True))

    def learn(self, wins: Mapping) -> None:
        """The guest saw what each hand wins by playing on.

        That can be exactly what it was promised, for example when the last plan was even play and
        the new one begins with it. Such a tie must not be decided by rounding.
        """
        wins = {
            h: self.promised[h] if math.isclose(win, self.promised[h], rel_tol=ROUNDING) else win
            for h, win in wins.items()
        }
        if self.kind == "max_margin":
            chances = self._pick()
            gains = {h: (wins[h] - self.promised[h]) / self.weight[h] for h in chances}
            average = sum(chances[h] * gains[h] for h in chances)
            for h in chances:
                self.stay[h] = max(self.stay[h] + gains[h] - average, 0.0)
            return
        for h, win in wins.items():
            leave, stay = even([self.leave[h], self.stay[h]])
            average = leave * self.promised[h] + stay * win
            self.leave[h] = max(self.leave[h] + self.promised[h] - average, 0.0)
            self.stay[h] = max(self.stay[h] + win - average, 0.0)


class Solver:
    """CFR+ with alternating updates and linear averaging, from an entrance on."""

    def __init__(self, entrance: Entrance, regrets: Bot | None = None) -> None:
        self.entrance = entrance
        self.regrets = {key: list(row) for key, row in (regrets or {}).items()}
        self.totals: dict[str, list[float]] = {}

    def solve(self, steps: int) -> dict[str, list[float]]:
        """The average strategy after this many steps."""
        for step in range(1, steps + 1):
            for player in (0, 1):
                self._improve(player, step)
        return {key: even(row) for key, row in self.totals.items()}

    def _improve(self, player: int, step: int) -> None:
        self.plan = {key: even(row) for key, row in self.regrets.items()}
        self.gained: dict[str, list[float]] = {}
        self.played: dict[str, list[float]] = {}
        entrance, wins = self.entrance, dict.fromkeys(self.entrance.promised, 0.0)
        doors = {hand: entrance.reach(hand) for hand in entrance.promised}
        for spot, chance, *reach in entrance.starts:
            if entrance.guest >= 0:
                reach[entrance.guest] = doors[spot.hand[entrance.guest]]
            value = self._walk(spot, player, chance, reach)
            if player == entrance.guest:
                wins[spot.hand[player]] += chance * reach[1 - player] * value
        for key, row in self.gained.items():
            old = self.regrets.get(key, [0.0] * len(row))
            self.regrets[key] = [max(a + b, 0.0) for a, b in zip(old, row, strict=True)]
        for key, row in self.played.items():
            old = self.totals.get(key, [0.0] * len(row))
            self.totals[key] = [a + step * b for a, b in zip(old, row, strict=True)]
        if player == entrance.guest:
            entrance.learn(wins)

    def _walk(self, spot: Spot, player: int, chance: float, reach: list[float]) -> float:
        """What `player` wins from here, given that this history happened."""
        if spot.terminal:
            return spot.payoff if player == 0 else -spot.payoff
        if spot.chance:
            pairs = zip(spot.weights, spot.children, strict=True)
            return sum(w * self._walk(c, player, chance * w, reach) for w, c in pairs)
        plan = self.plan.get(spot.key) or even([0.0] * len(spot.children))
        values = []
        for share, child in zip(plan, spot.children, strict=True):
            after = list(reach)
            after[spot.player] *= share
            values.append(self._walk(child, player, chance, after))
        average = sum(p * v for p, v in zip(plan, values, strict=True))
        if spot.player == player:
            others = chance * reach[1 - player]
            row = self.gained.setdefault(spot.key, [0.0] * len(plan))
            for i, value in enumerate(values):
                row[i] += others * (value - average)
            # every history that looks the same has the same own reach, so it counts once
            self.played[spot.key] = [reach[player] * share for share in plan]
        return average


def train(root: Spot, passes: int, regrets: Bot | None = None) -> dict[str, list[float]]:
    """Full passes from the start of the game."""
    return Solver(Entrance([(root, 1.0, 1.0, 1.0)]), regrets).solve(passes)


class Thinking:
    """What one kind of thinking makes of a trained bot, and what it costs per hand."""

    def __init__(
        self,
        root: Spot,
        bot: Bot,
        kind: str,
        every_move: bool,
        steps: int,
        opening: Callable[[Spot], bool],
        nudge: float = 0.0,
    ) -> None:
        self.root, self.kind, self.steps, self.nudge = root, kind, steps, nudge
        self.every_move = every_move
        # breaks exact ties, see solver/think.hpp. Not for Leduc, where suits would split it.
        self.head_start = {k: [nudge * p for p in row] for k, row in bot.items()} if nudge else {}
        self.played = dict(bot)
        self.plans: list[list[Start]] = []  # where each plan begins
        whole: list[Start] = [(root, 1.0, 1.0, 1.0)]
        for seat in (0, 1):
            wanted = self._first_turns(seat, opening) if every_move else opening
            for starts in find_starts(whole, bot, wanted).values():
                self._think(starts, seat, bot)

    def _first_turns(self, seat: int, opening: Callable[[Spot], bool]) -> Callable[[Spot], bool]:
        """Where this seat makes its first plan: its own first choice after the opening."""
        found: set[int] = set()

        def mark(spot: Spot, over: bool) -> None:
            over = over or opening(spot)
            if over and plans_here(spot, seat):
                found.add(id(spot))
                return
            for child in spot.children:
                mark(child, over)

        mark(self.root, False)
        return lambda spot: id(spot) in found

    def _think(self, starts: list[Start], seat: int, last_plan: Bot) -> None:
        guest = 1 - seat
        entrance = Entrance(starts)
        if self.kind != "simple":
            promised = best_values(starts, guest, last_plan)
            entrance = Entrance(starts, self.kind, guest, promised, self.nudge)
        plan = {**last_plan, **Solver(entrance, self.head_start).solve(self.steps)}
        self.plans.append(starts)
        self._follow(starts, seat, plan)
        if not self.every_move:
            return
        now = {spot.seen for spot, *_ in starts}

        def next_turn(spot: Spot) -> bool:
            return plans_here(spot, seat) and spot.seen not in now

        for later in find_starts(starts, plan, next_turn).values():
            self._think(later, seat, plan)

    def _follow(self, starts: list[Start], seat: int, plan: Bot) -> None:
        """Play by the plan: only at this seat's first choice, or to the end of the hand."""

        def go(spot: Spot) -> None:
            if spot.player == seat and spot.is_choice:
                self.played[spot.key] = plan[spot.key]
                if self.every_move:
                    return
            for child in spot.children:
                go(child)

        for spot, *_ in starts:
            go(spot)

    def positions_per_hand(self) -> float:
        """Average positions visited per hand by the bot as it really plays, over both seats."""
        chances: dict[int, float] = {}

        def go(spot: Spot, chance: float) -> None:
            chances[id(spot)] = chance
            shares = spot.weights if spot.chance else self.played.get(spot.key, [])
            for share, child in zip(shares, spot.children, strict=True):
                go(child, chance * share)

        go(self.root, 1.0)
        total = 0.0
        for starts in self.plans:
            below = count_positions(starts)
            cost = WALKS_PER_STEP * self.steps * below
            if self.kind != "simple":
                door = LEAVE_OR_STAY * len(starts)
                cost = WALKS_PER_STEP * self.steps * (below + door) + below
            total += sum(chances[id(spot)] for spot, *_ in starts) * cost / 2
        return total


def plans_here(spot: Spot, seat: int) -> bool:
    """Whether this seat plans here. When both choose at once, both plan from the first one."""
    return spot.is_choice and (spot.player == seat or spot.both_choose)


def count_positions(starts: Iterable[Start]) -> int:
    """Positions in the part of the game a plan covers. Two choices at once are one position."""

    def count(spot: Spot, hidden: bool) -> int:
        both = spot.both_choose
        return (0 if hidden else 1) + sum(count(child, both) for child in spot.children)

    return sum(count(spot, False) for spot, *_ in starts)


def payoff_chances(root: Spot, bot: Bot, opening: Callable[[Spot], bool]) -> dict:
    """What each move after the opening can lead to: key -> move -> payoff -> chance, for the
    player who moves, if both play `bot` from there on."""
    found: dict[str, list[dict[float, float]]] = {}

    def go(spot: Spot, chance: float, reach: tuple[float, ...], over: bool) -> dict[float, float]:
        over = over or opening(spot)
        if spot.terminal:
            return {spot.payoff: 1.0}
        shares = spot.weights if spot.chance else bot[spot.key]
        after: dict[float, float] = {}
        ends = []
        for share, child in zip(shares, spot.children, strict=True):
            then = list(reach)
            if spot.player >= 0:
                then[spot.player] *= share
            ends.append(go(child, chance * (share if spot.chance else 1), tuple(then), over))
            for payoff, part in ends[-1].items():
                after[payoff] = after.get(payoff, 0.0) + share * part
        if over and spot.is_choice:
            others = chance * reach[1 - spot.player]
            rows = found.setdefault(spot.key, [{} for _ in shares])
            for row, end in zip(rows, ends, strict=True):
                for payoff, part in end.items():
                    mine = payoff if spot.player == 0 else -payoff
                    row[mine] = row.get(mine, 0.0) + others * part
        return after

    go(root, 1.0, (1.0, 1.0), False)
    return {
        key: [{payoff: w / sum(row.values()) for payoff, w in row.items()} for row in rows]
        for key, rows in found.items()
        if all(sum(row.values()) > 0 for row in rows)
    }


def averages(one: Mapping[float, float], draws: int) -> dict[float, float]:
    """What the average of some independent draws can be, with its chances."""
    total = {0.0: 1.0}
    for _ in range(draws):
        more: dict[float, float] = {}
        for so_far, chance in total.items():
            for payoff, part in one.items():
                more[so_far + payoff] = more.get(so_far + payoff, 0.0) + chance * part
        total = more
    return {value / draws: chance for value, chance in total.items()}


def one_step(
    root: Spot,
    bot: Bot,
    step_size: float,
    pull_to_even: float,
    largest_payoff: float,
    opening: Callable[[Spot], bool],
    playouts: int | None = None,
) -> dict[str, list[float]]:
    """The one-step update against the trained bot. Without `playouts` it uses exact values. With
    them it goes through every way they can turn out, and averages what the bot then plays."""

    def update(play: list[float], values: Iterable[float]) -> list[float]:
        logs = [
            (math.log(chance) + step_size * value / largest_payoff) / (1 + step_size * pull_to_even)
            if chance > 0
            else -math.inf
            for chance, value in zip(play, values, strict=True)
        ]
        return even(math.exp(x - max(logs)) for x in logs)

    played = dict(bot)
    for key, moves in payoff_chances(root, bot, opening).items():
        if playouts is None:
            played[key] = update(bot[key], [sum(v * c for v, c in row.items()) for row in moves])
            continue
        shown = [averages(row, playouts).items() for row in moves]
        average = [0.0] * len(moves)
        for way in itertools.product(*shown):
            chance = math.prod(part for _, part in way)
            for i, new in enumerate(update(bot[key], [value for value, _ in way])):
                average[i] += chance * new
        played[key] = average
    return played
