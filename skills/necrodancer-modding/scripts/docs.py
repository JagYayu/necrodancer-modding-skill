#!/usr/bin/env python3
"""Offline lookup for the Synchrony (Crypt of the NecroDancer) Lua API manual.

Data is a gzip of MkDocs search_index.json captured 2026-12-18.
No network, no third-party dependencies.

Examples:
  python docs.py search "CustomEntities.extend" --limit 5
  python docs.py search "itemPoolChest" --limit 8
  python docs.py show "modules/necro.game.item.ItemGeneration/#enum-Pool"
  python docs.py list "necro.game.data.item."

  python docs.py lookup "itemPoolChest"
  python docs.py toc "modules/necro.game.item.ItemGeneration/" --grep Pool
  python docs.py show "modules/necro.game.item.ItemGeneration/" --section "ItemGeneration.Pool"
"""
from __future__ import annotations

import argparse
import gzip
import html
import json
import re
import sys
from pathlib import Path

BASE_URL = "https://vortexbuffer.com/synchrony/docs/"
HERE = Path(__file__).resolve().parent.parent

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sectiontext import parse_sections, find_sections

BLOCK_END = re.compile(r"</(?:p|div|li|tr|h[1-6]|pre|table|ul|ol)>", re.I)
BR = re.compile(r"<br\s*/?>", re.I)
TAG = re.compile(r"<[^>]+>")


def find_index() -> Path:
    for p in (HERE / "data" / "synchrony_search_index.json.gz",
              HERE / "data" / "synchrony_search_index.json"):
        if p.is_file():
            return p
    sys.exit("Cannot find data/synchrony_search_index.json.gz next to scripts/")


def load_docs():
    p = find_index()
    if p.suffix == ".gz":
        with gzip.open(p, "rt", encoding="utf-8") as f:
            data = json.load(f)
    else:
        data = json.loads(p.read_text(encoding="utf-8"))
    return data["docs"]


def load_pages():
    """The converted page-level cache, when present (lookup is offline)."""
    for p in (HERE / "data" / "synchrony_docs_pages.jsonl.gz",
              HERE / "data" / "synchrony_docs_pages.jsonl"):
        if p.is_file():
            op = gzip.open if p.suffix == ".gz" else open
            with op(p, "rt", encoding="utf-8") as f:
                return {r["location"]: r for r in (json.loads(line) for line in f if line.strip())}
    return {}


def plain(value: str) -> str:
    """Turn the HTML fragment stored in the index into line-oriented plain text."""
    s = value or ""
    s = BR.sub("\n", s)
    s = BLOCK_END.sub("\n", s)
    s = TAG.sub(" ", s)
    s = html.unescape(s)
    lines = []
    for line in s.splitlines():
        line = " ".join(line.split())
        if line:
            lines.append(line)
    return "\n".join(lines)


def one_line(s: str) -> str:
    return " ".join(s.split())


def snippet(body: str, rx: re.Pattern, context: int) -> str:
    flat = one_line(body)
    m = rx.search(flat)
    if not m:
        return flat[: context * 2] + ("..." if len(flat) > context * 2 else "")
    a = max(0, m.start() - context)
    b = min(len(flat), m.end() + context)
    out = flat[a:b]
    return ("..." if a else "") + out + ("..." if b < len(flat) else "")


def _norm_location(value: str) -> str:
    arg = (value or "").strip().replace("\\", "/")
    if arg.startswith(BASE_URL):
        arg = arg[len(BASE_URL):]
    return arg


def _quote(s: str) -> str:
    return '"' + (s or "").replace('"', '\\"') + '"'


def pick_section(text, sections, rx):
    best = None
    best_key = None
    for sec in sections:
        if sec["level"] == 0:
            continue
        in_title = bool(rx.search(sec["title"]))
        if not in_title and not rx.search(text, sec["start"], sec["end"]):
            continue
        key = (0 if in_title else 1, sec["chars"], sec["start"])
        if best_key is None or key < best_key:
            best_key = key
            best = sec
    return best


