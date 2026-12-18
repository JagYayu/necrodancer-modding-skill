# Official-certified NecroDancer Wiki dictionary (v0.8)

The skill bundles a searchable snapshot of the **Crypt of the NecroDancer Wiki** (Miraheze). The user confirmed on 2026-12-18 that it is an **official-certified, first-hand source** and can be trusted for game content: lore, enemy/item notes, mechanics explanations, terminology, navigation and index lookup. For the exact Synchrony **API contract** (names, signatures, field tables, enum values), still use the API manual and Lua source; see [start-here.md](start-here.md).

## Cheap retrieval: resolve → locate → read one section

When you know the page or term, avoid full-page output:

```text
python "$skill/scripts/wiki.py" lookup "king conga"
python "$skill/scripts/wiki.py" toc "Sub-beat timing" --grep trapdoor
python "$skill/scripts/wiki.py" show "Sub-beat timing" --section "Trapdoors as Aria/Coda + Food"
```

- `lookup QUERY` checks titles and redirect aliases only (exact match first, then partial). It prints the candidate page and copyable `show`/`toc` commands; use `search` when you only know a phrase.
- `toc TITLE [--grep REGEX] [--limit N]` prints a level/heading/char-count outline (L2/L3 headings and an optional LEAD block; 3,552 headings across 1,147 pages in this snapshot).
- `show TITLE --section NAME` prints only the matching heading section, including descendant subsections. Matching is case-insensitive: exact normalized heading first, then substring. Ambiguous names list candidates and return 2; pass a longer heading or `--all`. A miss points to `toc`.
- `search` output adds a heuristic `section:` hint (the best matching heading range) and a copyable `narrow:` command. Treat it as a lead, not evidence; a hit can still be in page body outside the suggested heading.
- The section index is computed on demand from cached page text by shared `scripts/sectiontext.py`; there is no stored vector database, model, network call, or new data download.

## What is in the snapshot

- **2,283 non-redirect pages** from all **13 page-bearing namespaces**; **2,837,625 text chars**; gzip **877,543 bytes**; **503 alias mappings**; 0 fetch errors.
- Namespace page counts: main 489 · talk 5 · User 61 · User talk 4 · project 6 · File 1,370 · MediaWiki 19 · Template 195 · Template talk 1 · Category 77 · Module 47 · guide 1 · Fun 8.
- **634 pages have an empty text body** (mostly File metadata pages and 5 Category shells). They were enumerated, not fetch failures. 1,460 unique titles are in at least one category.
- Count reconciliation: **2,283 non-redirect pages + 502 redirect pages = 2,785**, matching siteinfo `statistics.pages` on this audit. `redirectsCount` is 503 because the API returned one extra localization alias for a double redirect (`Innate peace` → `Special:MyLanguage/Innate Peace` → `Innate Peace`). `redirectPagesListed` is 502.
- **Complete category index**: 77 Categories → 2,354 direct member records — page 856 · file 1,394 · subcategory 104; 72 categories have at least one member. Each page record carries its `categories` reverse links. The member index lives in [../data/necrodancer_wiki_categories.json](../data/necrodancer_wiki_categories.json) (250,694 bytes; sha256 `b6b9e34ee0bbf957a96330ce2c32924c0077a6fbc901becd0c081b3f77f670ad`).
- Fetched 2026-12-18 05:11 (+08); `fetchedAt` 2026-12-17T21:11:15+00:00; server time 21:11:17Z; source https://necrodancer.miraheze.org/ . Snapshot date: **2026-12-18**.
- License: **CC BY-SA 4.0**. Cite the page title + URL printed by the tool.
- Data: [../data/necrodancer_wiki_pages.jsonl.gz](../data/necrodancer_wiki_pages.jsonl.gz), [../data/necrodancer_wiki_categories.json](../data/necrodancer_wiki_categories.json), [../data/necrodancer_wiki_meta.json](../data/necrodancer_wiki_meta.json).
- Rebuild: [../scripts/fetch_wiki.py](../scripts/fetch_wiki.py); query: [../scripts/wiki.py](../scripts/wiki.py).

The wiki rendered HTML was converted to line-oriented text: headings, tables (including infobox rows such as slot/cost/chances), lists and prose remain; navigation boxes, edit links and references chrome were removed. Template and Module pages are included as wiki source text (Scribunto/Lua and markup), not as game API documentation. File description pages are included, but the wiki's original image binaries are not — this is a text dictionary.

## Lookup (offline; standard-library Python)

