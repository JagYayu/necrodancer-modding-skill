<div align="center">

<img src="docs/assets/necrodancer-modding-banner.svg" alt="NecroDancer Modding Skill — offline, source-grounded Agent Skill for Crypt of the NecroDancer + Synchrony" width="100%" />

# NecroDancer Modding Skill

**A source-grounded, offline Agent Skill for Crypt of the NecroDancer + Synchrony modding.**

[![Game snapshot](https://img.shields.io/badge/game%20snapshot-v4.2.1--b5713-2d79c7.svg)](#snapshot-and-evidence)
[![License](https://img.shields.io/badge/license-WTFPL-16a34a.svg)](LICENSE)
[![Agent Skills](https://img.shields.io/badge/Agent%20Skills-SKILL.md-8b5cf6.svg)](skills/necrodancer-modding/SKILL.md)

**English** · [简体中文](README.zh-CN.md)

</div>

---

This repository is an [Agent Skill](https://code.claude.com/docs/en/skills): a folder of instructions, references and helper scripts that a coding agent loads when a task involves **Crypt of the NecroDancer** and its **Synchrony** mod framework.

The goal is not to give an AI a pile of prose. It is to give it a small router, a large but searchable offline library, task-shaped recipes and an evidence ladder, so it can look up an API, write Lua that matches the real game, find its own mistakes and verify them in a real installation.

> Packaged snapshot: game **v4.2.1-b5713**, Synchrony **4.2.1**, captured **2026-12-18**. This is a community project, not an official Brace Yourself Games product or support channel.

## Install

The repository is laid out for the [**skills** CLI](https://github.com/vercel-labs/skills), the same one-command route used by planning-with-files:

~~~bash
npx skills add JagYayu/necrodancer-modding-skill
~~~

The CLI finds the single skill at [skills/necrodancer-modding/SKILL.md](skills/necrodancer-modding/SKILL.md) and asks which agent and scope to install it to. Useful non-interactive forms:

~~~bash
# one skill, current project, skip confirmations
npx skills add JagYayu/necrodancer-modding-skill --skill necrodancer-modding -y

# user-level install
npx skills add JagYayu/necrodancer-modding-skill --skill necrodancer-modding -g -y

# inspect what the repository offers without installing
npx skills add JagYayu/necrodancer-modding-skill --list
~~~

The CLI copies or links the skill directory; keep its folder tree intact because every script resolves its data relative to SKILL.md.

**Manual install.** Copy [skills/necrodancer-modding/](skills/necrodancer-modding/) as a whole into a skill directory understood by your agent. For **DeepSeek Harness (DSH)** that can be:

~~~text
<your project>/.dsh/skills/necrodancer-modding/SKILL.md
~~~

DSH also scans `.agents/skills` and the user-level skill directories. Other Agent Skills hosts use their documented skills directory.

### Uninstall

For an installation managed by the skills CLI, remove it with the same CLI so agent links and lock entries are cleaned with it:

~~~bash
npx skills remove necrodancer-modding -y
# add -g if you installed at user scope
~~~

For a manual copy, use the bundled helper (preview first; add `--yes` to delete):

~~~bash
python skills/necrodancer-modding/scripts/uninstall_skill.py
python skills/necrodancer-modding/scripts/uninstall_skill.py --yes
~~~

It verifies the SKILL.md frontmatter name `necrodancer-modding`, refuses to run if the current directory is inside the target, and deletes the whole skill directory (including an optional local_paths.json cache or fetched dump). Use `--root` to point at another copy. For symlink or junction installs made by the CLI, use `npx skills remove` instead. It does not touch game files, saves or other skills.

**Requirements.** Python 3.10+ with only the standard library is enough for all bundled helpers (tested with Python 3.12). The game itself is not required for document lookup: the optional dump zip is a GitHub Release asset and can be fetched once with `source.py fetch-dump`. A local game install enables source-version checks, log reading, install helpers and live testing.

## What the agent gets

- **Four offline lookup layers**, all queryable through small stdlib-only CLIs:
  - clean Synchrony API manual — **680 pages**, **7,945 search entries** and **7,941 heading sections**;
  - **10,521** source-cited Lua signature cards;
  - the optional full dump — **3,102 files** in one release zip, about **58.9 MB**, fetched with `source.py fetch-dump`;
  - the official-certified NecroDancer Wiki dictionary — **2,283 pages**, **503 aliases**, **77 categories**.
- **A 56-topic map** covering the modding taxonomy: 9 game-content topics, 20 game-mechanics topics and 27 technical-concepts topics. Every topic has a source-cited page. The map is a router; each page records its own evidence boundary and open questions.
- **Task-shaped guides** for adding an item, the item lifecycle, the scripting contract, loading events, filters, components, pools, weapon-shape sprites, live reload, preflight checks and troubleshooting.
- **Determinism by default:** unless the user explicitly waives it, gameplay-affecting changes must preserve frame-synchronized multiplayer and replay behavior. A source-cited **desync checklist** from yuka's 2023 field notes covers iteration order, RNG, client-local state and in-turn mutation ([synchronization.md](skills/necrodancer-modding/references/topics/technical-concepts/synchronization.md)).
- **A worked item recipe** ([references/new-item.md](skills/necrodancer-modding/references/new-item.md)) that starts from a namespace and sprite and ends with a loadable Lua item and log checks. The first version of this recipe was mounted, registered and spawned in a real game run; its numbers and drop rates were not measured.
- **Three long-form architecture studies** of official developer Marukyu's mods: Drift (real-time-feeling turn action cars), HyperRando (schema randomisation), and RC (an in-engine UI and network-sync talk). These are **static source reviews, not API contracts**.
- **NecroMCP usage notes** for the optional local single-player bridge: a pause-safe 9-step loop, 79 `nd_*` tools across six families (13 core, 27 API-family, 9 read-only diagnostics, 2 gated DebugCommand, 21 schema/world/menu/soundtrack/Lua, 7 scenario/reload/trace), guard behavior and limits such as "a timeout is not a retry signal".
- **Portable path discovery**: no machine-specific paths are shipped. SKILL.md starts by running:

~~~text
python "$skill/scripts/source.py" where
~~~

It prints the resolved **dump**, **mods**, **log** and **gameExe** paths. Resolution order is environment override → an existing saved cache → auto-discovery. If the local dump is absent, run `python <skill>/scripts/source.py fetch-dump` once: it downloads the 58.9 MB zip from the v0.15.0 GitHub Release into `data/` and verifies its SHA-256. Source lookups then work offline. `where --write` caches this machine's paths in a gitignored `local_paths.json` next to SKILL.md.

## Use it

After installing, simply ask your agent about a NecroDancer modding task. SKILL.md is the entry point; it will tell the agent to run path discovery first, then load *one* matching reference instead of the whole library.

Examples of prompts that fit the routes:

- "Help me add a new ring item for Crypt of the NecroDancer showing a hint on pickup. Start from the new-item recipe."
- "My Lua event handler never fires. Look up the event order, the filter contract and the actual source before suggesting a fix."
- "Check whether `itemHealOnLevelChange` exists for v4.2.1-b5713 and cite the docs page and the Lua line."
- "This mod crashes with … — triage the log, find the evidence and propose the smallest verified change."
- "Review this AI-written mod against the scripting contract and list what is still unverified."

A typical lookup loop is deliberately cheap:

~~~text
source.py where                    # resolve this machine's paths
source.py search "MySymbol"        # search the Lua dump / signature cards
docs.py search "MySymbol"          # search the clean API manual
docs.py toc "MyPage"                # show the section list
docs.py show "MyPage" --section "…" # read only the relevant slice
~~~

The scripts live in [skills/necrodancer-modding/scripts/](skills/necrodancer-modding/scripts/). Run them from their actual `$skill` directory, where `$skill` is the folder containing SKILL.md (DSH passes this as the skill resource base). See [references/start-here.md](skills/necrodancer-modding/references/start-here.md) for the complete command list.

## Repository layout

~~~text
README.md, README.zh-CN.md   this page and its Chinese counterpart
CHANGELOGS*.md           version history
LICENSE                      WTFPL (see attribution notes below)
skills/necrodancer-modding/   THE SKILL — copy/install this directory
  SKILL.md                    small agent-facing router (starts with path discovery)
  references/                 15 top-level guides + 56 topics + 4 official-mod study pages
  scripts/                    13 Python helpers (stdlib only)
  data/                       offline snapshots, indexes, metadata and hashes
~~~

The runtime skill does **not** include these READMEs; the public-project documentation lives at the repository root. All files are plain text except the compressed snapshots under `data/`. The 58,901,804-byte dump zip (`necrodancer_dump_4.2.1-b5713.zip`) is stored as a GitHub Release asset, not a git blob, so `npx skills add` clones a small repository; `python scripts/source.py fetch-dump` downloads and SHA-256-verifies it into `data/` on demand. Do not paste `data/` into a model context — query it with the scripts.

## Documentation map

These are the 15 top-level runtime references plus the index of the official-mod study category. Read one; do not read all of them up front.

| Reference | Use it for |
|---|---|
| [start-here.md](skills/necrodancer-modding/references/start-here.md) | Every task: path discovery, lookup layers, truth hierarchy, citation style |
| [topic-index.md](skills/necrodancer-modding/references/topic-index.md) | The 56-topic router and coverage states |
| [technical-concepts.md](skills/necrodancer-modding/references/technical-concepts.md) | Reading order for the 27 technical topics |
| [source-map.md](skills/necrodancer-modding/references/source-map.md) | Where modules, components, callers and examples live in the dump |
| [signature-cards.md](skills/necrodancer-modding/references/signature-cards.md) | How to use the 10,521 Lua signature cards |
| [wiki.md](skills/necrodancer-modding/references/wiki.md) | Wiki snapshot commands and evidence caveats |
| [official-mod-studies/index.md](skills/necrodancer-modding/references/official-mod-studies/index.md) | Comparison and boundaries for the Drift / HyperRando / RC static studies |
| [new-item.md](skills/necrodancer-modding/references/new-item.md) | End-to-end first item: mod.json, Lua, sprite, pools, install, verify |
| [item-lifecycle.md](skills/necrodancer-modding/references/item-lifecycle.md) | Item kinds, schema hooks and the item function lifecycle |
| [modding-walkthrough.md](skills/necrodancer-modding/references/modding-walkthrough.md) | Community-guide digest with corrections (Danizk0, DoubleStar and yuka): handlers, filters, RNG, pools, lobbies, schema markers |
| [weapon-template-sprites.md](skills/necrodancer-modding/references/weapon-template-sprites.md) | Split-template workflow for custom weapon-shape sprite art |
| [scripting-contract.md](skills/necrodancer-modding/references/scripting-contract.md) | Load-time vs run-time, handler/filter contracts, ECS, namespace and script loading |
| [live-reload.md](skills/necrodancer-modding/references/live-reload.md) | Edit-while-running workflow, debug console, logs and persistence |
| [necrodancer-mcp.md](skills/necrodancer-modding/references/necrodancer-mcp.md) | The optional local single-player bridge: 79 `nd_*` tools across six families, safe loop, guards, uninstall and scope limits |
| [preflight.md](skills/necrodancer-modding/references/preflight.md) | Settings/component static checks, evidence levels, what "verified" means |
| [troubleshooting.md](skills/necrodancer-modding/references/troubleshooting.md) | Exact-error triage, gotchas, code-review checklist and verification protocol |

The other docs are the 56 files under [references/topics/](skills/necrodancer-modding/references/topics/) and the 4 pages under [references/official-mod-studies/](skills/necrodancer-modding/references/official-mod-studies/).

## Helper scripts

| Script | What it does |
|---|---|
| `source.py` | Resolve paths (`where`), search the dump (`search`), read one slice (`show`), list/search signature cards (`sig`) |
| `docs.py` | Search and read the clean Synchrony API manual offline: `search / lookup / toc / show --section` |
| `wiki.py` | Search and read the official-certified wiki snapshot, aliases, tables of contents and categories |
| `install_mod.py` | Validate a deliverable tree, back up an existing mod, copy it into `mods/` and verify hashes |
| `tail_log.py` | Follow/read the right NecroDancer.log lines for a task |
| `preflight_mod.py` | Static settings/component sanity checks before launching the game |
| `enable_diagnostic.py` | Check whether the mod is enabled in the available stores and whether the log shows a mount |
| `uninstall_skill.py` | Preview and remove this manually installed Skill directory (`npx skills remove necrodancer-modding -y` for CLI installs) |
| `topic_audit.py` | Validate the 56-topic structure and metadata |
| `sectiontext.py` | Section parser shared by `docs.py` and `wiki.py` |
| `build_signatures.py`, `pack_dump.py`, `fetch_docs.py`, `fetch_wiki.py` | Build-time ingestion helpers for the offline snapshots |

Most helpers need no network. The `fetch_*` tools are for refreshing snapshots from their upstream sources; an ordinary lookup is offline.

## Snapshot and evidence

This project treats evidence in a strict order:

1. the official **Synchrony API documentation** (contract: names, fields, signatures);
2. the extracted **Lua source** (actual behaviour and implementation details);
3. an **actual game run** (the final oracle).

The wiki is a dated, official-certified first-hand source for mechanics, lore and terminology; exact API contracts still come from the manual/Lua. Community-guide digests and official-mod studies are leads, not contracts. Every research page states its scope and open questions.

Facts about the bundled snapshot (`data/snapshot.json` is the source of truth):

- Documentation capture: **680** canonical pages, **7,945** search entries, **7,941** heading sections, about 1.28 million characters. It includes the full **Synchrony API Documentation Overview** as an offline page.
- Lua corpus: **10,521** source-cited definitions; **3,102** files in the compressed dump; scripts, renderers, menus, mods, data and assets are all present.
- Wiki snapshot: **2,283** pages, **503** redirect aliases, **77** categories, **2,354** category edges. The wiki text is attributed upstream and remains CC BY-SA 4.0.
- 56 topics (9 content / 20 mechanics / 27 technical) with a source-cited page each; **28** topic pages also carry official-mod example notes.

**What has actually been run.** The first worked item slice was mounted, loaded and spawned in the live game (`Ring of Embers`: item sprite, hint, pickup). The broad static/CLI validation covers links, topic metadata, hashes, path discovery in simulated other-user environments, and helpers. Since then the documentation and code changes are **source-reviewed** or **statically validated**, not newly game-tested. Details and the evidence ladder are in [preflight.md](skills/necrodancer-modding/references/preflight.md) and [troubleshooting.md](skills/necrodancer-modding/references/troubleshooting.md). Do not turn a passing link check into a gameplay claim.

No engine binary is bundled. The dump contains Lua scripts and game data, not the native runtime. `version`, component effects and event order still have to be checked against the cited pages or source. Uncertainties are deliberately left visible.

**Optional live bridge.** [references/necrodancer-mcp.md](skills/necrodancer-modding/references/necrodancer-mcp.md) documents **NecroMCP v1.0.1**: 79 `nd_*` tools (13 core run-control, 27 API-family, 9 read-only diagnostics, 2 gated DebugCommand, 21 schema/world/menu/soundtrack/Lua, and 7 scenario/reload/event-trace tools), variable-radius/projected views, 11 named action tokens plus `action_id`, `nd_menu_action` and ⚠ `nd_run_lua`, and the uninstall helpers for its mod/mailbox and this Skill. All 79 tools have source/contract coverage; the v0.4–v0.7 additions were live-tested in a paused local single-player run, with fixes after the test rounds; the 27 API-family tools remain source/unit/synthetic only and active-profiler/replay branches remain unobserved. It is an optional local single-player companion with a manual lobby start and a 15-module runtime-whitelist prerequisite; the Skill itself works without it.

## Contributing and feedback

- Found a wrong API name, a missing field, a broken citation or a bad recipe? Open an issue with the **exact file and line**, the page/section, the game version, and (if possible) the documentation or Lua source that proves it.
- Corrections, new references, standalone skills and pull requests are welcome; start with [CONTRIBUTING.md](CONTRIBUTING.md). Keep the evidence label accurate: `game-observed` only with a log/screenshot, `source-reviewed` with a citation, and `user-reported-unverified` where a claim is not yet checked.
- Do not add engine guesses or model memory as fact. Do not paste a huge document into a context file — add a pointer to the right data layer.
- For new system knowledge, prefer an existing topic page over a new top-level file. If you add a top-level reference, update SKILL.md's router and the snapshot metadata.

## Licence and attribution

Original code and documentation in this repository are released under the **WTFPL** ([LICENSE](LICENSE)). The bundled snapshots summarise or quote third-party material and keep their upstream provenance: the Synchrony API documentation, the extracted game scripts/mod data, and the official-certified NecroDancer Wiki (CC BY-SA 4.0, see `data/snapshot.json` for the recorded source, date and hashes). Those upstream texts and game assets are not claimed to be original work. All product names belong to their respective owners.

See [CHANGELOGS.md](CHANGELOGS.md) for the release history.