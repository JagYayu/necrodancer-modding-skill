# NecroMCP — drive a local single-player run through a local MCP bridge

**Snapshot:** Necrodancer v4.2.1-b5713 / Synchrony 4.2.1, NecroMCP **v0.2.0** (2026-12-18). **Evidence:** accepted project reports (68 unit tests; 14 DSH tools healthy; real-game paths for pause/step/run_steps/view/plan_path/move_to/inventory/use_bomb/settings). This reference was written after acceptance; no new game run was made for v0.15.0.

Use this page when an agent needs to **read or act in a live local single-player run without screen/keyboard automation**, or when asked how NecroMCP works. It is an optional companion project, not a game API. Project-relative citations below (`necrodancer_mcp/...`, `deliverable/...`, `docs/...`) refer to the necrodancer-mcp repository; game Lua citations keep the dump-relative convention.

## What it is — and is not

- A two-part bridge: a Lua mod (`deliverable/NecroMCP/scripts/main.lua`) runs inside the game, and a Python stdlib MCP server (`necrodancer_mcp/server.py`) exposes tools to an MCP host such as DSH.
- Reads a small, visibility-limited snapshot; submits **normal player inputs** through `gameInput.add`; a small settings allowlist uses `settingsStorage`. It does **not** assign position, HP, enemies, world or turn fields. No arbitrary Lua, arbitrary action id or hidden-memory read.
- **Local single-player only.** No multiplayer or replay-safety claim. A plan is not a combat-safety promise.
- There is **no start-run tool**. Start the run yourself via the normal lobby; it cannot automate menus. No auto-win, combat AI or general modding API either.

## First use: prerequisites and ownership

1. Use Windows, game v4.2.1-b5713 and Synchrony 4.2.1; Python 3.11+ (stdlib only). Only this snapshot was tested.
2. Install the mod at `%LOCALAPPDATA%/NecroDancer/mods/NecroMCP` (the project has `deliverable/NecroMCP`: `mod.json` + `scripts/main.lua`), launch the game and enable **NecroMCP** in the in-game Mods list. Disable the old **NecroStorageProbe** if it is present.
3. **Whitelist precondition (do not silently edit config):** the mod requires the internal `system.file.Storage` module. A default install does not put it in `wos.game.mods.scriptWhitelist` and will report Permission denied. The tested machine already had whitelist `["*"]` / blacklist `[]`; on another install the user must explicitly allow `system.file.Storage` (prefer the exact module name over a wildcard). See the repository README "Runtime prerequisites".
4. Dedicated mailbox files: `%LOCALAPPDATA%/NecroDancer/NecroMCP/request.json` and `response.json` (Storage prefix `NecroMCP`, `Storage.Location.USER_DATA_TRANSIENT`). **NecroDancer.log is diagnostics only, never an RPC channel.**
5. One server may own the real mailbox. In this DSH workspace the connector `custom-necrodancer-mcp` is configured **project-scoped** for the necrodancer-mcp workspace (stdio, connected; 14 tools). Keep that one; do not add a duplicate connector or start a second server for the same mailbox. Other workspaces need their own connector configuration.
6. Standalone only when no host server is running: `python -m necrodancer_mcp.server` from the project root — newline-delimited JSON-RPC 2.0 over stdio, diagnostics on stderr; optional `--mailbox-dir <dir>` and `--timeout-ms 1000` are for isolated tests. `python scripts/smoke_client.py --get-settings` asserts all 14 tools; `--expect in-run` checks a run.

In a DSH host, tools usually appear as `mcp__necrodancer-mcp__necrodancer_get_state` etc; the prefix is host-dependent. The short names below are the MCP names.

## The safe operating loop

