#!/usr/bin/env python3
"""Offline dictionary for the official-certified Crypt of the NecroDancer Wiki.

Reads the snapshot built by fetch_wiki.py:
  data/necrodancer_wiki_pages.jsonl.gz   clean text, all page-bearing namespaces
  data/necrodancer_wiki_meta.json        snapshot metadata and redirect aliases
  data/necrodancer_wiki_categories.json  category members + reverse category map
No network, no third-party dependencies.

Examples:
  python scripts/wiki.py search "King Conga" --limit 5
  python scripts/wiki.py show "King Conga"
  python scripts/wiki.py show "https://necrodancer.miraheze.org/wiki/NecroDancer_Wiki:About"
  python scripts/wiki.py show "Item Chances" --grep "chest|shop" --max-chars 20000
  python scripts/wiki.py list "^Boss"
  python scripts/wiki.py stats

Evidence boundary: this is the user-confirmed official-certified, first-hand
NecroDancer Wiki snapshot (CC BY-SA 4.0) — a trusted gameplay/content source.
For exact Synchrony API names/defaults use docs.py, then source.py; a game run
is still the final oracle. Cite the printed URL and page title.

  python scripts/wiki.py lookup "king conga"
  python scripts/wiki.py toc "Sub-beat timing" --grep trapdoor
  python scripts/wiki.py show "Sub-beat timing" --section "Trapdoors as Aria/Coda + Food"
"""
from __future__ import annotations

import argparse
import gzip
import json
import re
import sys
import urllib.parse
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))
from sectiontext import parse_sections, find_sections, heading_titles

HERE = Path(__file__).resolve().parent.parent
DATA = HERE / "data"
PAGES_FILE = DATA / "necrodancer_wiki_pages.jsonl.gz"
META_FILE = DATA / "necrodancer_wiki_meta.json"
NS_LABEL = {0: "article", 1: "talk", 2: "user", 3: "user talk", 4: "project", 6: "file",
            8: "mediawiki", 10: "template", 11: "template talk", 14: "category", 828: "module",
            3000: "guide", 3002: "fun"}
CATEGORIES_FILE = DATA / "necrodancer_wiki_categories.json"


def _utf8_stdout():
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass


def load_meta():
    return json.loads(META_FILE.read_text(encoding="utf-8"))


def load_category_index():
    if not CATEGORIES_FILE.exists():
        return None
    return json.loads(CATEGORIES_FILE.read_text(encoding="utf-8"))


def load_pages():
    loads = json.loads
    with gzip.open(PAGES_FILE, "rt", encoding="utf-8") as f:
        return [loads(line) for line in f if line.strip()]


def flat(s: str) -> str:
    return re.sub(r"\s+", " ", s or "").strip()


def snippet(body: str, rx: re.Pattern, context: int) -> str:
    ft = flat(body)
    m = rx.search(ft)
    if not m:
        return ft[: context * 2] + ("..." if len(ft) > context * 2 else "")
    a = max(0, m.start() - context)
    b = min(len(ft), m.end() + context)
    return ("..." if a else "") + ft[a:b] + ("..." if b < len(ft) else "")


def alias_index(meta):
    """Return (aliases_by_target_casefold, alias_lookup_casefold)."""
    by_target = {}
    lookup = {}
    for a in meta.get("redirects", []):
        frm, to = a.get("from", ""), a.get("to", "")
        by_target.setdefault(to.split("#", 1)[0].strip().casefold(), []).append(frm)
        lookup[frm.casefold()] = to
    return by_target, lookup


def _title_key(s: str) -> str:
    return (s or "").replace("_", " ").strip().casefold()


def _normalize_show_arg(s: str) -> str:
    s = (s or "").strip()
    if "/wiki/" in s:
        path = urllib.parse.urlsplit(s).path
        if "/wiki/" in path:
            s = urllib.parse.unquote(path.split("/wiki/", 1)[1])
    return _title_key(s)


def best_section(text: str, rx: re.Pattern):
    """Return the smallest matching heading section (heading hit beats body hit)."""
    scored = []
    for sec in parse_sections(text):
        heading_hit = bool(rx.search(sec["title"]))
        if heading_hit or rx.search(text[sec["start"]:sec["end"]]):
            scored.append((0 if heading_hit else 1, sec["chars"], sec["start"], sec))
    if not scored:
        return None
    scored.sort(key=lambda t: (t[0], t[1], t[2]))
    return scored[0][3]


