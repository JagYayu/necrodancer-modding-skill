#!/usr/bin/env python3
"""Search the NecroDancer/Synchrony source dump (read-only helpers).

Usage:
  python source.py where
  python source.py search "itemPoolChest" --limit 20
  python source.py search "CustomEntities.extend" --scope scripts --context 2
  python source.py show scripts/necro/game/data/CustomEntities.lua --start 48 --lines 70
  python source.py sig "customEntities%.extend" --limit 20
  python source.py extract ./necrodancer-dump

The dump root is auto-discovered (or comes from ../local_paths.json / NECRODANCER_DUMP).
If no local dump exists, fetch the release-hosted read-only zip once with:
  python source.py fetch-dump
It is then read from ../data/ like a bundled archive.
Pass --dump to choose a different directory (or zip) for a run. Run "source.py where --write"
to save discovered paths in the machine-local local_paths.json.
All commands use the Python standard library only.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
DEFAULT_EXTENSIONS = ("lua",)
ARCHIVE_GLOB = "necrodancer*dump*.zip"
STEAM_APP_ID = "247080"
GAME_DIR_NAME = "Crypt of the NecroDancer"
PATH_KEYS = ("dump", "mods", "log", "gameExe")


def _path_key(p):
    return os.path.normcase(os.path.abspath(str(p)))


def _add_unique(paths, seen, value):
    if not value:
        return
    try:
        p = Path(str(value)).expanduser()
    except (TypeError, ValueError):
        return
    key = _path_key(p)
    if key not in seen:
        seen.add(key)
        paths.append(p)


def _vdf_unescape(value):
    return value.replace("\\\\", "\\").replace('\\"', '"')


def _vdf_path_values(text):
    """Yield library paths from current or older Steam libraryfolders.vdf text."""
    pats = (r'"path"\s+"((?:\\.|[^"\\])*)"', r'^\s*"\d+"\s+"((?:\\.|[^"\\])*)"\s*$')
    for pat in pats:
        for m in re.finditer(pat, text, re.I | re.M):
            val = _vdf_unescape(m.group(1))
            if "/" in val or "\\" in val:
                yield val


def _user_data_roots(env):
    home = Path(env.get("USERPROFILE") or env.get("HOME") or str(Path.home()))
    roots = []
    seen = set()
    if os.name == "nt":
        if env.get("LOCALAPPDATA"):
            _add_unique(roots, seen, Path(env["LOCALAPPDATA"]) / "NecroDancer")
        _add_unique(roots, seen, home / "AppData" / "Local" / "NecroDancer")
    elif sys.platform == "darwin":
        _add_unique(roots, seen, home / "Library" / "Application Support" / "NecroDancer")
    else:
        if env.get("XDG_DATA_HOME"):
            _add_unique(roots, seen, Path(env["XDG_DATA_HOME"]) / "NecroDancer")
        _add_unique(roots, seen, home / ".local" / "share" / "NecroDancer")
    return roots


def _steam_roots(env):
    roots = []
    seen = set()
    if env.get("NECRODANCER_STEAM_ROOT"):
        _add_unique(roots, seen, env["NECRODANCER_STEAM_ROOT"])
    home = Path(env.get("USERPROFILE") or env.get("HOME") or str(Path.home()))
    if os.name == "nt":
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam") as key:
                for name in ("SteamPath", "SteamExe"):
                    try:
                        val = winreg.QueryValueEx(key, name)[0]
                    except OSError:
                        continue
                    _add_unique(roots, seen, Path(val).parent if name == "SteamExe" else val)
        except OSError:
            pass
        for name in ("PROGRAMFILES(X86)", "PROGRAMFILES"):
            base = env.get(name)
            if base:
                _add_unique(roots, seen, Path(base) / "Steam")
        if env.get("LOCALAPPDATA"):
            _add_unique(roots, seen, Path(env["LOCALAPPDATA"]) / "Steam")
        _add_unique(roots, seen, home / "AppData" / "Local" / "Steam")
    else:
        for p in (home / ".local" / "share" / "Steam", home / ".steam" / "steam",
                  home / ".steam" / "root",
                  home / ".var" / "app" / "com.valvesoftware.Steam" / ".local" / "share" / "Steam",
                  home / "Library" / "Application Support" / "Steam"):
            _add_unique(roots, seen, p)
    return roots


def _steam_libraries(env):
    libs = []
    seen = set()
    for root in _steam_roots(env):
        _add_unique(libs, seen, root)
        vdf = root / "steamapps" / "libraryfolders.vdf"
        if vdf.is_file():
            try:
                text = vdf.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            for value in _vdf_path_values(text):
                _add_unique(libs, seen, value)
    return libs


def _steam_game_dirs(env):
    dirs = []
    seen = set()
    if env.get("NECRODANCER_GAME_DIR"):
        _add_unique(dirs, seen, env["NECRODANCER_GAME_DIR"])
    for lib in _steam_libraries(env):
        sa = lib / "steamapps"
        candidates = []
        manifest = sa / ("appmanifest_" + STEAM_APP_ID + ".acf")
        if manifest.is_file():
            try:
                mtext = manifest.read_text(encoding="utf-8", errors="replace")
            except OSError:
                mtext = ""
            m = re.search(r'"installdir"\s+"((?:\\.|[^"\\])*)"', mtext, re.I)
            if m:
                candidates.append(sa / "common" / _vdf_unescape(m.group(1)))
        candidates.append(sa / "common" / GAME_DIR_NAME)
        common = sa / "common"
        if common.is_dir():
            try:
                for p in common.iterdir():
                    if p.is_dir() and "necrodancer" in p.name.lower():
                        candidates.append(p)
            except OSError:
                pass
        for p in candidates:
            if p.is_dir():
                _add_unique(dirs, seen, p)
    return dirs


def _find_game_exe(game_dir):
    rels = ("Necrodancer64/Necrodancer.exe", "Necrodancer64/Necrodancer",
            "NecroDancer.exe", "Necrodancer.exe", "Necrodancer.x86_64", "Necrodancer")
    for rel in rels:
        p = game_dir / rel
        if p.is_file():
            return p
    try:
        for p in game_dir.iterdir():
            if p.is_file() and p.name.lower() == "necrodancer.exe":
                return p
    except OSError:
        pass
    return None


def _find_game_log(game_dir, exe=None):
    candidates = [game_dir / "Necrodancer64" / "NecroDancer.log", game_dir / "NecroDancer.log"]
    if exe is not None:
        candidates.insert(0, exe.parent / "NecroDancer.log")
    for p in candidates:
        if p.is_file():
            return p
    for p in candidates:
        if p.parent.is_dir():
            return p
    return candidates[0]


def discover_paths(env=None):
    """Find conventional per-user data and Steam library paths for this machine.

    This is read-only: load_paths() uses it in memory. Use source.py where --write
    to cache the result into local_paths.json (machine-local, not for commit).
    """
    env = os.environ if env is None else env
    out = {}
    roots = _user_data_roots(env)
    for root in roots:
        d = root / "dump"
        if d.is_dir():
            out["dump"] = str(d)
            break
    for root in roots:
        m = root / "mods"
        if m.is_dir():
            out["mods"] = str(m)
            break
    if "mods" not in out and roots:
        out["mods"] = str(roots[0] / "mods")
    for gd in _steam_game_dirs(env):
        exe = _find_game_exe(gd)
        if exe is None:
            continue
        out["gameExe"] = str(exe)
        out["log"] = str(_find_game_log(gd, exe))
        break
    return out


def load_paths():
    """Resolve snapshot config, then env overrides, then fresh per-machine discovery.

    Precedence: NECRODANCER_* env > existing local_paths.json value > auto-discovery.
    local_paths.json is an optional cache; a fresh clone needs no file.
    """
    cfg = {}
    p = SKILL / "local_paths.json"
    if p.is_file():
        try:
            loaded = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                cfg = loaded
        except Exception as e:
            print(f"warning: cannot read {p}: {e}", file=sys.stderr)
    forced = set()
    for env_name, key in (("NECRODANCER_DUMP", "dump"), ("NECRODANCER_MODS", "mods"),
                          ("NECRODANCER_LOG", "log"), ("NECRODANCER_GAME_EXE", "gameExe")):
        if os.environ.get(env_name):
            cfg[key] = os.environ[env_name]
            forced.add(key)
    discovered = None
    for key in PATH_KEYS:
        if key in forced:
            continue
        cur = cfg.get(key)
        try:
            exists = bool(cur) and Path(str(cur)).expanduser().exists()
        except OSError:
            exists = False
        if exists:
            continue
        if discovered is None:
            discovered = discover_paths()
        if discovered.get(key):
            cfg[key] = discovered[key]
    return cfg


def save_paths(cfg=None):
    """Write this machine's resolved paths to local_paths.json (ignored by git)."""
    cfg = load_paths() if cfg is None else cfg
    dest = SKILL / "local_paths.json"
    out = {k: str(cfg[k]) for k in PATH_KEYS if cfg.get(k)}
    dest.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return dest
