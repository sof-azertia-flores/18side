"""Run a deterministic match and return a full-information spectator log."""

from hashlib import sha256
from itertools import cycle

from .abi import observe
from .game import DEFAULT_LIMIT, Game, Invalid, validate_setup
from .runtime import Seat, engine, load


def seat_salt(seed, s):
    return int(sha256(f"junqi-v1/{seed}/{s}".encode()).hexdigest()[:7], 16)


def play(lineup, mode="face", seed=42, limit=DEFAULT_LIMIT):
    if len(lineup) != 18:
        raise ValueError("expected 18 (name, bytes) pairs")
    g = Game(mode, seed, limit)
    vm = engine()
    modules, bots, starts, data, salts = {}, [], [], [], []
    for s, (name, binary) in enumerate(lineup):
        digest = sha256(binary).hexdigest()
        salt = seat_salt(seed, s)
        salts.append(salt)
        bot, setup = None, [0] * 30
        record = {"name": name, "sha256": digest, "fuel": 0, "error": ""}
        try:
            if digest not in modules:
                modules[digest] = load(vm, binary)
            bot = Seat(vm, modules[digest])
            answer = bot.invoke(observe(g, s, salt), deploy=True)
            validate_setup(answer)
            setup = answer
        except Invalid as e:
            record["error"] = str(e)
        record["fuel"] = bot.used if bot else 0
        data.append(record)
        bots.append(bot)
        starts.append(setup)

    # All deployments use identical empty boards. Commit only after collecting all.
    for s, d in enumerate(data):
        if d["error"]:
            g.eliminate(s)
        else:
            g.install(s, starts[s])
    for s in cycle(g.order):
        end = g.finish()
        if end:
            break
        if not g.alive[s]:
            continue
        moves = g.legal(s)
        if not moves:
            g.forfeit(s)
            continue
        bot = bots[s]
        try:
            choice = bot.invoke(observe(g, s, salts[s], moves))
            g.last[s] = len(g.events)
            if not 0 <= choice < len(moves):
                raise Invalid("着法下标越界或未填写")
            g.play(s, moves[choice], bot.used)
        except Invalid as e:
            g.forfeit(s, str(e), bot.used)
    return {
        "version": 1,
        "mode": mode,
        "seed": seed,
        "limit": limit,
        "order": g.order,
        "teams": g.teams,
        "setup": starts,
        "players": data,
        "events": g.events,
        "winner": end[0],
        "reason": end[1],
        "survivors": g.alive,
    }