1. **Read first.** Call **necrodancer_get_state {}**. If `{"in_run": false}`, there is no loaded run (this also cannot tell a lobby floor from a menu overlay). Use the normal UI to reach the single-player lobby floor. From the default spawn, window-directed keys `Down, Down, Left` were observed to enter the All Zones stair; wait about 1.5 s, then call get_state until `in_run:true`. This key sequence is a tested default-spawn fact, not a general menu API. Escape steps back out of menus.
2. **Pause before thinking.** Call **necrodancer_pause {}** (idempotent; expect `{"paused":true}`). A paused state should be stable: a short wait and re-read should give the same state/current_turn_id. Unpaused turns advance while the model thinks.
3. **Look.** Call **necrodancer_get_view {}** (works paused). It returns the state plus a radius-4, 9×9 row-major grid centred on the player. Coordinates: +x right, +y down (up is y−1); `tiles` kinds are `floor`, `wall_or_obstacle`, `hazard`, `item`, `unknown`, `out_of_bounds`; nearby visible entities are informational. Only **floor** is a movement candidate. `unknown` is not revealed map.
4. **Plan from this view.** **necrodancer_plan_path {"x": X, "y": Y}** is server-local BFS over floor tiles only; no game input. Expect reachable:true + path/directions/steps (a current-tile target gives an empty path, steps 0). Walls, unknown, hazard, item/out-of-bounds or outside the view return structured refusals. Never override a refusal.
5. **Act once, then re-read.** **necrodancer_move_to {"x": X, "y": Y}** takes a fresh view, replans, refuses before input if invalid or longer than 8 steps, otherwise calls run_steps exactly once. `reached:true` requires the actual final x/y to equal the target. No auto-replan, no retry. Then call **necrodancer_get_view {}** again. Success means the observation, not the request.
6. **Lower level:** **necrodancer_step {"direction":"up"|"down"|"left"|"right"|"wait"}** = one pause-safe step; **necrodancer_run_steps {"actions":[...]}** = 1–16 tokens from the same set. `accepted:true,paused:true` only says the normal Input.add was accepted and it re-paused — re-read state/view; the move may have been blocked. **necrodancer_act** is the legacy four-direction tool and is not pause-safe; prefer pause/step/run_steps/move_to.
7. **Optional reads:** **necrodancer_get_inventory {}** returns bounded observed inventory/equipment records, slot contents/counts/totals and gold/diamonds (truncation flags included). **necrodancer_get_known_map {}** returns a bounded, in-memory, **non-authoritative** merge of validated get_view observations only; unknown is never stored, it resets outside a run or on identity/turn rewind, and it must not be used for pathfinding. **necrodancer_use_bomb {}** is the only named special action (normal Action.Special.BOMB path); re-read state/view/inventory afterward, never assume combat safety.
8. **Settings:** **necrodancer_get_settings {}** returns four fixed entries; writable ones are **music_volume**, **sound_volume** (finite number in [0,1], 0.05 grid) and **vsync** (JSON boolean). framerate_limit is read-only. Call **necrodancer_set_setting** with exactly `{"name":"music_volume","value":0.25}` etc. Record the previous value, read it back and restore the original before finishing. No raw config edits.
9. **Finish:** call **necrodancer_pause {}** if needed, then use the normal pause menu: with “继续游戏” selected, press Down six times to “退出至大厅”, Enter, then Enter to confirm “是”. Confirm get_state returns `{"in_run":false}`. Restore any changed settings; leave NecroStorageProbe disabled and do not delete evidence. See the cleanup section below.

## Tool reference (14 exact short names)

| Tool | Kind | Use |
|---|---|---|
| necrodancer_get_state | read | Snapshot: in_run + 12 run fields (player/entity ids, entity_name, hp/max_hp, x/y, level_number/floor/zone, current_turn_id); exactly {"in_run":false} outside a run. |
| necrodancer_get_view | read | Paused-safe state + radius-4 9×9 classified tiles + visible entities + resources/truncation. |
| necrodancer_pause | control | Pause a loaded local single-player run; idempotent. Opens the normal pause menu. |
| necrodancer_resume | control | Unpause with stateControl.unpause(0). Usually unnecessary; prefer pause/step/move_to. |
| necrodancer_step | input | One pause-safe token: up/down/left/right/wait. Unpause → beat window → one Input.add → observe → repause. |
| necrodancer_run_steps | input | 1–16 pause-safe tokens sequentially; per-step results/final_state, stopped_at on first rejection, no retry. |
| necrodancer_act | input | Legacy four-direction normal Input.add; **not pause-safe**. Prefer the pause-safe tools. |
| necrodancer_plan_path | read/local | Fresh view → shortest floor-only four-neighbour BFS to integer x,y; no game input. |
| necrodancer_move_to | input/local | Fresh view → plan → cap 8 → exactly one run_steps call; reached comes only from actual final x/y; no auto-replan. |
| necrodancer_get_inventory | read | Bounded inventory/equipment, slots/counts/totals, optional gold/diamonds, truncation flags. |
| necrodancer_use_bomb | input | The only named special action (normal BOMB through pause/beat/observe/repause); no arbitrary action id. |
| necrodancer_get_settings | read | Fixed settings allowlist and names of writable settings; works in lobby. |
| necrodancer_set_setting | config | One of the three writable settings through settingsStorage with validation, readback, save and restore-on-error. |
| necrodancer_get_known_map | read/local | Bounded non-authoritative ledger fed only by validated get_view responses; resets on run/identity/turn rewind. |

