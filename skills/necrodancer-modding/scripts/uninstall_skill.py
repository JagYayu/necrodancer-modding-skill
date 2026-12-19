#!/usr/bin/env python3
"""Preview and remove one installed copy of the necrodancer-modding Skill.

For installs managed by the skills CLI, prefer:
    npx skills remove necrodancer-modding -y
because the CLI also removes agent links and lock entries. This helper is for
a manual copy. It deletes the whole skill folder (including any local
local_paths.json cache and fetched dump); it does not touch the game or saves.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from pathlib import Path

SKILL_NAME = "necrodancer-modding"


def default_skill_dir() -> Path:
    return Path(__file__).absolute().parent.parent


def is_skill_root(path: Path) -> tuple[bool, str]:
    if not path.is_dir():
        return False, "not a directory"
    skill_md = path / "SKILL.md"
    try:
        text = skill_md.read_text(encoding="utf-8")
    except OSError as exc:
        return False, "SKILL.md missing or unreadable: " + str(exc)
    front = text.split("---", 2)
    if len(front) < 3:
        return False, "SKILL.md has no YAML frontmatter"
    if not re.search(r"(?m)^name:\s*necrodancer-modding\s*$", front[1]):
        return False, "SKILL.md name is not necrodancer-modding"
    return True, "recognized necrodancer-modding skill directory"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="uninstall_skill.py",
        description="Remove the manually installed necrodancer-modding Skill directory. Preview by default; use --yes to delete.",
    )
    parser.add_argument("--root", type=Path, default=None, help="Installed skill directory (default: the directory containing this script).")
    parser.add_argument("--yes", "-y", action="store_true", help="Delete after validation. Without this flag the command only previews.")
    parser.add_argument("--json", action="store_true", help="Print machine-readable output.")
    args = parser.parse_args(argv)
    root = args.root or default_skill_dir()
    ok, detail = is_skill_root(root)
    cwd = Path.cwd().resolve()
    try:
        inside_cwd = cwd == root.resolve() or root.resolve() in cwd.parents
    except OSError:
        inside_cwd = False
    result = {"ok": ok, "dry_run": not args.yes, "kind": "skill", "path": str(root), "detail": detail}
    if ok and not args.yes:
        result["status"] = "planned"
    elif not ok:
        result["status"] = "refused"
    elif inside_cwd:
        result["status"] = "refused"
        result["detail"] = "current directory is inside the target; cd elsewhere before --yes"
    else:
        try:
            shutil.rmtree(root)
            result["status"] = "removed"
        except OSError as exc:
            result["ok"] = False
            result["status"] = "failed"
            result["error"] = str(exc)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print("necrodancer-modding Skill uninstall: " + result["status"])
        print("  path: " + result["path"])
        print("  " + result.get("detail", ""))
        if result["status"] == "planned":
            print("Preview only. Re-run with --yes to delete this directory.")
        if result["status"] == "removed":
            print("Removed. This helper does not remove other copies; use npx skills remove necrodancer-modding -y for CLI-managed installs.")
    return 0 if ok and result["status"] not in {"refused", "failed"} else 1


if __name__ == "__main__":
    raise SystemExit(main())
