---
topic: debugging
title: Debugging
group: technical-concepts
coverage: covered
---

# Debugging

**Coverage:** covered · **Group:** Technical concepts · **Snapshot:** v4.2.1-b5713

## What this covers

The built-in debugging tools: debug-key combinations (`DebugKeys`), the Lua debug console and its evaluator (`DebugEval`), the console `debugCommands` table, and the F1 overlay (`DebugOverlay`). Use it to diagnose a mod in the live game. Using the console permanently disables leaderboard submissions for that session, so never present it as a normal play path.

## Verified notes

### Debug keys (`necro.debug.DebugKeys`)

- `enableDebugKeys` is `settings.shared.bool`, id `debug.keys.enabled`, name `Enable debug keys`, default `not not config.dev` (false in a release build), visibility HIDDEN (scripts/necro/debug/DebugKeys.lua:24-29). The tick handler runs the debug-key table if `enableDebugKeys` OR either Shift key is down; it then checks `input.keyPress(key)` for every key in the table (L66-68,172-179). Shift is a temporary gate, not a separate setting.
- Defaults: F1 toggles `debugOverlay.setOverlayEnabled(not …isOverlayEnabled())`; F2 and F3 cycle the overlay mode; F4 on console/mobile opens the `debugCommands` menu, on desktop closes an open chatbox, otherwise opens the Lua console only if `eval.isEnabled()` (L71-90). F5 (with Shift) asks to duplicate the client session; F6 (with debug keys) runs a 10 s rollback/turn perf test; F7 (Shift) reloads translations; F8/F9 (Shift or console) open `powerSettings` local/remote-pending; F10/F11 (with debug keys) start/stop the LuaJIT profiler (`LJProfile.txt`) (L91-169).
- `openLuaConsole()` calls `chat.openChatbox("Lua", consolePrompt)`; the prompt is `chat.Prompt.extend("DEBUG_CONSOLE", {keepOpen=true, showHistory=true, writeHistory=true, func=function(source) if #source > 0 then eval.runScriptInChat(source) end end})` (L51-64).
- If the overlay is enabled and the mouse is focused, the tick handler forwards mouse/touch press events to `debugOverlay.handleOverlayMouseInput` (L181-189).

### The debug console and its warning (`necro.debug.DebugEval`)

- `eval.EnableMode` is `OFF=1`, `SINGLE_PLAYER=2` (its `func` is `singlePlayer.isActive()`), `ON=3` (L16-32). `enableDebugConsole = settings.overridable.enum` has id `debugConsole.enabled`, name `Enable debug console`, treeKey `misc.other.debugConsole.enabled`, enum `eval.EnableMode`, default `OFF`, visibility ADVANCED on desktop (HIDDEN on console) (L33-40). `debugConsoleUsed` is `settings.shared.bool`, id `debugConsole.used`, transient, HIDDEN (L41-46).
- `eval.isEnabled()` = `evaluator.isEnabled()` AND the selected EnableMode's `func()` (L66-70). F4's desktop path therefore requires both the evaluator gate and the setting; a `SINGLE_PLAYER` setting is enabled only during a single-player session.
- On the first console submission in a non-dev session when `debugConsoleUsed` is not set: if the caller is host, the chat shows `"Using the debug console will disable leaderboard submissions. Please re-enter your command to continue."` (two messages) and returns without evaluating; `evalWarningShown = true` (L74-107). On the next submission the chat shows `"Leaderboards have been disabled for this session."`, then `remoteSettings.setLocalOverrideValue("debugConsole.used", true)` and upload are performed (L79-88). A non-host sees `"The debug console can only be enabled by the host player."` and the command does not run (L107-116). `event.leaderboardContextUpdate` marks `ev.context.debugConsoleUsed = true` when used (L150-154).
- `eval.runScriptInChat(source)` evaluates through `system.debug.Evaluator.execute(source, env)`. Its environment's `__index` resolves names via `debugCommands.commands[key]` and otherwise errors with `"'<key>' is not a valid debug function"` (L48-60). On success it prints up to `result[0]` values as chat messages named `[1]`, `[2]`, ...; on failure it adds a chat message named `Error` with the simplified message (L119-147). The source line is echoed as a chat message named `Lua` (L119-125).

### `debugCommands` (`necro.debug.DebugCommands`)

