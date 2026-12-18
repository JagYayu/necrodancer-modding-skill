---
topic: tangibility
title: Tangibility
group: game-mechanics
coverage: covered
---
# Tangibility

**Coverage:** covered · **Group:** Game mechanics · **Snapshot:** v4.2.1-b5713

## What this covers

`gameObject.tangible`: what it means, how `Tangibility.setTangible` and `Tangibility.update` fire the `objectTangible`/`objectIntangible` events, the `objectUpdateTangibility` rule list that computes the value, and which systems (collision, light, visibility) stop seeing an intangible entity. It is not the same as entity visibility or light.

## Verified notes

- **Field contract (docs).** `gameObject.tangible` is a protected boolean, default true: whether the entity is currently present in the world. While false its position fields are described as meaningless. Use `Tangibility.setTangible` or `Tangibility.update`; do not write it directly (`docs: components/necro.game.data.component.core.CoreComponents/#comp-gameObject`).
- **`setTangible` (source-reviewed).** `Tangibility.setTangible(entity, true)` changes false to true and fires `'tangible'` only if the entity is not despawned. `setTangible(entity, false)` changes true to false, sets `gameObject.active = false`, and fires `'intangible'`. Setting the value it already has fires nothing. Becoming tangible does not set `active` back to true (`scripts/necro/game/object/Tangibility.lua:8-19`).
- **`update` recomputes.** `Tangibility.update(entity)` creates `{tangible = not entity.gameObject.despawned}` and fires `objectUpdateTangibility` on the entity, then passes the final value to `setTangible` (`Tangibility.lua:23-31`). Handlers may only narrow `ev.tangible` in practice: every built-in rule starts from true and ANDs its condition. The event field is `tangible` (boolean) (`docs: events/object/#event-objectUpdateTangibility`).
- **Built-in rules in source order.** `descent` (`descentIntangibleOnCompletion`) requires `not descent.complete`; `spectator` (`spectatorIntangible`) requires `not spectator.active`; `killable` requires `not killable.dead`; `item` requires `item.dropped` for items without `itemTangibleWhileEquipped`; `itemEquipped` requires `item.dropped or item.equipped` for `itemTangibleWhileEquipped`; `storable` requires no live `storable.container`; `apparition` requires `apparition.appeared`; `caster` (`spawnableInheritCasterTangibility`) requires a live tangible caster; `casterSegment` (`spawnableCasterSegmentTangibility`) requires the caster and entity share a `segment`; `soulLink` always sets false. This is `Tangibility.lua:33-111`, filters named in each clause. The docs order line is descent, spectator, killable, item, itemEquipped, storable, apparition, caster, casterSegment, soulLink.
- **`objectTangible` is more than a notification.** On becoming tangible the entity is inserted into gameplay systems; the docs' handler order includes collision (`addMultiTileCollision`, `addToCollisionMap`), equipment, light (`initializeLightSource`), visionRaycast and targeting (`addToTargetingTeam`). On `objectIntangible` the matching systems remove it. `objectTangible` also fires just after spawning according to the docs (`docs: events/object/#event-objectTangible`, `#event-objectIntangible`).
- **Collision follows tangibility.** `Collision.lua` adds the entity's collision mask on `objectTangible`, removes it on `objectIntangible`, and its `objectMove` handler updates the map only while `gameObject.tangible` is true (`scripts/necro/game/tile/Collision.lua:293-375`). An intangible entity contributes no collision bits (`docs: events/object/#event-objectTangible`).
- **Light follows tangibility.** `lightSourceUpdate`'s `activateRadialLight` sets `lightSourceRadial.active = entity.gameObject.tangible` (`scripts/necro/game/vision/LightSource.lua:137-142`); `objectIntangible` disables the radial light and queued vision updates. See [Lighting](../game-mechanics/lighting.md).
- **Visibility follows tangibility in several places.** `updateRevealed` only reveals `visibilityRevealWhenLit` entities when `gameObject.tangible` (`scripts/necro/game/vision/Visibility.lua:75-86`); the `segmentVisibility` handler requires tangibility (`Visibility.lua:285-292`); an intangible entity loses its silhouette unless `silhouetteForceWhileIntangible` (`Visibility.lua:313-331`). It can still have `visibility.revealed` true from before; tangibility is a separate gate. See [Visibility](../game-mechanics/visibility.md).
- **Item nuance (docs).** `itemTangibleWhileEquipped` makes an item tangible while equipped; normally items are intangible in an inventory regardless of equipped status. Its handler requires `dropped or equipped`. `apparition.appeared` default false, and apparition entities are intangible by default until the `apparitionSpawn` event (`docs: components/necro.game.data.component.item.ItemComponents/#comp-itemTangibleWhileEquipped`; `components/necro.game.data.component.character.ApparitionComponents/#comp-apparition`).

