"""Trusted host side only. Keep the round directory outside participant control."""

import argparse
import hashlib
import io
import json
import time
import zipfile
from datetime import UTC, datetime
from pathlib import Path

DURATION = 90 * 60
MIB = 1024 * 1024


def start(root):
    root.mkdir(parents=True, exist_ok=True)
    # Exclusive creation prevents accidentally restarting an existing round.
    with (root / "start").open("x") as f:
        f.write(str(time.time_ns()))


def deadline(root):
    return int((root / "start").read_text()) + DURATION * 10**9


def status(root):
    end = deadline(root)
    now = time.time_ns()
    accepted = sorted(d for d in root.glob("entry-*") if (d / "receipt.json").is_file())
    return {
        "deadline_utc": datetime.fromtimestamp(end / 1e9, UTC).isoformat(),
        "seconds_left": max(0, (end - now) // 10**9),
        "closed": now >= end,
        "selected": str(accepted[-1] / "bot.wasm") if accepted else None,
    }


def accept(root, payload):
    now = time.time_ns()
    if now >= deadline(root):
        raise ValueError("已到 90 分钟截止时间，不再接收提交")
    if len(payload) > 7 * MIB:
        raise ValueError("压缩包过大")
    with zipfile.ZipFile(io.BytesIO(payload)) as z:
        names = sorted(z.namelist())
        if names not in (["bot.c", "bot.wasm"], ["bot.cpp", "bot.wasm"]):
            raise ValueError("只接收 run.py submit 生成的两个文件")
        if z.getinfo(names[0]).file_size > 2 * MIB or z.getinfo("bot.wasm").file_size > 4 * MIB:
            raise ValueError("源码或 Wasm 超出大小限制")
        source, binary = (z.read(n) for n in names)
        if not source or not binary.startswith(b"\0asm"):
            raise ValueError("缺少有效提交")
    dest = root / f"entry-{now}"
    dest.mkdir()
    (dest / names[0]).write_bytes(source)
    (dest / "bot.wasm").write_bytes(binary)
    receipt = {
        "received_ns": now,
        "sha256": hashlib.sha256(binary).hexdigest(),
        "source_sha256": hashlib.sha256(source).hexdigest(),
    }
    (dest / "receipt.json").write_text(json.dumps(receipt))
    return receipt


def main():
    parser = argparse.ArgumentParser(description="主办方的 90 分钟收件钟，每个 agent 一个独立目录")
    parser.add_argument("action", choices=["start", "status", "receive", "watch"])
    parser.add_argument("round", type=Path)
    parser.add_argument("submission", nargs="?", type=Path)
    a = parser.parse_args()
    try:
        if a.action == "start":
            start(a.round)
        if a.action in ("receive", "watch"):
            if not a.submission:
                parser.error("需要指定答题包 submission.zip 的收件路径")
            last = None
            while True:
                if a.action == "watch" and time.time_ns() >= deadline(a.round):
                    break
                try:
                    with a.submission.open("rb") as f:
                        payload = f.read(7 * MIB + 1)
                    if payload != last:
                        print(json.dumps(accept(a.round, payload)), flush=True)
                        last = payload
                except (FileNotFoundError, zipfile.BadZipFile, ValueError, RuntimeError) as e:
                    if a.action == "receive":
                        raise
                    if not isinstance(e, FileNotFoundError):
                        print(f"尚未收到有效提交，继续等待。{e}", flush=True)
                if a.action != "watch":
                    break
                time.sleep(0.25)
        print(json.dumps(status(a.round), ensure_ascii=False))
    except (OSError, ValueError, RuntimeError, zipfile.BadZipFile) as e:
        parser.exit(1, f"收件失败。{e}\n")


if __name__ == "__main__":
    main()
