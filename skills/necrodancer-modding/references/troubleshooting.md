# Troubleshooting and verification

## Start with exact evidence

1. Capture the **first relevant error line** (not just the last line) from the game log or Lua console. Do not paraphrase identifiers.
2. Search that text in the dump: `python scripts/source.py search "the exact message" --scope scripts --limit 20 --context 1`. If regex characters appear, escape them or use a plain unique substring. Then `source.py show` the file and line it reports.
3. Search the symbol in docs too: `docs.py search "symbolName"` then `show` the hit. Read the manual and the actual consumer; both.
4. State one hypothesis, make one change, rerun the same check. Log result in your MODLOG/notes.
5. **3-strike rule:** after the same failure repeats 3 times, stop. Summarize what was tried, the input/output, and change approach or report the blocker. Do not keep playing with unrelated fields.

Log path: run `python scripts/source.py where`. The live log is next to the game exe, typically `...\Necrodancer64\NecroDancer.log`. Find it rather than hard-coding a path.
- PowerShell: `Get-Content $log -Tail 80`, `Select-String -Path $log -Pattern 'NecroSkillDemo|error'`.
- In-game debug output overlay: F1 when Shift is held (source: DebugKeys). Lua console: **Shift+F4** (hold Shift while pressing F4 — F4 alone is gated out at DebugKeys.lua:66-68,172-179), when enabled in single-player. Setting name "Enable debug console" (ID debugConsole.enabled, default OFF). First use may warn that leaderboards are disabled; re-enter the command to confirm, per DebugEval.lua:74-117. Use a disposable save.

## Triage table

