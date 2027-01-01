"""Run a trusted Linux launcher for an isolated contestant and enforce the deadline."""

import argparse
import json
import os
import signal
import subprocess
import time
import zipfile
from pathlib import Path

from clock import MIB, accept, deadline, start, status


def supervise(root, submission, command):
    if submission.exists():
        raise ValueError("请为新比赛使用空的收件位置")
    start(root)
    end = deadline(root)
    proc = subprocess.Popen(command, start_new_session=True)
    last = None
    try:
        while time.time_ns() < end:
            finished = proc.poll() is not None
            try:
                with submission.open("rb") as f:
                    data = f.read(7 * MIB + 1)
                if data != last:
                    print(json.dumps(accept(root, data)), flush=True)
                    last = data
            except (FileNotFoundError, zipfile.BadZipFile, ValueError, RuntimeError):
                # An atomic rename by run.py publishes the next complete archive.
                pass
            if finished:
                break
            time.sleep(min(0.2, max(0, (end - time.time_ns()) / 1e9)))
    finally:
        if proc.poll() is None:
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            proc.wait()
    report = status(root)
    report["launcher_exit"] = proc.returncode
    return report


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="在 90 分钟内运行受控的答题 agent 启动器，自动归档提交")
    p.add_argument("round", type=Path)
    p.add_argument("submission", type=Path)
    p.add_argument("command", nargs=argparse.REMAINDER)
    args = p.parse_args()
    if not args.command:
        p.error("请提供启动答题 agent 的前台命令")
    try:
        result = supervise(args.round, args.submission, args.command)
        print(json.dumps(result, ensure_ascii=False))
        raise SystemExit(0 if result["selected"] else 1)
    except (OSError, ValueError) as e:
        p.exit(1, str(e) + "\n")
