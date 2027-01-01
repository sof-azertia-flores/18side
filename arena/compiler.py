"""Build trusted local sources. The web service accepts Wasm only."""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BUILD = ROOT / "build"
PRESETS = ("weak", "strong")


def compile_bot(path, dest):
    path, dest = Path(path), Path(dest)
    if path.suffix not in (".c", ".cpp", ".cc", ".cxx"):
        raise ValueError("expected .c, .cc, .cpp or .cxx")
    cpp = path.suffix != ".c"
    dest.parent.mkdir(parents=True, exist_ok=True)
    command = [
        sys.executable,
        "-m",
        "ziglang",
        "c++" if cpp else "cc",
        "-target",
        "wasm32-freestanding",
        "-O3",
        "-nostdlib",
        "-fno-builtin",
        "-std=c++17" if cpp else "-std=c11",
        "-I",
        str(ROOT / "sdk"),
        "-Wl,--no-entry",
        "-Wl,--export=act",
        "-Wl,--export=obs",
        "-Wl,--export=out",
        "-Wl,--export-memory",
        "-Wl,--max-memory=99942400",
        "-Wl,-z,stack-size=1048576",
        "-Wl,--strip-all",
    ]
    if cpp:
        command.extend(["-fno-exceptions", "-fno-rtti"])
    subprocess.run([*command, str(path), "-o", str(dest)], check=True)
    return dest


def presets():
    return {name: (ROOT / "bots" / (name + ".wasm")).read_bytes() for name in PRESETS}
