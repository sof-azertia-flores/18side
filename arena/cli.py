import argparse
import json
import subprocess
import sys
import unittest
import zipfile
from pathlib import Path

from .board import MODES, TEAMS, team_of
from .compiler import BUILD, PRESETS, ROOT, compile_bot, presets
from .game import DEFAULT_LIMIT, Invalid
from .match import play
from .runtime import MAX_BINARY


def participant(key):
    if key in PRESETS:
        return key, presets()[key]
    path = Path(key)
    if path.stat().st_size > MAX_BINARY:
        raise Invalid("模块超过 4 MiB")
    return path.name, path.read_bytes()


def faults(r):
    errors = [(s, p["error"]) for s, p in enumerate(r["players"]) if p["error"]]
    errors += [(e["s"], e["error"]) for e in r["events"] if e.get("error")]
    return errors


def summary(r):
    events = r["events"]
    return {
        "mode": r["mode"],
        "seed": r["seed"],
        "winner": r["winner"],
        "reason": r["reason"],
        "plies": len(events),
        "faults": faults(r),
        "max_fuel": max((x["fuel"] for x in events + r["players"]), default=0),
    }


def show(obj):
    print(json.dumps(obj, ensure_ascii=False), flush=True)


def team_lineup(mode, keys):
    n = TEAMS[MODES.index(mode)]
    if len(keys) == 1:
        keys *= n
    if len(keys) != n:
        raise Invalid(f"{mode} 需要 1 或 {n} 个阵营模块")
    return [keys[team_of(s, mode)] for s in range(18)]


def run_game(args):
    keys = team_lineup(args.mode, args.teams)
    for item in args.seat:
        i, key = item.split("=", 1)
        if not 0 <= int(i) < 18:
            raise Invalid("座位编号为 0..17")
        keys[int(i)] = key
    r = play([participant(k) for k in keys], args.mode, args.seed, args.limit)
    if args.out:
        Path(args.out).parent.mkdir(exist_ok=True, parents=True)
        Path(args.out).write_text(json.dumps(r, ensure_ascii=False), encoding="utf8")
    show(summary(r))
    return bool(faults(r))


def bench(args):
    if not 1 <= args.games <= 10000:
        raise Invalid("每组局数需在 1..10000")
    bot = participant(args.bot)
    failed = False
    for mode in MODES if args.mode == "all" else [args.mode]:
        n = TEAMS[MODES.index(mode)]
        for rival in PRESETS if args.vs == "both" else [args.vs]:
            counts = {"win": 0, "draw": 0, "loss": 0, "faults": 0, "max_fuel": 0, "decisions": 0}
            for i in range(args.games):
                chair = (args.seat + i) % 18
                t = team_of(chair, mode) if args.single else i % n
                seats = [chair] if args.single else [s for s in range(18) if team_of(s, mode) == t]
                lineup = [participant(rival)] * 18
                for s in seats:
                    lineup[s] = bot
                r = play(lineup, mode, args.seed + i, args.limit)
                errors = faults(r)
                if errors:
                    failed = True
                    show({"mode": mode, "vs": rival, "seed": r["seed"], "errors": errors})
                counts["faults"] += len(errors)
                counts["draw" if r["winner"] < 0 else "win" if r["winner"] == t else "loss"] += 1
                costs = [r["players"][s]["fuel"] for s in seats]
                costs.extend(e["fuel"] for e in r["events"] if e["s"] in seats and e["result"] != 5)
                counts["max_fuel"] = max(counts["max_fuel"], *costs)
                counts["decisions"] += len(costs)
            show(dict(mode=mode, vs=rival, **counts))
    return failed


def check(path, turns=72):
    bot = participant(str(path))
    for mode in MODES:
        r = play([bot] * 18, mode, 42, turns)
        show(summary(r))
        if faults(r):
            raise Invalid("自测出现判负，请查看 faults")
    return bot


