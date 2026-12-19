# NecroMCP — drive a local single-player run through a local MCP bridge

**Snapshot:** Necrodancer v4.2.1-b5713 / Synchrony 4.2.1, NecroMCP **v0.7.0** (2026-12-19). **v0.7.0 adds 7 scenario/reload/event-trace tools (79 nd_* total; 104 tests; 66-line main.lua + 18 inert modules; v07_scenario/reload/trace plus v07_tools.py): all 7 called live after 2 late fixes. The v0.6.0 pass had added 21 schema/world/menu/soundtrack/Lua tools (then 72 total, 99 tests, 59-line main + 15 modules); its live fixes included the run_lua std env, loadedScripts enum discovery and get_entity default component names.** **Evidence:** both v0.6 and v0.7 additions have live calls (2026-12-19); see the Evidence boundary below.

Use this page when an agent needs to **read or act in a live local single-player run without screen/keyboard automation**, or when asked how NecroMCP works. It is an optional companion project, not a game API. Project-relative citations below (`necrodancer_mcp/...`, `mods/...`, `docs/...`) refer to the necrodancer-mcp repository; game Lua citations keep the dump-relative convention.

## What it is — and is not

- A two-part bridge: a Lua mod under `mods/NecroMCP/scripts/` (66-line `main.lua` boot glue plus 18 inert factory modules in `scripts/necromcp/`: protocol, context, readers, settings, actions, control, requests, mailbox, v03_readers, v04_readers, v05_debug, v06_schema, v06_world, v06_menu, v06_script, v07_scenario, v07_reload, v07_trace) runs inside the game, and a Python stdlib MCP server (`necrodancer_mcp/server.py` + `v03_tools.py` + `v04_tools.py` + `v05_tools.py` + `v06_tools.py` + `v07_tools.py`) exposes tools to an MCP host such as DSH.
- Reads a small, visibility-limited snapshot; submits **normal player inputs** through `gameInput.add`; a small settings allowlist uses `settingsStorage`. It does **not** assign position, HP, enemies, world or turn fields. v0.6.0 adds three deliberate state-changing exceptions: `nd_menu_action` invokes the selected menu callback, `nd_run_lua` is a ⚠ sandbox escape, and `nd_set_character_soundtrack` writes a user-visible audio mapping. v0.3.0 added 27 family tools (25 read-only; `nd_skip_cutscene`, `nd_set_local_coop_count`); v0.4.0 added 9 getter-only diagnostics; v0.5.0 added view options, 11 named nd_act tokens and two gated DebugCommand tools. v0.7.0 adds scenario commands, reload, load report and event trace. No hidden-memory read.
- **Local single-player only.** No multiplayer or replay-safety claim. A plan is not a combat-safety promise.
- There is **no dedicated start-run tool**. Start the run via the normal lobby, or use the explicit menu tools below. `nd_get_menu` is read-only; **`nd_menu_action`** can select/activate/back on the CURRENT menu via the game callbacks. No auto-win, combat AI or general modding API.

## First use: prerequisites and ownership

1. Use Windows, game v4.2.1-b5713 and Synchrony 4.2.1; Python 3.11+ (stdlib only). Only this snapshot was tested.
2. Install the mod at `%LOCALAPPDATA%/NecroDancer/mods/NecroMCP` (the project has `mods/NecroMCP`: `mod.json` + `scripts/main.lua` + the `scripts/necromcp/` modules), launch the game and enable **NecroMCP** in the in-game Mods list. Disable the old **NecroStorageProbe** if it is present.
3. **Whitelist precondition (do not silently edit config):** the mod requires the internal `system.file.Storage` module. A default install does not put it in `wos.game.mods.scriptWhitelist` and will report Permission denied. The tested machine already had whitelist `["*"]` / blacklist `[]`; on another install the user must explicitly allow `system.file.Storage` (prefer the exact module name over a wildcard). See the repository README "Runtime prerequisites".
4. Dedicated mailbox files: `%LOCALAPPDATA%/NecroDancer/NecroMCP/request.json` and `response.json` (Storage prefix `NecroMCP`, `Storage.Location.USER_DATA_TRANSIENT`). **NecroDancer.log is diagnostics only, never an RPC channel.**
5. One server may own the real mailbox. In this DSH workspace the connector `custom-necrodancer-mcp` is configured **project-scoped** for the necrodancer-mcp workspace (stdio, expect 79 tools after a host reload; older cached lists may show fewer). Keep that one; do not add a duplicate connector or start a second server for the same mailbox. Other workspaces need their own connector configuration.
6. Standalone only when no host server is running: `python -m necrodancer_mcp.server` from the project root — newline-delimited JSON-RPC 2.0 over stdio, diagnostics on stderr; optional `--mailbox-dir <dir>` and `--timeout-ms 1000` are for isolated tests. `python scripts/smoke_client.py --get-settings` asserts all 79 tools; `--expect in-run` checks a run.

