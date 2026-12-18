#!/usr/bin/env python3
"""Fetch the official Synchrony API manual into a small offline, text-only cache.

The docs site is MkDocs. Its sitemap is empty, so the page list comes from the
bundled search_index.json. For every canonical page we download the HTML once,
keep only the <article> body, convert it to compact Markdown-ish text (headings,
tables, lists, code), and write one JSON object per line gzipped.

This is a build-time tool only; lookup uses docs.py and needs no network.

Examples:
  python fetch_docs.py
  python fetch_docs.py --workers 6 --out ../data/synchrony_docs_pages.jsonl.gz
"""
from __future__ import annotations

import argparse
import concurrent.futures
import gzip
import json
import re
import sys
import time
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

BASE = "https://vortexbuffer.com/synchrony/docs/"
HERE = Path(__file__).resolve().parent.parent
BLOCK_TAGS = {"h1", "h2", "h3", "h4", "h5", "h6", "p", "li", "pre"}


def search_index_path():
    for p in (HERE / "data" / "synchrony_search_index.json.gz",
              HERE / "data" / "synchrony_search_index.json"):
        if p.is_file():
            return p
    raise SystemExit("Missing data/synchrony_search_index.json.gz")


def load_pages():
    p = search_index_path()
    if p.suffix == ".gz":
        with gzip.open(p, "rt", encoding="utf-8") as f:
            docs = json.load(f)["docs"]
    else:
        docs = json.loads(p.read_text(encoding="utf-8"))["docs"]
    seen = {}
    for d in docs:
        loc = (d.get("location") or "").split("#", 1)[0]
        if loc and loc not in seen:
            seen[loc] = d.get("title") or loc
    return seen


class ArticleText(HTMLParser):
    """HTMLParser -> compact Markdown-ish text, never raw HTML or page chrome."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out = []
        self.stack = []             # [tag, buf] for a current block
        self.in_table = 0
        self.rows = []
        self.row = None
        self.cell = None
        self.skip = 0               # skip a.headerlink or script/style
        self.h1 = ""

    @staticmethod
    def _clean(s):
        return re.sub(r"\s+", " ", s).strip()

    def handle_starttag(self, tag, attrs):
        at = dict(attrs)
        cls = at.get("class", "")
        if tag in ("script", "style"):
            self.skip += 1
            return
        if self.skip:
            if tag == "a" and "headerlink" in cls:
                self.skip += 1
            return
        if tag == "a" and "headerlink" in cls:
            self.skip = 1
            return
        if tag == "table":
            self.in_table += 1
            if self.in_table == 1:
                self.rows = []
            return
        if self.in_table:
            if tag == "tr":
                self.row = []
            elif tag in ("td", "th"):
                self.cell = []
            elif tag == "br" and self.cell is not None:
                self.cell.append(" ")
            return
        if tag in BLOCK_TAGS:
            self.stack.append([tag, []])
        elif tag == "br" and self.stack:
            self.stack[-1][1].append(" ")

    def handle_data(self, data):
        if self.skip:
            return
        if self.in_table:
            if self.cell is not None:
                self.cell.append(data)
            return
        if self.stack:
            self.stack[-1][1].append(data)

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            if self.skip:
                self.skip -= 1
            return
        if self.skip:
            if tag == "a":
                self.skip = 0
            return
        if self.in_table:
            if tag in ("td", "th") and self.cell is not None and self.row is not None:
                txt = self._clean("".join(self.cell)).replace("|", "\\|")
                self.row.append(txt)
                self.cell = None
            elif tag == "tr" and self.row is not None:
                if any(c for c in self.row):
                    self.rows.append(self.row)
                self.row = None
            elif tag == "table":
                self.in_table -= 1
                if self.in_table == 0 and self.rows:
                    self.out.append(self.render_table(self.rows))
                    self.rows = []
            return
        if not self.stack:
            return
        # Close the last matching block only; tolerate stray inline end tags.
        if not any(frame[0] == tag for frame in self.stack):
            return
        while self.stack:
            ftag, buf = self.stack.pop()
            raw = "".join(buf)
            text = raw.strip() if ftag == "pre" else self._clean(raw)
            if ftag == "pre":
                if text:
                    self.out.append("~~~\n" + text.strip("\n") + "\n~~~")
            elif text:
                if ftag.startswith("h") and len(ftag) == 2 and ftag[1].isdigit():
                    text = "#" * int(ftag[1]) + " " + text
                    if ftag == "h1" and not self.h1:
                        self.h1 = self._clean(raw)
                elif ftag == "li":
                    text = "- " + text
                self.out.append(text)
            if ftag == tag:
                break
            # A nested block ended first: carry its text into the parent buffer.
            if self.stack:
                self.stack[-1][1].append(text)

    @staticmethod
    def render_table(rows):
        width = max(len(r) for r in rows)
        rows = [r + [""] * (width - len(r)) for r in rows]
        lines = ["| " + " | ".join(rows[0]) + " |",
                 "| " + " | ".join("---" for _ in range(width)) + " |"]
        for r in rows[1:]:
            lines.append("| " + " | ".join(r) + " |")
        return "\n".join(lines)


def extract_article(html):
    a = html.find("<article")
    if a < 0:
        return None
    b = html.find("</article>", a)
    if b < 0:
        return None
    return html[a:b + len("</article>")]


def fetch_one(loc, title, timeout, retries):
    url = BASE + loc
    last = None
    for attempt in range(retries + 1):
        try:
            req = urllib.request.Request(url, headers={
                "User-Agent": "necrodancer-modding-skill-docs-cache/0.2 (one-off static manual snapshot)"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                raw = r.read().decode("utf-8", "replace")
            art = extract_article(raw)
            if art is None:
                return {"location": loc, "title": title, "url": url, "error": "no <article>"}
            parser = ArticleText()
            parser.feed(art)
            parser.close()
            text = "\n\n".join(x for x in parser.out if x).strip() + "\n"
            if not text.strip():
                return {"location": loc, "title": title, "url": url, "error": "empty article text"}
            return {"location": loc, "title": parser.h1 or title, "url": url, "text": text,
                    "indexTitle": title}
        except Exception as e:  # noqa: BLE001 - report all fetch failures to the caller
            last = repr(e)
            if attempt < retries:
                time.sleep(min(2 ** attempt, 5))
    return {"location": loc, "title": title, "url": url, "error": last}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", default=str(HERE / "data" / "synchrony_docs_pages.jsonl.gz"))
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--timeout", type=int, default=30)
    ap.add_argument("--retries", type=int, default=2)
    args = ap.parse_args()
    pages = load_pages()
    out = Path(args.out)
    errors = []
    results = {}
    print(f"Fetching {len(pages)} canonical pages from {BASE} ...", flush=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as ex:
        futs = {ex.submit(fetch_one, loc, title, args.timeout, args.retries): loc
                for loc, title in pages.items()}
        for i, fut in enumerate(concurrent.futures.as_completed(futs), 1):
            r = fut.result()
            if "error" in r:
                errors.append(r)
            else:
                results[r["location"]] = r
            if i % 50 == 0:
                print(f"  {i}/{len(pages)} pages, {len(errors)} errors", flush=True)
    out.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(out, "wt", encoding="utf-8", compresslevel=9) as f:
        for loc, _title in pages.items():
            r = results.get(loc)
            if r:
                f.write(json.dumps(r, ensure_ascii=False, separators=(",", ":")) + "\n")
    print(f"Wrote {len(results)} pages -> {out} ({out.stat().st_size} bytes); {len(errors)} errors")
    for r in errors[:30]:
        print("ERROR", r["location"], r.get("error"), file=sys.stderr)
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