def find_archive():
    hits = sorted((SKILL / "data").glob(ARCHIVE_GLOB))
    return hits[0] if hits else None


def do_fetch_dump(args):
    """Download the optional read-only dump zip from its GitHub release asset."""
    import hashlib
    import urllib.request
    snap_path = SKILL / "data" / "snapshot.json"
    snap = json.loads(snap_path.read_text(encoding="utf-8"))
    name = snap.get("dumpArchive")
    url = snap.get("dumpArchiveUrl")
    sha = snap.get("dumpArchiveSha256")
    size = snap.get("dumpArchiveBytes")
    if not name or not url:
        sys.exit("This skill copy has no dumpArchiveUrl in data/snapshot.json; cannot fetch the dump.")
    dest = Path(args.dest).expanduser() if getattr(args, "dest", None) else SKILL / "data" / name
    if dest.exists() and not getattr(args, "force", False):
        print(f"Dump archive already present: {dest} ({dest.stat().st_size:,} bytes). Use --force to replace it.")
        return 0
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_name(dest.name + ".download")
    try:
        print(f"Downloading {name} ({size:,} bytes) from {url}")
        req = urllib.request.Request(url, headers={"User-Agent": "necrodancer-modding-skill-source-helper"})
        digest = hashlib.sha256()
        got = 0
        with urllib.request.urlopen(req, timeout=120) as resp, tmp.open("wb") as out:
            while True:
                chunk = resp.read(1024 * 1024)
                if not chunk:
                    break
                out.write(chunk)
                digest.update(chunk)
                got += len(chunk)
        if got != size:
            raise ValueError(f"size mismatch: got {got}, expected {size}")
        if digest.hexdigest().lower() != str(sha).lower():
            raise ValueError("SHA-256 mismatch: download is corrupt or changed")
        tmp.replace(dest)
        print(f"Verified SHA-256 {digest.hexdigest()}\nSaved {dest}")
        print("Next: python source.py where")
        return 0
    except Exception as e:
        try:
            tmp.unlink()
        except OSError:
            pass
        sys.exit(f"Dump download failed: {e}\nManual URL: {url}")


