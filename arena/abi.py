"""The only serialization path to a competitor. See sdk/junqi.h."""

import struct

from .board import KIND, MODES, RAIL, ROAD, XYZ, N
from .game import QUIET_LIMIT

MAX_MOVES = 25 * (N - 1)
VERSION = 1
OUTPUT = struct.Struct("<31i")
EVENT = struct.Struct("<7i")
MOVE = struct.Struct("<2i")
HEADER = struct.Struct("<63i")


def pack(values):
    return struct.pack(f"<{len(values)}i", *values)


def topology():
    values = [v for p in XYZ for v in p] + KIND
    values.extend(len(r) + len(t) for r, t in zip(ROAD, RAIL))
    for r, t in zip(ROAD, RAIL):
        # Sign is the type, magnitude is node ID + 1. Zero pads unused slots.
        row = [-(j + 1) for j in r] + [j + 1 for j in t]
        assert len(row) <= 8
        values.extend(row + [0] * (8 - len(row)))
    return pack(values)


MAP = topology()
EVENT_OFFSET = HEADER.size + len(MAP) + 8 * N
MOVE_OFFSET = EVENT_OFFSET + 4 + 18 * EVENT.size
INPUT_SIZE = MOVE_OFFSET + 4 + MAX_MOVES * MOVE.size


def observe(g, s, salt, moves=None):
    phase = int(moves is not None)
    buf = bytearray(INPUT_SIZE)
    HEADER.pack_into(
        buf,
        0,
        VERSION,
        phase,
        MODES.index(g.mode),
        s,
        len(g.events),
        g.limit,
        g.quiet,
        QUIET_LIMIT,
        salt,
        *g.teams,
        *g.alive,
        *g.order,
    )
    i = HEADER.size + len(MAP)
    buf[HEADER.size : i] = MAP
    buf[i:EVENT_OFFSET] = pack(g.owner + g.visible(s))
    events = g.events[g.last[s] :]
    assert len(events) <= 18
    struct.pack_into("<i", buf, EVENT_OFFSET, len(events))
    for i, e in enumerate(events):
        EVENT.pack_into(
            buf,
            EVENT_OFFSET + 4 + i * EVENT.size,
            *(e[k] for k in ("s", "src", "dst", "other", "result", "out", "reveal")),
        )
    if moves is not None:
        assert 0 < len(moves) <= MAX_MOVES
        struct.pack_into("<i", buf, MOVE_OFFSET, len(moves))
        for i, pair in enumerate(moves):
            MOVE.pack_into(buf, MOVE_OFFSET + 4 + i * MOVE.size, *pair)
    return buf