- `commands` is a table of functions returning a `{register = function(name, func) ... end, commands = setmetatable(...)}` module (scripts/necro/debug/DebugCommands.lua:706-743). Unknown names hit the metatable and fire the `event.debugCommand` selector with `{command, args, argCount}`; if no handler sets `found` it errors `"No such command: <name>"` (L713-740). `debugCommands.register(name, func)` is the extension point via `event.debugCommand.add(name, name, ...)` (L707-712).
- `commands.spawn(entityType, dx, dy, attributes)` is single-player only: `if not singlePlayer.isActive() then error("Cannot spawn entities in online games") end`, then `if not ecs.isValidEntityType(entityType) then error("'...' is not a valid entity type") end`. It takes the local player's position (or 0,0), calls `object.spawn(entityType, x + (dx or 0), y + (dy or 0), attributes)` and `visualUpdate.trigger()` (L146-164).
- Other commands (source L80-699; docs `modules/necro.debug.DebugCommands/` lists the same function names): `print`, `bard`, `char`, `sendClientTransfer`, `cancelClientTransfer`, `reconnect`, `level`, `skip`, `musicSeek`, `transferHost`, `forceStart`, `songEnd`, `spectate`, `players`, `kick`, `ban`, `unbanAll`, `changePlayerID`, `revive`, `dumpTextPoolKillerName`, `removeLeaderboardEntry`, `listLeaderboards`, `lockAchievement`, `netDebug`, `showLobbyID`, `joinUDP`, `joinSteam`, `joinGalaxy`, `joinBC`, `saveDungeon`, `timeScale`, `credits`, `tutorial`, `translateMods`, `reloadShaders`, `reloadRenderer`, `desync`, `resync`, `artificialRollback`, `assetDL`, `assetStat`, `overscan`, `unlockAll`, `testAssets`, `testCutscenes`, `win`, `compileMod`.
- Useful semantics: `commands.level(levelNumber)` — with a replay loaded it sets `replayPlayer.getReplayData().autoSkip`, otherwise `gameSession.goToLevel(clamp(1, levelNumber, levelSequence.getLength()))` or `nextLevel()` (L131-145). `commands.skip()` performs `descent.perform(entity, descent.Type.STAIRS)` for entities with `descent` and `descentExitLevel` (L166-173). `commands.timeScale(factor)` sets `RoomAttribute.TEMPO_MULTIPLIER` to `factor or 1` through `room.setAttribute` (L341-343) — i.e. it is the replay speed attribute, and the host-only guard in `Room.setAttribute` applies. `commands.resync(turnID)` calls `synchronizer.resynchronize(turnID)`; `commands.desync()` moves the player right one tile; `commands.artificialRollback()` adds a RIGHT action (L377-393). `commands.win(timestamp)` only works when `allowAutoWin()` (leaderboard submission mode Development), otherwise errors `"Leaderboard submission mode must be set to 'Development'"` (L598-610).

### The F1 overlay (`necro.debug.DebugOverlay`)

- `overlayEnabled` starts false and `currentDebugOverlay = 1` (scripts/necro/debug/DebugOverlay.lua:28-31). `debugOverlay.Overlay` is an `enum.sequence` with at least `OUTPUT`, `PERF_TICK`, `PERF_TURN`, `PERF_RENDER`, `PERF_GPU`, `ROLLBACK` (L281-357; also NETWORK, HUD, MENU, LIGHT and LAG_LOG). `setOverlayEnabled`, `isOverlayEnabled`, `getOverlayCount`, `setOverlayMode`, `getOverlayMode` are the API F1/F2/F3 drive (L370-393; F1/F2/F3 at DebugKeys.lua:71-79).
- The overlay draws debug output and per-tick/turn/render/GPU performance numbers; enabling it also enables `perf` (DebugOverlay.lua:360; L281-330). It is a display of debug state, not an automation API.

### Verification status

- Game-observed earlier in this workspace (2026-12-18, live check recorded in the prior debugging notes): a user opened the Lua console with Shift+F4, entered `spawn("NecroSkillDemo_RingOfEmbers", 1, 0)`; the screenshot shows the item beside the player and the log recorded the `[Chat] Lua` line plus the leaderboard-disabled warning. It is the one observed console path; the detailed line numbers above come from the snapshot source, not from a new run.

## How to do it

