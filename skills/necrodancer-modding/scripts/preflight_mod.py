#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Static preflight for a NecroDancer/Synchrony mod directory (stdlib only).

Usage:
  python scripts/preflight_mod.py deliverable/Aftertone
  python scripts/preflight_mod.py deliverable/Aftertone --strict

It checks mod.json basics, settings.* factory bindings, components.register names,
and mod resource paths. It is a text-level heuristic, not a Lua interpreter and not
proof that the game loads or renders anything. It cannot decide getter/key uses
for autoRegister locals; read the warnings and finish with the in-game checks.
Exit code: 0 no errors (warnings allowed unless --strict), 1 on errors.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class Finding:
    level: str  # ERROR, WARN, PASS, NOTE
    text: str
    where: str = ""

    def render(self):
        loc = (" [" + self.where + "]") if self.where else ""
        return "[%s]%s %s" % (self.level, loc, self.text)


def scan_lua(src: str):
    """Return (mask, strings). Mask has same length/newlines as src with comments
    and string contents blanked, so regexes only see code. strings records literal
    values and their 1-based line numbers.
    """
    n = len(src)
    out = list(src)
    strings = []

    def blank(a: int, b: int):
        for k in range(a, b):
            if out[k] not in "\r\n":
                out[k] = " "

    def add_string(start: int, end: int, value: str):
        strings.append({
            "start": start, "end": end, "value": value,
            "line": src.count("\n", 0, start) + 1,
        })

    i = 0
    while i < n:
        if src.startswith("--", i):
            m = re.match(r"--\[(=*)\[", src[i:])
            if m:
                close = "]" + m.group(1) + "]"
                j = src.find(close, i + m.end())
                j = n if j < 0 else j + len(close)
                blank(i, j)
                i = j
            else:
                j = src.find("\n", i)
                j = n if j < 0 else j
                blank(i, j)
                i = j
            continue
        if src[i] in "'\"":
            q = src[i]
            j = i + 1
            while j < n:
                if src[j] == "\\":
                    j += 2
                    continue
                if src[j] == q:
                    break
                j += 1
            if j >= n:
                j = n - 1
            add_string(i, j + 1, src[i + 1:j])
            blank(i + 1, j)
            i = j + 1
            continue
        if src[i] == "[":
            m = re.match(r"\[(=*)\[", src[i:])
            if m:
                close = "]" + m.group(1) + "]"
                j = src.find(close, i + m.end())
                j = n if j < 0 else j
                add_string(i, j + len(close), src[i + m.end():j])
                blank(i + m.end(), j)
                i = j + len(close)
                continue
        i += 1
    return "".join(out), strings


def match_bracket(mask: str, i: int):
    """Index of the matching close bracket for mask[i] (braces/parens/brackets), or None."""
    pairs = {"{": "}", "(": ")", "[": "]"}
    want = pairs.get(mask[i])
    if not want:
        return None
    depth = 0
    for k in range(i, len(mask)):
        c = mask[k]
        if c == mask[i]:
            depth += 1
        elif c == want:
            depth -= 1
            if depth == 0:
                return k
    return None


def split_top_level(mask: str, start: int, end: int):
    """Split ranges at commas/brackets at depth zero; strings/comments already blank."""
    chunks = []
    depth = 0
    cur = start
    for i in range(start, end):
        c = mask[i]
        if c in "({[":
            depth += 1
        elif c in ")}]":
            depth -= 1
        elif c == "," and depth == 0:
            chunks.append((cur + 1, i))
            cur = i
    chunks.append((cur + 1, end))
    return [(a, b) for a, b in chunks if mask[a:b].strip()]