## How to do it

1. To turn an entity off temporarily call `Tangibility.setTangible(entity, false)`; it also sets `gameObject.active = false` and fires `objectIntangible`, which pulls it out of collision, light and visibility. Restore with `Tangibility.setTangible(entity, true)` and set `gameObject.active` again if it should act the same turn.
2. To let status change decide tangibility, add an `objectUpdateTangibility` handler with an existing order (`item`, `killable`, `spectator`, `caster`, ...) and set `ev.tangible = ev.tangible and yourCondition`. Then call `Tangibility.update(entity)` after the status change.
3. Prefer `Tangibility.update(entity)` after changing components it reads; never assign `entity.gameObject.tangible` directly. `setTangible` does not re-run the rule list.
4. If your system caches entities by tangibility, add your own handlers to `objectTangible` and `objectIntangible` instead of polling the boolean every frame.

## Minimal example

```lua
local Tangibility = require "necro.game.object.Tangibility"

-- Source-inferred shape, not run in-game.
Tangibility.setTangible(entity, false) -- fires objectIntangible, clears active
-- ... later, after the condition is restored:
Tangibility.update(entity) -- recomputes from all objectUpdateTangibility handlers

event.objectUpdateTangibility.add("myModIntangibleWhenCharging", {
    filter = "myModMarker",
    order = "killable",
}, function(ev)
    ev.tangible = ev.tangible and not ev.entity.myModMarker.charging
end)
```

## Pitfalls and review checks

- `gameObject.tangible` is protected. Direct writes skip the events that add/remove the entity from collision, light and targeting; nothing will notice until some other update runs.
- `Tangibility.setTangible(entity, false)` also clears `gameObject.active`; restoring tangibility does not restore activation. In a turn handler plan for the next activation pass or set activation explicitly.
- `setTangible` is a no-op when the value is unchanged and fires `objectTangible` only if the entity is not despawned. Do not use its event count as a general 'object exists' signal.
- Because all built-in `objectUpdateTangibility` handlers AND their condition, an `ev.tangible = true` in your handler cannot revive a dead/despawned one later; only set it to false or leave it. Use the documented condition style.
- An entity can be `visibility.revealed = true` before it becomes intangible; being intangible hides it and stops new reveal checks, but does not erase stored flags.
- Items are intangible in inventory by default; a dropped check uses `item.dropped`, so a dropped item does not need to be equipped.
- `spawnableInheritCasterTangibility` and the segment variant require a live caster. If the caster has been despawned, the follower turns intangible.
- No game run was performed; this page is docs-declared and source-reviewed.

## Open questions

- Which code paths call `Tangibility.update` automatically after a status change, beyond spawn and the known item/despawn paths, was not exhaustively enumerated. In user code call it explicitly after your own changes.
- Exact same-order tie-breaking between built-in and mod `objectUpdateTangibility` handlers was not tested.
- No game run validated the event order listed above; the docs' documented order is the fallback authority.

## Sources read

- Docs: `modules/necro.game.object.Tangibility/` (`#func-setTangible`, `#func-update`); `components/necro.game.data.component.core.CoreComponents/#comp-gameObject`; `events/object/#event-objectTangible`, `#event-objectIntangible`, `#event-objectUpdateTangibility`; `components/necro.game.data.component.core.DescentComponents/#comp-descentIntangibleOnCompletion`; `components/necro.game.data.component.character.SpectatorComponents/#comp-spectatorIntangible`; `components/necro.game.data.component.item.ItemComponents/#comp-itemTangibleWhileEquipped`; `components/necro.game.data.component.character.ApparitionComponents/#comp-apparition`.
- Source: `scripts/necro/game/object/Tangibility.lua:1-113`; `scripts/necro/game/tile/Collision.lua:293-375`; `scripts/necro/game/vision/LightSource.lua:137-142`; `scripts/necro/game/vision/Visibility.lua:75-86,285-331`.
- Wiki: no page used.
- Related: [Collision](../game-mechanics/collision.md), [Lighting](../game-mechanics/lighting.md), [Visibility](../game-mechanics/visibility.md).