1. In single-player, enable `Enable debug console` (`debugConsole.enabled`, on the ADVANCED options page) or use the temporary Shift gate for the debug keys themselves. The console path additionally requires `eval.isEnabled()` (DebugEval.lua:33-40,66-70; DebugKeys.lua:80-90).
2. Press Shift+F4 to open the `Lua` chat prompt (on desktop it is the "Lua" chatbox; on console/mobile F4 opens the `debugCommands` menu instead). Click/type in the chat input; on the first submission expect the warning and re-enter the same command (DebugKeys.lua:51-64,80-90; DebugEval.lua:74-117).
3. Type a Lua expression or a command name. Use `spawn("MyMod_MyItem", 1, 0)` after the entity type exists; invalid entity types error with `"... is not a valid entity type"` (DebugCommands.lua:146-164). `level(2)`, `skip()`, `timeScale(2)` etc. work as above.
4. Press F1 for the overlay and F2/F3 to change its mode while diagnosing performance; turn debug keys off for normal play (DebugKeys.lua:71-79,24-29).
5. For errors, read the log and use `source.py show <path> --start <line> --lines 40` to inspect the implementation (see [Troubleshooting](../../troubleshooting.md) and [Live reload](../../live-reload.md)).

## Minimal example

```lua
-- after the mod is loaded, type this as one line in the Shift+F4 Lua prompt:
spawn("NecroSkillDemo_RingOfEmbers", 1, 0)
```

This is the console line observed in the earlier live acceptance run (see Verification status); it spawns at the local player's position plus `dx=1, dy=0` (DebugCommands.lua:146-164). `spawn` refuses to run in an online game.

## Pitfalls and review checks

- Using the console permanently disables leaderboard submissions for the session and sets the transient shared `debugConsole.used` / `ev.context.debugConsoleUsed` (DebugEval.lua:79-116,150-154). Do not tell players to use it for legitimate runs.
- The first command in a non-dev session is a warning-only submission (host) or a host-only error (non-host); re-enter the command once if nothing happened (DebugEval.lua:79-117).
- `enableDebugKeys` defaults to `not not config.dev` (normally false), and the console also needs `debugConsole.enabled` not OFF; an enabled Shift gate alone does not make F4 open the Lua console (DebugKeys.lua:24-29,80-90; DebugEval.lua:33-40,66-70).
- F4 on console/mobile opens the `debugCommands` menu rather than the Lua console; do not assume the desktop flow (DebugKeys.lua:80-88).
- `commands.spawn` and several other commands fail in online games; `commands.timeScale` goes through the host-only `Room.setAttribute` path (DebugCommands.lua:146-149; L341-343; client/Room.lua:27-35).
- `commands.win` requires the Development leaderboard mode; other leaderboard-changing commands are likewise privileged (DebugCommands.lua:598-610).
- The debug console state is `settings.shared`/`overridable`; do not ship settings that default it ON or encourage cheating (DebugEval.lua:33-46).
- Do not call internal debug functions from gameplay code merely because the console can; they are client/debug-only (e.g. `spawn` is single-player only).

## Open questions

- The exact options-menu path and wording vary by UI layout and language; use the setting id `debugConsole.enabled` / `debug.keys.enabled` in lookups.
- The complete `DebugOverlay.Overlay` list and the meaning of every performance row were not transcribed (DebugOverlay.lua:281-330 was read only in part).
- No new live test was run for this pass: the only game observation is the earlier Shift+F4 spawn noted above.

## Sources read

- Manual: `events/debug/` (debugCommand, consoleInput, debugPrint, error); docs list confirmed the `modules/necro.debug.DebugCommands/` function anchors and the `DebugEval/`, `DebugOverlay/`, `ErrorHandler/`, `Evaluator/`, `Performance/`, `Profiler/`, `StackTrace/` module pages. DebugKeys has no docs module page (source only).
- Lua: `scripts/necro/debug/DebugKeys.lua` (whole file); `scripts/necro/debug/DebugEval.lua` (whole file); `scripts/necro/debug/DebugCommands.lua` (131-166, 341-343, 377-393, 598-622, 706-743; names list from function definitions); `scripts/necro/debug/DebugOverlay.lua` (28-31, 281-330, 360-393).
- Game: earlier 2026-12-18 live acceptance record for Shift+F4 + spawn (workspace log/screenshot notes, not re-run here).

Related: [Settings](settings.md) · [Troubleshooting](../../troubleshooting.md) · [Live reload](../../live-reload.md) · [Topic index](../../topic-index.md)