## Failure handling — never guess or auto-retry

- **not_in_run:** the run ended. Stop calling controls; return to the lobby stairs or stop.
- **not_paused:** only step/run_steps/use_bomb require paused. Call necrodancer_pause {}, re-read, then retry only from a fresh observation.
- **input_rejected / accepted:false:** read state and choose a fresh view/plan; the action did not happen.
- **Timeout / no_game_response:** ambiguous — an action may already be queued. Re-read **necrodancer_get_state** first; never resend the same request blindly. Check game/mod/connector before trying again.
- **state_transition_timeout / state_control_rejected:** the paused transition was not confirmed; re-read state, do not send further actions blindly.
- **invalid_target / invalid_params / invalid_arguments:** local validation rejected before mailbox/input. Fix the arguments from the documented schema; a move_to cap refusal sends no input.
- **Path was valid earlier:** never reuse stale path coordinates. Fresh get_view → think → plan_path → move_to again.
- **Truncated results:** respect counts/truncation flags; do not assume the whole inventory/map is present.

## How it works (for debugging and explanation)

1. **Transport.** The Python server talks newline-delimited JSON-RPC 2.0 over stdio (MCP). Its `McpStdioServer` validates inputs, exposes 14 tools, and for a hardware call uses `MailboxClient` to write **request.json** (write `request.json.tmp`, then Python os.replace) and waits for the matching **response.json** for one request only. It deletes the previous response before a new request; a timeout leaves the request maybe already queued. No pipelining. See `necrodancer_mcp/server.py:707` (McpStdioServer), `necrodancer_mcp/mailbox.py`, and docs/mailbox-protocol.md.
2. **In-game poll.** The mod registers `event.tick.add("necromcpMailboxPoll", {order="config", sequence=1000}, poll)` at `deliverable/NecroMCP/scripts/main.lua:1461`. Poll ignores the unchanged request bytes, decodes one validated request envelope (`protocol_version` 1, new id, method, object params), handles it, writes `response.json.tmp` then renames to response.json. Duplicate ids/changed same-id requests are rejected. See `main.lua:1393-1461` (poll) and `:1198` (handleRequest).
3. **Deferred control state machine.** get_state/get_view/get_inventory/get_settings are answered in the tick they are read. pause/unpause/step/run_steps/use_bomb may span ticks: a pending request is remembered; unpausing waits for a valid beat window, calls `gameInput.add(direction, playerID)` once, observes the turn, then repauses via `stateControl.pause(0)`. This is why accepted only means acceptance, and why results are re-read. No direct state assignments. See main.lua:964-1191,1393-1461.
4. **Server-local logic.** `necrodancer_mcp/planning.py` does deterministic BFS and the exploration ledger; `plan_path`, `move_to` and `get_known_map` do not have mailbox methods. The mailbox only exposes explicit read/control/input methods and one settings write path (docs/mailbox-protocol.md).
5. **Evidence boundary.** Real-game tests cover a local run at v4.2.1-b5713 with whitelist allowed; 68 tests pass in the accepted report. Three branches are unit/source-only, not live-tested: an out_of_bounds tile, a stopped:true run_steps rejection envelope, and move_to's >8-step refusal. Truncation branches were not forced live. Mention “not live-tested” if asked. Multiplayer/replay are never claimed.

## Cleanup / connection state

- Final accepted state: game in lobby, NecroMCP enabled, old NecroStorageProbe disabled; settings restored. Do not delete user evidence.
- If you launched your own standalone server, stop it via stdin EOF/Ctrl+C only when no request is pending. A server startup removes only the four stale protocol files; never delete request.json in flight. A temporary --mailbox-dir may be discarded.
- If DSH tools are missing: check the MCP Connector status (connection `custom-necrodancer-mcp`, project scope) before changing anything. `mcp_connector_status` previously showed connected. Do not create a second server/connection for the same mailbox.

## Where to look next

The full repository README, docs/agent-playbook.md and docs/mailbox-protocol.md are authoritative for exact schema details; use this page for the task loop. For the related modding contracts, use [scripting-contract.md](scripting-contract.md), [troubleshooting.md](troubleshooting.md) and [live-reload.md](live-reload.md). This page is usage knowledge; it does not replace the actual tool schemas.