class ModCheck:
    def __init__(self, moddir: Path):
        self.moddir = moddir
        self.findings = []
        self.namespace = ""
        self.meta = {}
        self.files = []  # (relpath, src, mask, strings)

    def add(self, level, text, where=""):
        self.findings.append(Finding(level, text, where))

    def load(self):
        mj = self.moddir / "mod.json"
        if not mj.is_file():
            self.add("ERROR", "mod.json not found; not a mod directory", str(self.moddir))
            return False
        try:
            self.meta = json.loads(mj.read_text(encoding="utf-8-sig"))
        except Exception as exc:
            self.add("ERROR", "mod.json does not parse: %s" % exc, "mod.json")
            return False
        self.namespace = str(self.meta.get("namespace", ""))
        if not self.namespace:
            self.add("ERROR", "mod.json has no namespace", "mod.json")
            return False
        if not re.fullmatch(r"[A-Za-z0-9_]+", self.namespace):
            self.add("ERROR", "namespace %r is not ASCII letters/digits/underscore" % self.namespace, "mod.json")
        if self.moddir.name != self.namespace:
            self.add("WARN", "directory name %r != mod.json namespace %r (installed folder must match namespace)" % (self.moddir.name, self.namespace), "mod.json")
        self.add("PASS", "mod.json parses; namespace=%s, version=%s, displayName=%s" % (self.namespace, self.meta.get("version"), self.meta.get("displayName", self.meta.get("name"))), "mod.json")
        for p in sorted(self.moddir.rglob("*.lua")):
            if any(part in {"__pycache__", ".git"} for part in p.parts):
                continue
            src = p.read_text(encoding="utf-8-sig", errors="replace")
            mask, strings = scan_lua(src)
            self.files.append((p.relative_to(self.moddir).as_posix(), src, mask, strings))
        self.add("NOTE", "%d Lua file(s) scanned" % len(self.files))
        return True

    def check_settings(self):
        pat = re.compile(r"\bsettings\.(user|shared|overridable)\.([A-Za-z_]\w*)\s*")
        for rel, src, mask, _strings in self.files:
            for m in pat.finditer(mask):
                j = m.end()
                while j < len(mask) and mask[j].isspace():
                    j += 1
                if j >= len(mask) or mask[j] not in "({":
                    continue
                close = match_bracket(mask, j)
                if close is None:
                    self.add("WARN", "unterminated settings factory call; static check skipped", "%s:%d" % (rel, src.count("\n", 0, m.start()) + 1))
                    continue
                opts = mask[j:close + 1]
                auto = re.search(r"\bautoRegister\s*=\s*true\b", opts) is not None
                pre = src[:m.start()]
                am = re.search(r"(?:^|[;\n])[ \t]*(?:(local)[ \t]+)?([A-Za-z_]\w*)[ \t]*=[ \t]*$", pre)
                kind = "discard"; name = ""
                if am:
                    kind = "local" if am.group(1) else "global"
                    name = am.group(2)
                where = "%s:%d" % (rel, src.count("\n", 0, m.start()) + 1)
                call = "settings.%s.%s" % (m.group(1), m.group(2))
                if kind == "local" and not auto:
                    self.add("ERROR", "%s assigned to local %s without autoRegister=true: the placeholder never reaches the global-binding callback, so the setting is not registered. Use a module-level global (%s = %s...) or add autoRegister=true and read the returned key via settingsStorage.get()." % (call, name, name, call), where)
                elif kind == "discard" and not auto:
                    self.add("ERROR", "%s result is discarded and autoRegister is absent: the setting is never bound/registered. Assign to a module-level global or set autoRegister=true." % call, where)
                elif kind == "global" and not auto:
                    self.add("PASS", "%s -> module-level global %s (binds a DynamicGlobal placeholder; normal mod pattern)" % (call, name), where)
                elif kind == "local" and auto:
                    self.add("WARN", "%s has autoRegister=true and is kept in local %s. Auto-registration is immediate, but the returned local is the setting KEY STRING, not a live boolean. Read the value with settingsStorage.get(%s), or switch to a module-level global without autoRegister." % (call, name, name), where)
                elif kind == "discard" and auto:
                    self.add("PASS", "%s uses autoRegister=true (defines script global with the literal id; read with settingsStorage.get(key))" % call, where)
                else:
                    self.add("WARN", "%s uses autoRegister=true together with global assignment %s; prefer one binding style (autoRegister returns a key string)." % (call, name), where)

    def constants_for(self, src, mask, strings):
        """Map simple local identifier = string-literal constants in one Lua file."""
        const = {}
        for t in strings:
            if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", t["value"]):
                continue
            pre = mask[:t["start"]]
            m = re.search(r"(?:^|[;\n])[ \t]*(?:local[ \t]+)?([A-Za-z_]\w*)[ \t]*=[ \t]*$", pre)
            if m:
                const[m.group(1)] = t["value"]
        return const

    def component_names(self):
        """Find literal/computed names at components.register top-level keys."""
        found = []  # (name, rel, line)
        for rel, src, mask, strings in self.files:
            const = self.constants_for(src, mask, strings)
            for m in re.finditer(r"\bcomponents\.register\s*", mask):
                j = m.end()
                while j < len(mask) and mask[j].isspace(): j += 1
                if j >= len(mask) or mask[j] not in "({": continue
                close = match_bracket(mask, j)
                if close is None: continue
                k = j + 1
                while k < len(mask) and mask[k].isspace(): k += 1
                if k >= close or mask[k] != "{": continue
                brace_close = match_bracket(mask, k)
                if brace_close is None: continue
                for a, b in split_top_level(mask, k + 1, brace_close):
                    raw = src[a:b]
                    mm = re.match(r"\s*(?:\[\s*(?:([A-Za-z_]\w*)|[\"\']([^\"\']+)[\"\'])\s*\]|([A-Za-z_]\w*))\s*=", raw)
                    if not mm: continue
                    if mm.group(1): name = const.get(mm.group(1))
                    elif mm.group(2) is not None: name = mm.group(2)
                    else: name = mm.group(3)
                    if name:
                        found.append((name, rel, src.count("\n", 0, a) + 1))
        return found

    def check_components(self):
        ns = self.namespace
        regs = self.component_names()
        bare = {}
        full = set()
        invalid = []
        for name, rel, line in regs:
            if "_" not in name:
                final = ns + "_" + name
                bare[name] = (rel, line)
                self.add("NOTE", "components.register key %r becomes %r at runtime (namespace prefix; field names unaffected). Use the final name in entity definitions, filters and reads." % (name, final), "%s:%d" % (rel, line))
            elif name.startswith(ns + "_"):
                final = name
            else:
                final = None
                invalid.append(name)
                self.add("ERROR", "components.register key %r has an underscore but not the %s_ prefix; validateAndPrefix will raise Invalid identifier" % (name, ns), "%s:%d" % (rel, line))
            if final:
                full.add(final)
        if not regs:
            self.add("NOTE", "no literal components.register table found (nothing to namespace-check)")
            return
        # Warn about a bare component-name string used outside components.register keys.
        for name, (rel0, line0) in bare.items():
            final = ns + "_" + name
            hits = []
            for rel, src, mask, strings in self.files:
                for t in strings:
                    if t["value"] == name:
                        # locate leading quote; skip exact registration-position only when it is a string key in register (rare)
                        hits.append("%s:%d" % (rel, t["line"]))
                # bare field read such as entity.sparkleCounter (heuristic only)
                depthless = re.findall(r"[.\[]\s*" + re.escape(name) + r"\b", mask)
                if depthless:
                    for k, ln in enumerate(mask.splitlines(), 1):
                        if re.search(r"[.\[]\s*" + re.escape(name) + r"\b", ln):
                            hits.append("%s:%d" % (rel, k))
            hits = sorted(set(hits))
            if hits:
                self.add("WARN", "bare component name %r also appears as a string or field access at %s — if this is a component reference it must be the final %r. If the literal is only the registration key, ignore." % (name, ", ".join(hits[:12]), final))
        if full:
            self.add("PASS", "components registered: " + ", ".join(sorted(full)))

    def check_resources(self):
        ns = self.namespace
        missing = []; seen = 0
        for rel, src, mask, strings in self.files:
            for t in strings:
                v = t["value"].replace("\\", "/")
                prefix = "mods/%s/" % ns
                if v.startswith(prefix):
                    seen += 1
                    rest = v[len(prefix):]
                    if rest and not (self.moddir / rest).is_file():
                        missing.append("%s:%d -> %s" % (rel, t["line"], v))
        if missing:
            self.add("WARN", "resource path(s) do not exist under this mod: " + "; ".join(missing[:10]))
        elif seen:
            self.add("PASS", "all %d mods/%s/... string resource paths exist under the mod directory" % (seen, ns))