def cmd_search(args) -> int:
    pages = load_pages()
    meta = load_meta()
    by_target, alias_lookup = alias_index(meta)
    try:
        rx = re.compile(args.pattern, re.I)
    except re.error as e:
        sys.exit("Bad regular expression: " + str(e))
    q = args.pattern.casefold()
    scored = []
    for r in pages:
        if args.ns is not None and r.get("ns") != args.ns:
            continue
        title, body = r.get("title", ""), r.get("text", "")
        th = rx.search(title)
        bh = rx.search(body)
        ah = [a for a in by_target.get(title.casefold(), []) if rx.search(a)]
        if not (th or bh or ah):
            continue
        score = 0
        if title.casefold() == q:
            score += 500
        elif title.casefold().startswith(q):
            score += 150
        if th:
            score += 60
        if ah:
            score += 30
        if bh:
            score += 20 + min(40, 3 * sum(1 for _ in rx.finditer(body)))
            heading_hit = any(rx.search(heading) for heading in heading_titles(body))
            if not heading_hit and rx.search("(lead)"):
                # Only the synthetic level-0 heading can add the title bonus
                # without a real heading match; resolve that rare case exactly.
                lead_sec = best_section(body, rx)
                heading_hit = lead_sec is not None and bool(rx.search(lead_sec["title"]))
            if heading_hit:
                score += 15
        scored.append((score, r, bh, ah))
    scored.sort(key=lambda x: (-x[0], x[1]["title"].casefold()))
    for i, (score, r, bh, ah) in enumerate(scored[: args.limit], 1):
        sec = best_section(r.get("text", ""), rx) if bh else None
        print("#%d [%s] %s  (%s chars)" % (i, NS_LABEL.get(r.get("ns"), str(r.get("ns"))), r["title"], r.get("chars", len(r.get("text", "")))))
        if ah:
            print("   aliases: " + ", ".join(ah[:6]))
        if sec is not None:
            print("   section: [L%d] %s (%d chars)" % (sec["level"], sec["title"], sec["chars"]))
            print("   narrow: python scripts/wiki.py show \"%s\" --section \"%s\"" % (r["title"].replace('"', '\\"'), sec["title"].replace('"', '\\"')))
        if bh:
            hit_text = r["text"][sec["start"]:sec["end"]] if sec is not None else r.get("text", "")
            print("   " + snippet(hit_text, rx, args.context))
        else:
            first = flat(r.get("text", ""))[: args.context * 2]
            print("   " + first + ("..." if len(flat(r.get("text", ""))) > len(first) else ""))
        print("   show: python scripts/wiki.py show \"%s\"" % r["title"].replace('"', '\\"'))
    # Redirects to a page outside the snapshot (e.g. Special:/Template:) get a hint.
    existing = {r["title"].casefold() for r in pages}
    dangling = []
    for frm, to in alias_lookup.items():
        if rx.search(frm) and to.split("#", 1)[0].strip().casefold() not in existing:
            dangling.append((frm, to))
    if dangling:
        print("--- redirect aliases with a target outside this snapshot:")
        for frm, to in dangling[: min(20, args.limit)]:
            print("  %s -> %s" % (frm, to))
    print("--- %d matching pages; showing %d" % (len(scored), min(len(scored), args.limit)))
    snap = meta.get("snapshotDate", "?")
    print("=== Official-certified NecroDancer Wiki snapshot %s (CC BY-SA 4.0). For exact Synchrony API signatures use docs.py/source.py. ===" % snap)
    if scored:
        print("URL: " + (scored[0][1].get("url") or ""))
    return 0 if scored else 1