def cmd_search(args) -> int:
    docs = load_docs()
    pages = None
    try:
        rx = re.compile(args.pattern, re.I)
    except re.error as e:
        sys.exit(f"Bad regular expression: {e}")
    scored = []
    sec_cache = {}
    for d in docs:
        title = d.get("title") or ""
        loc = d.get("location") or ""
        body = plain(d.get("text") or "")
        t_hit = rx.search(title)
        l_hit = rx.search(loc)
        body_count = sum(1 for _ in rx.finditer(body))
        if not (t_hit or l_hit or body_count):
            continue
        score = (50 if t_hit else 0) + (10 if l_hit else 0) + min(10, body_count) * 3
        page_loc = loc.split("#", 1)[0]
        if pages is None:
            pages = load_pages()
        page = pages.get(page_loc)
        sec = None
        if page:
            if page_loc not in sec_cache:
                sec_cache[page_loc] = parse_sections(page.get("text") or "")
            sec = pick_section(page.get("text") or "", sec_cache[page_loc], rx)
        if sec and rx.search(sec["title"]):
            score += 15
        scored.append((score, loc, title, body, sec))
    scored.sort(key=lambda x: (-x[0], x[1]))
    for i, (score, loc, title, body, sec) in enumerate(scored[: args.limit], 1):
        print(f"#{i} {loc} | {title}")
        if sec:
            page_loc = loc.split("#", 1)[0]
            print(f"   section: [L{sec['level']}] {sec['title']} ({sec['chars']} chars)")
            print(f"   read: python docs.py show {_quote(page_loc)} --section {_quote(sec['title'])}")
        else:
            print(f"   read: python docs.py show {_quote(loc)}")
        hit = snippet(body, rx, args.context)
        if not hit:
            hit = "(no text body in this index entry; use show on the location)"
        print("   " + hit)
    print(f"--- {len(scored)} matching entries; showing {min(len(scored), args.limit)}")
    print("URL: " + BASE_URL + (scored[0][1] if scored else ""))
    return 0 if scored else 1

