import struct
import unittest
from collections import deque
from itertools import pairwise, product

from arena.abi import EVENT, EVENT_OFFSET, HEADER, INPUT_SIZE, MAP, MOVE_OFFSET, observe
from arena.board import EDGES, KIND, MODES, RAIL, ROAD, TEAMS, XYZ, N, team_of
from arena.game import (
    BOMB,
    BOTH,
    COMMANDER,
    ENGINEER,
    FLAG,
    LOSS,
    MINE,
    QUIET_LIMIT,
    WIN,
    Game,
    Invalid,
    fight,
    validate_setup,
)

START = [
    5,
    1,
    8,
    1,
    7,
    3,
    0,
    9,
    0,
    6,
    1,
    4,
    0,
    4,
    3,
    2,
    0,
    10,
    0,
    5,
    7,
    11,
    6,
    10,
    2,
    11,
    12,
    11,
    2,
    3,
]


class Geometry(unittest.TestCase):
    def test_network(self):
        self.assertEqual((N, len(set(XYZ))), (567, 567))
        self.assertEqual(set(XYZ[540:]), set(product((-2, 0, 2), repeat=3)))
        self.assertEqual(sum(i < 540 <= j for i, j, _ in EDGES), 54)
        self.assertEqual(sum(i >= 540 for i, j, _ in EDGES), 54)
        for i, j, rail in EDGES:
            if rail:
                self.assertEqual(sum(x != y for x, y in zip(XYZ[i], XYZ[j])), 1)
            else:
                self.assertEqual(i // 30, j // 30)
        visited, queue = {0}, deque([0])
        while queue:
            i = queue.popleft()
            for j in RAIL[i] + ROAD[i]:
                if j not in visited:
                    visited.add(j)
                    queue.append(j)
        self.assertEqual(len(visited), N)

    def test_automorphisms(self):
        edges = {(a, b, t) for i, j, t in EDGES for a, b in ((i, j), (j, i))}
        for transform in (lambda x, y, z: (z, x, y), lambda x, y, z: (-x, -y, -z)):
            ids = [XYZ.index(transform(*p)) for p in XYZ]
            self.assertEqual([KIND[i] for i in ids], KIND)
            self.assertEqual({(ids[i], ids[j], t) for i, j, t in edges}, edges)
            for mode in MODES:
                g = Game(mode)
                mapping = {(g.teams[s], g.teams[ids[30 * s] // 30]) for s in range(18)}
                self.assertEqual(len(mapping), len(set(g.teams)))
                if mode == "axis" and transform(1, 0, 0) == (0, 1, 0):
                    self.assertEqual(mapping, {(0, 1), (1, 2), (2, 0)})
                if mode == "inverse" and transform(1, 0, 0) == (-1, 0, 0):
                    self.assertEqual(mapping, {(0, 1), (1, 0)})

    def test_balance(self):
        for mode, n in zip(MODES, TEAMS):
            g = Game(mode)
            self.assertEqual(sorted(g.order), list(range(18)))
            for start in range(0, 18, n):
                self.assertEqual(len({g.teams[s] for s in g.order[start : start + n]}), n)
            for t in range(n):
                members = [s for s in range(18) if team_of(s, mode) == t]
                self.assertEqual(len(members), 18 // n)
                self.assertEqual(sum(s % 3 == 1 for s in members), 6 // n)
                if mode == "cross":
                    self.assertEqual(len({s // 3 for s in members}), 3)


class Rules(unittest.TestCase):
    def setUp(self):
        self.g = Game()

    def put(self, i, k, s=0):
        self.g.owner[i] = s
        self.g.rank[i] = k

    def test_deploy(self):
        validate_setup(START)
        for i, j in [(26, 24), (21, 9), (0, 17), (6, 1)]:
            a = START.copy()
            a[i], a[j] = a[j], a[i]
            with self.assertRaises(Invalid):
                validate_setup(a)
        with self.assertRaises(Invalid):
            validate_setup(START[:-1])

    def test_single_axis_and_turns(self):
        self.put(2, 5)
        self.assertIn((2, 272), self.g.legal(0))
        self.assertNotIn((2, 92), self.g.legal(0))
        self.put(2, ENGINEER)
        self.assertIn((2, 92), self.g.legal(0))
        path = self.g.path(2, 92)
        self.assertTrue(all(b in RAIL[a] for a, b in pairwise(path)))
        for src in range(N):
            self.g.owner = [-1] * N
            self.put(src, 2)
            for _, dst in self.g.legal(0):
                if dst not in ROAD[src]:
                    self.assertEqual(sum(a != b for a, b in zip(XYZ[src], XYZ[dst])), 1)

    def test_blockage(self):
        self.put(2, 5)
        self.put(561, 4, 3)
        self.assertIn((2, 561), self.g.legal(0))
        self.assertNotIn((2, 552), self.g.legal(0))
        for i in RAIL[2]:
            self.put(i, 4, 1)
        self.put(2, ENGINEER)
        self.assertTrue(all(dst in ROAD[2] for _, dst in self.g.legal(0)))

    def test_camp_base_static(self):
        self.put(0, 4)
        self.assertIn((0, 6), self.g.legal(0))
        self.put(6, 3, 3)
        self.assertNotIn((0, 6), self.g.legal(0))
        self.put(0, MINE)
        self.put(26, ENGINEER)
        self.put(28, FLAG)
        self.assertEqual(self.g.legal(0), [])

    def test_combat(self):
        cases = [
            (1, MINE, WIN),
            (COMMANDER, MINE, LOSS),
            (3, 4, LOSS),
            (8, 6, WIN),
            (5, 5, BOTH),
            (BOMB, MINE, BOTH),
            (BOMB, FLAG, BOTH),
            (1, FLAG, WIN),
        ]
        for k, t, result in cases:
            self.assertEqual(fight(k, t), result)

    def test_capture(self):
        self.put(115, BOMB)
        self.put(116, FLAG, 3)
        self.put(35, 5, 3)
        self.put(118, 4, 7)
        self.g.play(0, (115, 116), 3)
        self.assertFalse(self.g.alive[3])
        self.assertEqual(self.g.owner[35], -1)
        self.assertEqual(self.g.owner[118], 7)
        self.assertEqual(self.g.rank[116], 0)

    def test_fog_and_public_reveal(self):
        g = self.g
        self.put(0, COMMANDER)
        self.put(1, COMMANDER, 3)
        self.put(26, FLAG)
        self.put(116, FLAG, 3)
        self.assertEqual(g.visible(1)[0], COMMANDER)
        self.assertEqual(g.visible(1)[1], -1)
        self.assertEqual(g.visible(1)[116], -1)
        g.play(0, (0, 1), 1000)
        self.assertEqual(g.visible(4)[26], FLAG)
        self.assertEqual(g.visible(1)[116], FLAG)
        self.assertEqual(g.events[-1]["reveal"], 9)

    def test_hidden_invariant(self):
        g = self.g
        g.install(0, START)
        g.install(3, START)
        a = observe(g, 0, 123, g.legal(0))
        g.rank[90], g.rank[91] = g.rank[91], g.rank[90]
        b = observe(g, 0, 123, g.legal(0))
        self.assertEqual(a, b)
        self.assertEqual(len(a), INPUT_SIZE)
        self.assertEqual(struct.unpack_from("<i", a, MOVE_OFFSET)[0], len(g.legal(0)))
        self.assertEqual(struct.unpack_from("<i", a, HEADER.size + len(MAP) + 4 * (N + 90))[0], -1)
        g.play(0, g.legal(0)[0], 345)
        c = observe(g, 1, 123)
        self.assertEqual(EVENT.unpack_from(c, EVENT_OFFSET + 4)[0], 0)

    def test_conditions(self):
        self.g.quiet = QUIET_LIMIT
        self.assertEqual(self.g.finish(), (-1, "quiet"))
        for s in range(3, 18):
            self.g.eliminate(s)
        self.assertEqual(self.g.finish(), (0, "victory"))