def main():
    parser = argparse.ArgumentParser(description="十八国军棋 AI 测试台 · ABI v1")
    cmd = parser.add_subparsers(dest="cmd", required=True)
    cmd.add_parser("test", help="运行裁判与沙箱回归测试")
    cmd.add_parser("smoke", help="编译 starter 并自测所有模式")
    c = cmd.add_parser("check", help="用同一个 Wasm 执行四种模式的开局自测")
    c.add_argument("bot")
    for name in ("build", "submit"):
        p = cmd.add_parser(
            name, help="编译单个 C/C++ 源文件" if name == "build" else "编译并自测，打包源码和 Wasm"
        )
        p.add_argument("source")
        p.add_argument(
            "-o", "--out", default="build/bot.wasm" if name == "build" else "submission.zip"
        )
    for name in ("play", "bench"):
        p = cmd.add_parser(
            name, help="单局，可指定阵营和座位" if name == "play" else "轮换阵营批量测试"
        )
        p.add_argument("--seed", type=int, default=42)
        p.add_argument("--limit", type=int, default=DEFAULT_LIMIT)
        if name == "play":
            p.add_argument("--mode", choices=MODES, default="face")
            p.add_argument("--teams", nargs="+", default=["weak"])
            p.add_argument("--seat", action="append", default=[], metavar="N=MODULE")
            p.add_argument("-o", "--out", help="写出 JSON 全知回放")
        else:
            p.add_argument("bot")
            p.add_argument("--mode", choices=(*MODES, "all"), default="all")
            p.add_argument("--vs", default="both", help="weak / strong / both / 其他 Wasm 文件")
            p.add_argument("--games", type=int, default=1)
            p.add_argument("--single", action="store_true", help="只替换一个座位，其余全用对手模块")
            p.add_argument("--seat", type=int, default=0, help="单座测试起始座位，之后循环")
    p = cmd.add_parser("inspect", help="还原回放中某次决策的输入与输出")
    p.add_argument("replay", type=Path)
    select = p.add_mutually_exclusive_group(required=True)
    select.add_argument("--ply", type=int, help="全局第几手，从 1 开始")
    select.add_argument("--deploy", type=int, help="指定国家布阵，国家号从 0 开始")
    p = cmd.add_parser("serve", help="三维观战与本地 Wasm 对战")
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", default=3000, type=int)
    a = parser.parse_args()
    try:
        if a.cmd == "inspect":
            from .inspect_turn import inspect_turn

            show(inspect_turn(json.loads(a.replay.read_text(encoding="utf8")), a.ply, a.deploy))
        if a.cmd == "test":
            suite = unittest.defaultTestLoader.discover(str(ROOT / "tests"))
            sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
        if a.cmd == "serve":
            from .server import serve

            serve(a.host, a.port)
        if a.cmd == "play":
            sys.exit(int(run_game(a)))
        if a.cmd == "bench":
            sys.exit(int(bench(a)))
        if a.cmd == "check":
            check(a.bot)
        if a.cmd == "smoke":
            check(compile_bot(ROOT / "examples/starter.c", BUILD / "starter.wasm"))
        if a.cmd == "build":
            path = compile_bot(a.source, a.out)
            show({"wasm": str(path), "bytes": path.stat().st_size})
        if a.cmd == "submit":
            source = Path(a.source)
            path = compile_bot(source, BUILD / "submission.wasm")
            check(path)
            if source.stat().st_size > 2 * 1024 * 1024:
                raise Invalid("源码超过 2 MiB")
            target = Path(a.out)
            temp = target.with_suffix(target.suffix + ".part")
            with zipfile.ZipFile(temp, "w", compression=zipfile.ZIP_DEFLATED) as z:
                z.write(source, "bot.c" if source.suffix == ".c" else "bot.cpp")
                z.write(path, "bot.wasm")
            temp.replace(target)
            show({"submission": str(a.out)})
    except (Invalid, ValueError, OSError, subprocess.CalledProcessError) as e:
        parser.exit(1, f"错误：{e}\n")