In a DSH host, tools usually appear as `mcp__necrodancer-mcp__nd_get_state` etc; the prefix is host-dependent. The short names below are the MCP names. **Breaking rename in v0.3.0:** every old `necrodancer_*` tool name is now `nd_*` (including `nd_get_known_map`); no aliases remain. If the host still lists `necrodancer_*`, its connector cache is stale.

## The safe operating loop

1. **Read first.** Call **nd_get_state {}**. If `{"in_run": false}`, there is no loaded run (this also cannot tell a lobby floor from a menu overlay). Use the normal UI to reach the single-player lobby floor. From the default spawn, window-directed keys `Down, Down, Left` were observed to enter the All Zones stair; wait about 1.5 s, then call get_state until `in_run:true`. This key sequence is a tested default-spawn fact, not a general menu API. Escape steps back out of menus.
2. **Pause before thinking.** Call **nd_pause {}** (idempotent; expect `{"paused":true}`). A paused state should be stable: a short wait and re-read should give the same state/current_turn_id. Unpaused turns advance while the model thinks.
3. **Look.** Call **nd_get_view {}** (works paused). It returns the state plus a radius-4, 9×9 row-major grid centred on the player. Optional **radius** (integer 1–8, default 4; at most 17×17) and **include** (1–3 distinct names from tiles, entities, resources) narrow the reply. include is server-side projection only: the full view is still validated and fed to nd_get_known_map. Coordinates: +x right, +y down (up is y−1); `tiles` kinds are `floor`, `wall_or_obstacle`, `hazard`, `item`, `unknown`, `out_of_bounds`; nearby visible entities are informational. Only **floor** is a movement candidate. `unknown` is not revealed map.
4. **Plan from this view.** **nd_plan_path {"x": X, "y": Y}** is server-local BFS over floor tiles only; no game input. Expect reachable:true + path/directions/steps (a current-tile target gives an empty path, steps 0). Walls, unknown, hazard, item/out-of-bounds or outside the view return structured refusals. Never override a refusal.
5. **Act once, then re-read.** **nd_move_to {"x": X, "y": Y}** takes a fresh view, replans, refuses before input if invalid or longer than 8 steps, otherwise calls run_steps exactly once. `reached:true` requires the actual final x/y to equal the target. No auto-replan, no retry. Then call **nd_get_view {}** again. Success means the observation, not the request.
6. **Lower level:** **nd_step {"direction":"up"|"down"|"left"|"right"|"wait"}** = one pause-safe step; **nd_run_steps {"actions":[...]}** = 1–16 tokens from the same set. `accepted:true,paused:true` only says the normal Input.add was accepted and it re-paused — re-read state/view; the move may have been blocked. **nd_act** accepts exactly one `action` token (up, down, left, right, wait, bomb, item_1, item_2, spell_1, spell_2, throw) or the legacy `direction` (up/down/left/right). It is one normal Input.add and **not pause-safe**; use it for item/spell/throw/bomb actions, then read state/view. `nd_use_bomb` has been removed — use `nd_act {"action":"bomb"}`.
7. **Optional reads:** **nd_get_inventory {}** returns bounded observed inventory/equipment records, slot contents/counts/totals and gold/diamonds (truncation flags included). **nd_get_known_map {}** returns a bounded, in-memory, **non-authoritative** merge of validated get_view observations only; unknown is never stored, it resets outside a run or on identity/turn rewind, and it must not be used for pathfinding. Use `nd_act` for bomb/item/spell/throw; never assume combat safety.
8. **Debug commands (optional, state-changing):** **nd_list_debug_commands {}** returns sorted command names (+ optional params hints; event.debugCommand-only names are not enumerable). **nd_run_debug_command {"name":"…","args":[…]?}** validates a name matching ^[A-Za-z_][A-Za-z0-9_]{0,95}$ and ≤16 args, then checks the same DebugEval.isEnabled() gate as the console. Disabled returns debug_console_disabled; nothing runs. On success it mirrors the console session flag debugConsole.used (leaderboard_disabled:true for this session) and pcalls the named command — no Lua source (use nd_run_lua for arbitrary Lua). Returned ok:true only means it did not error: re-read state/view/inventory/log. Details below.
9. **Settings:** **nd_get_settings {}** returns four fixed entries; writable ones are **music_volume**, **sound_volume** (finite number in [0,1], 0.05 grid) and **vsync** (JSON boolean). framerate_limit is read-only. Call **nd_set_setting** with exactly `{"name":"music_volume","value":0.25}` etc. Record the previous value, read it back and restore the original before finishing. No raw config edits.
10. **Finish:** call **nd_pause {}** if needed, then use the normal pause menu: with “继续游戏” selected, press Down six times to “退出至大厅”, Enter, then Enter to confirm “是”. Confirm get_state returns `{"in_run":false}`. Restore any changed settings; leave NecroStorageProbe disabled and do not delete evidence. See the cleanup section below.

