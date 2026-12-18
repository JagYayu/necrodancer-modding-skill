#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Read-only diagnostic: is a mod persisted in the enabled-mod lists, and what did the log say last?

Usage:
  python scripts/enable_diagnostic.py Aftertone
  python scripts/enable_diagnostic.py Aftertone --config-dir "C:/Users/me/AppData/Roaming/NecroDancer" --log path/to/NecroDancer.log

Synchrony keeps the enabled-mod target list in SynchronyOptions.lua and a per-user
SynchronyUser_<SteamID>.lua; the legacy userconfig.json also carries a wos.game.mods.list.
This script parses them without executing Lua. It does NOT edit configs and cannot
prove the in-memory target list of a running game. Use the in-game Mods menu, fully
exit, restart, then re-run this and read the new ModLoader lines.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from preflight_mod import scan_lua, match_bracket, split_top_level  # noqa: E402
from source import load_paths  # noqa: E402


def default_config_dir():
    appdata = os.environ.get("APPDATA")
    base = Path(appdata) if appdata else Path.home() / "AppData" / "Roaming"
    return base / "NecroDancer"


def _field(chunk, key):
    m = re.search(r"\b" + re.escape(key) + r"\s*=\s*(\"[^\"]*\"|'[^']*'|true|false)", chunk)
    if not m: return None
    v = m.group(1)
    if v in ("true", "false"): return v == "true"
    return v[1:-1]


def parse_lua_modlist(text: str):
    mask, _ = scan_lua(text)
    out = []
    for m in re.finditer(r'\[\s*["\']modLoader\.list["\']\s*\]\s*=\s*\{', text):
        brace = m.end() - 1
        close = match_bracket(mask, brace)
        if close is None:
            raise ValueError("unbalanced modLoader.list braces")
        for a, b in split_top_level(mask, brace + 1, close):
            chunk = text[a:b]
            nm = _field(chunk, "name")
            if not nm: continue
            out.append({"name": nm, "version": _field(chunk, "version"), "package": _field(chunk, "package")})
    return out


def parse_json_modlist(text: str):
    w = json.loads(text)
    vals = w.get("wos", {}).get("game", {}).get("mods", {}).get("list", [])
    return [{"name": e.get("name"), "version": e.get("version"), "package": e.get("package")} for e in vals if isinstance(e, dict)]


def read_store(path: Path):
    text = path.read_text(encoding="utf-8-sig", errors="replace")
    if path.suffix.lower() == ".json": return parse_json_modlist(text)
    return parse_lua_modlist(text)


def shown_time(path: Path):
    try: return datetime.fromtimestamp(path.stat().st_mtime).strftime("%Y-%m-%d %H:%M:%S")
    except OSError: return "?"


def candidates(cfgdir: Path):
    """Rank files: global, newest SynchronyUser_<id>, legacy JSON; return (relevant, other, missing)."""
    found = []
    global_f = cfgdir / "SynchronyOptions.lua"
    if global_f.exists(): found.append(global_f)
    for p in sorted(cfgdir.glob("SynchronyUser_*.lua"), key=lambda q: q.stat().st_mtime, reverse=True):
        found.append(p)
    legacy = cfgdir / "userconfig.json"
    if legacy.exists(): found.append(legacy)
    users = [p for p in found if p.name.startswith("SynchronyUser_")]
    relevant = []
    for p in found:
        if p.name == "SynchronyOptions.lua" or p == legacy or (users and p == users[0]):
            relevant.append(p)
    other = [p for p in found if p not in relevant and p.name.startswith("SynchronyUser_")]
    return relevant, other


def find_entry(entries, name):
    return next((e for e in entries if (e.get("name") or "").lower() == name.lower()), None)