def cmd_show(args) -> int:
    pages = load_pages()
    meta = load_meta()
    _by_target, lookup = alias_index(meta)
    q = _normalize_show_arg(args.title)
    if not q:
        sys.exit("Empty title.")
    exact = [r for r in pages if r["title"].casefold() == q]
    via = ""
    if not exact and q in lookup:
        to = lookup[q]
        to_key = to.split("#", 1)[0].strip().casefold()
        exact = [r for r in pages if r["title"].casefold() == to_key]
        via = "redirect: " + to + "\n"
    if not exact:
        if q in lookup:
            print("Redirect alias %r -> %r: the target is not a page in this snapshot." % (args.title.strip(), lookup[q]))
            print("Try: python scripts/wiki.py search <regex>")
        hits = [r for r in pages if q in r["title"].casefold()]
        if not hits:
            if q not in lookup:
                print("No page title contains %r." % args.title)
            if q not in lookup:
                print("Try: python scripts/wiki.py search <regex>   (e.g. search \"cong|king\")")
            return 1
        if len(hits) > 1 and not args.all:
            print("%d page titles match %r:" % (len(hits), args.title))
            for r in hits[:30]:
                print("  " + r["title"])
            print("Pass a longer title substring (or --all).")
            return 2
        exact = hits
    for r in (exact if args.all else exact[:1]):
        text = r.get("text") or ""
        if args.section:
            section_matches = find_sections(parse_sections(text), args.section)
            if not section_matches:
                print("No section heading in %r contains %r. Try: python scripts/wiki.py toc %r" % (r["title"], args.section, r["title"]))
                return 1
            if len(section_matches) > 1 and not args.all:
                print("%d sections match %r in %s:" % (len(section_matches), args.section, r["title"]))
                for sec in section_matches[:30]:
                    print("  L%d %s (%d chars)" % (sec["level"], sec["title"], sec["chars"]))
                print("Pass a longer --section string (or --all).")
                return 2
            chosen = section_matches if args.all else section_matches[:1]
            text = "\n\n".join(text[s["start"]:s["end"]].strip("\n") for s in chosen)
        print("### " + r["title"])
        print("[%s] snapshot %s | %s chars | %s" % (NS_LABEL.get(r.get("ns"), r.get("ns")), meta.get("snapshotDate", "?"), r.get("chars", len(text)), r.get("url", "")))
        if via:
            print(via.strip())
        if args.section:
            print("section: %s (%d chars shown from %s total)" % (args.section, len(text), r.get("chars", len(text))))
        if not text:
            print("(empty text body: this page is a category shell or image-only gallery; use search for nearby article text)")
        if args.grep:
            try:
                rx = re.compile(args.grep, re.I)
            except re.error as e:
                sys.exit("Bad --grep regular expression: " + str(e))
            text = "\n".join(line for line in text.splitlines() if rx.search(line))
        print(text[: args.max_chars])
        if len(text) > args.max_chars:
            print("[truncated at %d of %d chars; use --section, --grep, --max-chars, or --all]" % (args.max_chars, len(text)))
        cats_here = r.get("categories") or []
        if cats_here and not args.section:
            print("\nCategories: " + " | ".join(cats_here))
        if r.get("ns") == 14 and not args.section:
            idx = load_category_index() or {}
            mem = (idx.get("categories") or {}).get(r["title"], [])
            if mem:
                print("\n=== Direct members (%d) ===" % len(mem))
                for m in mem[:200]:
                    print("[%s] %s" % (m.get("type", "page"), m.get("title", "")))
                if len(mem) > 200:
                    print("... use wiki.py category %s --limit %d for the rest" % (r["title"], len(mem)))
        print("URL: " + (r.get("url") or ""))
    print("=== Official-certified NecroDancer Wiki snapshot %s (CC BY-SA 4.0). ===" % meta.get("snapshotDate", "?"))
    return 0

def _q(s: str) -> str:
    return "\"" + s.replace("\"", "\\\"") + "\""


def cmd_toc(args) -> int:
    pages = load_pages()
    _by_target, lookup = alias_index(load_meta())
    q = _normalize_show_arg(args.title)
    exact = [r for r in pages if r["title"].casefold() == q]
    if not exact and q in lookup:
        to_key = lookup[q].split("#", 1)[0].strip().casefold()
        exact = [r for r in pages if r["title"].casefold() == to_key]
    if not exact:
        hits = [r for r in pages if q in r["title"].casefold()]
        if not hits:
            print("No page title contains %r. Use wiki.py lookup or wiki.py search." % args.title)
            return 1
        if len(hits) > 1:
            print("%d page titles match %r:" % (len(hits), args.title))
            for r in hits[:30]:
                print("  " + r["title"])
            print("Pass a longer title.")
            return 2
        exact = hits
    r = exact[0]
    all_sections = parse_sections(r.get("text") or "")
    secs = all_sections
    if args.grep:
        try:
            rx = re.compile(args.grep, re.I)
        except re.error as e:
            sys.exit("Bad --grep regular expression: " + str(e))
        secs = [s for s in all_sections if rx.search(s["title"])]
    n_heads = sum(1 for s in all_sections if s["level"] > 0)
    print("### %s - section outline (%d headings beside the lead)" % (r["title"], n_heads))
    print("Read one: python scripts/wiki.py show %s --section \"<heading>\"" % _q(r["title"]))
    for s in secs[: args.limit]:
        indent = "  " * max(0, s["level"] - 1)
        tag = "LEAD" if s["level"] == 0 else "L%d" % s["level"]
        print("%s%s  %s  (%d chars)" % (indent, tag, s["title"], s["chars"]))
    if len(secs) > args.limit:
        print("... showing %d of %d; raise --limit" % (args.limit, len(secs)))
    print("URL: " + (r.get("url") or ""))
    return 0


