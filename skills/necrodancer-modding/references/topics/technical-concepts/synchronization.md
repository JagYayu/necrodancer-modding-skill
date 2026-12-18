---
topic: synchronization
title: Synchronization
group: technical-concepts
coverage: covered
---

# Synchronization

**Coverage:** covered · **Group:** Technical concepts · **Snapshot:** v4.2.1-b5713

## What this covers

Deterministic simulation, snapshot variables and their reset lifetimes, in-turn mutation contexts, rollback, the RNG facility, and the synchronizer's desync handling. Use this before putting mutable state in a mod that must work in co-op, survive a rollback or restore from a save.

## Verified notes

- **Determinism is a simulation contract.** State that affects gameplay must be represented in snapshots (entity components or snapshot variables), not in unsnapshotted globals or locals. Use the game's RNG rather than `math.random`, ordered iteration (`utils.sortedPairs`) rather than `pairs`, and `Delay` rather than wall-clock timers. Do not let Beatmap or Focus decide outcomes; sprite/animation state is visual only. Evidence: docs: overview/#determinism.
- **Snapshot factories and their reset lifetimes.** `snapshot.variable(default, complexData)` has no reset flag. `snapshot.runVariable` has `resetOnRun=true`; `snapshot.loopVariable` has `resetOnLoop=true` and `resetOnRun=true`; `snapshot.levelVariable` has `resetOnLevel=true` and `resetOnRun=true`; `snapshot.invariant` is assigned `snapshot.runVariable` (`scripts/necro/game/system/Snapshot.lua:74-100`). The reset handlers are `event.gameStateReset` -> reset run variables, `event.gameStateLevel` -> reset level variables, and `event.levelLoopReset` -> reset loop variables (`Snapshot.lua:222-230`). Each reset sets the registry value to a deep copy of `data.default` (`Snapshot.lua:212-220`).
- **Docs vs source: level and loop variables also reset on a new run.** The docs say `levelVariable` "automatically resets when starting a new level"; source adds `resetOnRun=true` for both `levelVariable` and `loopVariable`. A `loopVariable` therefore does not survive a run restart either. Treat the source's lifetime table as authoritative for this snapshot; the public docs omit that part of the reset matrix. Evidence: `Snapshot.lua:74-100, 222-230`; docs: modules/necro.game.system.Snapshot/.
- **A snapshot value must be bound to a global.** The variable registry is a `DynamicGlobal` constructed with `prefixModName=true, prefixScriptName=true` (`Snapshot.lua:10-13`). `registerVariable` deep-copies the default, stores the `complexData` argument as `args.complex`, and calls `variableRegistry.new(nil, defaultValue, args)` (`Snapshot.lua:62-72`). The docs state the return value must be assigned to a global variable; assigning it to a local or an object field never binds it. Reading/writing the global then reaches the registered snapshot value. Evidence: docs: overview/#snapshots; `Snapshot.lua:10-72, 74-100`; DynamicGlobal mechanics in `scripts/system/utils/DynamicGlobal.lua:1-211`.
- **Serialization limits, and the unresolved `complexData` conflict.** The overview says snapshot values must be serializable and that functions, userdata and entity wrappers are not allowed (metatables are discarded on restore). The `complexData` parameter documentation instead says: "If true, allows serializing entity references and arrays, at the cost of reduced performance." Source merely forwards that flag to the registry (`Snapshot.lua:62-72`). No game run has settled the conflict. Safe default: plain numbers, booleans, strings and plain tables only; do not rely on storing wrappers or metatables. Evidence: docs: overview/#snapshots; docs: modules/necro.game.system.Snapshot/#func-variable (complexData); `Snapshot.lua:62-72`.
- **Snapshots capture ECS state automatically.** Snapshot save/load handlers call `variableRegistry.getAll/setAll` and the ECS `serializeState/deserializeState` (`Snapshot.lua:174-185`); `snapshot.serialize` uses `makeSchemaIndependentSnapshot` (`186-188`). Prefer real entity components for per-entity state rather than a shadow table. A deserialize also sets `snapData.remote = true`, marks the new id, and the remote postprocess initializes non-nullable defaults before `snapshotResync` fires (`Snapshot.lua:162-210`).
- **Manual snapshot API exists.** `snapshot.create(id)`, `snapshot.restore(id)`, `snapshot.isValid(id)`, `snapshot.drop(id)`, `snapshot.clearAll()`, `snapshot.serialize()` and `snapshot.deserialize(data)` are exposed (`Snapshot.lua:102-172`). Restoring an unknown id raises `Attempt to restore invalid snapshot with ID ...` (`119-125`); dropping one warns `Attempt to drop invalid snapshot with ID %s` (`131-139`). Use these for controlled local rollback tooling, not as a replacement for the snapshot-variable contract.
- **In-turn vs out-of-turn.** Gameplay state mutation is safe in `event.turn`, `event.gameStateLevel` and `event.gameStateReset`. Tick callbacks, client messages and render callbacks are not safe places to change gameplay state. Sprite/render fields may be touched out-of-turn because they are visual only; a visual update can still be overwritten by rollback, so expect brief artifacts. Evidence: docs: overview/#in-turn-vs-out-of-turn, #determinism.
- **Rollback model.** Actions are processed with local speculation. If an action's turnID is in the future, the turn may need to be processed; if the turnID is past or equal, the game restores a snapshot and resimulates. Read the overview's rollback, turn-simulation and rollback-artifacts sections before dispatching custom actions; `necro.cycles.Turn` is the turn helper named by the docs. Evidence: docs: overview/#rollback, #turn-simulation, #rollback-artifacts (docs-declared; no rollback test here).
- **Action packets and rhythm.** Inputs become action packets with `playerID`, `actionID`, `turnID`, `timestamp` and `args`; an action's turnID is normally beatmap-snapped for rhythm characters. Rhythm decisions use shared turn timestamps, not the local music clock. Evidence: docs: overview/#action-packets, #rhythm (docs-declared).
- **RNG channels and seeding.** `rng.Channel` is an `enum.sequence` with values 1..16 (`SOUNDTRACK, CRATE, SHOP, DROPS, ARENA, AMBUSH, VISUAL_EFFECTS, SOUND_EFFECTS, ENEMY_UPGRADES, ITEM_GENERATION, ENEMY_CULLING, LEVEL_INIT_PLACEMENT, BOSS_BUTTON_PUZZLES, SUPER_SECRET_SHOP, WALL_CRACK, FACING`). `rng.rollGranularity = 16777216`. `globalRandom` is a `snapshot.variable({state1=0,state2=0,state3=0})`; `seededRandom` is a `snapshot.levelVariable({})`; `forceSeededRNG` is the shared bool id `gameplay.rng.forceSeeded`. Evidence: `scripts/necro/game/system/RNG.lua:16-48`.
- **How `rng.int(limit, channel)` chooses a stream.** A numeric channel lazily creates `seededRandom[channel] = {state1=currentLevel.getSeed(), state2=currentLevel.getNumber(), state3=channel}`. A table channel with a `.random` state table uses that state; otherwise the call uses `globalRandom`. It advances `rng3Advance` and returns `rng3Get(r1,r2,r3,limit)` (`RNG.lua:56-75`). `rng.range(lower, upper)` is `rng.int(upper-lower+1)+lower`; `shuffle`, `choice`, `float`, `roll`, `seed` and `makeChannel` are the other helpers in the same module (`77-129`). `makeChannel(seed1, seed2, seed3)` returns `{random={state1,state2,state3}}` and advances it 10 steps (`115-129`). `rng.seed` also advances 10 steps (`103-113`).
- **RNG reset and object seeds.** On `event.gameStateReset`, handler `seedGlobalRandomState` calls `rng.seed(forceSeededRNG and rng.getDungeonSeed() or netRNG.getSeed() or 0, 100, 100)` (`RNG.lua:139-141`). An `objectSpawn` handler `initializeRandomState` with filter `random` seeds `ev.entity.random.state1..3` via three `rng.int(rollGranularity)` draws (`131-138`). This is a statically reviewed mechanism; no runtime seed-value check was made.
- **Synchronizer modes and default.** `Synchronizer.DesyncMode` is an `enum.sequence`: `IGNORE=1`, `NOTIFY=2`, `AUTO_CORRECT=3`, `RECONNECT=4`, `DISCONNECT=5` (`scripts/necro/client/Synchronizer.lua:38-64`). The user setting `desyncHandlingMode` in the `net.sync` category defaults to `AUTO_CORRECT` (`66-77`). NOTIFY sets the `desyncNotification` field to `Desync detected!`; AUTO_CORRECT sets the notification to `Resynchronizing...` and sets `snapshotRequestPending` to the current turn; RECONNECT calls `gameClient.reconnect()`; DISCONNECT calls `gameClient.disconnect()` (`38-64`).
- **Synchronizer status and resync entry points.** `isGameStateSynced()` returns `playerList.isHost() or stateSynchronized and not isChecksumMismatched() or not networkMods.isActive()` (`Synchronizer.lua:135-137`). `getDesyncNotification()` (`139-141`); `resynchronize(turnID)` (`143-150`) sets a client's `stateSynchronized=false` and `snapshotRequestPending=turnID or current`, or on the host sets `snapshotBroadcastPending`; `resynchronizeDeferred()` sets `deferredResyncPending=true` (`152-154`); `isDeferredResynchronizationPending()` exposes that flag (`156-158`). On `gameStateLevel` the deferred flag is consumed, and a host queues a snapshot broadcast (`292-305`); `gameStateReset` and client disconnect reset the synchronizer (`289-291, 306-308`).
- **Checksums are part of normal sync maintenance.** The tick handler runs checksum detection on clients whose mode is not IGNORE and checksum broadcasting on the host (`Synchronizer.lua:255-281`); the `turn` handler clears the synchronizer cache (`282-285`). Adjustable timings live in the same `net.sync` settings prefix (for example checksum delay 2s and interval 1, correction delay 2 min and interval 10 in source defaults, `80-109`). Do not call `resynchronize` casually to hide a state bug: capture the log first, and remember `NOTIFY`, `RECONNECT` and `DISCONNECT` are user-selectable policies.

