"""One immutable module may be shared, but never a Store, Instance or Memory."""

import wasmtime as wasm

from .abi import INPUT_SIZE, OUTPUT
from .game import Invalid

FUEL = 100_000_000
MEMORY = 100_000_000  # decimal MB. Wasm grows in 65536-byte increments.
MAX_BINARY = 4 * 1024 * 1024


def engine():
    cfg = wasm.Config()
    cfg.consume_fuel = True
    cfg.wasm_threads = False
    cfg.wasm_multi_memory = False
    cfg.wasm_memory64 = False
    cfg.wasm_relaxed_simd = False
    cfg.parallel_compilation = False
    return wasm.Engine(cfg)


def load(vm, binary):
    if not binary.startswith(b"\0asm") or len(binary) > MAX_BINARY:
        raise Invalid("需要不超过 4 MiB 的 Wasm 二进制")
    try:
        mod = wasm.Module(vm, binary)
    except wasm.WasmtimeError as e:
        raise Invalid("无效或不支持的 Wasm 模块") from e
    if mod.imports:
        raise Invalid("禁止导入任何函数或对象（含 WASI）")
    exports = {e.name: e.type for e in mod.exports}
    f = exports.get("act")
    if not isinstance(f, wasm.FuncType) or f.params or f.results:
        raise Invalid("需要导出 void act(void)")
    if not isinstance(exports.get("memory"), wasm.MemoryType):
        raise Invalid("需要导出线性内存 memory")
    for name in ("obs", "out"):
        g = exports.get(name)
        if not isinstance(g, wasm.GlobalType) or g.mutable or g.content != wasm.ValType.i32():
            raise Invalid(f"需要导出只读 i32 地址 {name}")
    return mod


class Seat:
    def __init__(self, vm, mod):
        self.store = wasm.Store(vm)
        self.store.set_limits(
            memory_size=MEMORY, table_elements=4096, instances=1, tables=1, memories=1
        )
        self.store.set_fuel(FUEL)
        self.used = 0
        try:
            instance = wasm.Instance(self.store, mod, [])
        except (wasm.Trap, wasm.WasmtimeError) as e:
            raise Invalid("实例化失败或资源超限") from e
        ex = instance.exports(self.store)
        self.act, self.mem = ex["act"], ex["memory"]
        self.src, self.dst = (ex[k].value(self.store) for k in ("obs", "out"))
        size = self.mem.data_len(self.store)
        if (
            min(self.src, self.dst) < 0
            or self.src + INPUT_SIZE > size
            or self.dst + OUTPUT.size > size
            or (self.src < self.dst + OUTPUT.size and self.dst < self.src + INPUT_SIZE)
        ):
            raise Invalid("输入输出缓冲区越界或重叠")

    def invoke(self, buf, deploy=False):
        # A start function, if present, is charged against deployment.
        if not deploy:
            self.store.set_fuel(FUEL)
        self.mem.write(self.store, buf, self.src)
        self.mem.write(self.store, b"\xff" * OUTPUT.size, self.dst)
        try:
            self.act(self.store)
        except (wasm.Trap, wasm.WasmtimeError) as e:
            raise Invalid("Fuel 耗尽" if self.store.get_fuel() == 0 else "Wasm 运行异常") from e
        finally:
            self.used = FUEL - self.store.get_fuel()
        words = OUTPUT.unpack(self.mem.read(self.store, self.dst, self.dst + OUTPUT.size))
        return list(words[:30]) if deploy else words[30]