def cmd_lookup(args) -> int:
    pages = load_pages()
    meta = load_meta()
    q = _normalize_show_arg(args.query)
    if not q:
        sys.exit("Empty query.")
    redirects = meta.get("redirects") or []
    exact_pages = [r for r in pages if r["title"].casefold() == q]
    exact_aliases = [a for a in redirects if _title_key(a.get("from", "")) == q]
    print("### title lookup (titles and redirect aliases only; page text is not searched): %s" % args.query)
    if exact_pages:
        for r in exact_pages:
            print("PAGE   %s  [%s]  %s chars" % (r["title"], NS_LABEL.get(r.get("ns"), r.get("ns")), r.get("chars", len(r.get("text", "")))))
            print("  show: python scripts/wiki.py show %s" % _q(r["title"]))
            print("  toc:  python scripts/wiki.py toc %s" % _q(r["title"]))
    for a in exact_aliases[: args.limit]:
        print("ALIAS  %s -> %s" % (a.get("from", ""), a.get("to", "")))
    if exact_pages or exact_aliases:
        return 0
    hits = []
    for r in pages:
        if q in r["title"].casefold():
            hits.append("PAGE   %s  (%s chars)" % (r["title"], r.get("chars", len(r.get("text", "")))))
    for a in redirects:
        if q in a.get("from", "").casefold():
            hits.append("ALIAS  %s -> %s" % (a.get("from", ""), a.get("to", "")))
    if hits:
        for line in hits[: args.limit]:
            print(line)
        print("--- %d partial title/alias matches; showing %d. Use a longer query or wiki.py search for page text." % (len(hits), min(len(hits), args.limit)))
        return 0
    print("No page title or redirect alias contains %r. Use: python scripts/wiki.py search <regex> --ns 0" % args.query)
    return 1


def cmd_category(args) -> int:
    idx = load_category_index()
    if not idx:
        sys.exit("Category index missing. Rebuild with scripts/fetch_wiki.py.")
    cats = idx.get("categories") or {}
    if args.of:
        q = args.of.strip().casefold()
        hit = next((t for t in (idx.get("pages") or {}) if t.casefold() == q), None)
        if hit is None:
            print("No indexed category memberships for page %r." % args.of)
            return 1
        print("### Categories of " + hit)
        for c in idx["pages"][hit]:
            print(c)
        return 0
    if not args.name:
        sys.exit("Provide a category name (e.g. Enemies) or --of PAGE.")
    q = args.name.strip()
    if not q.casefold().startswith("category:"):
        q = "Category:" + q
    exact = next((k for k in cats if k.casefold() == q.casefold()), None)
    if exact is None:
        hits = [k for k in cats if q.casefold() in k.casefold()]
        if not hits:
            print("No indexed category title contains %r." % args.name)
            return 1
        print("Category titles matching %r:" % args.name)
        for h in hits:
            print("  " + h)
        print("Pass a longer name or `wiki.py list ^Category:`.")
        return 2
    members = cats.get(exact, [])
    if args.kind:
        members = [m for m in members if m.get("type") == args.kind]
    print("### " + exact)
    print("%d direct members (kind: %s)" % (len(members), args.kind or "all"))
    for m in members[: args.limit]:
        print("[%s] %s  (ns %s)" % (m.get("type", "page"), m.get("title", ""), m.get("ns")))
    if len(members) > args.limit:
        print("... showing %d of %d; raise --limit" % (args.limit, len(members)))
    return 0


def cmd_list(args) -> int:
    pages = load_pages()
    try:
        rx = re.compile(args.pattern or ".", re.I)
    except re.error as e:
        sys.exit("Bad regular expression: " + str(e))
    n = 0
    for r in pages:
        if args.ns is not None and r.get("ns") != args.ns:
            continue
        if rx.search(r["title"]):
            print(r["title"])
            n += 1
            if n >= args.limit:
                break
    print("--- listed %d titles (limit %d)" % (n, args.limit))
    return 0 if n else 1


