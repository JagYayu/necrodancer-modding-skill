---
topic: lua
title: Lua
group: technical-concepts
coverage: covered
---

# Lua

**Coverage:** covered · **Group:** Technical concepts · **Snapshot:** v4.2.1-b5713

## What this covers

The Lua runtime a Synchrony mod script executes in: per-module environments, load-time versus run-time rules, `require` exports, reload persistence and the `script` object. Read this before adding top-level code or module state.

## Verified notes

- **Runtime.** Synchrony uses LuaJIT v2.1-beta3, Lua 5.1 compatible with some Lua 5.2 extensions. The manual lists the standard globals and libraries available per script. Evidence: docs: overview/#lua-environment. The loader injects a per-module `_G`, plus virtual names such as `script`, `require`, `log`, `bit` and `utf8` (scripts/core/ScriptLoader.lua:45-81, 282-314). `setmetatable` is a common virtual global (45-59) even though the manual's list omits it. Privileged globals/libraries (`load`, `loadstring`, `setfenv`, `rawset`, `io`, `os`, `debug`, `ffi`, `package`, `coroutine`, ...) require `permissions.allowUnsafeGlobals`; the `event` global requires `permissions.allowEvents` (60-97, 306-314). Do not assume a privileged library is present.
- **Module require gate (v1.0.0 source audit).** For mods, `require` accepts the mod’s own loaded namespace plus modules matching `wos.game.mods.scriptWhitelist` unless they match `scriptBlacklist` (`system/mod/ModScriptProvider.lua:68-93`); patterns may be wildcard prefixes and the blacklist wins. The 4.2.1 dump default allows `necro.*` but blacklists `necro.mod.*`, and lacks several `core.*`/`system.*` modules. NecroMCP needs 15 extra whitelist entries: `core.ScriptLoader`, `core.StandardLibrary`, `necro.mod.AssetMod`, `necro.mod.ModApproval`, `necro.mod.ModDependency`, `necro.mod.Mods`, `system.debug.DebugUtilities`, `system.debug.Errors`, `system.debug.Evaluator`, `system.debug.Performance`, `system.debug.Profiler`, `system.file.Storage`, `system.game.Session`, `system.game.Window`, `system.mod.ModLoader` (see [necrodancer-mcp.md](../../necrodancer-mcp.md)). Our live runs used `scriptWhitelist:["*"]` / `scriptBlacklist:[]`, so they do not prove stock config works. `getfenv`/`loadstring`/`setfenv` are exported fields of `core.StandardLibrary` (`.lua:31,36,48`), not normal mod globals; whitelisting the module is what makes them reachable (`ScriptLoader.lua:60-72,306-310`).
- **Module environment.** Each script gets its own global table; module globals are private and are not shared with other scripts or mods. Evidence: docs: overview/#global-vs-local-variables; scripts/core/ScriptLoader.lua:325-424. Share code by returning a table from a module and requiring it. A `require` whose target returns `nil` raises `Module '<name>' does not export anything`; a non-table result raises `Module '<name>' exports result of invalid type '<type>'` (ScriptLoader.lua:159-175). The lazy export table is read-only (`Attempt to modify module member '<target>.<key>'`).
- **Load time vs run time.** Top-level code runs on every (re)load and may initialise locals, require modules, read static members and register handlers/schema. It must not read or change live ECS/gameplay state or call functions that fire gameplay events. Evidence: docs: overview/#load-time-vs-run-time. The loader enforces global-variable access: at run time, reading an undefined global raises `Attempt to access non-existent global variable '<key>'` and writing one raises `Attempt to write to non-existent global variable '<key>'`; at load time a virtual-global name raises `Global variable name '<key>' is reserved`. Evidence: scripts/core/ScriptLoader.lua:360-424. Initialise a nil-valued global explicitly so the slot exists.
- **Globals survive reload only while their initializer is unchanged.** On reload the loader compares the new initial value with the previous initial value using `deepEquals`; it keeps the runtime value while they match, and replaces both current and initial values otherwise. Evidence: scripts/core/ScriptLoader.lua:386-389. The manual says globals are matched by name, so renaming one resets it. Evidence: docs: overview/#global-vs-local-variables. Locals are not carried over; use `script.persist` for those.
- **`script.persist`.** The manual's syntax declares the locals with initial values first, then assigns them back from one closure (order must not change; not supported for globals): `local varA = 123; local varB = nil; varA, varB = script.persist(function() return varA, varB end)`. Evidence: docs: overview/#scriptpersist. In source, the helper exists only during loading; it stores the closure in the script's data and on the next load calls the previously stored closure rather than the new one. Evidence: scripts/core/ScriptLoader.lua:22-44. It is reload-local state, not networked or rolled back; gameplay state belongs in snapshot variables.
- **`script.loader`.** It is the module name of the script being loaded at load time, and nil at run time. Evidence: docs: overview/#load-time-vs-run-time. The same section notes that when a load-time call travels across modules it can name the script that started the call.
- **`require`, dependencies and cycles.** Top-level module access is a load-time dependency; merely reading a member counts. Cycles are allowed unless the whole cycle is load-time. Evidence: docs: overview/#load-time-vs-run-time, #cyclic-dependencies. Source: auto-loaded dependencies get a lazy, read-only interface; load-time member access records the dependency edge and is rejected with `Cyclic dependency involving '<source>' and '<target>'`, while run-time access does not add an edge. Missing members raise `Attempt to access non-existent member '<key>' of module '<target>'`. Evidence: scripts/core/ScriptLoader.lua:200-237. Reloading a module also reloads scripts with a load-time dependency on it (docs: same; ScriptLoader.lua:468-470). Move the member access into a handler to break the cycle.
- **A failed load cleans up.** Load errors are caught through `xpcall` with a traceback; the loader removes that script's exports and event handlers and reports the error. Evidence: scripts/core/ScriptLoader.lua:101-109, 445-465. A syntax or top-level error therefore does not leave half-registered handlers behind.
- **Live reload.** Docs: a native filesystem watcher reloads all Lua in currently loaded unpackaged mods on Windows/Linux; macOS has no watcher (use the manual full reload, Shift+F7). Evidence: docs: overview/#live-reloading-and-variables; scripts/necro/debug/DebugKeys.lua:119-123. Not game-tested in this research.

