"""Build a participant-only bundle from an explicit file list."""

import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BUILD = ROOT / "build"
FILES = [
    "README.md",
    "PROMPT.md",
    "requirements.txt",
    "run.py",
    "sdk/junqi.h",
    "examples/starter.c",
    "bots/weak.wasm",
    "bots/strong.wasm",
    "docs/ABI.md",
    "docs/RULES.md",
]


def bundle(offline):
    dest = BUILD / ("junqi-agent-linux-x64.zip" if offline else "junqi-agent.zip")
    extra = [
        p
        for pattern in ("arena/*.py", "tests/test_*.py", "web/*")
        for p in ROOT.glob(pattern)
        if p.is_file()
    ]
    with zipfile.ZipFile(dest, "w", compression=zipfile.ZIP_DEFLATED) as z:
        for p in [ROOT / f for f in FILES] + sorted(extra):
            z.write(p, "junqi/" + p.relative_to(ROOT).as_posix())
        if offline:
            wheels = sorted((BUILD / "wheels").glob("*.whl"))
            if len(wheels) != 3:
                raise ValueError("请先按照主办方说明下载离线 wheels")
            for wheel in wheels:
                z.write(wheel, "junqi/wheels/" + wheel.name, compress_type=zipfile.ZIP_STORED)
    print(dest, dest.stat().st_size)


if __name__ == "__main__":
    BUILD.mkdir(exist_ok=True)
    bundle(False)
    bundle(True)
