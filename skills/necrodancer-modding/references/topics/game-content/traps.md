---
topic: traps
title: Traps
group: game-content
coverage: covered
---
# Traps

**Coverage:** covered · **Group:** Game content · **Snapshot:** v4.2.1-b5713

## What this covers

Trap entities and their component-driven behaviour: `trap` and `trappable`, turn-based trigger scheduling, damage, movement, conversion/crush/delete, and built-in trap data. Not covered: enemy attacks, the damage system, spells, level layout. See [tiles](tiles.md), [zones](zones.md).

## Verified notes

- **Trap defaults (source-reviewed).** `commonTrap.registerTrap(name, components)` registers an entity with `trap={}`, collision mask `collision.Type.TRAP`, `killable`, explosive attackability, `trapDestructible`, decal-layer `rowOrder`, SOURCE_TRAP audio, a DANGER ping and a minimap pixel, then merges `components` (`scripts/necro/game/data/trap/CommonTrap.lua:12-59`). `registerTrigger` sets `trap={targetFlags=attack.Flag.PLAYER_CONTROLLED}` for lobby triggers (`CommonTrap.lua:61-69`).
- **Fields (docs-declared: `docs: components/necro.game.data.component.level.TrapComponents/#comp-trap`).** `trap.targetFlags` defaults to `attack.Flag.TRAP`; `trap.triggerDelay` to 0.2 seconds. `trappable.immuneTurnID` defaults to -1; -2 means immunity that also ignores the same-turn stacked-trap exception. The page also documents `trapInflictDamage` (`damage=0`, `type=damage.Type.TRAP`), the `trapMove*` variants (`moveType` default `move.Type.KNOCKBACK`), `trapConvert`, `trapCrushable`, `trapDestructible`, `trapSegmentImmunity` and trapCast/descend/travel/etc. fields.
- **Damage (source-reviewed).** `TrapInfliction.lua:1-46` handles `trapInflictDamage` with `damage.inflict{attacker=ev.trap, victim=ev.victim, damage=..., type=...}`. If the victim has `trappableTakeDoubleDamage`, the first hit succeeded and the victim has not despawned, a second identical hit is applied. It also maps `trapCast` to `spell.cast`, `trapDescend` to `descent.perform`, and `trapGrantInvincibility` to `victim.invincibility.remainingTurns`.
- **Movement (source-reviewed).** `TrapMove.lua:1-161` sets `ev.moveDirection` from the trap's facing direction (`trapMoveAbsoluteDirection`) or from the victim's `previousPosition` rotated by `rotation` (`trapMoveRelativeDirection`). The `trapMove` handler calls `move.direction(victim, direction, 1, trap.trapMove.moveType)` and sets `ev.success` false on `INHIBIT`; `trapMoveRedirectSlide` copies the direction into `victim.slide.direction`.
- **Trigger pipeline (source-reviewed).** `event.turn` handler `checkTrapTrigger` runs only when `ev.isPlayerTurn` or the predictor is speculative. It scans `trappable` entities on the victim's tile, needs `immuneTurnID == -1 or == turnID` and `attack.isAttackable(entity, victim, entity.trap.targetFlags)`, sets `immuneTurnID=turnID` and calls `trap.addPendingTrap`. That enqueues via `delay.register("trap", trap.processPendingTrap, {processOnPlayerAction=true})` with the trap's `triggerDelay`: zero-delay traps are handled before delayed ones. The queued function fires the `event.trapTrigger` selector keyed by the trap entity's type name (`scripts/necro/game/trap/Trap.lua:64-120`).
- **Immunity and rearm (source-reviewed).** `objectMove` handler `rearmTraps` (filter `trappable`, order `tileEffects`) resets `immuneTurnID=-1`; `trap.disarmTraps(victim)` sets it to -2 (`Trap.lua:57-62,84-86`). A victim therefore normally triggers at most one trap per turn, while stacked traps share the same `turnID` (`docs: .../TrapComponents/#comp-trappable`).
- **Ordered `event.trapTrigger` selector (source-reviewed).** `entitySelector.new(event.trapTrigger, {...})` orders confirmation/lobby handlers, `damage`, movement (`moveDirection`, `move`, `redirectSlide`), `spell`, `scatter`, `descend`, `animation`, `flyaway`, `sound`, `targetFlags`, `convert`, `crush`, `delete` and `clientTriggerRepeatAction` among others (`Trap.lua:18-55`; `docs: events/entity/#event-trapTrigger`). Handlers set `ev.success` (`TrapInfliction.lua:5-10`).
- **After-effects and cleanup (source-reviewed).** Branches use `ev.success` for animation, `trapFailAnimation`, flyaway text, sounds and `trapVocalize`. `crushTrap` calls `object.kill(ev.trap)` only if `ev.victim.crushTraps`; `delete` calls `object.delete`; `convert` calls `object.convert(ev.trap, trap.trapConvert.targetType)`; `trapSegmentImmunity` respawns a trap outside `segment.MAIN` (`Trap.lua:121-211`).
- **Built-in data examples (source-reviewed).** SpikeTrap has `trapInflictDamage={damage=4,type=damage.Type.TRAP}`, `trapCrushable`, collision `TRAP|FIXTURE`, `trapXMLMapping={id=2}`, sprite and fail/activate animations (`scripts/necro/game/data/trap/SpikeTrap.lua:1-68`). BounceTrap uses `trap={triggerDelay=0}`, `trapMove`, `trapMoveRedirectSlide`, `trapXMLMapping={id=1}` and absolute or relative direction variants (`scripts/necro/game/data/trap/BounceTrap.lua:1-132`).
- **Wiki context (wiki-only).** Traps act after the player and monsters; trap damage is not the player's attack (no gold, heal, or spell-cooldown credit); hazards erase traps; bombs destroy most traps; airborne actors ignore ground traps ([Traps](https://necrodancer.miraheze.org/wiki/Traps)).

