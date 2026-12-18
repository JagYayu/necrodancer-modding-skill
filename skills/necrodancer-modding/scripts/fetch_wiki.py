#!/usr/bin/env python3
"""Build the offline Crypt of the NecroDancer wiki dictionary.

Network builder (stdlib only) for scripts/wiki.py. It enumerates every page-bearing
namespace through the MediaWiki Action API, fetches rendered HTML for every
non-redirect article, removes wiki chrome/navigation templates, stores clean
text plus redirect aliases in gzip JSONL.

Examples:
  python scripts/fetch_wiki.py                      # full refresh
  python scripts/fetch_wiki.py --limit 3 --out /tmp/wiki-smoke
  python scripts/fetch_wiki.py --workers 4 --namespaces 0,1,2,3,4,6,8,10,11,14,828,3000,3002

The generated offline files live in data/ and wiki.py reads them without network.
The wiki is the user-confirmed officially certified first-hand NecroDancer reference.
For exact API signatures, use the Synchrony API manual, then Lua.
"""
from __future__ import annotations

import argparse
import concurrent.futures
import gzip
import hashlib
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path

SITE = "https://necrodancer.miraheze.org"
API = SITE + "/w/api.php"
ABOUT_URL = SITE + "/wiki/NecroDancer_Wiki:About"
USER_AGENT = "NecroDancerModdingSkill/0.7 (offline wiki dictionary; one-off documentation crawl)"
HERE = Path(__file__).resolve().parent.parent
DEFAULT_OUT = HERE / "data"
DEFAULT_NAMESPACES = "0,1,2,3,4,6,8,10,11,14,828,3000,3002"
PAGES_NAME = "necrodancer_wiki_pages.jsonl.gz"
META_NAME = "necrodancer_wiki_meta.json"
CATEGORIES_NAME = "necrodancer_wiki_categories.json"

# HTMLParser-starttag filter: remove chrome and navigation templates.
SKIP_CLASSES = {
    "mw-editsection", "toc", "catlinks", "printfooter", "mw-indicators",
    "shortdescription", "metadata", "noprint", "mw-references-wrap",
    "navbox", "navbox-inner", "navbox-abovebelow", "navigation-not-searchable",
    "navbar", "mw-jump-link", "mw-hidden-catlinks",
}
SKIP_TAGS = {"script", "style", "noscript"}
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}
BLOCK = {"p", "div", "section", "table", "tbody", "thead", "tfoot", "dl", "dt", "dd", "ul", "ol", "center"}


def _attrs_dict(attrs):
    return {str(k).lower(): (v or "") for k, v in attrs}


def _is_navbox_table(attrs):
    """The wiki uses old raw navbox tables without a class; they have this style."""
    style = _attrs_dict(attrs).get("style", "").replace(" ", "").lower()
    return "border-spacing:2px" in style and "border:1pxsolid#aaaaaa" in style and "width:100%" in style


class WikiHtmlText(HTMLParser):
    """Small, deterministic HTML -> line-oriented text converter.

    Keeps infobox rows and article tables, but drops edit links, reference sups,
    TOC, navbar fragments, navboxes and other wiki chrome.
    """
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out = []
        self.skip = 0

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        a = _attrs_dict(attrs)
        cls = set(a.get("class", "").split())
        if self.skip:
            if tag not in VOID:
                self.skip += 1
            return
        if tag in SKIP_TAGS or (cls & SKIP_CLASSES) or (tag == "table" and _is_navbox_table(attrs)):
            if tag not in VOID:
                self.skip = 1
            return
        if re.fullmatch(r"h[1-6]", tag):
            self.out.append("\n\n" + "#" * int(tag[1]) + " ")
        elif tag == "tr":
            self.out.append("\n")
        elif tag in ("th", "td"):
            self.out.append(" | ")
        elif tag == "li":
            self.out.append("\n- ")
        elif tag == "br":
            self.out.append("\n")
        elif tag in BLOCK:
            self.out.append("\n")
        # img: its alt/title is useful for figure-only pages; keep short alt.
        elif tag == "img":
            alt = (a.get("alt") or "").strip()
            if alt:
                self.out.append(alt)

    def handle_startendtag(self, tag, attrs):
        if tag.lower() == "br" and not self.skip:
            self.out.append("\n")

    def handle_endtag(self, tag):
        tag = tag.lower()
        if self.skip:
            if tag not in VOID:
                self.skip -= 1
            return
        if re.fullmatch(r"h[1-6]", tag):
            self.out.append("\n")
        elif tag in BLOCK or tag in ("ul", "ol"):
            self.out.append("\n")

    def handle_data(self, data):
        if not self.skip:
            self.out.append(data)


def html_to_text(html_text: str) -> str:
    p = WikiHtmlText()
    p.feed(html_text or "")
    p.close()
    t = "".join(p.out).replace("\xa0", " ").replace("\u200b", "")
    lines, blank = [], False
    for ln in t.splitlines():
        ln = re.sub(r"[ \t]+", " ", ln).strip()
        # Our table cells begin lines with '| '. Strip only that formatting marker.
        if ln.startswith("|"):
            ln = re.sub(r"^\|\s*", "", ln)
        if not ln:
            if lines and not blank:
                lines.append("")
            blank = True
        else:
            lines.append(ln)
            blank = False
    return "\n".join(lines).strip()