## Core tool reference (13 exact short names; nd_use_bomb removed)

| Tool | Kind | Use |
|---|---|---|
| nd_get_state | read | Snapshot: in_run + 12 run fields (player/entity ids, entity_name, hp/max_hp, x/y, level_number/floor/zone, current_turn_id); exactly {"in_run":false} outside a run. |
| nd_get_view | read | Paused-safe state + variable-radius classified tiles + visible entities + resources/truncation. Optional radius 1–8 (default 4) and include subset (server-side projection). |
| nd_pause | control | Pause a loaded local single-player run; idempotent. Opens the normal pause menu. |
| nd_resume | control | Unpause with stateControl.unpause(0). Usually unnecessary; prefer pause/step/move_to. |
| nd_step | input | One pause-safe token: up/down/left/right/wait. Unpause → beat window → one Input.add → observe → repause. |
| nd_run_steps | input | 1–16 pause-safe tokens sequentially; per-step results/final_state, stopped_at on first rejection, no retry. |
| nd_act | input | One of 11 named normal actions (directions, wait, bomb, item_1/2, spell_1/2, throw) or legacy direction; one Input.add, **not pause-safe**. Prefer pause-safe steps for movement. |
| nd_plan_path | read/local | Fresh view → shortest floor-only four-neighbour BFS to integer x,y; no game input. |
| nd_move_to | input/local | Fresh view → plan → cap 8 → exactly one run_steps call; reached comes only from actual final x/y; no auto-replan. |
| nd_get_inventory | read | Bounded inventory/equipment, slots/counts/totals, optional gold/diamonds, truncation flags. |
| nd_get_settings | read | Fixed settings allowlist and names of writable settings; works in lobby. |
| nd_set_setting | config | One of the three writable settings through settingsStorage with validation, readback, save and restore-on-error. |
| nd_get_known_map | read/local | Bounded non-authoritative ledger fed only by validated get_view responses; resets on run/identity/turn rewind. |

### v0.3.0 API-family tools (27 exact names)

All 79 tool names have the `nd_` prefix. The 27 new tools below are **read-only except the two guarded controls**; they were source-reviewed/unit/synthetic-fixture tested, **not live-game-tested**. The repository's `docs/tool-reference.md` (中文: `docs/tool-reference.zh-CN.md`) has the per-tool arguments, caps, return fields and guards. Do not invent extra ones.

| Family | Tools |
|---|---|
| Music / beat / time scale | nd_get_music, nd_get_beat, nd_get_time_scale |
| Autosave / cutscene / character select | nd_get_autosave, nd_get_cutscene, **nd_skip_cutscene**, nd_get_character_select |
| Chat / blocklist | nd_get_chat, nd_get_blocklist |
| Session / players / instance / local co-op | nd_get_session, nd_list_players, nd_get_instance, **nd_set_local_coop_count** |
| Leaderboards / stats / replays / dungeons | nd_get_leaderboard_summary, nd_get_personal_stats, nd_list_replays, nd_list_dungeons, nd_get_win_streak |
| Localization / menu | nd_list_languages, nd_translate, nd_get_menu |
| Mods / DLC / levels | nd_list_mods, nd_get_mod, nd_get_content_availability, nd_get_level_info, nd_get_level_plan |
| Run summary | nd_get_run_summary |