def main():
    ap = argparse.ArgumentParser(description="Read-only persisted-enable diagnosis for a NecroDancer mod")
    ap.add_argument("mod", help="mod name as shown in the enabled list, e.g. Aftertone")
    ap.add_argument("--config-dir", default=None)
    ap.add_argument("--log", default=None)
    ap.add_argument("--tail", type=int, default=8000, help="only inspect the last N log lines (default 8000)")
    args = ap.parse_args()
    name = args.mod
    cfgdir = Path(args.config_dir).expanduser() if args.config_dir else default_config_dir()
    print("Persistent-enable diagnostic for %r (read-only; no config is modified)" % name)
    print("config dir:", cfgdir)
    if not cfgdir.is_dir():
        print("WARN config dir does not exist; pass --config-dir. No store checked.")
        return 2
    relevant, other = candidates(cfgdir)
    missing_in = []
    versions = set()
    found_any = False
    for p in relevant:
        try: entries = read_store(p)
        except Exception as exc:
            print("  ERROR  %-32s parse failed: %s" % (p.name, exc)); missing_in.append(p.name); continue
        e = find_entry(entries, name)
        stamp = shown_time(p)
        if e:
            found_any = True; versions.add(str(e.get("version")))
            print("  PRESENT %-32s  %s  entry: version=%s package=%s" % (p.name, stamp, e.get("version"), e.get("package")))
        else:
            print("  MISSING %-32s  %s  (list has %d entries; %s not listed)" % (p.name, stamp, len(entries), name))
            missing_in.append(p.name)
    for p in other:
        try:
            e = find_entry(read_store(p), name)
            mark = "has" if e else "does not list"
            print("  other profile file %-28s %s  (%s; not part of verdict)" % (p.name, shown_time(p), mark))
        except Exception as exc:
            print("  other profile file %-28s parse skipped: %s" % (p.name, exc))
    if len(versions) > 1:
        print("  WARN: stores disagree on version(s):", sorted(versions))
    print()
    if missing_in:
        print("VERDICT(stores): %s is MISSING from: %s. This is a persisted-list mismatch — the game can silently not mount it. Do not hand-edit config; use the in-game Customize -> Mods switch or a verified backup with game closed, in all active stores." % (name, ", ".join(missing_in)))
    elif relevant and found_any:
        print("VERDICT(stores): %s is present in all relevant-looking stores (%d). Persisted target list looks consistent; that alone is not proof of this boot." % (name, len(relevant)))
    else:
        print("VERDICT(stores): no modLoader.list found in the checked files; cannot conclude.")
    # ---- latest load history from the game log ----
    paths = load_paths()
    if args.log:
        logpath = Path(args.log).expanduser()
    else:
        log_text = paths.get("log") or ""
        if not log_text:
            print()
            print("log path could not be auto-discovered; pass --log. Load history unknown.")
            return 1 if missing_in else 0
        logpath = Path(str(log_text)).expanduser()
    print()
    print("log:", logpath)
    if not logpath.is_file():
        print("  log file missing; pass --log. Load history unknown.")
        return 1 if missing_in else 0
    lines = logpath.read_text(encoding="utf-8", errors="replace").splitlines()[-args.tail:]
    pat_mount = re.compile(r"\[ModLoader\].*?Mounting (?:unpacked |packed )?mod (.+?) v(\S+)\s*$")
    pat_unmount = re.compile(r"\[ModLoader\].*?Unmounting mod (.+?)\s*$")
    events = []
    for i, line in enumerate(lines):
        mm = pat_mount.search(line)
        if mm and mm.group(1) == name: events.append(("mount", i, line)); continue
        mu = pat_unmount.search(line)
        if mu and mu.group(1) == name: events.append(("unmount", i, line))
    if not events:
        print("  No ModLoader mount/unmount line for %r in the last %d lines. This does not mean the setting is wrong: the game may not have booted since enabling, or this log was rotated." % (name, args.tail))
    else:
        for kind, i, line in events[-6:]:
            print("  " + line[:300])
        kind = events[-1][0]
        print("  LAST ModLoader event: %s." % ("MOUNTED in this (last) boot" if kind == "mount" else "UNMOUNTED after a mount — silent removal is possible; compare stores and UI"))
        if kind == "mount":
            after = lines[events[-1][1] + 1:]
            bad = [l for l in after if ("[error]" in l.lower() or "error in " in l.lower()) and name.lower() in l.lower()]
            print("  error lines mentioning %s after that mount: %d%s" % (name, len(bad), (" — " + bad[0][:200]) if bad else ""))
        print("  NOTE: Mounting is a load signal, not proof that registration, the settings UI or gameplay succeeded.")
    print()
    print("Next: after a FULL game exit and restart, re-run this; a successful live reload is not a persistence test. Use references/troubleshooting.md for acceptance grades.")
    return 1 if missing_in else 0


if __name__ == "__main__":
    raise SystemExit(main())