class Dump:
    """Uniform read-only view of a directory dump and the bundled zip dump."""

    def __init__(self, directory=None, archive=None):
        self.directory = Path(directory) if directory else None
        self.archive = Path(archive) if archive else None
        self._zip = None
        if self.archive:
            import zipfile
            self._zip = zipfile.ZipFile(self.archive)
        self._names = None

    @property
    def kind(self):
        return "archive" if self.archive else "directory"

    def names(self):
        if self._names is None:
            if self.archive:
                self._names = [n for n in self._zip.namelist() if not n.endswith("/")]
            else:
                vals = []
                root = str(self.directory)
                for dirpath, dirnames, filenames in os.walk(root):
                    dirnames.sort()
                    rel_dir = os.path.relpath(dirpath, root)
                    prefix = "" if rel_dir == os.curdir else rel_dir.replace(os.sep, "/") + "/"
                    for fn in sorted(filenames):
                        vals.append(prefix + fn)
                self._names = vals
        return self._names

    def read_lines(self, rel):
        if self.archive:
            raw = self._zip.read(rel)
            return raw.decode("utf-8-sig", "replace").splitlines()
        return (self.directory / rel).read_text(encoding="utf-8-sig", errors="replace").splitlines()

    def read_text(self, rel):
        if self.archive:
            return self._zip.read(rel).decode("utf-8-sig", "replace")
        return (self.directory / rel).read_text(encoding="utf-8-sig", errors="replace")

    def iter_paths(self, scope="all", exts=("lua",), contains=""):
        roots = []
        if scope in ("scripts", "all"):
            roots.append("scripts/")
        if scope in ("mods", "all"):
            roots.append("mods/")
        c = contains.lower()
        for rel in self.names():
            low = rel.lower()
            if not any(low.startswith(r) for r in roots):
                continue
            if os.path.splitext(rel)[1].lower().lstrip(".") not in exts:
                continue
            if c and c not in low:
                continue
            yield rel

    def resolve(self, needle):
        """Return (relative_name, lines) for a path or unique suffix, else (None, matches)."""
        n = needle.replace("\\", "/").lstrip("./")
        low = n.lower()
        names = self.names()
        if n in names:
            return n, self.read_lines(n)
        cand = [x for x in names if x.lower() == low]
        if not cand:
            cand = [x for x in names if x.lower().endswith(low)]
        if len(cand) == 1:
            return cand[0], self.read_lines(cand[0])
        return None, cand