## How to do it

1. Put per-entity mutable state in real components (captured automatically) and global gameplay state in one of the snapshot variable kinds. Pick the lifetime from source: `variable` = never auto-reset; `runVariable`/`invariant` = reset on a new run; `loopVariable` = run + loop reset; `levelVariable` = run + level reset.
2. Declare the snapshot variable once at module top level as a global; never wrap it in a `local`. Give it a deterministic plain-data default and read/modify it only from in-turn event handlers.
3. Replace `math.random` with `rng.int`, `rng.range`, `rng.choice` and `rng.float`. Use a dedicated channel (extend `rng.Channel` at load time) or `rng.makeChannel` for an isolated stream; keep a seeded channel's value in the right scope.
4. Use ordered iteration, `Delay`, and turn timestamps for scheduling. Never use wall-clock timers, local music time, Beatmap or Focus to decide gameplay outcomes.
5. For desync investigation, capture logs at the first mismatch; compare checksums and avoid mutating state from ticks, client messages or render. A deferral is a policy, not a fix for nondeterministic code.

## Desync checklist — yuka's field notes (2023-04-29)

**Default contract (project rule):** NecroDancer is frame-synchronized with rollback. Unless the user explicitly waives determinism, every gameplay-affecting change must preserve deterministic multiplayer networking and replay behavior. yuka's 2023-04-29 field list is a lead; the mechanism below was re-checked against the v4.2.1 docs + Lua on 2026-12-19 (static review, not a multiplayer run). The client-only exceptions apply only to code that cannot feed back into gameplay or snapshot state.