## How to do it

1. Put `require`, constants, component registrations and `event.<name>.add` at top level. Put reads/writes of entities or gameplay globals inside handlers; use `event.turn`, `event.gameStateLevel` or `event.gameStateReset` for simulation state.
2. For a persistent local, declare it with its initial value, then assign it back from a single `script.persist(function() return ... end)` statement and keep the order fixed.
3. For gameplay state that must survive rollback and network synchronisation use snapshot variables, not `script.persist` or unmodified globals; see [Synchronization](synchronization.md).
4. Return a table to export a module. Do not rely on `_G` or a module global to communicate with another script; each environment is private.
5. When a reload fails, read the first error in the log and fix the top-level cause; the failed script's handlers and exports are removed already.

## Minimal example

```lua
-- Update the persisted local only from a callback; not game-tested.
local count = 0
count = script.persist(function()
    return count
end)

event.turn.add("countTurns", { order = "customActions" }, function(ev)
    count = count + 1
end)
```

This is a reload-persistence illustration, not gameplay state: use a `snapshot.*Variable` for anything that affects simulation. It is not a run-tested mod.

## Pitfalls and review checks

- Reading an undefined global at run time throws; use the value initialised at load time. Do not add globals lazily from a callback.
- Renaming a global resets it; changing a persistent global's initializer value also resets its runtime value. Keep names and initializers stable.
- A top-level member read turns a dependency load-time and can complete a forbidden cycle. Move the read inside a handler or a runtime function.
- Returning the wrong type from a required module errors: return a table (even an empty one) for a module with no exports.
- A module global is not a cross-mod bus; each script has a separate environment.
- Reloading a module reloads its load-time dependents (and their state); design top-level effects to be re-runnable.
- Do not assume LuaJIT-only libraries or privileged globals are available; check permissions in the manual.

## Open questions

- The manual says a handler name may be `nil` (docs: overview/#event-handler-registration), but the source `add` path stores handlers in a table keyed by name and has no nil branch (scripts/core/EventRegistry.lua:123-168). This was not game-tested; pass a string name.
- The docs' caveat that `script.loader` can name the script that started a cross-module load-time call was not tested here.
- The watcher's filesystem details and whether editing the body of a stored `script.persist` closure changes the retained value on reload were not tested; the source shows only that the previous closure is called (ScriptLoader.lua:22-44).
- This page is docs- and source-reviewed only; no game run was performed.

## Sources read

- Manual: overview/#lua-environment, #load-time-vs-run-time, #cyclic-dependencies, #live-reloading-and-variables, #global-vs-local-variables, #scriptpersist.
- Lua: scripts/core/ScriptLoader.lua:22-44, 45-109, 138-175, 200-237, 282-314, 325-424, 445-470; scripts/necro/debug/DebugKeys.lua:119-123.
- Also: [scripting-contract.md](../../scripting-contract.md) has the starter version.

Related: [Events](events.md) · [Synchronization](synchronization.md) · [Topic index](../../topic-index.md)