def api_get(params, attempts=5):
    params = {"format": "json", "formatversion": "2", **params}
    url = API + "?" + urllib.parse.urlencode(params)
    for attempt in range(attempts):
        try:
            req = urllib.request.Request(url, headers={
                "User-Agent": USER_AGENT,
                "Accept": "application/json",
                "Accept-Encoding": "gzip",
            })
            with urllib.request.urlopen(req, timeout=90) as resp:
                raw = resp.read()
                if resp.headers.get("Content-Encoding") == "gzip":
                    raw = gzip.decompress(raw)
                data = json.loads(raw.decode("utf-8"))
            if "error" in data:
                raise RuntimeError("API error: " + json.dumps(data["error"], ensure_ascii=False)[:500])
            return data
        except Exception as e:
            wait = min(30, 1 + attempt * attempt)
            print(f"  retry {attempt + 1}/{attempts} after {wait}s: {type(e).__name__}: {e}", file=sys.stderr, flush=True)
            if attempt + 1 == attempts:
                raise
            time.sleep(wait)
    raise AssertionError("unreachable")


def get_siteinfo():
    j = api_get({"action": "query", "meta": "siteinfo", "siprop": "general|statistics|rightsinfo"})
    return j.get("query", {})


def list_all_pages(namespace: int, filterredir: str):
    params = {"action": "query", "list": "allpages", "apnamespace": str(namespace),
              "aplimit": "max", "apfilterredir": filterredir}
    out = []
    cont = {}
    while True:
        j = api_get({**params, **cont})
        out.extend(j.get("query", {}).get("allpages", []))
        if "continue" in j:
            cont = j["continue"]
        else:
            break
    return out


def list_category_members(category_title):
    """Return every direct member of a category (continuation-aware)."""
    params = {"action": "query", "list": "categorymembers", "cmtitle": category_title,
              "cmlimit": "max"}
    out = []
    cont = {}
    while True:
        j = api_get({**params, **cont})
        out.extend(j.get("query", {}).get("categorymembers", []))
        if "continue" in j:
            cont = j["continue"]
        else:
            break
    return out


def get_redirect_map(titles):
    """Resolve redirect titles (batches of 50) through the API redirects=1 helper."""
    out = {}
    for i in range(0, len(titles), 50):
        batch = titles[i:i + 50]
        j = api_get({"action": "query", "titles": "|".join(batch), "redirects": "1",
                     "prop": "info"})
        for r in j.get("query", {}).get("redirects", []):
            out[r.get("from", "")] = r.get("to", "")
    # Anything not listed stays unmapped (e.g. double redirects with no direct entry).
    return out