## How to do it

1. Search `TrapComponents`; copy the nearest built-in: `SpikeTrap.lua` (damage), `BounceTrap.lua` (movement), others under `scripts/necro/game/data/trap/`.
2. Register top-level: `local commonTrap = require "necro.game.data.trap.CommonTrap"`; `commonTrap.registerTrap("Trap_MyTrap", {...})` merges over the `CommonTrap.lua:12-59` defaults.
3. Custom logic: add a handler to ordered `event.trapTrigger`; copy a filter shape from `TrapInfliction.lua:5-10`, pick a position from the docs order; read `ev.trap`/`ev.victim`, may set `ev.success`.
4. Test in game: step on it, check delay, immunity, death, save/reload. Not run for this page.

## Minimal example

Source-inferred from `CommonTrap.lua:12-59` and `SpikeTrap.lua:1-68`; **not run in game**.

```lua
local commonTrap = require "necro.game.data.trap.CommonTrap"
local damage = require "necro.game.system.Damage"
local collision = require "necro.game.tile.Collision"

commonTrap.registerTrap("Trap_SpikeExample", {
    trapInflictDamage = { damage = 2, type = damage.Type.TRAP },
    trapCrushable = {},
    collision = { mask = collision.mask(collision.Type.TRAP, collision.Type.FIXTURE) },
    sprite = { height = 20, texture = "ext/traps/spiketrap.png", width = 34 },
})
```

## Pitfalls and review checks

- A new trap is delayed: `triggerDelay` defaults to 0.2s and uses a delayed queue; BounceTrap overrides it to 0.
- Immunity is per victim and turn: `immuneTurnID` defaults -1; `disarmTraps` sets -2 (defeats the stacked-trap exception); `rearmTraps` resets it on move (`Trap.lua:57-86`).
- Traps are checked only on the player turn or speculative predictor (`Trap.lua:98-120`); a direct `move.direction` is not a trap test. The selector key is the trap entity type name (`Trap.lua:64-74`).
- `trapCrushable` needs `victim.crushTraps`; `trapDestructible` is the separate flag for destroy-traps spells (`docs: .../TrapComponents/#comp-trapDestructible`; `Trap.lua:178-185`).

## Open questions

- No game run was made; delay/animation/sound claims are source-reviewed only.
- Untraced beyond docs: `trapScatterInventory`, `trapTravel`, `trapFirepig`, `trapModifyMusicSpeed`, `trapEnchantWeapon` and other trap files. Whether `ev.success=false` stops the chain and the full trap-id catalogue are unestablished.
- The wiki timing and bomb/hazard interactions were not cross-checked in source.

## Sources read

- Docs: `components/necro.game.data.component.level.TrapComponents/`; `events/entity/#event-trapTrigger`; `modules/necro.game.trap.Trap/`; `modules/necro.game.data.trap.CommonTrap/`.
- Lua: `scripts/necro/game/trap/Trap.lua:18-211`; `TrapInfliction.lua:1-46`; `TrapMove.lua:1-161`; `scripts/necro/game/data/trap/CommonTrap.lua:12-69`; `SpikeTrap.lua:1-68`; `BounceTrap.lua:1-132`.
- Wiki: [Traps](https://necrodancer.miraheze.org/wiki/Traps).