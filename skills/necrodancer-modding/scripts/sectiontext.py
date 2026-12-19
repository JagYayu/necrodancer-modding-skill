#!/usr/bin/env python3
"""Small Markdown-heading helper shared by wiki.py and docs.py.

Both the wiki text and the converted API manual use Markdown-style headings
(the API manual) or rendered wiki headings converted to "## ..."/"### ...".
This module turns a page string into line/char ranges without any dependency,
network or stored index. Fenced code blocks are ignored.
"""
from __future__ import annotations

import re

_HEADING = re.compile(r"^(#{1,6})[ \t]+(.+?)[ \t]*$")
_FENCE = re.compile(r"^\s*(`{3,}|~{3,})")


def _clean_heading(s: str) -> str:
    s = re.sub(r"\s+#+\s*$", "", s).strip()
    return re.sub(r"\s+", " ", s)


def _match_key(s: str) -> str:
    return re.sub(r"\s+", " ", s or "").strip().casefold()


def _scan_heading_lines(text: str):
    """Yield (line number, heading match, char offset) outside fenced code."""
    lines = (text or "").splitlines(keepends=True)
    fence = None
    pos = 0
    for i, line in enumerate(lines, 1):
        bare = line.rstrip("\r\n")
        fm = _FENCE.match(bare)
        if fm:
            marker = fm.group(1)[0]
            if fence is None:
                fence = marker
            elif fence == marker:
                fence = None
            pos += len(line)
            continue
        if fence is None:
            hm = _HEADING.match(bare)
            if hm:
                yield i, hm, pos
        pos += len(line)


def parse_sections(text: str):
    """Return heading ranges in a page text.

    Each dict: level (1-6, or 0 for an optional leading text block), title,
    line (1-based), start/end (Python char offsets), chars. A section includes
    its descendant subheadings. A synthetic level-0 section "(lead)" is added
    only when text exists before the first heading.
    """
    text = text or ""
    raw = []
    for i, hm, pos in _scan_heading_lines(text):
        raw.append({"level": len(hm.group(1)), "title": _clean_heading(hm.group(2)), "line": i, "start": pos})
    if text.strip() and (not raw or raw[0]["start"] > 0):
        if not raw or text[: raw[0]["start"]].strip():
            raw.insert(0, {"level": 0, "title": "(lead)", "line": 1, "start": 0})
    stack = []
    for i in range(len(raw) - 1, -1, -1):
        sec = raw[i]
        if sec["level"] == 0:
            # The leading block stops at the first real heading; it must not
            # swallow all descendants of level >= 1.
            end = raw[i + 1]["start"] if i + 1 < len(raw) else len(text)
        else:
            # Next heading whose level is <= this one: pop deeper candidates
            # from the monotonic stack, then the top is the nearest such heading.
            while stack and raw[stack[-1]]["level"] > sec["level"]:
                stack.pop()
            end = raw[stack[-1]]["start"] if stack else len(text)
            stack.append(i)
        sec["end"] = end
        sec["chars"] = end - sec["start"]
    return raw


def find_sections(sections, query: str):
    """Exact (normalized) heading matches first, then substring matches."""
    q = _match_key(query)
    if not q:
        return []
    exact = [s for s in sections if _match_key(s["title"]) == q]
    if exact:
        return exact
    return [s for s in sections if q in _match_key(s["title"])]


def heading_titles(text: str):
    """Yield cleaned titles of real headings, mirroring parse_sections()."""
    for _line, hm, _pos in _scan_heading_lines(text):
        yield _clean_heading(hm.group(2))