- **Read-only families:** call them for context (music timing, session, session/player list, level info, languages, menu labels, mods/DLC, run summary). They send no input or mutator. `nd_get_menu` is read-only data; use the state-changing `nd_menu_action` for menu control. `nd_get_beat`/`nd_get_time_scale`/`nd_get_level_info` are in-run only and return `in_run:false` outside. `nd_get_leaderboard_summary` never submits; `nd_list_replays` never reads .data; `nd_get_chat` never sends.
- **nd_skip_cutscene {}** — guarded control: only local single-player active, cutscene active and unfinished, no replay active. Returns `{requested:true}` after pcall(cutscene.skip()), then poll `nd_get_cutscene`. Errors: `not_local_single_player`, `no_active_cutscene`. No arguments.
- **nd_set_local_coop_count {count:1..4}** — guarded control: local single-player lobby, no pending transition, not duplicate window. Errors: `not_local_single_player`, `not_in_lobby`, `busy`. Same count → already_at_count:true; else async {requested,before,dispatched:true}. Poll `nd_get_session`; never claim applied or blindly resend.
- Bounded listing defaults: `nd_get_chat` 20 (max 50), `nd_get_blocklist` 50 (max 200), `nd_list_replays` 20 (max 50, optional category), `nd_list_dungeons` 20 (max 50), `nd_get_menu` 20 (max 20, offset), `nd_list_mods` 20 (max 50, scope loaded|all|unloaded), `nd_get_level_plan` 20 (max 20). Respect `truncated`, `available:false`, `failure` and null fields — never fill missing data in.

### Read-only diagnostics (9 exact names)

All nine are getter-only and safe to use for diagnosing a stuck or surprising state; no new writes. Repository detail: docs/tool-reference.md (zh-CN twin).

| Tool | Args | Read |
|---|---|---|
| nd_get_debug_state | none | debug_console enabled/evaluator_enabled, overlay enabled/mode/count, performance + profiler flags, errors flags and error_mods (≤30 sorted) |
| nd_get_performance | none | framerate, total_frame_time/tick_time/render_time/target_time, memory_usage, system_ram, named render_performance map (live: 23 fields) |
| nd_get_profiler | limit 1–20, default 5 | active/log_limit_reached, log_count, sample_count, number_count, truncated, recent (frame_time number or sample times/vm_preview/index) |
| nd_get_state_control | none | start_allowed, pause_allowed, seek_allowed, restart_allowed, enter_lobby_allowed, change_level_allowed, cooldown_active |
| nd_get_window_state | none | focused/minimized/maximized/fullscreen/system_ui_visible; width/height/view_width/view_height/framerate_limit |
| nd_get_input_state | none | held_keys, pressed_keys (sorted, ≤32 each), frame_index, any_key_pressed, on_screen_keyboard_visible |
| nd_get_sync_state | none | action_buffer ids/flags + participant_player_ids (≤16); rollback turn bounds; synchronizer flags + optional desync_notification |
| nd_get_replay_state | none | ReplayPlayer flags; count fields and replay-level fields only when their getters return numbers |
| nd_read_log_tail | limit 1–100, default 20 | line_count, returned, truncated, clipped, lines [{number,text≤500,clipped}] |