def acquire_dump(args, cfg=None):
    if cfg is None:
        cfg = load_paths()
    explicit = getattr(args, "dump", None)
    value = explicit or cfg.get("dump")
    if value:
        p = Path(value).expanduser()
        if p.is_dir():
            return Dump(directory=p)
        if p.is_file() and p.suffix.lower() == ".zip":
            import zipfile
            try:
                return Dump(archive=p)
            except zipfile.BadZipFile:
                sys.exit(f"Not a readable zip dump: {p}")
        if explicit:
            sys.exit(f"--dump path does not exist: {p}")
        print(f"notice: configured dump is missing ({p}); trying the bundled read-only archive", file=sys.stderr)
    archive = find_archive()
    if archive:
        print(f"notice: using bundled archive {archive.name} (read-only; {archive.stat().st_size:,} bytes)", file=sys.stderr)
        return Dump(archive=archive)
    sys.exit("No source dump is available. Set NECRODANCER_DUMP, put \"dump\" in local_paths.json, "
             "pass --dump, or run: python scripts/source.py fetch-dump (downloads the optional "
             "read-only dump zip from its GitHub release and verifies its SHA-256).")


def cmd_where(args):
    cfg = load_paths()
    cf = SKILL / "local_paths.json"
    print(f"localPathsFile: {cf} [{'ok' if cf.is_file() else 'absent — auto-discovery is active'}]")
    for label, key in (("dump", "dump"), ("mods", "mods"), ("log", "log"), ("gameExe", "gameExe")):
        p = Path(cfg[key]).expanduser() if cfg.get(key) else None
        print(f"{label}: {p if p is not None else '(not configured)'}" + ("" if p is None else f" [{'ok' if p.exists() else 'MISSING'}]"))
    archive = find_archive()
    print("bundledDump: " + (f"{archive} [ok]" if archive else "(none — optional: python scripts/source.py fetch-dump)"))
    try:
        d = acquire_dump(args, cfg)
        print(f"sourceInUse: {d.kind} {getattr(d, 'directory', None) or getattr(d, 'archive', '')}")
        print(f"filesInSource: {len(d.names())}")
        if d.archive:
            print("note: reads are from the bundled zip; source paths below are still dump-relative.")
    except SystemExit as e:
        print(f"sourceInUse: ERROR {e}")
    sig = SKILL / "data" / "source_signatures.jsonl.gz"
    print(f"signatureIndex: {sig} [{'ok' if sig.is_file() else 'MISSING'}]")
    if getattr(args, "write", False):
        print(f"saved: {save_paths(cfg)} — machine-local; do not commit")
    return 0


def do_search(args, dump):
    try:
        rx = re.compile(args.pattern, re.I if args.ignore_case else 0)
    except re.error as e:
        sys.exit(f"Bad regular expression: {e}")
    exts = {e.strip().lower().lstrip(".") for e in args.ext.split(",") if e.strip()}
    found = 0
    files = 0
    for rel in dump.iter_paths(args.scope, exts, args.path_contains):
        files += 1
        try:
            lines = dump.read_lines(rel)
        except Exception:
            continue
        for i, line in enumerate(lines, 1):
            if not rx.search(line):
                continue
            lo = max(0, i - 1 - args.context)
            hi = min(len(lines), i + args.context)
            for j in range(lo, hi):
                shown = lines[j].rstrip()[: args.max_line_width]
                tag = ":" if j == i - 1 else "-"
                if args.context:
                    print(f"{rel}{tag}{j + 1}{tag} {shown}")
                else:
                    print(f"{rel}:{j + 1}: {shown}")
            found += 1
            if found >= args.limit:
                print(f"--- stopped at --limit {args.limit}; {files} files scanned")
                return 0
    print(f"--- {found} matching lines in {files} files")
    return 0 if found else 1


def do_show(args, dump):
    if Path(args.path).is_absolute():
        p = Path(args.path)
        if not p.is_file():
            sys.exit(f"File not found: {p}")
        lines = p.read_text(encoding="utf-8-sig", errors="replace").splitlines()
        label = str(p)
    else:
        rel, got = dump.resolve(args.path)
        if rel is None:
            msg = f"File not found: {args.path}"
            if got:
                msg += f" ({len(got)} suffix matches: {', '.join(got[:8])})"
            sys.exit(msg)
        lines = got
        label = rel
    start = max(1, args.start)
    end = min(len(lines), start + args.lines - 1)
    print(f"### {label} (lines {start}-{end} of {len(lines)})")
    for i in range(start, end + 1):
        print(f"{i}: {lines[i - 1]}")
    return 0