```text
python "$skill/scripts/wiki.py" stats
python "$skill/scripts/wiki.py" search "King Conga" --limit 5
python "$skill/scripts/wiki.py" search "Hatsune Miku" --ns 0 --limit 10
python "$skill/scripts/wiki.py" search "ring of shadows|Rune" --limit 10
python "$skill/scripts/wiki.py" show "King Conga" --max-chars 12000
python "$skill/scripts/wiki.py" show "NecroDancer Wiki:About"
python "$skill/scripts/wiki.py" show "https://necrodancer.miraheze.org/wiki/NecroDancer_Wiki:About"
python "$skill/scripts/wiki.py" show "Item Chances" --grep "chest|shop" --max-chars 30000
python "$skill/scripts/wiki.py" list "^Boss"
python "$skill/scripts/wiki.py" list "^Category:" --limit 200
python "$skill/scripts/wiki.py" category Enemies --limit 20
python "$skill/scripts/wiki.py" category Enemies --kind subcat
python "$skill/scripts/wiki.py" category --of "Hatsune Miku"
```

- `lookup QUERY` resolves exact titles and redirect aliases without reading page text; partial title/alias candidates follow. Prints copyable `show`/`toc` commands.
- `toc TITLE [--grep REGEX] [--limit N]` gives a heading outline with level, name and section char counts.
- `search PATTERN` is a Python case-insensitive regular expression over **titles, page text and redirect aliases** across all namespaces. It ranks exact/starts-with titles first; use `--ns 0` to limit to main articles (or e.g. `--ns 10` for templates, `--ns 828` for Modules). `--context` widens snippets. Hits print title, namespace, size, snippet, the correct `show` command and a URL, plus a heuristic `section:` hint and `narrow:` command.
- `show TITLE|URL` accepts a case-insensitive exact title, a redirect alias, a page URL, or an unambiguous title substring. It prints page text plus source URL and the page's categories. For a Category page it also prints its direct members. `--section NAME` prints only that heading and descendant subsections (exact normalized heading first, then substring; ambiguous list returned, `--all` prints all; a miss points to `toc`). `--grep REGEX` keeps matching lines, `--max-chars` truncates (default 12,000) and `--all` also prints ambiguous pages/sections.
- `list PATTERN` lists titles (all namespaces unless filtered); `stats` prints snapshot provenance, counts, sha256 and license.
- `category NAME` lists a category's direct members; `--kind page|subcat|file` filters them, `--limit N` caps the list; `--of PAGE` instead shows that page's categories. Category member lists are not recursive — follow a subcategory with another `category` call.
- The tool is read-only and needs no network. It loads only local gzip JSONL; no `pip install`.

## Evidence rules (important)

1. The user confirmed (2026-12-18) that the wiki is an **official-certified first-hand source**. Quote it as “the NecroDancer Wiki says …”, cite its URL/title and treat its gameplay statements as trustworthy evidence.
2. For exact Synchrony API names, signatures, field tables, enum values or calling conventions, the API manual → Lua → game-run chain in [start-here.md](start-here.md) remains the way to resolve implementation contracts. If a wiki statement conflicts with the docs/Lua, show both and say which source is which.
3. Do not cite this summary as evidence; cite the page URL/title printed by `wiki.py show` and quote the relevant lines. Keep “wiki says”, “code shows” and “game run observed” distinct.
4. The snapshot is dated **2026-12-18** and frozen with the rest of the skill. Version drift applies to the game too. Ask the user (a 3-year modder) if a domain detail is unclear.
5. Search over all namespaces can return Talk/User/Template/Module noise; restrict to `--ns 0` when you want the main article on gameplay.

## Refresh the snapshot (maintainers only; needs network)

```text
python "$skill/scripts/fetch_wiki.py" --workers 4
python "$skill/scripts/fetch_wiki.py" --limit 3 --workers 1 --out research/wiki-smoke
python "$skill/scripts/fetch_wiki.py" --namespaces 0,1,2,3,4,6,8,10,11,14,828,3000,3002
```

The builder enumerates redirects and non-redirect pages across the 13 page-bearing namespaces through the MediaWiki Action API, requests `action=parse` rendered HTML per non-redirect page, applies the stdlib HTML-to-text converter, resolves redirect aliases, then does a second pass for all `categorymembers` (77 categories, continuation-aware) and writes the pages data, category index, and metadata (counts, hashes, fetch errors, license). Defaults cover all 13 namespaces observed on 2026-12-18: 0,1,2,3,4,6,8,10,11,14,828,3000,3002. Use `--limit` only for a smoke directory; a production crawl should have `partial: false`, `fetchErrors: []`, and all 13 namespaces. Be polite: leave `--workers` at 4 or lower.