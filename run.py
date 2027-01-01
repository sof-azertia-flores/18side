#!/usr/bin/env python3
"""Zero-network bootstrap when the Linux x86_64 wheel bundle is present."""

import os
import platform
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DEPS = ROOT / ".deps"


def prepare():
    wheels = ROOT / "wheels"
    if not wheels.is_dir():
        return
    if sys.platform != "linux" or platform.machine() not in ("x86_64", "amd64"):
        return
    if not (DEPS / ".ready").exists():
        print("正在展开离线工具链…", file=sys.stderr)
        for path in sorted(wheels.glob("*.whl")):
            with zipfile.ZipFile(path) as z:
                z.extractall(DEPS)
        (DEPS / "ziglang/zig").chmod(0o755)
        (DEPS / ".ready").touch()
    sys.path.insert(0, str(DEPS))
    os.environ["PYTHONPATH"] = os.pathsep.join([str(DEPS), os.getenv("PYTHONPATH", "")])


if __name__ == "__main__":
    prepare()
    try:
        from arena.cli import main
    except ModuleNotFoundError as exc:
        if exc.name not in ("wasmtime", "importlib_resources"):
            raise
        sys.exit(f"请先执行 {sys.executable} -m pip install -r requirements.txt")
    main()