def do_sig(args):
    import gzip
    p = SKILL / "data" / "source_signatures.jsonl.gz"
    if not p.is_file():
        sys.exit("Missing data/source_signatures.jsonl.gz; run scripts/build_signatures.py on a dump.")
    try:
        rx = re.compile(args.pattern, re.I)
    except re.error as e:
        sys.exit(f"Bad regular expression: {e}")
    hits = []
    op = gzip.open if p.suffix == ".gz" else open
    with op(p, "rt", encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            r = json.loads(line)
            if args.path_contains and args.path_contains.lower() not in r["path"].lower():
                continue
            if (rx.search(r.get("name", "")) or rx.search(r.get("signature", ""))
                    or rx.search(r["path"])):
                hits.append(r)
    for i, r in enumerate(hits[: args.limit], 1):
        print(f"#{i} {r['path']}:{r['line']}: {r['signature']}")
    print(f"--- {len(hits)} signature(s); showing {min(len(hits), args.limit)}")
    return 0 if hits else 1


def do_extract(args):
    archive = find_archive()
    if not archive:
        sys.exit("No bundled dump archive to extract (use a directory dump with source.py show/search).")
    if args.dest:
        dest = Path(args.dest).expanduser().resolve()
    else:
        dest = Path.cwd().resolve() / archive.stem
    if dest.exists() and any(dest.iterdir()):
        sys.exit(f"Destination is not empty: {dest}")
    dest.mkdir(parents=True, exist_ok=True)
    import zipfile
    with zipfile.ZipFile(archive) as z:
        z.extractall(dest)
    print(f"Extracted {len(z.namelist())} entries -> {dest}")
    print(f"Use: python source.py --dump \"{dest}\" where")
    return 0


def main():
    ap = argparse.ArgumentParser(description="Search the local NecroDancer source dump")
    ap.add_argument("--dump", help="override dump directory (or .zip) for this call")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("where", help="show discovered paths, the archive fallback and availability")
    s.add_argument("--write", action="store_true", help="save the resolved paths in local_paths.json (machine-local, ignored)")
    s.set_defaults(func=None)

    s = sub.add_parser("search", help="regex-search a source tree")
    s.add_argument("pattern")
    s.add_argument("--scope", choices=("scripts", "mods", "all"), default="all")
    s.add_argument("--ext", default="lua", help="comma-separated extensions (default: lua)")
    s.add_argument("--path-contains", default="", help="only search paths containing this text")
    s.add_argument("--limit", type=int, default=40)
    s.add_argument("--context", type=int, default=0)
    s.add_argument("--ignore-case", action="store_true")
    s.add_argument("--max-line-width", type=int, default=400)
    s.set_defaults(func=None)

    s = sub.add_parser("show", help="print numbered lines from a dump-relative file")
    s.add_argument("path")
    s.add_argument("--start", type=int, default=1)
    s.add_argument("--lines", type=int, default=80)
    s.set_defaults(func=None)

    s = sub.add_parser("sig", help="look up a generated Lua signature card (name/path regex)")
    s.add_argument("pattern")
    s.add_argument("--limit", type=int, default=20)
    s.add_argument("--path-contains", default="")
    s.set_defaults(func=None)

    s = sub.add_parser("extract", help="extract the zip for deeper browsing")
    s.add_argument("dest", nargs="?", default=None)
    s.set_defaults(func=None)

    s = sub.add_parser("fetch-dump", help="download the read-only dump zip from its GitHub release and verify SHA-256")
    s.add_argument("--dest", default=None, help="where to save it (default: data/<dumpArchive>)")
    s.add_argument("--force", action="store_true", help="replace an existing downloaded archive")
    s.set_defaults(func=None)

    args = ap.parse_args()
    if args.cmd == "where":
        return cmd_where(args)
    if args.cmd == "sig":
        return do_sig(args)
    if args.cmd == "extract":
        return do_extract(args)
    if args.cmd == "fetch-dump":
        return do_fetch_dump(args)
    dump = acquire_dump(args)
    if args.cmd == "search":
        return do_search(args, dump)
    if args.cmd == "show":
        return do_show(args, dump)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
