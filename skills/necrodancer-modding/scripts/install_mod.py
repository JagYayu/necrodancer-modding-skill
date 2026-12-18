#!/usr/bin/env python3
r"""Install a finished mod directory into the real (live) NecroDancer mods folder.

Default for novice-facing mod work: copy deliverable/<Namespace>/ to the live
mods folder. This tool does NOT enable the mod; the in-game Mods menu (or a
restart after enabling) is still needed. For overwrite, --force first moves an
existing installed folder to a timestamped backup beside it.

Usage:
  python install_mod.py deliverable/PauperBell
  python install_mod.py deliverable/PauperBell --dry-run
  python install_mod.py deliverable/PauperBell --force
  python install_mod.py deliverable/PauperBell --mods "D:\NecroDancer\mods"
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from source import load_paths  # noqa: E402


def tree_hash(root: Path):
    rows = []
    for p in sorted(root.rglob("*")):
        if p.is_file():
            h = hashlib.sha256(p.read_bytes()).hexdigest()
            rows.append((p.relative_to(root).as_posix(), h))
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("source_dir", help="mod folder containing mod.json")
    ap.add_argument("--mods", default=None, help="override live mods folder")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--force", action="store_true", help="replace an existing install (creates a backup)")
    args = ap.parse_args()
    src = Path(args.source_dir).expanduser().resolve()
    mj = src / "mod.json"
    if not src.is_dir() or not mj.is_file():
        sys.exit(f"Not a mod directory (need mod.json): {src}")
    try:
        meta = json.loads(mj.read_text(encoding="utf-8-sig"))
    except Exception as e:
        sys.exit(f"Cannot parse {mj}: {e}")
    ns = meta.get("namespace")
    if not ns:
        sys.exit("mod.json has no namespace")
    cfg = load_paths()
    mods_text = args.mods or cfg.get("mods") or ""
    if not mods_text:
        sys.exit("Live mods folder not determined by auto-discovery. Pass --mods or set NECRODANCER_MODS.")
    mods = Path(mods_text).expanduser()
    if not args.mods and not mods.exists():
        sys.exit(f"Live mods folder not found: {mods}. Pass --mods or set NECRODANCER_MODS.")
    print(f"source: {src}")
    print(f"live mods: {mods}")
    dest = mods / ns
    print(f"destination: {dest}")
    if dest.exists() and dest.resolve() == src:
        print("Already installed at that exact path; nothing to copy.")
        return 0
    if dest.exists():
        same = dest.is_dir() and tree_hash(dest) == tree_hash(src)
        if same and not args.force:
            print("Already installed and byte-identical; nothing to do.")
            return 0
        print("Existing destination: " + ("same content" if same else "DIFFERENT content"))
        if not args.force:
            sys.exit("Refusing to overwrite. Re-run with --force to back up and replace it.")
    if args.dry_run:
        print("DRY RUN: no files changed.")
        return 0
    mods.mkdir(parents=True, exist_ok=True)
    if dest.exists():
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        backup = dest.with_name(f"{dest.name}.backup-{stamp}")
        i = 0
        while backup.exists():
            i += 1
            backup = dest.with_name(f"{dest.name}.backup-{stamp}-{i}")
        shutil.move(str(dest), str(backup))
        print("backup: " + str(backup))
    shutil.copytree(src, dest)
    files = sum(1 for p in dest.rglob("*") if p.is_file())
    print(f"installed: {dest} ({files} files)")
    print("Next (once per install): in the game open Customize -> Mods, find the mod, enable it, then close/apply the menu. "
          "If the game was already running before the folder existed, restart so the mod list refreshes.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