- Use nd_get_window_state (focused/minimized) + nd_get_input_state first when input seems ignored, then nd_get_debug_state for error flags. The input lists are a frame snapshot: pressed_keys is momentary. any_key_pressed is true when the game getter says true, otherwise derived from pressed_keys non-empty (the raw getter returned nil in ordinary live frames). In the live check a 120 ms Up hold reported held_keys:["up"], pressed_keys:[], any_key_pressed:false, and a held Shift was not in held_keys.
- nd_get_state_control values are permission predicates, not guarantees. nd_get_sync_state only reports; no rollback/resync exists. nd_get_replay_state only reports; inactive replay omits nil fields.
- nd_get_performance.render_performance is a named map, not the raw alternating array: pair rawRender[i] label with rawRender[i+1] value (≤48; 23 live). nd_get_profiler with log_count:0 may just mean performance logging is off; active-profiler records were not live-exercised.
- nd_read_log_tail reads the whole log internally then returns a bounded tail. line_count excludes the trailing newline; returned=#lines. This works even with the debug console closed. None of these tools executes Lua, changes overlay/profiler state, focuses the window, injects input or edits logs.
- After any timeout re-read state; never loop-retry. 104 standard-library tests pass.

### v0.5.0 — view options, 11 named action tokens and gated DebugCommand tools

- **nd_get_view {radius?, include?}** — radius is an integer 1–8 (default 4; side 2×radius+1, at most 17×17 = 289 tiles). include is a non-empty list of 1–3 distinct names from tiles, entities, resources. With include, top-level state fields are unchanged and view keeps orientation, radius, entity_count_total, truncated plus the selected groups. **include is projected only by the MCP server**: the complete snapshot is still validated and fed to nd_get_known_map before projection. Unknown fields, boolean radius, out-of-range radius, empty/duplicate/unknown include → local tool error with no mailbox request. Direct mailbox callers send get_view {"radius":N} only. Repository detail: docs/tool-reference.md.
- **nd_act** — exactly one of **action** ∈ {up, down, left, right, wait, bomb, item_1, item_2, spell_1, spell_2, throw} or legacy **direction** ∈ {up,down,left,right}. Any other token, both fields or neither is rejected before the mailbox. These are normal player actions (Action.Special IDLE/BOMB/ITEM_1/ITEM_2/SPELL_1/SPELL_2/THROW); one gameInput.add, **not pause-safe**, so read state/view after. **nd_use_bomb has been removed** — replace it with nd_act {"action":"bomb"}.
- **nd_list_debug_commands {}** — read-only. Returns command_count, commands (sorted [{name, params?}]) and note. It enumerates necro.debug.DebugCommands.commands with pairs and merges a snapshot-fixed list of 48 built-in command names; built-ins are behind the table's __index, so pairs alone returns none (live command_count 48). parms hints clipped. Commands registered only via event.debugCommand are callable but not enumerable. No gate check and no execution.
- **nd_run_debug_command {name, args?}** — state-changing. name matches ^[A-Za-z_][A-Za-z0-9_]{0,95}$, args is an optional JSON array of 0–16 items (default []). After local validation it checks the console's DebugEval.isEnabled() gate; disabled → tool error debug_console_disabled and nothing runs. On success it mirrors the console's session flag debugConsole.used (remoteSettings setLocalOverrideValue plus attempted upload, pcall) so returns leaderboard_disabled:true (leaderboards disqualified for this session; no persistent setting). It calls `commandsTable[name](unpack(args,1,#args))` in pcall; no Lua source is accepted. Success: {ok:true,name,args_count,result_type,leaderboard_disabled:true} plus result only for number/boolean/string≤400 characters. Errors: invalid_params, api_unavailable, debug_console_disabled, unknown_command, debug_command_failed, internal_error. ok:true only means no error, not that the run is safe. Re-read state/view/inventory or nd_read_log_tail after. Full detail: docs/tool-reference.md.

### v0.6.0 — schema, world, menu, soundtrack, enums and Lua (21 exact names; then 72 total)

Read the exact arguments and returned shapes in the repository's single current **docs/tool-reference.md** / **docs/tool-reference.zh-CN.md**. `docs/CHANGELOGS.md` holds the version history. Evidence: all 21 were called live on 2026-12-19 after a mid-run reload (mod metadata still 0.5.0 during the test; source says 0.6.0); the field-type label is a runtime heuristic, not an API contract.