| Symptom | Check first | Evidence/reference |
|---|---|---|
| Module/script not loaded | Is the file .lua under the path selected by mod.json `api.scriptPath`? For the New Mod template it is the **mod root** (`api.scriptPath=""`). Is the mod enabled? Reload/restart after adding files. | ModScriptProvider.lua:75-93,130-190; ModTemplate.lua:46-48,113-121 |
| "Permission denied" when a mod requires a module (e.g. `core.StandardLibrary`, `system.mod.ModLoader`, `system.file.Storage`) | A mod’s `require` is gated by `wos.game.mods.scriptWhitelist`; `scriptBlacklist` wins. Default 4.2.1 allows `necro.*` but blacklists `necro.mod.*`; allowlist the full module path and remove conflicting blacklist entries, then restart. Our live runs used whitelist `["*"]` / blacklist `[]` — not a stock config. | system/mod/ModScriptProvider.lua:68-93; [lua topic](topics/technical-concepts/lua.md); [NecroMCP prerequisites](necrodancer-mcp.md) |
| "Invalid identifier ... (mod namespace is ...)" | New entity name has an underscore with the wrong or missing namespace prefix. Use bare `RingOfEmbers` so the prefix is added, or the exact `<Namespace>_` form. | ScriptMetaInfo.lua:69-89 |
| Entity loads but no texture / blank sprite | Texture must be the game resource path `mods/<namespace>/gfx/....png` (not an OS absolute path); width/height match actual, usually 24x24; file exists. | CommonItem.lua:183-219; sprite component docs |
| Item never drops | Pool component has weights? Every intended pool explicit? Weight at that tier > 0? last array element repeats, missing index uses last (or 0). Use debug spawn to separate entity vs pool issues. | ItemGeneration.lua:75-128,216,276-291 |
| Item too common / absent on later floors | The array is **tier-indexed**, not probabilities. Larger arrays cover more tiers and the last value applies to all later tiers. | ItemGeneration.lua:276-291 |
| Error indexing nil while writing a component | Wrong component/field name, missing required sibling field, or a component not on this entity type. Check docs and read the loader. | docs component page + source |
| Load-time error about ECS / schema / gameplay APIs | You accessed runtime state at module top level. Move the call inside an event handler; require lazily if needed. | overview/#load-time-vs-run-time; scripting-contract.md |
| Handler runs for every entity or too often | Use `filter = "componentName"` or correct `key` for that event; confirm the event callback fires on each turn/entity. | overview/#filtering; event docs |
| Schema edit not taking effect | Hook is not firing/order is wrong. Use documented schema-load events/`customEntities.extend` or read `EntityGenerator.lua:27-43` for item order. | source-map.md |
| Spawn says "Cannot spawn entities in online games" / no valid entity type | `commands.spawn` requires single-player; check the entity ID includes `<Namespace>_`; check the exact ID in logs. | DebugCommands.lua:147-165 |
| Shift+F4 does not open a console | "Enable debug console" is OFF by default; set ON/SINGLE_PLAYER. Close chat, then **hold Shift while pressing F4**. F4 alone is ignored by the Shift gate. | DebugEval.lua:33-40,74-79; DebugKeys.lua:66-90,172-179 |
| Changes after edit don't show | Loaded unpacked mods on Windows/Linux watch .lua files (official overview: live-reloading-and-variables). Check the file is under the mod and that the log shows new output. Try Shift+F7 manual reload, toggle the mod, or restart. | live-reload.md; overview/#live-reloading-and-variables |
| API help changed after game update | Check observed game version against snapshot 4.2.1-b5713; re-query the installed dump/docs, don't carry old assumptions. | ../data/snapshot.json |
| Settings never show up in Options | First inspect the factory binding: a `local` without `autoRegister` never registers; a discarded return never registers (`SettingsStorage.lua:591-600`, `DynamicGlobal.lua:52-76`). Use a module-level global, or `autoRegister=true` + `settingsStorage.get(key)`. Then verify from the **Options root** → Mod Options → display-name group; Ctrl+F inside a game-options subpage may search a narrower tree. Run `preflight_mod.py`. | Aftertone field report 2026-12-18; [preflight.md](preflight.md) ``2–3 |
| `Attempt to access invalid component aftertoneEchoRing on Aftertone_EchoRing. Did you mean itemCommon?` | `components.register` keys are namespace-prefixed like entities: registering `aftertoneEchoRing` in namespace `Aftertone` makes `Aftertone_aftertoneEchoRing`. Use the final name in the entity definition, `filter`, and reads (`ring[FINAL]`). `preflight_mod.py` prints final names and warns about bare references. | Components.lua:242-279; ScriptMetaInfo.lua:69-89; [preflight.md](preflight.md) `4 |
| The setting's local is always truthy | `autoRegister=true` registers immediately but returns the **key string**, not a boolean. Read with `settingsStorage.get(key)`, or use a module-level global without `autoRegister`. | DynamicGlobal.lua:94-119; RunSettings.lua:6-13; [preflight.md](preflight.md) `2 |
| Mod vanishes after a full restart; no [error], log has `Unmounting mod ...` | It was not in the startup target list. Compare `SynchronyOptions.lua`, the newest `SynchronyUser_<SteamID>.lua` and `userconfig.json` via `enable_diagnostic.py`. Do not hand-edit config; use the in-game Mods switch or a full verified-backup restore with the game closed. | [preflight.md](preflight.md) `5; Mods.lua:29-34 |
| `Event type 'cycle' is inaccessible` / `rawget` nil / `require "system.events.Events"` cyclic | `event.error` and `event.cycle` are not subscribable from an ordinary mod; rawget is not exposed in the sandbox and that require is unsafe at load. Use `log.info`/`log.warn` with a prefix and documented events. | Aftertone field report; [preflight.md](preflight.md) `6 |
| Menu screenshot keeps failing with WINDOW_CHANGED or is off-screen | Try once or twice, then use the environment fallback: move/resize the window on-screen via UI Automation Transform, capture the DPI-aware desktop with PowerShell CopyFromScreen, crop before viewing, send window-directed keys. This is tool-layer only, not gameplay proof. | aftertone field report; [preflight.md](preflight.md) `7 |
| Manual config edit caused parse failure / mod still vanishes | Never splice strings; an extra brace or one stale enabled list is enough. Keep game closed, use a whole verified backup, structurally parse JSON and re-check every active store. | aftertone field report; [preflight.md](preflight.md) `5 |