| Avoid in gameplay / snapshot state | Use instead | Why (v4.2.1 evidence) |
|---|---|---|
| `pairs(t)` | `utils.sortedPairs(t)` for keyed tables; `ipairs` or a numeric `for` for sequences | Hash iteration order is not a contract. `utils.sortedPairs` copies and sorts the keys first (`scripts/system/utils/Utilities.lua:445-459`); docs: overview/#determinism. |
| `math.random` | The game RNG: `rng.int`, `rng.range`, `rng.choice`, `rng.float`, or a dedicated channel | A client-local RNG cannot produce the same result on every peer. Docs: overview/#determinism; channel details in the RNG notes above. |
| `playerList.getPlayerList()` for a gameplay loop | `for _, entity in ipairs(player.getPlayerEntities()) do` | The cached `getPlayerList()` result is filtered by the client-local `ownRoomID` (`scripts/necro/client/PlayerList.lua:21-34`), while `player.getPlayerEntities()` returns an ordered value list of the player entity cache (`scripts/necro/game/character/Player.lua:178-184`). |
| `playerList.getLocalPlayerID()` / `playerList.isHost()` to decide gameplay | Carry the acting `playerID` through the action and decide from in-turn state; keep these helpers to UI/cosmetic code | Both read module-local client state (`PlayerList.lua:16-17,143-149`), so they may answer differently on each peer. |
| Gameplay mutations from `event.tick` or menu/non-synced handlers | Register a custom system action at load time; mutate shared state only inside its callback | `customActions.registerSystemAction(args)` (with `args.id` and `args.callback`) returns two values: action id and a send function. The callback is wrapped in `event.turn` and fed from `ev.actionMap[id]` (`scripts/necro/game/data/CustomActions.lua:33-61,89-93`); sending goes through `gameInput.add(id, playerID, arg)` (`scripts/necro/client/Input.lua:242-256`). |
| An `event.objectCheckAbility` handler that mutates without checking its context | Start with `if ev.client then return end`; keep the `ev.client` branch preview/cosmetic only | The event fires "locally or in-turn"; `ev.client` means it is a local client-side run and "should not alter game state" (docs: events/object/#event-objectCheckAbility). Source uses the guard in `scripts/necro/game/character/AutoCast.lua:205-227`, `ActionDelay.lua:74`, and `system/Ability.lua:116`. |

**Queue intent, not just an outcome.** Register at load time, then send only deterministic plain-data arguments from the local/tick path. The turn callback re-reads shared state and makes the decision. Sketch (shape verified against source, not a game run):

```lua
local customActions = require "necro.game.data.CustomActions"

local myActionID, queueMyAction = customActions.registerSystemAction({
    id = "markTarget",
    callback = function(playerID, args)
        -- shared, deterministic mutation: runs inside event.turn
    end,
})

-- Later, from a non-synced path: queueMyAction(playerID, {target = targetID})
```

Pure rendering/UI code may use locals, `math.random`, raycasts or other client-only state freely — but never let those results alter gameplay state, cooldowns, rewards, collision or snapshot data. The same discipline applies when a handler is triggered from a client message: ask whether that event is running in-turn before mutating.

## Minimal example

```lua
local snapshot = require "necro.game.system.Snapshot"

-- A module-level global: this assignment is what binds the snapshot variable.
myTurnCount = snapshot.runVariable({ count = 0 })

event.turn.add("countTurns", { order = "customActions" }, function(ev)
    myTurnCount.count = myTurnCount.count + 1
end)
```

Source-shaped: `runVariable` resets with the run (`Snapshot.lua:74-100, 222-230`) and the overview requires assignment to a global (`docs: overview/#snapshots`). Not run; register it at load time and change it only in an in-turn handler.

## Pitfalls and review checks

- A snapshot variable assigned to a local (or returned from a function and never bound) does not persist across rollback. Use a module-level global assignment.
- `levelVariable` and `loopVariable` also reset on run restart in this snapshot's source, even though the docs mention only level reset. Do not design cross-run state on those factories.
- `complexData=true` is documented as allowing entity references/arrays while the overview forbids entity wrappers and says metatables are discarded. Prefer plain data; test before relying on complex references.
- Unsorted `pairs`, `math.random`, wall clocks, local Beatmap/Focus and state changes in tick/render/client messages are common desync sources even when single-player appears fine.
- Wrappers and snapshot-stored entity references go stale after restore; store `entity.id` and re-query with the entity helpers. See [Entities](entities.md).
- A save or remote snapshot discards metatables; functions and userdata are not valid snapshot data. Do not put closures or object methods in a snapshot variable.
- Setting `desyncHandlingMode` to IGNORE/NOTIFY does not make divergent state correct. A deferred resync happens at the next level; do not assume it occurs immediately.

## Open questions

- The `complexData` parameter conflicts with the overview's warning against entity references. What exactly can be serialized and what survives a remote restore would need a focused test.
- Whether a handler on `event.gameStateReset` observes values before or after the snapshot system's reset depends on handler ordering; this was not tested. Use `event.gameStateReset` only for initialization that does not read other reset state.
- The rollback, speculation and action-packet behaviour is documented in the overview but was not re-tested in a game run; no multiplayer determinism test was performed for this page.
- The RNG seeding and reset order were reviewed statically only; exact seed values and per-channel state across level reloads were not measured.

## Official-mod examples (v0.14.0 — static source review only)

- **Name-seeded RNG channel (HyperRando).** `resetChannel(name)` builds `{random={state1=index,state2=seed,state3=seed}}` accepted by `rng.int`, then draws per entity name after the post hook. The channel is a plain local table (not snapshot/network state); the pre-hook gate draws before that reset. [HyperRando study](../../official-mod-studies/hyperrando.md)
- **The turn boundary is the consistency boundary (Drift).** Per-tick car physics only mutates private Lua state and emits small `Drift_M/O/F` actions; callbacks at the `turn` order own shared position/damage/facing. Its `deferRollbackTurn` override only removes a delay — not a rollback implementation. [Drift study](../../official-mod-studies/drift.md)
- **Rollback claims to treat as talk history (RC).** Sparse turnID buffer, local beat authority, beatmap excluded from snapshots, rollback-safe animation/sound, oldest-snapshot late join and input+state checksums are narrated in Lua strings; `RC12LateJoin.lua`/`RC13Desync.lua` are disabled. [RC study](../../official-mod-studies/rc.md)

## Sources read

- Manual: overview/#networking-and-synchronization, #determinism, #in-turn-vs-out-of-turn, #snapshots, #rhythm, #rollback, #action-packets, #turn-simulation, #rollback-artifacts; modules/necro.client.Synchronizer/; modules/necro.game.system.Snapshot/#func-levelVariable, #func-loopVariable, #func-runVariable, #func-variable, #func-invariant; events/level/#event-levelLoopReset.
- Lua: scripts/necro/game/system/Snapshot.lua:10-25, 62-100, 102-210, 212-230; scripts/necro/client/Synchronizer.lua:38-109, 135-158, 160-174, 255-308; scripts/necro/game/system/RNG.lua:16-48, 50-129, 131-141; scripts/system/utils/DynamicGlobal.lua:1-211.
- Desync checklist: yuka, *NecroDancer Mod Guide* (2023-04-29), digested at [modding-walkthrough.md](../../modding-walkthrough.md) §9; docs: events/object/#event-objectCheckAbility, modules/necro.game.data.CustomActions/, modules/necro.client.Input/#func-add, modules/system.game.Entities/#func-entitiesWithComponents; Lua: `scripts/system/utils/Utilities.lua:445-459`; `scripts/necro/client/PlayerList.lua:16-34,143-149`; `scripts/necro/game/character/Player.lua:178-184`; `scripts/necro/game/data/CustomActions.lua:33-61,89-93`; `scripts/necro/client/Input.lua:242-256`; `scripts/necro/game/character/AutoCast.lua:205-227`; `scripts/necro/game/character/ActionDelay.lua:74`; `scripts/necro/game/system/Ability.lua:116`.
- Cross-check: [modding-walkthrough.md](../../modding-walkthrough.md) §7 (RNG), §9 (yuka field checklist), [Timing](timing.md), [Actions](actions.md), [Multiplayer](multiplayer.md).

Related: [Timing](timing.md) · [Actions](actions.md) · [Multiplayer](multiplayer.md) · [Topic index](../../topic-index.md)