def cmd_show(args) -> int:
    loc_arg = _norm_location(args.location)
    page_loc = loc_arg.split("#", 1)[0]
    pages = load_pages()
    # A page-level location gets the full cleaned article converted from the
    # docs site. An exact #anchor keeps the fine-grained search-index entry.
    # --section always uses the page-level text so headings exist.
    if args.page or args.section or (page_loc == loc_arg and page_loc in pages):
        exact = pages.get(page_loc)
        if exact is None:
            hits = [k for k in pages if page_loc and page_loc in k]
            if len(hits) == 1:
                exact = pages[hits[0]]
            elif hits:
                print(f"{len(hits)} pages match {page_loc!r}:")
                for k in hits[:30]:
                    print("  " + k)
                print("Pass a longer location.")
                return 2
        if exact is not None:
            text = exact.get("text") or ""
            total_len = len(text)
            if args.section:
                secs = find_sections(parse_sections(text), args.section)
                if not secs:
                    print(f"No section heading in {exact.get('location', page_loc)!r} contains {args.section!r}. Try: python docs.py toc {_quote(exact.get('location', page_loc))}")
                    return 1
                if len(secs) > 1 and not args.all:
                    print(f"{len(secs)} sections match {args.section!r} in {exact.get('location', page_loc)}:")
                    for sec in secs[:30]:
                        print(f"  L{sec['level']} {sec['title']} ({sec['chars']} chars)")
                    print("Pass a longer --section substring (or --all).")
                    return 2
                chosen = secs if args.all else secs[:1]
                text = "\n\n".join(text[s["start"]:s["end"]].strip("\n") for s in chosen)
            selected_len = len(text)
            if args.grep:
                try:
                    rx = re.compile(args.grep, re.I)
                except re.error as e:
                    sys.exit(f"Bad --grep regular expression: {e}")
                text = "\n".join(line for line in text.splitlines() if rx.search(line))
            print("### " + exact.get("location", page_loc))
            print(exact.get("title", ""))
            if args.section:
                print(f"section: {args.section} ({selected_len} chars shown from {total_len} total)")
            print(text[: args.max_chars])
            if len(text) > args.max_chars:
                print(f"[truncated at {args.max_chars} of {len(text)} chars; use --section, --grep, --max-chars, or a finer anchor]")
            print("URL: " + (exact.get("url") or BASE_URL + exact.get("location", "")))
            return 0
        if args.page or args.section:
            sys.exit(f"No converted page contains {page_loc!r}")
    docs = load_docs()
    exact = [d for d in docs if (d.get("location") or "") == args.location]
    hits = exact or [d for d in docs if args.location in (d.get("location") or "")]
    if not hits:
        sys.exit(f"No document location contains {args.location!r}")
    if len(hits) > 1 and not args.all:
        print(f"{len(hits)} locations match {args.location!r}:")
        for d in hits[:30]:
            print("  " + d.get("location", ""))
        print("Pass a longer location substring (or --all), or use --page for the full page.")
        return 2
    for d in (hits if args.all else hits[:1]):
        print("### " + d.get("location", ""))
        print(d.get("title", ""))
        text = plain(d.get("text") or "")
        if not text:
            print("(no body text in this search-index entry; its title/location may still identify a symbol. Check the Lua dump.)")
        if args.grep:
            try:
                rx = re.compile(args.grep, re.I)
            except re.error as e:
                sys.exit(f"Bad --grep regular expression: {e}")
            text = "\n".join(line for line in text.splitlines() if rx.search(line))
        print(text[: args.max_chars])
        if len(text) > args.max_chars:
            print(f"[truncated at {args.max_chars} of {len(text)} chars; use a more specific anchor or --grep/--max-chars]")
        print("URL: " + BASE_URL + d.get("location", ""))
        if page_loc in pages:
            print("Full converted page: docs.py show " + page_loc)
    return 0

def cmd_toc(args) -> int:
    pages = load_pages()
    loc_arg = _norm_location(args.location).split("#", 1)[0]
    exact = pages.get(loc_arg)
    if exact is None:
        hits = sorted(k for k in pages if loc_arg and loc_arg in k)
        if not hits:
            cq = loc_arg.casefold()
            hits = sorted(k for k, r in pages.items() if cq and (cq in k.casefold() or cq in (r.get("title") or "").casefold()))
        if not hits:
            print(f"No converted API page matches {args.location!r}. Try: docs.py list <regex> --pages-only")
            return 1
        if len(hits) > 1:
            print(f"{len(hits)} API pages match {args.location!r}:")
            for k in hits[:30]:
                print("  " + k + " | " + (pages[k].get("title") or ""))
            print("Pass a longer location.")
            return 2
        exact = pages[hits[0]]
    text = exact.get("text") or ""
    all_sections = parse_sections(text)
    secs = all_sections
    if args.grep:
        try:
            rx = re.compile(args.grep, re.I)
        except re.error as e:
            sys.exit(f"Bad --grep regular expression: {e}")
        secs = [s for s in all_sections if rx.search(s["title"])]
    n_heads = sum(1 for s in all_sections if s["level"] > 0)
    print("### " + exact.get("location", "") + " | " + (exact.get("title") or ""))
    print(f"{n_heads} headings | {len(text)} chars")
    print(f"Read one: python docs.py show {_quote(exact.get('location', ''))} --section \"<heading>\"")
    for s in secs[: args.limit]:
        indent = "  " * max(0, s["level"] - 1)
        tag = "LEAD" if s["level"] == 0 else f"L{s['level']}"
        print(f"{indent}{tag}  {s['title']}  ({s['chars']} chars)")
    if len(secs) > args.limit:
        print(f"... showing {args.limit} of {len(secs)}; raise --limit")
    print("URL: " + (exact.get("url") or BASE_URL + exact.get("location", "")))
    return 0


