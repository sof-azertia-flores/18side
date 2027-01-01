"""Volleyball orientation: columns, then layers, follow the normal cyclically."""

from itertools import product

FACES = ("+X", "+Y", "+Z", "-X", "-Y", "-Z")
MODES = ("face", "cross", "axis", "inverse")
TEAMS = (6, 6, 3, 2)
CAMP = (6, 8, 12, 16, 18)
HQ = (26, 28)
N = 18 * 30 + 27
PLAIN, SAFE, BASE, HUB = range(4)


def team_of(seat, mode):
    face, layer = divmod(seat, 3)
    if mode == "face":
        return face
    if mode == "cross":
        if layer == 1:
            return face
        return (face + 2) % 3 + (3 if layer == 0 else 0)
    if mode == "axis":
        return face % 3
    if mode == "inverse":
        return face // 3
    raise ValueError("unknown mode")


def nation_xyz(seat, row, col):
    f, layer = divmod(seat, 3)
    a = f % 3
    p = [0, 0, 0]
    p[a] = (row + 3) * (1 if f < 3 else -1)
    p[(a + 1) % 3] = col - 2
    p[(a + 2) % 3] = 2 * (layer - 1)
    return tuple(p)


def board():
    xyz = [nation_xyz(s, *divmod(i, 5)) for s in range(18) for i in range(30)]
    xyz.extend(product((-2, 0, 2), repeat=3))
    index = {p: i for i, p in enumerate(xyz)}
    assert len(index) == N
    kind = [SAFE if i % 30 in CAMP else BASE if i % 30 in HQ else PLAIN for i in range(540)] + [
        HUB
    ] * 27
    roads, rails = [set() for _ in xyz], [set() for _ in xyz]

    def link(a, b, rail):
        net = rails if rail else roads
        net[a].add(b)
        net[b].add(a)

    for s in range(18):
        for i in range(30):
            a = s * 30 + i
            r, c = divmod(i, 5)
            if c < 4:
                link(a, a + 1, r in (0, 4))
            if r < 5:
                link(a, a + 5, c in (0, 4) and r < 4)
                for dc in (-1, 1):
                    j = i + 5 + dc
                    if 0 <= c + dc <= 4 and (i in CAMP or j in CAMP):
                        link(a, s * 30 + j, False)
            if r == 0 and c % 2 == 0:
                link(a, index[nation_xyz(s, -1, c)], True)
    for a in range(540, N):
        for k in range(3):
            p = list(xyz[a])
            if p[k] < 2:
                p[k] += 2
                link(a, index[tuple(p)], True)
    return xyz, kind, [sorted(x) for x in roads], [sorted(x) for x in rails]


XYZ, KIND, ROAD, RAIL = board()
EDGES = [
    (i, j, t) for t, net in enumerate((ROAD, RAIL)) for i, ns in enumerate(net) for j in ns if i < j
]
# Straight rail rays have at most one continuation in each signed direction.
RAYS = [[] for _ in XYZ]
for src in range(N):
    for first in RAIL[src]:
        (axis,) = [k for k in range(3) if XYZ[src][k] != XYZ[first][k]]
        sign = XYZ[first][axis] - XYZ[src][axis]
        ray, current = [], first
        while current is not None:
            ray.append(current)
            current = next(
                (n for n in RAIL[current] if (XYZ[n][axis] - XYZ[current][axis]) * sign > 0), None
            )
        RAYS[src].append(ray)


def metadata():
    return {
        "xyz": XYZ,
        "kind": KIND,
        "edges": EDGES,
        "faces": FACES,
        "teams": {m: [team_of(s, m) for s in range(18)] for m in MODES},
    }