def fetch_html(page):
    title = page["title"]
    j = api_get({"action": "parse", "page": title, "prop": "text", "formatversion": "2",
                 "disableeditsection": "1", "disablelimitreport": "1", "disabletoc": "1"})
    p = j.get("parse")
    if not p or "text" not in p:
        raise RuntimeError("parse did not return text for " + title)
    return page, p["text"]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT, help="output directory (default: skill/data)")
    ap.add_argument("--namespaces", default=DEFAULT_NAMESPACES,
                    help="comma-separated namespaces (default: all 13 page-bearing namespaces observed 2026-12-18; includes Module=828, Template=10, File=6, talk/user namespaces)")
    ap.add_argument("--workers", type=int, default=4, help="parallel HTTP requests (default 4; be polite)")
    ap.add_argument("--limit", type=int, default=0, help="smoke-test only: fetch at most N nonredirect pages; meta marks partial")
    args = ap.parse_args(argv)
    ns_list = [int(x.strip()) for x in args.namespaces.split(",") if x.strip()]
    args.out.mkdir(parents=True, exist_ok=True)

    started = datetime.now(timezone.utc).isoformat(timespec="seconds")
    local_date = datetime.now().astimezone().date().isoformat()
    print("Reading site info and page lists from " + API, flush=True)
    si = get_siteinfo()
    general = si.get("general", {})
    stats = si.get("statistics", {})
    all_pages = {}
    for ns in ns_list:
        art = list_all_pages(ns, "nonredirects")
        red = list_all_pages(ns, "redirects")
        all_pages[ns] = art
        print(f"  namespace {ns}: {len(art)} articles, {len(red)} redirects", flush=True)
    total_articles_before_limit = sum(len(v) for v in all_pages.values())
    page_list = []
    for ns in ns_list:
        page_list.extend(all_pages[ns])
    if args.limit:
        page_list = page_list[:args.limit]

    print("Fetching rendered HTML for", len(page_list), "pages with", args.workers, "workers...", flush=True)
    html_by_title = {}
    errors = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, args.workers)) as ex:
        futs = {ex.submit(fetch_html, p): p for p in page_list}
        for k, fut in enumerate(concurrent.futures.as_completed(futs), 1):
            pg = futs[fut]
            try:
                p, html = fut.result()
                html_by_title[p["title"]] = html
            except Exception as e:
                errors.append({"title": pg.get("title"), "error": f"{type(e).__name__}: {e}"})
                print("  ERROR", pg.get("title"), type(e).__name__, e, file=sys.stderr, flush=True)
            if k % 25 == 0 or k == len(page_list):
                print(f"  fetched {k}/{len(page_list)}", flush=True)

    records = []
    for p in page_list:
        title = p["title"]
        html = html_by_title.get(title)
        if html is None:
            continue
        text = html_to_text(html)
        url = SITE + "/wiki/" + urllib.parse.quote(title.replace(" ", "_"), safe=":/()_,!$&'*+;=@")
        records.append({
            "pageid": p.get("pageid"), "ns": p.get("ns"), "title": title,
            "url": url, "text": text, "chars": len(text), "htmlBytes": len(html.encode("utf-8")),
        })
    records.sort(key=lambda r: (r["title"].casefold(), r["title"]))

    # action=parse's category page text has only its description, not the dynamic
    # member list. Build both directions of the category index with the API.
    category_titles = [p["title"] for p in page_list if p.get("ns") == 14]
    category_members = {}
    for i, cat in enumerate(category_titles, 1):
        mem = list_category_members(cat)
        category_members[cat] = [
            {"title": m.get("title", ""), "ns": m.get("ns"), "type": "subcat" if m.get("ns") == 14 else ("file" if m.get("ns") == 6 else "page")}
            for m in mem
        ]
        if i % 20 == 0 or i == len(category_titles):
            print(f"  category members {i}/{len(category_titles)}", flush=True)

    by_page = {}
    for cat, members in category_members.items():
        for m in members:
            by_page.setdefault(m["title"], []).append(cat)
    for r in records:
        r["categories"] = sorted(by_page.get(r["title"], []), key=str.casefold)

    categories_path = args.out / CATEGORIES_NAME
    categories_obj = {
        "schema": "necrodancer-wiki-categories-v1",
        "fetchedAt": started,
        "categories": category_members,
        "pages": {k: sorted(v, key=str.casefold) for k, v in sorted(by_page.items(), key=lambda kv: kv[0].casefold())},
    }
    categories_path.write_text(json.dumps(categories_obj, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")

    pages_path = args.out / PAGES_NAME
    with gzip.open(pages_path, "wt", encoding="utf-8", newline="\n") as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    # Redirect aliases are cheap and useful for dictionary lookup. Only main/wiki content namespace map.
    redirect_titles = []
    for ns in ns_list:
        redirect_titles.extend(x["title"] for x in list_all_pages(ns, "redirects"))
    redirect_map = get_redirect_map(redirect_titles) if redirect_titles else {}
    aliases = [{"from": k, "to": v} for k, v in sorted(redirect_map.items(), key=lambda kv: kv[0].casefold())]

    meta = {
        "schema": "necrodancer-wiki-dictionary-v1",
        "siteName": general.get("sitename"), "generator": general.get("generator"),
        "source": SITE + "/", "api": API, "aboutPage": ABOUT_URL,
        "fetchedAt": started, "serverTime": general.get("time"),
        "snapshotDate": local_date,
        "namespaces": ns_list,
        "pagesListed": total_articles_before_limit, "pagesFetched": len(records),
        "fetchErrors": errors, "emptyTextPages": [r["title"] for r in records if not r["text"].strip()],
        "redirectsCount": len(aliases), "redirectPagesListed": len(redirect_titles), "redirects": aliases,
        "categoryIndexFile": CATEGORIES_NAME,
        "categoryIndexBytes": categories_path.stat().st_size,
        "categoryIndexSha256": hashlib.sha256(categories_path.read_bytes()).hexdigest(),
        "categoryCount": len(category_titles),
        "categoryMemberEdges": sum(len(v) for v in category_members.values()),
        "wikiStatistics": stats,
        "pagesFile": PAGES_NAME,
        "pagesBytes": pages_path.stat().st_size,
        "pagesSha256": hashlib.sha256(pages_path.read_bytes()).hexdigest(),
        "totalTextChars": sum(r["chars"] for r in records),
        "license": si.get("rightsinfo", {}),
        "partial": bool(args.limit) or bool(errors),
        "evidenceStatus": "Official-certified first-hand NecroDancer Wiki (user-confirmed 2026-12-18); for API signatures the Synchrony API manual remains the precise contract.",
        "note": "Official-certified NecroDancer Wiki text snapshot; search offline with scripts/wiki.py.",
    }
    (args.out / META_NAME).write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {len(records)} pages, {meta['totalTextChars']:,} chars, {len(aliases)} redirect aliases -> {pages_path}")
    print(f"fetch errors: {len(errors)}; empty text pages: {len(meta['emptyTextPages'])}")
    print("meta: " + str(args.out / META_NAME))
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
