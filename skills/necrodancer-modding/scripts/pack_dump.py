#!/usr/bin/env python3
r"""Pack a complete local NecroDancer dump into one portable zip for the skill.

This is a build-time tool. The resulting zip is a read-only fallback for
source.py search/show; source.py also knows an extracted directory.

Usage:
  python pack_dump.py
  python pack_dump.py --dump C:\path\to\dump --out ../data/necrodancer_dump_v4.2.1-b5713.zip
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILL = HERE.parent


def main():
    import sys
    sys.path.insert(0, str(HERE))
    import source as source_paths
    default_dump = str(source_paths.load_paths().get("dump") or "")
    snap = json.loads((SKILL / "data" / "snapshot.json").read_text(encoding="utf-8"))
    ver = snap.get("gameVersion", "snapshot").replace(" ", "_")
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--dump", default=default_dump)
    ap.add_argument("--out", default=str(SKILL / "data" / f"necrodancer_dump_{ver}.zip"))
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    root = Path(args.dump).expanduser().resolve()
    out = Path(args.out).expanduser().resolve()
    if not root.is_dir():
        raise SystemExit(f"Dump directory missing: {root}")
    if out.exists() and not args.force:
        raise SystemExit(f"Output exists (use --force): {out}")
    files = []
    for dp, dns, fns in os.walk(root):
        dns.sort()
        for fn in sorted(fns):
            p = Path(dp) / fn
            files.append((p, p.relative_to(root).as_posix()))
    out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=9, allowZip64=True) as z:
        for p, rel in files:
            z.write(p, rel)
        z.comment = f"NecroDancer/Synchrony dump {ver}; built from local extract; paths relative to dump root".encode()
    h = hashlib.sha256()
    with out.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    print(f"Wrote {out} ({out.stat().st_size:,} bytes) from {len(files)} files")
    print("sha256", h.hexdigest())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