| Tool | Args / purpose |
|---|---|
| nd_list_entity_types | query?, component?, offset?, limit? (1–200) — bounded live ECS prototype index including mod types (live total 1074). |
| nd_get_entity_schema | type_name, component?, include_fields? (default true) — component names plus field names, inferred types, default, mutability, enum names (Cadence: 274 components, 502 fields). |
| nd_list_components / nd_get_component_schema | query? / component — registered component index (live health total 36) and one component's field schema. |
| nd_list_tiles / nd_get_tile_schema | query?/offset?/limit? or tile_id — live registry (563 tiles); tile 185 was Floor. |
| nd_get_segments | none — current level segment count + bounds; in_run:false outside a run (live: 1 segment, x −14 y −13 w 35 h 34). |
| nd_list_enums / nd_get_enum | query?, include_values?, offset?, limit? 1–200 / name or unique suffix — dynamic enum tables from sequence/string/bitmask; live 235 found. Action.Special has built-in and mod-added entries. |
| nd_get_attack_flags | none — live Attack.Flag and FlagGroup memberships (live 16 flags; mod values included). |
| nd_get_descent_types | none — live Descent.Type values with ids/pretty names (mod values included). |
| nd_list_custom_actions | include_builtin? — live Action.Special membership; use its numeric action_id with **nd_act {"action_id":N}**. live 18 values (core 0,9,10,11,12,13,14 and mod 15–25; is_custom may be false for registered-but-not-in-`data.custom` mod actions). |
| nd_list_soundtracks | none — 20 live characters, artist list, active/default ids. |
| nd_set_character_soundtrack | character, artist_id (0/null clears) — ⚠ state-changing but non-destructive; uses the same setCharacterArtist path as the Change Soundtrack menu and may persist. live Cadence 1→7→1. |
| nd_query_entities | type_name?, component?, query?, offset?, limit? 1–200 — live ECS rows (id, type_name, x/y, hp/max_hp; live total 87 before the Bomb was used). |
| nd_get_entity | id, component?, include_fields? — by default returns component **names only** (fast); pass one component, or include_fields:true for all fields (slow: a full Cadence dump timed out before this default was added; after fix 256ms). Values are JSON-safe approximations. |
| nd_get_tile_at | x,y — metadata at current-run coordinates (+x right, +y down): in_bounds/tile_id/name/solid/scalar info; in_run:false outside. |
| nd_get_errors | none — read-only error_mods/errorLines/executionErrors + ScriptLoader load errors and invalid/duplicate handler counts (≤50); never clears them. |
| nd_get_event_handlers | event?, query?, offset?, limit? 1–200 — events or one event's handlers (name, key, script, priority, override count). live tick: 82 handlers; turn query: 2 event rows. modification_count is Events.getModificationCount as returned; do not infer a semantic beyond that. |
| nd_menu_action | ⚠ action (select/activate/left/right/special/back), plus id or index exactly one for select; affects CURRENT menu via the same entry callback. Call nd_get_menu first. Live: selected, activated, drew, and backed out of Mods/Customize/pause. A toggle followed only by menu_action back did not log a reload in one attempt; verify the resulting state instead of assuming. |
| nd_run_lua | ⚠ code ≤64000, args? (Lua varargs `...`), max_steps 1000–50000000 (default 2,000,000). `core.StandardLibrary.loadstring` sandbox escape: can read/modify client files, corrupt state or crash. Returns type-tagged JSON-safe values (≤16): results, stage load|run, ok, error, budget_exceeded, elapsed_ms. Env exposes `std`, `std.debug`, `require` (cached-first; arbitrary load may fail), rawget/setfenv; live tests: type(std)=table, typed multiple results, args varargs, syntax stage load, infinite loop budget_exceeded. It does NOT wait game ticks; prefer typed tools for routine reads. |

- **nd_act action_id** is accepted live: with a beat-windowed submission, `{"action_id":11}` spawned BombLit and the Bomb was consumed, state turn 2114→2129. It must be a numeric Action.Special value; use `nd_list_custom_actions` for ids. Numeric action IDs are not arbitrary globals. Named tokens and action_id are mutually exclusive; do not confuse the engine's Action enum with server-side validation. Do not claim action_id was tried with a third-party mod's custom action specially; list has 18 ids live.
- **nd_get_entity** default changed during live loop: use component for fields. `include_fields:true` with a 274-component entity is expensive; prefer a targeted component.
- **enum discovery** after the live fix walks `scriptLoader.loadedScripts` exports (bounded); `std.package.loaded` was almost empty in a loadstring chunk. Names are full or unique suffixes. Live Action.Special and mod ids appear.
- **Error triage:** use nd_get_errors → nd_get_event_handlers → nd_read_log_tail; the errors getter is read-only and does not call collectErrors. For a menu result, nd_get_menu is current selection; after any state-changing menu/Lua call re-read state/view/errors.