Record every error and its resolution in your notes (e.g. MODLOG.md / findings log).

## Evidence ladder — never collapse the levels

1. **Source-reviewed** — docs + Lua path:line; say `source-reviewed, not game-tested`.
2. **Preflight** — `preflight_mod.py` is green: static text checks only.
3. **Installed** — live mods files match workspace hashes.
4. **Loaded this boot** — log says `Mounting ...` and the mod's registration line printed; no traceback.
5. **UI-confirmed** — a screenshot/user report shows the specific screen (e.g. settings exist and default checked).
6. **Gameplay-confirmed** — a specific effect happened in a real run (same say which property; not implied by rung 4–5).

**Persistence needs a full exit + relaunch** — a successful live reload is not a persistence test. Aftertone got only these actual confirmations: enabled after restart, both settings visible/default ON and found from the Options root, no HUD component error after the fix. Its combat numbers and pool distribution were not gameplay-verified. See [preflight.md](preflight.md) `8–9 for templates.

## New-item verification protocol (short)

The full commands are in new-item.md §4. Default when the user asked for a working mod: install and verify it (do not stop at a workspace deliverable unless asked).

1. **Preflight:** run §python scripts/preflight_mod.py <moddir>§ and fix its ERROR lines; also check mod.json JSON, namespace=directory, every call against §source.py sig§, fields against docs/source. A simple data-only item needs no pip/mock framework.
2. **Install:** `python scripts/install_mod.py <moddir>` copies into the live mods folder; it refuses to overwrite different content unless `--force` (which makes a timestamped backup; ask first). Enable it in game via **Customize → Mods**. Do not hand-edit userconfig as an enable shortcut.
3. **Load proof:** `python scripts/tail_log.py --lines 40 --pattern "MyMod|error|Error" --timeout 60`. The example prints `NecroSkillDemo: registered NecroSkillDemo_RingOfEmbers` after its mount line. A missing mount means not enabled (or missing from the target list: enable_diagnostic.py); a Lua traceback means loaded but failing.
   **Persistence check:** fully exit the game, relaunch, confirm §Mounting ...§ again and run §python scripts/enable_diagnostic.py <ModName>§; compare all relevant stores. Successful reload does not count.
4. **Optional spawn proof (single-player, disposable run):** enable "Enable debug console"; press **Shift+F4** with chat closed. Enter e.g. `spawn("NecroSkillDemo_RingOfEmbers", 1, 0)`; if it first shows only the leaderboard warning, enter again. This spawns one tile to the right (`DebugCommands.lua:147-165`). It does not prove loot distribution/pricing.
5. **Observe:** sprite/hint/pickup/effects visible? State clearly what was game-observed vs source-reviewed. Real drops need a separate normal run; do not claim a rate from a weight.
6. **Budget:** one change → one observation; after two verification passes without new evidence or three repeats of the same error, stop and report. Do not spin up extra harnesses.

## Review checklist when reading AI-written mod code

- API names/fields/enum values exist in docs/Lua and are spelled exactly.
- Top-level side effects only register things; runtime state work is inside callbacks.
- Handler names unique; filter/key correct; no mod-wide per-frame work unless required.
- Callbacks guard optional components; no invented variables (watch for globals that Lua silently reads as nil).
- All script files auto-load: no stub copy left that double-registers items.
- Namespace prefix correct; path consistent; resource path in texture is the game path.
- Pool values are tier-indexed arrays with >0 weights; no "probability" assumption.
- No conflict with existing entities/mod namespaces; no overwrite of a loaded template.
- Tests documented; actual game run clearly distinguished from source reading.

