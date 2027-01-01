"""Referee. A player sees only the filtered snapshot in arena.abi."""

from collections import Counter, deque
from random import Random

from .board import BASE, CAMP, HQ, KIND, MODES, RAIL, RAYS, ROAD, SAFE, N, team_of

ENGINEER, COMMANDER, BOMB, MINE, FLAG = 1, 9, 10, 11, 12
COUNTS = (5, 3, 3, 3, 2, 2, 2, 2, 1, 1, 2, 3, 1)
MOVE, WIN, LOSS, BOTH, STUCK, FAULT = range(1, 7)
QUIET_LIMIT = 180
DEFAULT_LIMIT = 1800


class Invalid(Exception):
    """A seat submitted an unusable response."""


def validate_setup(pieces):
    if len(pieces) != 30 or Counter(pieces) != dict(enumerate(COUNTS)):
        raise Invalid("棋子数量或种类错误")
    for i, k in enumerate(pieces):
        if (i in CAMP) != (k == 0):
            raise Invalid("行营必须留空")
        if k == FLAG and i not in HQ:
            raise Invalid("军旗必须放在大本营")
        if k == MINE and i < 20:
            raise Invalid("地雷必须放在后两排")
        if k == BOMB and i < 5:
            raise Invalid("炸弹不能放在第一排")


def fight(a, b):
    if BOMB in (a, b) or a == b:
        return BOTH
    if b == FLAG or (b == MINE and a == ENGINEER):
        return WIN
    return WIN if a > b else LOSS


def turn_order(teams, seed):
    # One seat from each team per group, each country once per cycle.
    rng = Random(seed)
    ids = list(range(max(teams) + 1))
    rng.shuffle(ids)
    lines = [[s for s, team in enumerate(teams) if team == t] for t in ids]
    for line in lines:
        rng.shuffle(line)
    return [s for group in zip(*lines) for s in group]


class Game:
    def __init__(self, mode="face", seed=42, limit=DEFAULT_LIMIT):
        if mode not in MODES or not 1 <= limit <= 10000 or not 0 <= seed < 2**31:
            raise ValueError("invalid game parameters")
        self.mode, self.seed, self.limit = mode, seed, limit
        self.teams = [team_of(s, mode) for s in range(18)]
        self.order = turn_order(self.teams, seed)
        self.alive = [1] * 18
        self.owner = [-1] * N
        self.rank = [0] * N
        self.shown = [0] * 18
        self.events = []
        self.quiet = 0
        self.last = [0] * 18

    def install(self, s, pieces):
        validate_setup(pieces)
        for i, k in enumerate(pieces):
            if k:
                self.owner[s * 30 + i] = s
                self.rank[s * 30 + i] = k

    def eliminate(self, s):
        self.alive[s] = 0
        for i, who in enumerate(self.owner):
            if who == s:
                self.owner[i], self.rank[i] = -1, 0

    def visible(self, s):
        return [
            k if t == -1 or self.teams[s] == self.teams[t] or (k == FLAG and self.shown[t]) else -1
            for t, k in zip(self.owner, self.rank)
        ]

    def walk(self, src):
        """Engineer rail BFS. Occupied points are leaves, never intermediates."""
        parent, todo = {src: -1}, deque([src])
        while todo:
            i = todo.popleft()
            for j in RAIL[i]:
                if j not in parent:
                    parent[j] = i
                    if self.owner[j] < 0:
                        todo.append(j)
        return parent

    def destinations(self, src):
        yield from ROAD[src]
        if self.rank[src] == ENGINEER:
            for i in self.walk(src):
                if i != src:
                    yield i
        else:
            for ray in RAYS[src]:
                for i in ray:
                    yield i
                    if self.owner[i] != -1:
                        break

    def legal(self, s):
        moves = []
        for src, who in enumerate(self.owner):
            if who != s or KIND[src] == BASE or self.rank[src] >= MINE:
                continue
            for dst in self.destinations(src):
                t = self.owner[dst]
                if t == -1 or (self.teams[t] != self.teams[s] and KIND[dst] != SAFE):
                    moves.append((src, dst))
        return sorted(moves)

    def path(self, src, dst):
        if dst in ROAD[src]:
            return [src, dst]
        if self.rank[src] != ENGINEER:
            ray = next(r for r in RAYS[src] if dst in r)
            return [src] + ray[: ray.index(dst) + 1]
        parent, path = self.walk(src), [dst]
        while path[-1] != src:
            path.append(parent[path[-1]])
        return path[::-1]

    def play(self, s, move, fuel):
        # The caller indexes the list returned by legal(), never raw coordinates.
        src, dst = move
        a, b, t = self.rank[src], self.rank[dst], self.owner[dst]
        result = fight(a, b) if b else MOVE
        path = self.path(src, dst)
        self.quiet = self.quiet + 1 if not b else 0
        self.owner[src], self.rank[src] = -1, 0
        if result in (MOVE, WIN):
            self.owner[dst], self.rank[dst] = s, a
        elif result == BOTH:
            self.owner[dst], self.rank[dst] = -1, 0
        reveal = 0
        if a == COMMANDER and result in (BOTH, LOSS):
            self.shown[s] = 1
            reveal |= 1 << s
        if b == COMMANDER and result in (BOTH, WIN):
            self.shown[t] = 1
            reveal |= 1 << t
        if b == FLAG:
            self.eliminate(t)
        self.events.append(
            {
                "s": s,
                "src": src,
                "dst": dst,
                "other": t,
                "result": result,
                "out": t if b == FLAG else -1,
                "reveal": reveal,
                "fuel": fuel,
                "path": path,
            }
        )

    def forfeit(self, s, reason="", fuel=0):
        self.eliminate(s)
        self.quiet = 0
        self.events.append(
            {
                "s": s,
                "src": -1,
                "dst": -1,
                "other": -1,
                "result": FAULT if reason else STUCK,
                "out": s,
                "reveal": 0,
                "fuel": fuel,
                "error": reason,
                "path": [],
            }
        )

    def finish(self):
        left = {self.teams[s] for s in range(18) if self.alive[s]}
        if len(left) <= 1:
            return (next(iter(left)), "victory") if left else (-1, "empty")
        if self.quiet >= QUIET_LIMIT:
            return -1, "quiet"
        if len(self.events) >= self.limit:
            return -1, "limit"
        return None