### v0.7.0 — enum fields, scenario commands, reload and event trace (7 new tools; 79 total)

- **nd_list_enums / nd_get_enum**: every enum record now also has `accepted_names` (accepted spellings, e.g. full name, suffix `Action.Special`, `Special`) and `preview_values` (first 5, full values with include_values). Use this to avoid enum-name guessing.
- **nd_scenario_spawn(entity_type, dx=0, dy=0, attributes?)**, **nd_scenario_goto_level(level_number 1..999)**, **nd_scenario_set_time_scale(factor 0.05..20)** wrap built-in DebugCommands.spawn / level / timeScale, so they share the DebugEval gate and set the session leaderboard-disabled flag. **nd_scenario_select_character(character)** calls DebugCommands.char — it only changes the lobby's next-run selection, NOT the current run actor (nd_get_state may still say Cadence). Verify with nd_get_state / nd_get_time_scale / nd_get_character_select.
- **nd_reload_mod(name)**: paused-only in a run; reloads one mounted unpacked mod through ModLoader.loadMods after setting reloadPending (looked up through std.getfenv(modLoader.loadMods), not an upvalue). It is NOT transactional: returns before/after/loader_errors; follow with nd_get_mod_load_report. Live self-reload of NecroMCP succeeded after the getfenv fix. Stop nd_trace_events first: its wrappers and state are lost on reload.
- **nd_get_mod_load_report(name)**: read-only mounted/enabled/version/namespace/priority/package/path/loaded_script_count/load_errors/pending_changes/valid_version_loaded summary.
- **nd_trace_events({action:"start"|"read"|"stop"|"clear"})**: start accepts events (1–64 exact selector names; omitted = all, mostly unit-tested) and max_events (1–1000, default 200), wraps selector fire functions and stores newest entries with seq/event/args/duration_ms; read accepts since_seq and limit; clear resets seq/entries/dropped; stop restores wrappers. Live: tick trace had 20 retained, dropped grew, clear reset seq, stop restored 1 wrapper and seq stopped. All traces are in-memory and lost on reload. Check restore_conflicts and always stop.
- **nd_get_event_handlers** rows also have `mod`; pass `mod:"NecroMCP"` with event:`"tick"` to filter (live: one NecroMCP_necromcpMailboxPoll among 82 tick handlers).
- Live evidence (2026-12-19, paused local single-player): 7 tools called; timeScale 1→2→1, spawn Bat 87→88, goto level 2→1, select_character only lobby, trace flow above, reload self succeeded with load_error_count 0. Earlier 72-tool surface and evidence remain as recorded above. Boundary: local single-player only; active profiler/replay, omitted-events all trace and rare errors are source/unit-only.

## Failure handling — never guess or auto-retry

- **not_in_run:** the run ended. Stop calling controls; return to the lobby stairs or stop.
- **not_paused:** only step/run_steps require paused. Call nd_pause {}, re-read, then retry only from a fresh observation.
- **input_rejected / accepted:false:** read state and choose a fresh view/plan; the action did not happen.
- **Timeout / no_game_response:** ambiguous — an action may already be queued. Re-read **nd_get_state** first; never resend the same request blindly. Check game/mod/connector before trying again.
- **state_transition_timeout / state_control_rejected:** the paused transition was not confirmed; re-read state, do not send further actions blindly.
- **invalid_target / invalid_params / invalid_arguments:** local validation rejected before mailbox/input. Fix the arguments from the documented schema; a move_to cap refusal sends no input.
- **Path was valid earlier:** never reuse stale path coordinates. Fresh get_view → think → plan_path → move_to again.
- **Truncated results:** respect counts/truncation flags; do not assume the whole inventory/map is present.

## How it works (for debugging and explanation)

