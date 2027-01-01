import tempfile
import unittest
from pathlib import Path

import wasmtime as wasm

from arena.abi import INPUT_SIZE, OUTPUT, observe
from arena.compiler import ROOT, compile_bot, presets
from arena.game import Game, Invalid
from arena.match import play
from arena.runtime import FUEL, MEMORY, Seat, engine, load


def wat(code, pages=3, imports="", dest=INPUT_SIZE):
    return bytes(
        wasm.wat2wasm(f"""(module {imports}
      (memory (export "memory") {pages})
      (global (export "obs") i32 (i32.const 0))
      (global (export "out") i32 (i32.const {dest}))
      (func (export "act") {code}))""")
    )


class Sandbox(unittest.TestCase):
    def setUp(self):
        self.vm = engine()
        self.buf = observe(Game(), 0, 42)

    def seat(self, code="", **kw):
        return Seat(self.vm, load(self.vm, wat(code, **kw)))

    def test_binary(self):
        for binary in (
            b"bad",
            bytes(wasm.wat2wasm("(module)")),
            wat("", imports='(import "x" "y" (func))'),
        ):
            with self.assertRaises(Invalid):
                load(self.vm, binary)
        with self.assertRaises(Invalid):
            self.seat(dest=0)

    def test_memory(self):
        with self.assertRaises(Invalid):
            self.seat(pages=MEMORY // 65536 + 1)
        seat = self.seat()
        seat.mem.grow(seat.store, MEMORY // 65536 - 3)
        self.assertEqual(seat.mem.data_len(seat.store), 99942400)
        with self.assertRaises(wasm.WasmtimeError):
            seat.mem.grow(seat.store, 1)

    def test_fuel(self):
        seat = self.seat("(loop br 0)")
        with self.assertRaisesRegex(Invalid, "Fuel"):
            seat.invoke(self.buf, True)
        self.assertEqual(seat.used, FUEL)
        seat = self.seat("unreachable")
        with self.assertRaisesRegex(Invalid, "异常"):
            seat.invoke(self.buf)

    def test_private_persistent_instances_and_reset(self):
        addr = INPUT_SIZE + OUTPUT.size
        module = load(
            self.vm,
            wat(f"""
            i32.const {addr} i32.const {addr} i32.load i32.const 1 i32.add i32.store
            i32.const {addr - 4} i32.const {addr} i32.load i32.store"""),
        )
        a, b = Seat(self.vm, module), Seat(self.vm, module)
        self.assertEqual(a.invoke(self.buf), 1)
        used = a.used
        self.assertEqual(a.invoke(self.buf), 2)
        self.assertEqual(a.used, used)
        self.assertEqual(b.invoke(self.buf), 1)

    def test_compilers_and_errors(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
            p = Path(tmp)
            src = (ROOT / "examples/starter.c").read_text()
            for ext in ("c", "cpp"):
                path = p / ("bot." + ext)
                path.write_text(src)
                b = compile_bot(path, p / "bot.wasm").read_bytes()
                result = play([("bot", b)] * 18, limit=18)
                self.assertTrue(all(not d["error"] for d in result["players"]))
                self.assertTrue(all(e["result"] < 5 for e in result["events"]))
            path.write_text(src.replace("out.choice=0;", "out.choice=-2; return;"))
            bad = compile_bot(path, p / "bad.wasm").read_bytes()
            lineup = [("bot", b)] * 18
            lineup[0] = ("bad", bad)
            lineup[1] = ("empty", wat(""))
            r = play(lineup, limit=30)
            self.assertTrue(r["players"][1]["error"])
            self.assertTrue(any(e["s"] == 0 and e["result"] == 6 for e in r["events"]))

    def test_replay_observation(self):
        from unittest.mock import patch

        from arena.inspect_turn import decode, inspect_turn

        snapshots = []

        def record(*args):
            buf = observe(*args)
            snapshots.append(buf)
            return buf

        with patch("arena.match.observe", record):
            r = play(list(presets().items()) * 9, "cross", 121, 54)
        self.assertEqual(inspect_turn(r, deploy=3)["obs"], decode(snapshots[3]))
        for n in (1, 18, 19, 22, 54):
            x = inspect_turn(r, ply=n)
            self.assertEqual(x["obs"], decode(snapshots[17 + n]))
            chosen = x["obs"]["moves"][x["out"]["choice"]]
            self.assertEqual(chosen["dst"], r["events"][n - 1]["dst"])

    def test_reproducible_and_simultaneous(self):
        p = presets()
        slots = list(p.items()) * 9
        r = play(slots, "cross", 88, 80)
        self.assertEqual(r, play(slots, "cross", 88, 80))
        self.assertTrue(all(not d["error"] for d in r["players"]))
        self.assertTrue(all(e["result"] < 5 for e in r["events"]))
        slots[0] = ("empty", wat(""))
        self.assertEqual(r["setup"][1:], play(slots, "cross", 88, 1)["setup"][1:])