def cmd_stats(args) -> int:
    meta = load_meta()
    pages = load_pages()
    by = {}
    chars = {}
    for r in pages:
        ns = r.get("ns", 0)
        by[ns] = by.get(ns, 0) + 1
        chars[ns] = chars.get(ns, 0) + r.get("chars", 0)
    print("NecroDancer Wiki offline dictionary")
    print("  schema:      " + str(meta.get("schema")))
    print("  snapshot:    " + str(meta.get("snapshotDate")) + " (fetchedAt " + str(meta.get("fetchedAt")) + ")")
    print("  source:      " + str(meta.get("source")))
    print("  about page:  " + str(meta.get("aboutPage")))
    print("  pages:       %d  |  text chars: %s  |  gzip bytes: %s" % (len(pages), format(meta.get("totalTextChars", 0), ","), meta.get("pagesBytes")))
    print("  by namespace: " + ", ".join("%s %s=%d/%s chars" % (NS_LABEL.get(n, str(n)), n, by[n], format(chars[n], ",")) for n in sorted(by)))
    print("  redirects:   %d  |  fetch errors: %d  |  empty text pages: %d" % (meta.get("redirectsCount", 0), len(meta.get("fetchErrors", [])), len(meta.get("emptyTextPages", []))))
    print("  categories:  %s categories | %s member records | index sha256 %s" % (meta.get("categoryCount", 0), meta.get("categoryMemberEdges", 0), meta.get("categoryIndexSha256", "n/a")))
    print("  sha256:      " + str(meta.get("pagesSha256")))
    print("  license:     " + str((meta.get("license") or {}).get("text", "see wiki")))
    print("  note:        " + str(meta.get("note")))
    return 0


def main(argv=None) -> int:
    _utf8_stdout()
    ap = argparse.ArgumentParser(description="Offline dictionary for the official-certified Crypt of the NecroDancer Wiki. For Synchrony API signatures use docs.py/source.py.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("search", help="ranked regex search across page titles, bodies, and redirect aliases")
    s.add_argument("pattern")
    s.add_argument("--limit", type=int, default=10)
    s.add_argument("--context", type=int, default=110)
    s.add_argument("--ns", type=int, default=None, help="limit to namespace number (0 article, 4 project, 14 category, 828 Module, 3000 Guide, 3002 Fun, 6 File, 10 Template)")
    s.set_defaults(func=cmd_search)
    s = sub.add_parser("show", help="print one page by title, URL, redirect title, or title substring")
    s.add_argument("title")
    s.add_argument("--max-chars", type=int, default=12000)
    s.add_argument("--grep", help="print only lines matching this regex")
    s.add_argument("--section", metavar="NAME", help="print only the matching heading section (case-insensitive substring; use wiki.py toc TITLE to see headings)")
    s.add_argument("--all", action="store_true", help="print all matching pages or sections when ambiguous")
    s.set_defaults(func=cmd_show)
    s = sub.add_parser("lookup", help="resolve a title or redirect alias to candidate pages without reading page text")
    s.add_argument("query")
    s.add_argument("--limit", type=int, default=12)
    s.set_defaults(func=cmd_lookup)
    s = sub.add_parser("toc", help="print a page heading outline (level, title, section chars)")
    s.add_argument("title")
    s.add_argument("--grep", help="hide headings not matching this regex")
    s.add_argument("--limit", type=int, default=200)
    s.set_defaults(func=cmd_toc)
    s = sub.add_parser("category", help="show a category's direct members, or the categories of a page with --of")
    s.add_argument("name", nargs="?")
    s.add_argument("--of", metavar="PAGE", help="instead: list categories containing this page")
    s.add_argument("--kind", choices=["page", "subcat", "file"], default=None)
    s.add_argument("--limit", type=int, default=200)
    s.set_defaults(func=cmd_category)
    s = sub.add_parser("list", help="list page titles matching a regex")
    s.add_argument("pattern", nargs="?")
    s.add_argument("--limit", type=int, default=80)
    s.add_argument("--ns", type=int, default=None)
    s.set_defaults(func=cmd_list)
    s = sub.add_parser("stats", help="snapshot provenance, counts and namespaces")
    s.set_defaults(func=cmd_stats)
    args = ap.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