1. **Transport.** The Python server talks newline-delimited JSON-RPC 2.0 over stdio (MCP). Its `McpStdioServer` validates inputs, exposes 79 tools (13 core + 27 in `necrodancer_mcp/v03_tools.py` + 9 in `necrodancer_mcp/v04_tools.py` + 2 in `necrodancer_mcp/v05_tools.py` + 21 in `necrodancer_mcp/v06_tools.py` + 7 in `necrodancer_mcp/v07_tools.py`), and for a hardware call uses `MailboxClient` to write **request.json** (write `request.json.tmp`, then Python os.replace) and waits for the matching **response.json** for one request only. It deletes the previous response before a new request; a timeout leaves the request maybe already queued. No pipelining. See `necrodancer_mcp/server.py`, `necrodancer_mcp/v03_tools.py`, `necrodancer_mcp/mailbox.py`, and docs/mailbox-protocol.md.
2. **In-game poll.** The 66-line `mods/NecroMCP/scripts/main.lua` requires the inert factory modules and registers exactly one `event.tick.add("necromcpMailboxPoll", {order="config", sequence=1000}, poll)`. Poll ignores unchanged request bytes, decodes one validated request envelope (`protocol_version` 1, new id, method, object params), handles it, writes `response.json.tmp` then renames to response.json. Duplicate ids/changed same-id requests are rejected. Relevant modules: `protocol.lua`, `requests.lua`, `mailbox.lua`, `readers.lua`, `v03_readers.lua`, `v04_readers.lua`, `v05_debug.lua`, `actions.lua`, `control.lua`, `settings.lua`, `context.lua`. All are inert factories (no top-level event registration, Storage or print); do not add handlers to them.
3. **Deferred control state machine.** get_state/get_view/get_inventory/get_settings and most v0.3.0 readers are answered in the tick they are read. pause/unpause/step/run_steps may span ticks: a pending request is remembered; unpausing waits for a valid beat window, calls `gameInput.add(direction, playerID)` once, observes the turn, then repauses via `stateControl.pause(0)`. This is why accepted only means acceptance, and why results are re-read. No direct state assignments. See `control.lua` / `actions.lua` (state machine), `requests.lua` (dispatch) and `readers.lua` / `v03_readers.lua` (bounded readers).
4. **Server-local logic.** `necrodancer_mcp/planning.py` does deterministic BFS and the exploration ledger; `plan_path`, `move_to` and `get_known_map` do not have mailbox methods. The mailbox only exposes explicit read/control/input methods and one settings write path (docs/mailbox-protocol.md).
5. **Evidence boundary.** Current suite: 104 tests. v0.6.0 live on 2026-12-19: all 21 new tools called at least once (entity/component/tile/enum/schema lists, 87 entities, 82 tick handlers, attack flags, descent types, errors; soundtrack Cadence 1→7→1; m enu_action select/activate/back; nd_run_lua success/types/budget/syntax; beat-windowed action_id=11 BombLit spawned and Bomb consumed, turn 2114→2129). Three older core branches remain unit/source-only (out_of_bounds tile, stopped:true run_steps envelope, >8-step move_to refusal); all 27 v0.3 family tools and both guards are source/unit/synthetic only; nine v0.4 diagnostics got live calls after two fix rounds (active profiler/replay branches source-only). v0.5.0 live: view radius 1/4/8 = 9/81/289 tiles, include [entities], beat-windowed nd_act right x0→1, beat-windowed bomb spawn+consume (turn1957), 48 built-ins, print in nd_get_chat, unknown_command; other named tokens accepted only. No multiplayer/replay safety claim.

## Cleanup / connection state

- Final accepted state: game in lobby, NecroMCP enabled, old NecroStorageProbe disabled; settings restored. Do not delete user evidence.
- If you launched your own standalone server, stop it via stdin EOF/Ctrl+C only when no request is pending. A server startup removes only the four stale protocol files; never delete request.json in flight. A temporary --mailbox-dir may be discarded.
- If DSH tools are missing: check the MCP Connector status (connection `custom-necrodancer-mcp`, project scope) before changing anything. `mcp_connector_status` previously showed connected. Do not create a second server/connection for the same mailbox.

## Where to look next

The full repository README, docs/agent-playbook.md and docs/mailbox-protocol.md are authoritative for exact schema details; use this page for the task loop. For the related modding contracts, use [scripting-contract.md](scripting-contract.md), [troubleshooting.md](troubleshooting.md) and [live-reload.md](live-reload.md). This page is usage knowledge; it does not replace the actual tool schemas.
