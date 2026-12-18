#!/usr/bin/env python3
"""Read recent NecroDancer.log lines, then follow appended lines without busy waiting.

Examples:
  python tail_log.py --lines 30
  python tail_log.py --lines 10 --pattern "NecroSkillDemo|error|Error" --timeout 60
  python tail_log.py --once --lines 80 --pattern "NecroSkillDemo"

Path comes from source.py's auto-discovery (or --log / NECRODANCER_LOG).
Run it as a background process while editing/saving Lua code, then read its
output. Ctrl+C or --timeout stops following. It only reads the log file.
"""
from __future__ import annotations

import argparse
import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from source import load_paths  # noqa: E402


def decode(b):
    return b.decode("utf-8-sig", "replace")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--log", default=None)
    ap.add_argument("--lines", type=int, default=25, help="initial tail line count")
    ap.add_argument("--pattern", default=None, help="optional regex filter; all lines are read, matching lines printed")
    ap.add_argument("--timeout", type=float, default=0, help="seconds to follow; 0 = until interrupted")
    ap.add_argument("--once", action="store_true", help="print the initial tail and exit")
    ap.add_argument("--poll", type=float, default=0.3)
    args = ap.parse_args()
    log_text = args.log or load_paths().get("log") or ""
    if not log_text:
        sys.exit("Log path could not be auto-discovered. Pass --log or set NECRODANCER_LOG.")
    log = Path(log_text).expanduser()
    if not log.is_file():
        sys.exit(f"Log not found: {log}. Pass --log or set NECRODANCER_LOG.")
    rx = re.compile(args.pattern, re.I) if args.pattern else None
    def emit(line):
        if rx is None or rx.search(line):
            print(line, flush=True)
    data = log.read_bytes()
    lines = decode(data).splitlines()
    start = len(lines) - max(0, args.lines)
    for line in lines[start:]:
        emit(line)
    offset = len(data)
    print(f"--- following {log} from byte {offset}; {'once' if args.once else 'Ctrl+C to stop'}", flush=True)
    if args.once:
        return 0
    t0 = time.monotonic()
    try:
        while True:
            if args.timeout and time.monotonic() - t0 >= args.timeout:
                print("--- timeout", flush=True)
                return 0
            try:
                size = log.stat().st_size
            except FileNotFoundError:
                time.sleep(args.poll)
                continue
            if size < offset:
                offset = 0
                print("--- log was truncated/rotated; reading from start", flush=True)
            if size > offset:
                with log.open("rb") as f:
                    f.seek(offset)
                    take = f.read(size - offset)
                    offset = f.tell()
                buf = take.decode("utf-8-sig", "replace").splitlines()
                for line in buf:
                    emit(line)
            time.sleep(args.poll)
    except KeyboardInterrupt:
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