def main():
    ap = argparse.ArgumentParser(description="Static preflight for a NecroDancer/Synchrony mod (not a game test)")
    ap.add_argument("moddir")
    ap.add_argument("--strict", action="store_true", help="warnings fail the check")
    ap.add_argument("--json", action="store_true", help="print JSON instead of text")
    args = ap.parse_args()
    d = Path(args.moddir).expanduser().resolve()
    if not d.is_dir():
        sys.exit("not a directory: %s" % d)
    c = ModCheck(d)
    if c.load():
        c.check_settings()
        c.check_components()
        c.check_resources()
    if args.json:
        print(json.dumps({"moddir": str(d), "namespace": c.namespace, "findings": [f.__dict__ for f in c.findings]}, indent=2, ensure_ascii=False))
    else:
        print("NecroDancer mod preflight — %s" % d)
        for f in c.findings:
            print(f.render())
    errors = sum(f.level == "ERROR" for f in c.findings)
    warns = sum(f.level == "WARN" for f in c.findings)
    print("SUMMARY errors=%d warnings=%d" % (errors, warns))
    print("LIMITS: static text scan only — it cannot prove the setting appears in the menu, the mod loads, or gameplay works. After install+enable+full restart use scripts/enable_diagnostic.py and the live checks in references/troubleshooting.md.")
    return 1 if errors or (args.strict and warns) else 0


if __name__ == "__main__":
    raise SystemExit(main())
