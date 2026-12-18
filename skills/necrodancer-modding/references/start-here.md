# Start here — sources, paths, lookup

Snapshot: **Crypt of the NecroDancer + Synchrony, v4.2.1-b5713**, captured **2026-12-18**. Machine-readable values are in ../data/snapshot.json. This snapshot is the evidence boundary: version drift or a game update can invalidate details.

## FIRST — resolve this machine's paths

Run this **before any source, install or log command** (from the skill root; `$skill` is the folder containing SKILL.md):

```text
python "$skill/scripts/source.py" where
```

It auto-discovers the local `dump`, `mods`, `log` and `gameExe` and prints `[ok]` or `[MISSING]` for each. The path layer is optional for docs/wiki/signature queries because the optional dump zip (run `source.py fetch-dump` once) covers source reads; it is required for reading a local dump, installing a mod and watching the real log. Optional cache: `source.py where --write` writes the four resolved paths to the gitignored ../local_paths.json. Precedence: environment override → existing saved path → auto-discovery. Details and overrides are in [Portable paths and overrides](#portable-paths-and-overrides) below.

## Four retrieval layers (use the first that answers the question)

| Layer | What it proves | How to query |
|---|---|---|
| **1. API manual (contract)** | Official names, signatures, type/field tables, enum names. Ships both the search index (7,945 entries) and clean converted text for all **680** canonical pages. | scripts/docs.py |
| **2. Lua signature cards** | Which function definitions exist, exact parameter text, and the defining file:line. Generated from the dump; a locator, not a type system. | scripts/source.py sig |
| **3. Full Lua dump (behavior)** | What the shipped Lua actually does: defaults, merge order, guards, callers, bundled mod examples; all assets too. | scripts/source.py search / show |
| **Game run (oracle)** | Whether the installed game really loads/plays it; logs, screenshots, user playtest | user permission, game UI, log path from source.py where |
| **4. Official-certified wiki dictionary** | Official-certified first-hand lore, mechanics explanations, item/enemy descriptions, terminology and index navigation. Snapshot **2026-12-18**: 2,283 pages, 503 alias mappings, 77-category index. For exact Synchrony API contracts use docs/Lua. | scripts/wiki.py |

- API manual: https://vortexbuffer.com/synchrony/docs/ . The page HTML has huge MkDocs navigation chrome; the converted page cache contains **only the `<article>` text** (headings, tables, lists, code blocks). Open a page only when a search hit needs its context.
- The complete official **Synchrony API Documentation Overview** is part of the page cache. Read it from the router or with `docs.py show overview/`; it defines load-time vs run-time, events, persisted globals and live reload.
- Lua dump: all 3,102 extracted files (76,227,067 bytes) — scripts/, bundled mods/, config, assets. **No C++ engine source**: api headers are only binding declarations. The complete snapshot is the optional GitHub Release asset `data/necrodancer_dump_4.2.1-b5713.zip` (58,901,804 bytes; sha256 28ae51d7e1bf23e6527b9543905d243914c3da4e728ff02053e91fc07e40eb0a). It is not in git; run `python scripts/source.py fetch-dump` once. That downloads it into `data/` (release v0.15.0), verifies the byte count and SHA-256, and `source.py` reads it automatically if no local dump exists. Use `--dest FILE` to save elsewhere or `--force` to replace it.

## Lookup commands

Run these with any Python 3 (standard library only). The scripts locate their own data relative to themselves, so the current directory does not matter. In this workspace, a suitable interpreter is:
```text
C:\Users\15162\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe
```
Set `$skill` to the folder containing SKILL.md in a shell of your choice, and quote paths containing spaces.

### Cheap retrieval (v0.8, preferred)

1. **Resolve** a title or symbol name without reading bodies: `wiki.py lookup "king conga"` or `docs.py lookup "itemPoolChest"`.
2. **Locate** the part: `wiki.py toc "Sub-beat timing" --grep trapdoor` or `docs.py toc "modules/necro.game.item.ItemGeneration/"`.
3. **Read one section**: `wiki.py show "Sub-beat timing" --section "Trapdoors as Aria/Coda + Food"` or `docs.py show "modules/necro.game.item.ItemGeneration/" --section "ItemGeneration.Pool"`.

Search is the fallback for unknown names. Its results now include a suggested `section:` (a heading match in the cached page — a reading pointer, not extra evidence) and a copyable `read:` or `narrow:` command. `--section` is a case-insensitive heading substring; exact normalized headings win. It returns the heading's text and descendant subsections; ambiguous matches are listed so you can pass a longer heading (or `--all`).


### Official API manual — scripts/docs.py

```text
python "$skill/scripts/docs.py" lookup "itemPoolChest"
python "$skill/scripts/docs.py" toc "modules/necro.game.item.ItemGeneration/" --grep "Pool"
python "$skill/scripts/docs.py" show "modules/necro.game.item.ItemGeneration/" --section "ItemGeneration.Pool" --max-chars 1600
python "$skill/scripts/docs.py" search "itemPoolChest"
python "$skill/scripts/docs.py" search "entitySchemaLoadNamedItem" --limit 8 --context 110
python "$skill/scripts/docs.py" show "modules/necro.game.data.CustomEntities/"   # clean full page
python "$skill/scripts/docs.py" show "modules/necro.game.data.CustomEntities/#func-extend"   # anchor snippet
python "$skill/scripts/docs.py" show "overview/"   # the official Overview
python "$skill/scripts/docs.py" show "modules/necro.game.item.ItemGeneration/#enum-Pool" --max-chars 3000
python "$skill/scripts/docs.py" list "components/necro.game.data.component.item" --pages-only
```

- `lookup QUERY` matches **page titles and anchor headings only** (not page text). It prints candidate page locations and copyable `show`/`toc` commands; it is the cheap first step when you already know a symbol name.
- `toc LOCATION [--grep REGEX] [--limit N]` prints a page heading outline with level and section char counts. It accepts a page path, URL, or unambiguous path/title substring. Read a heading from here instead of printing a whole 80 KB page.
- `search` treats PATTERN as a Python regular expression (case-insensitive). It ranks title/location/body matches. Output is `#1 location | title`, then a suggested `section:` hint, a copyable `read:` command, and a snippet. The heading hint is a heuristic (from `sectiontext.py`), not evidence. Locations are relative to the docs base URL.
- `show` takes an exact location or substring. If the location is a **page path** (ends with `/`, e.g. `modules/necro.game.data.CustomEntities/`), you get the **converted full page** when it exists in the page cache. An anchor (`...#func-extend`) returns the search-index snippet for that anchor. `--page` forces the whole page for any anchor. `--section NAME` prints only the matching heading (exact normalized heading first, then substring; descendants included); ambiguous names list candidates, `--all` prints all, no match points back to `toc`. `--grep` filters printed lines, `--max-chars` truncates, `--all` also prints all matching anchors.
- `list` lists locations/titles; `--pages-only` drops # anchors. Use it to discover page-level symbols.
- Some anchors are only a heading in the generated manual (the `CustomEntities.extend` page body is empty). That is a docs-generation limitation, **not** missing API. Do not invent fields: `source.py sig <name>` and then `source.py show <path> --start <line> --lines 30`.

### Official-certified wiki dictionary — scripts/wiki.py

```text
python "$skill/scripts/wiki.py" stats
python "$skill/scripts/wiki.py" lookup "king conga"
python "$skill/scripts/wiki.py" toc "Sub-beat timing" --grep trapdoor
python "$skill/scripts/wiki.py" show "Sub-beat timing" --section "Trapdoors as Aria/Coda + Food"
python "$skill/scripts/wiki.py" search "King Conga" --limit 5
python "$skill/scripts/wiki.py" show "King Conga" --grep "health"
python "$skill/scripts/wiki.py" show "NecroDancer Wiki:About"
python "$skill/scripts/wiki.py" list "^Boss"
python "$skill/scripts/wiki.py" list "^Category:" --limit 200
python "$skill/scripts/wiki.py" category Enemies --limit 20
python "$skill/scripts/wiki.py" category Enemies --kind subcat
python "$skill/scripts/wiki.py" category --of "Hatsune Miku"
```

- `lookup QUERY` resolves exact titles and redirect aliases (then partial title/alias candidates) without reading page text; it prints copyable `show`/`toc` commands. Use it before search when you know a page name.
- `toc TITLE [--grep REGEX] [--limit N]` prints the heading outline with level, heading text and section char counts (the lead block is marked `LEAD`); use it to pick a section.
- `search` runs a case-insensitive Python regex over page titles, text and redirect aliases. It prints a ranked snippet, the matching title and URL, plus a heuristic `section:` hint and a copyable `narrow:` command. `--ns 0` limits to main articles.
- `show` accepts a title, a page URL, a redirect alias or an unambiguous title substring. `--section NAME` prints only the matching heading (normalized exact first, then substring; descendants included); ambiguous names list candidates, `--all` prints all, and a miss points back to `toc`. `--grep` filters lines, `--max-chars` truncates, `--all` also prints ambiguous pages/sections.
- Snapshot: **2,283 non-redirect pages** from all 13 page-bearing namespaces, 2,837,625 chars, **503 alias mappings** (502 redirect pages + 1 localization alias), **77 categories with 2,354 direct members**; fetched 2026-12-18, CC BY-SA 4.0. Details and provenance: [wiki.md](wiki.md).
- The user confirmed (2026-12-18) that this wiki is an **official-certified first-hand source** — trust its gameplay content. Use it for lore, terminology, lists, mechanics explanations and index navigation; cite the page URL it prints. For exact Synchrony API fields/signatures, docs + Lua remain the contract; if a wiki statement conflicts with them, show both.
- `category NAME` enumerates direct members (`--kind page|subcat|file`, `--limit`); `category --of PAGE` shows a page's categories; follow a subcategory with another call. Search covers all namespaces, so use `--ns 0` for main articles.

### Signature cards — scripts/source.py sig

```text
python "$skill/scripts/source.py" sig "customEntities" --limit 40
python "$skill/scripts/source.py" sig "itemGeneration" --path-contains game/item
```

- Generated from definitions: **10,521 cards** (4,810 `function`, 3,805 `local`, 1,906 `field` assignments) in `data/source_signatures.jsonl.gz`. Each record has name, signature text, path and defining line. Rebuild with `python scripts/build_signatures.py --dump <dir>`.
- `sig` matches name, full signature text and path with a Python regex. The cards are extracted text, not semantic types: to confirm argument-table fields, defaults or return values, read the cited lines.
- **Before writing a call, compare its arity.** `customEntities.extend(parameters)` takes ONE table — not three arguments. This was the actual mistake in the first acceptance test. `source.py show scripts/necro/game/data/CustomEntities.lua --start 48 --lines 60` shows the six fields it reads.

### Full dump — scripts/source.py search / show

```text
python "$skill/scripts/source.py" where
python "$skill/scripts/source.py" search "itemHealOnLevelChange = " --scope scripts --limit 30 --context 1
python "$skill/scripts/source.py" search "itemPool" --scope scripts --path-contains item --limit 30
python "$skill/scripts/source.py" show scripts/necro/game/item/ItemGeneration.lua --start 210 --lines 90
python "$skill/scripts/source.py" show necro/game/item/ItemGeneration.lua --start 210 --lines 90
python "$skill/scripts/source.py" extract ./necrodancer-dump   # only if you need to browse assets
```

- `search` is a regex over Lua files by default. Options: `--scope scripts|mods|all` (default all), `--path-contains SUBSTR`, `--ignore-case`, `--context N`, `--limit`, `--ext lua,json`, `--max-line-width`.
- `show` prints numbered lines. PATH is dump-relative; an unambiguous suffix works. `--start` and `--lines` select a range. `source.py` reads a local directory OR the downloaded dump zip directly; paths always stay dump-relative.
- `extract` unpacks the full archive where you ask; never extract unless you really need to browse images/other assets. Search/read the zip in place by default. Use this only on demand: do not read the whole dump into context.
- `where` prints the configured/auto-discovered dump, mods, log, game exe, the downloaded archive, which source is in use, and the signature index. `[MISSING]` means supply the path or run `source.py fetch-dump`; the zip still covers source reads.

### Portable paths and overrides

- No machine path ships with this skill. `source.py` discovers per-user data automatically. On Windows it checks `%LOCALAPPDATA%\NecroDancer\dump` and `\mods`, reads Steam's install path from the registry, follows `steamapps\libraryfolders.vdf` to each library, reads `appmanifest_247080.acf` for the install dir, and finds `Necrodancer64\Necrodancer.exe` plus its `NecroDancer.log`. The same conventions are attempted on macOS/Linux (Windows was tested). Run `python scripts/source.py where` to see what was found.
- `python scripts/source.py where --write` saves the resolved `dump`, `mods`, `log`, `gameExe` to `../local_paths.json` (a machine-local cache; gitignored — do not commit or share it). A saved value is kept only while it exists; missing values fall back to discovery again. Delete the file to test discovery.
- Override one value with `NECRODANCER_DUMP`, `NECRODANCER_MODS`, `NECRODANCER_LOG`, `NECRODANCER_GAME_EXE`, or pass `--dump <path-or-zip>` before the subcommand. Extra discovery roots: `NECRODANCER_STEAM_ROOT`, `NECRODANCER_GAME_DIR`. Helpers also take `install_mod.py --mods`, `tail_log.py --log`. Precedence: env → existing saved path → auto-discovery.
- If there is no dump at all, docs + signature cards still work, and `source.py fetch-dump` can download the optional dump zip from the GitHub release. Never paste your machine's path into a general rule.

### Install and watch (details in live-reload.md)

```text
python "$skill/scripts/install_mod.py" deliverable/MyMod --dry-run
python "$skill/scripts/install_mod.py" deliverable/MyMod    # copy to live mods; refuses to overwrite without --force
python "$skill/scripts/tail_log.py" --lines 30 --pattern "MyMod|error" --timeout 60
python "$skill/scripts/preflight_mod.py" deliverable/MyMod --strict
python "$skill/scripts/enable_diagnostic.py" MyMod
```

The default for a novice-facing request is to install the finished mod into the real live mods folder, then tell the user to enable it in **Customize → Mods** (a freshly copied folder cannot enable itself). Use `--force` only after permission; it backs up the old install. `tail_log.py --once` reads a snapshot; omit `--timeout` to follow until interrupted.

### Preflight and persistence checks (v0.11)

`preflight_mod.py <moddir> [--strict]` is a fast static check for settings bindings, auto-prefixed component names, and resource paths. It cannot execute Lua. `enable_diagnostic.py <ModName>` is read-only: it compares the global and per-user enabled lists (`SynchronyOptions.lua`, newest `SynchronyUser_<SteamID>.lua`, legacy `userconfig.json`) and the latest `[ModLoader]` mount/unmount state for that mod. Run it after a **full exit and relaunch**; a mount line proves only that boot, not gameplay. See [preflight.md](preflight.md) for all eight Aftertone field lessons and the evidence ladder.

## Evidence and citation rules

- Cite the **location** returned by docs.py (for example `modules/necro.game.item.ItemGeneration/#func-...`) and the **dump-relative path with line numbers** (for example `scripts/necro/game/data/CustomEntities.lua:48-110`). Those are the artifacts; do not cite this skill's summary as primary evidence. For wiki-backed wording cite the page title/URL printed by wiki.py (official-certified first-hand wiki evidence).
- Distinguish the rungs: **source-reviewed** (manual/Lua) → **preflight** → **installed** → **loaded this boot** → **UI-confirmed** → **gameplay-confirmed**. If you only read source, write **"source-reviewed, not game-tested"**. Game-tested claims need a log line, screenshot or user report; say which. A full restart is needed before claiming persistence; see [preflight.md](preflight.md).
- Prefer the simplest supported public entry point (an event or component) to reimplementing internals. Check an actual bundled mod for usage; a symbol existing in docs is not proof of a calling convention.
- If lookups disagree, state the conflict and lean on the lines you actually read. Do not silently invent a field or enum value. Absence from the manual is not proof; Lua exposes more.
- A 0-hit search is not proof of absence: rephrase, use `list`, inspect source. For an empty anchor, use the page `show` plus `sig`/`show`; do not guess arguments.
- Timebox lookups: 2 doc queries + 2 signature/source reads before the first write is normally enough. Continue only if a new fact is needed.

## Suggested reading order

1. This file.
2. For new Lua work, at least the official Overview: `docs.py show overview/` (or use the section anchors you need).
3. The recipe or contract reference for the task (router table in SKILL.md): new-item.md, signature-cards.md, scripting-contract.md, source-map.md, live-reload.md, troubleshooting.md, preflight.md.
4. For broad end-to-end recipes or sprites, the community-guide digests [modding-walkthrough.md](modding-walkthrough.md) and [weapon-template-sprites.md](weapon-template-sprites.md) show their provenance and verified corrections.

## Topic coverage

For a subject outside the current item workflows, open [topic-index.md](topic-index.md). All 56 entries now have source-cited **covered** pages (v0.10.0: 9 Game content + 20 Game mechanics + 27 Technical concepts), and the map is a router, not API evidence. Every page states its own evidence boundary and Open questions; cite the page’s docs/Lua/wiki locators directly, and use the layered lookup for anything it marks unverified. For the 27 Technical concepts topics start at [technical-concepts.md](technical-concepts.md). No new in-game tests were run for this v0.10 research pass.

## Version check notes

- snapshot.json has `gameVersion: 4.2.1-b5713`, `snapshotDate: 2026-12-18`, index hash, and dump archive metadata (including its release URL); `data/necrodancer_wiki_meta.json` has the wiki snapshot provenance, counts, redirects and license.
- If asked to inspect "current game", check the version you can observe (game window/log) before relying on these numbers. If it differs, report the mismatch rather than assuming compatibility.
