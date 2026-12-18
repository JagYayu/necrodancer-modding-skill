#!/usr/bin/env python3
r"""Generate source-cited Lua signature cards from the dump (stdlib only).

Scans dump scripts and bundled mods for Lua function definitions and table
function fields. Output: gzip JSONL with name, signature, path, line, kind.
This file is a locator, not a substitute for reading the cited lines.

Usage:
  python build_signatures.py
  python build_signatures.py --dump C:\path\to\dump --out ../data/source_signatures.jsonl.gz
  python source.py sig "customEntities%.extend"
"""
from __future__ import annotations

import argparse
import gzip
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILL = HERE.parent
sys.path.insert(0, str(HERE))
from source import Dump, load_paths  # noqa: E402

FUNC = re.compile(r"^\s*(local\s+)?function\s+([A-Za-z_]\w*(?:[.:]\w+)*)\s*\(", re.UNICODE)
ASSIGN = re.compile(r"^\s*([A-Za-z_]\w*(?:[.:]\w+)*)\s*=\s*function\s*\(", re.UNICODE)


def scan(dump):
    rows = []
    for rel in dump.iter_paths("all", ("lua", "")):
        try:
            lines = dump.read_lines(rel)
        except Exception:
            continue
        for i, line in enumerate(lines, 1):
            m = FUNC.match(line)
            kind = None
            if m:
                name = m.group(2)
                kind = "local" if m.group(1) else "function"
            else:
                m = ASSIGN.match(line)
                if m:
                    name = m.group(1)
                    kind = "field"
            if not kind:
                continue
            sig = line.strip()
            if not sig.endswith(")") and ")" not in sig:
                # Rare: a signature split over lines. Join a little to get the call shape.
                acc = [sig]
                for nxt in lines[i:i + 8]:
                    acc.append(nxt.strip())
                    if ")" in nxt:
                        break
                sig = " ".join(acc)[:400]
            rows.append({"name": name, "signature": sig[:400], "path": rel, "line": i, "kind": kind})
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--dump", default=None)
    ap.add_argument("--out", default=str(SKILL / "data" / "source_signatures.jsonl.gz"))
    args = ap.parse_args()
    val = args.dump
    if not val:
        cfg = load_paths()
        p = Path(cfg.get("dump", "")).expanduser()
        if not p.is_dir():
            sys.exit("No local dump; pass --dump path/to/extracted-dump")
        val = str(p)
    dump = Dump(directory=val)
    rows = scan(dump)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(out, "wt", encoding="utf-8", compresslevel=9) as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False, separators=(",", ":")) + "\n")
    print(f"Wrote {len(rows)} signature cards -> {out} ({out.stat().st_size:,} bytes)")
    from collections import Counter
    print("by kind:", dict(Counter(r["kind"] for r in rows)))
    top = Counter(r["path"] for r in rows).most_common(15)
    for p, n in top:
        print(f"  {n:4}  {p}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