def cmd_lookup(args) -> int:
    docs = load_docs()
    pages = load_pages()
    q = (args.query or "").strip().casefold()
    if not q:
        sys.exit("Empty query.")
    page_hits = [(loc, r) for loc, r in pages.items() if q in loc.casefold() or q in (r.get("title") or "").casefold()]
    page_hits.sort(key=lambda kv: (0 if q in (kv[1].get("title") or "").casefold() else 1, len(kv[0]), kv[0]))
    sec_hits = [d for d in docs if "#" in (d.get("location") or "") and q in (d.get("title") or "").casefold()]
    sec_hits.sort(key=lambda d: (0 if (d.get("title") or "").casefold() == q else 1, len(d.get("title") or ""), d.get("location") or ""))
    print(f"### API title lookup: {args.query} (headings/page titles only; page text is not searched)")
    budget = args.limit
    shown = 0
    if page_hits:
        print(f"PAGES ({len(page_hits)}):")
        for loc, r in page_hits[:budget]:
            print(f"  {loc} | {r.get('title') or ''} | {len(r.get('text') or '')} chars")
            print(f"    toc:  python docs.py toc {_quote(loc)}")
            print(f"    show: python docs.py show {_quote(loc)}")
            budget -= 1
            shown += 1
    if sec_hits and budget > 0:
        print(f"ANCHOR HEADINGS ({len(sec_hits)}):")
        for d in sec_hits[:budget]:
            print(f"  {d.get('location')} | {d.get('title') or ''}")
            print(f"    show: python docs.py show {_quote(d.get('location') or '')}")
            budget -= 1
            shown += 1
    total = len(page_hits) + len(sec_hits)
    if total == 0:
        print(f"No page title or heading contains {args.query!r}. Use: python docs.py search <regex> --limit 8")
        return 1
    if total > shown:
        print(f"--- {total} title hits; showing {shown}. Pass a longer query or use docs.py search.")
    return 0




def cmd_list(args) -> int:
    docs = load_docs()
    rx = re.compile(args.pattern or ".", re.I)
    n = 0
    for d in docs:
        loc = d.get("location") or ""
        if rx.search(loc) or rx.search(d.get("title") or ""):
            if args.pages_only and "#" in loc:
                continue
            print(loc)
            n += 1
            if n >= args.limit:
                break
    print(f"--- listed {n} locations (limit {args.limit})")
    return 0 if n else 1


def main() -> int:
    ap = argparse.ArgumentParser(description="Offline Synchrony API manual lookup")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("search", help="ranked full-text/regex search")
    s.add_argument("pattern")
    s.add_argument("--limit", type=int, default=8)
    s.add_argument("--context", type=int, default=110)
    s.set_defaults(func=cmd_search)
    s = sub.add_parser("show", help="print a page or anchor by exact/substring location")
    s.add_argument("location")
    s.add_argument("--max-chars", type=int, default=12000)
    s.add_argument("--grep", help="print only lines matching this regex")
    s.add_argument("--all", action="store_true", help="print every matching location")
    s.add_argument("--page", action="store_true", help="show the converted full page (strip any #anchor)")
    s.add_argument("--section", metavar="NAME", help="with a page location, print only the matching heading section (see docs.py toc LOCATION)")
    s.set_defaults(func=cmd_show)
    s = sub.add_parser("lookup", help="resolve page titles and anchor headings without page-body output")
    s.add_argument("query")
    s.add_argument("--limit", type=int, default=20)
    s.set_defaults(func=cmd_lookup)
    s = sub.add_parser("toc", help="print a page heading outline")
    s.add_argument("location")
    s.add_argument("--grep", help="hide headings not matching this regex")
    s.add_argument("--limit", type=int, default=200)
    s.set_defaults(func=cmd_toc)
    s = sub.add_parser("list", help="list locations/titles matching a regex")
    s.add_argument("pattern", nargs="?")
    s.add_argument("--limit", type=int, default=80)
    s.add_argument("--pages-only", action="store_true")
    s.set_defaults(func=cmd_list)
    args = ap.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
