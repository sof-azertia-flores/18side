"""Reconstruct the exact filtered buffers for a decision in a local replay."""

import struct

from .abi import EVENT, HEADER, MOVE, observe
from .board import N
from .game import Game, Invalid
from .match import seat_salt


def decode(buf):
    """Decode ABI v1, omitting zero padding at the end of variable-length lists."""
    out = {}
    cursor = 0

    def ints(n):
        nonlocal cursor
        data = struct.unpack_from(f"<{n}i", buf, cursor)
        cursor += 4 * n
        return list(data)

    keys = ["version", "phase", "mode", "me", "ply", "limit", "quiet", "quiet_limit", "salt"]
    out.update(zip(keys, ints(len(keys))))
    for key in ("team", "alive", "order"):
        out[key] = ints(18)
    assert cursor == HEADER.size
    out["xyz"] = [ints(3) for _ in range(N)]
    out["terrain"] = ints(N)
    out["degree"] = ints(N)
    out["adj"] = [ints(8) for _ in range(N)]
    out["owner"] = ints(N)
    out["rank"] = ints(N)
    (out["nevent"],) = ints(1)
    fields = ["s", "src", "dst", "other", "result", "out", "reveal"]
    out["events"] = [dict(zip(fields, ints(EVENT.size // 4))) for _ in range(18)][: out["nevent"]]
    (out["nmove"],) = ints(1)
    out["moves"] = [dict(zip(("src", "dst"), ints(MOVE.size // 4))) for _ in range(out["nmove"])]
    return out


def inspect_turn(r, ply=None, deploy=None):
    if r["version"] != 1:
        raise Invalid("需要 ABI v1 回放")
    g = Game(r["mode"], r["seed"], r["limit"])
    if deploy is not None:
        if not 0 <= deploy < 18:
            raise Invalid("国家编号必须在 0..17")
        buf = observe(g, deploy, seat_salt(g.seed, deploy))
        player = r["players"][deploy]
        return {
            "obs": decode(buf),
            "out": None if player["error"] else {"setup": r["setup"][deploy]},
            "fuel": player["fuel"],
            "error": player["error"],
        }
    if not ply or not 1 <= ply <= len(r["events"]):
        raise Invalid("手数从 1 开始，不能超过实际对局长度")
    for s, player in enumerate(r["players"]):
        if player["error"]:
            g.eliminate(s)
        else:
            g.install(s, r["setup"][s])
    for e in r["events"][: ply - 1]:
        s = e["s"]
        g.last[s] = len(g.events)
        if e["result"] >= 5:
            g.forfeit(s, e["error"], e["fuel"])
        else:
            g.play(s, (e["src"], e["dst"]), e["fuel"])
    e = r["events"][ply - 1]
    if e["result"] == 5:
        raise Invalid("该手无棋可走，没有调用 act()")
    s = e["s"]
    moves = g.legal(s)
    buf = observe(g, s, seat_salt(g.seed, s), moves)
    choice = None if e["result"] == 6 else {"choice": moves.index((e["src"], e["dst"]))}
    return {"obs": decode(buf), "out": choice, "fuel": e["fuel"], "error": e.get("error", "")}
