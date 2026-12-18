---
topic: perspective
title: Perspective
group: game-mechanics
coverage: covered
---
# Perspective

**Coverage:** covered · **Group:** Game mechanics · **Snapshot:** v4.2.1-b5713

## What this covers

The client-side visibility model that decides what locally focused entities (and each local player) can see: the `Perspective.Attribute` table, how attribute values from characters, items and events are merged, and where to hook a custom vision modifier. Related: [Visibility](../game-mechanics/visibility.md), [Lighting](../game-mechanics/lighting.md), [Segments](../game-mechanics/segments.md), [Spectating](../game-mechanics/spectating.md).

## Verified notes

- **Attribute vocabulary (docs-declared).** `Perspective.Attribute` has: `TILE_REVEAL_ALL`=1, `TILE_REVEAL_GROUPS`=2, `TILE_TARGET_POINTER_GROUPS`=3, `TILE_VISION_RADIUS`=4, `TILE_BRIGHTNESS_RATE`=5, `TILE_ILLUMINATED_GROUPS`=6, `OBJECT_VISIBILITY_GROUPS`=7, `CONTENTS_VISIBILITY_GROUPS`=8, `OBJECT_SILHOUETTE_GROUPS`=9, `OBJECT_UNSILHOUETTE_GROUPS`=10, `OBJECT_VISION_RADIUS`=11, `OBJECT_MINIMAP_GROUPS`=14, `SHADOW_INVERT`=15, `GOLD_OUTLINE`=16. The docs describe the group attributes as sets of type names; their entries feed `isTileTypeRevealed`, `isTileTypeIlluminated` and `isEntityTypeMatchedByAttribute` (docs: `modules/necro.game.system.Perspective/#enum-Attribute`; `#func-isTileTypeRevealed`; `#func-isTileTypeIlluminated`). Values 12 and 13 are absent from the enum.
- **Merge rules (source-reviewed).** Every attribute has a merge function (`scripts/necro/game/system/Perspective.lua:37-80`): `TILE_REVEAL_ALL` is OR; group sets use `mergeSets` except `OBJECT_SILHOUETTE_GROUPS`, which uses `intersectSets`; both vision radii and `TILE_BRIGHTNESS_RATE` use max; `SHADOW_INVERT` and `GOLD_OUTLINE` use AND. Defaults are an empty group table, radius `HUGE`=1,000,000, brightness rate 1 and `SHADOW_INVERT=false` (`Perspective.lua:84-100`). That is why a grant piles onto the default, while a silhouette (which should hide) is the intersection of every contributor.
- **From focused entities to one attribute table (source-reviewed).** `getPerspectiveAttributes(entities)` returns defaults with no entity; with one entity it copies the defaults and fires `updatePerspective` so handlers can add attributes; with several (local co-op) it computes a table per client and merges them (`Perspective.lua:131-175`). `recalculate()` reads `focus.getAll(focus.Flag.PERSPECTIVE)`, compares by `deepEquals` to the previous table, then fires `perspectiveUpdated` with `perspective`, `oldPerspective` and `changedAttributes` (`Perspective.lua:177-215`). A change is scheduled through `perspective.update(entity)`, which only marks the table dirty for an entity that carries the `PERSPECTIVE` focus flag (`Perspective.lua:223-227`; `Focus.Flag.PERSPECTIVE=11` in `scripts/necro/game/character/Focus.lua:60`).
- **Queries (source-reviewed).** `getAttribute` falls back to the default value for unknown/empty attributes; `getListAttribute` caches its result until recalculation (`Perspective.lua:229-252`). `isTileTypeRevealed(tileID)` returns false for `tileInfo.hideFromPerspective`; otherwise it honours `TILE_REVEAL_ALL` or the tile's `TILE_REVEAL_GROUPS` entries (`277-307`). `isTileTypeIlluminated` first honours the tile's own `tileInfo.illuminate` and then the group attributes (`309-337`). `getTargetPosition()` returns the focused position, or `0,0` with no focused entity (`339-347`). The docs type it as a single integer although the source returns x,y — the source is authoritative here.
- **Character components (docs-declared).** `PerspectiveComponents` (on characters) contains `limitTileVisionRadius`, `limitObjectVisionRadius`, `limitTileVisionRadiusToActivationRange` / `limitObjectVisionRadiusToActivationRange` (`minimumRadius` 2.5), `forceAllTileVision`, `forceObjectVision` (`component` default `"sprite"`), `forceNonSilhouetteVision` (`"silhouette"`), `minimapVision`, `perspectiveInvertShadows` (used by nightmares), `perspectiveGoldOutline` and `temporaryLevelTileVision` (`active` false). The docs explicitly mark the four limit fields and `forceAllTileVision` as unused (docs: `components/necro.game.data.component.character.PerspectiveComponents/`).
- **Items grant vision through components (docs + source).** `PerspectiveItemComponents` defines `itemPerspectiveModifier`, `itemLimitTileVisionRadius` (inclusive maximum L2 distance), `itemGrantAllTileVision`, `itemGrantTileVision` (`tileFlag`, `illuminate`: true means 100% brightness, false 36%), `itemTileBrightnessChangeRateMultiplier`, `itemShowTileTargetPointer`, `itemGrantObjectVision` / `itemGrantContentsVision` (component filters), `itemForceSilhouetteVision` (takes priority over `itemForceNonSilhouetteVision`), `itemGrantMinimapVision` and `consumableGrantTemporaryLevelTileVision` (docs: `components/necro.game.data.component.item.PerspectiveItemComponents/`). `scripts/necro/game/item/PerspectiveItem.lua:7-18` calls `perspective.update(ev.holder)` on equip/unequip of `itemPerspectiveModifier`; the `holderUpdatePerspective` handlers (`19-90`) map all those components to attributes, and a consumed item with `consumableGrantTemporaryLevelTileVision` sets `holder.temporaryLevelTileVision.active=true` (`91-100`). `scripts/necro/game/system/Perspective.lua:428-443` turns that active flag into `TILE_REVEAL_ALL` for the level and resets it on the next level load.
- **Event surface (docs).** `events/object/#event-objectUpdatePerspective` exposes the mutable `ev.perspective` table for a locally controlled or observed object (handlers ordered `tileVision`, `brightnessRate`, `objectVision`, `visionRadius`, `objectVisionRadius`, `goldOutline`, `instantReplay`, `targetPointer`, `label`). `events/holder/#event-holderUpdatePerspective` is the equivalent pass for perspective-contributing items on the holder. `events/other/#event-perspectiveUpdated` fires after recomputation (handler order `vision`, `minimap`, `visibility`, `targetPointer`). The engine's own handlers are registered at `scripts/necro/game/system/Perspective.lua:349-451` (vision limits, full tile/object vision, unsilhouette, minimap, shadow inversion, temporary level vision). A shipped mod writes attributes directly in this event (`mods/NecroEdit/EditorController.lua:52-57`).
- **Instant replay is separate.** `InstantReplay.Perspective` is `PLAYER`=1, `ALTERNATING`=2 or `ENEMY`=3 and the setting `replay.instant.perspective` names the post-death replay viewpoint (docs: `modules/necro.client.replay.InstantReplay/#enum-Perspective`). This is a replay-camera choice, not a way to grant vision.
- **Wiki coverage is thin (wiki-only).** There is no dedicated Perspective page. `Torch of Foresight` says its vision goes through walls with radius 3, its light radius is 1.45 / 4.45 and it reveals traps; `Multiplayer` says each online player has their own view; `Menu` documents the post-death replay perspective preference. Use these for player-facing framing, not for API behaviour.

## How to do it

1. Change the table from an object handler: `event.objectUpdatePerspective.add("myModVision", {order = "tileVision"}, function(ev) ... end)`. Write the attribute key inside `ev.perspective`, for example `ev.perspective[Perspective.Attribute.TILE_REVEAL_ALL] = true`. Use a `filter` when only entities with a particular component should be affected; this is how the built-in handlers (`Perspective.lua:356-427`) and NecroEdit (`EditorController.lua:52-57`) are registered.
2. Prefer the data path when a character or an item should own the effect: add the component from `PerspectiveItemComponents` or `PerspectiveComponents` to your definition (for example `itemGrantTileVision = {tileFlag = "myModTileType", illuminate = true}`). Items need `itemPerspectiveModifier` for the equip/unequip update. Then let `PerspectiveItem.lua` and `Perspective.lua` map it; do not duplicate those handlers.
3. After changing `ev.perspective` directly from a non-event code path, call `Perspective.update(entity)` to mark the cache dirty, then read the new state. Reading outside the handler goes through `Perspective.getAttribute`.
4. Scope local-only effects correctly. `Perspective` is computed per client and per focused entity; do not use it as an authority check for damage, pickups or other simulated outcomes (`Perspective.lua:131-175`; docs describe the getters as being for locally focused entities).

## Minimal example

```lua
local Perspective = require "necro.game.system.Perspective"

-- Source-inferred (not run in-game): every recomputed focused object sees all tiles.
event.objectUpdatePerspective.add("myModFullVision", {order = "tileVision"}, function(ev)
    ev.perspective[Perspective.Attribute.TILE_REVEAL_ALL] = true
end)
```

For a narrower, component-pattern version, take the shape of `Perspective.lua:398-403`: test a marker filter on the entity in your handler and only then set the attribute. `TILE_REVEAL_GROUPS` / `TILE_ILLUMINATED_GROUPS` are indexed sets (`[tileFlag] = true`), not arrays.

## Pitfalls and review checks

- The table is an aggregate, not per-entity state. `OBJECT_SILHOUETTE_GROUPS` intersects while the other group attributes union (`Perspective.lua:37-80`); adding a silhouette to one contributor can hide that type even when another contributor reveals it.
- Only entities with `focus.Flag.PERSPECTIVE` cause a recalculation; adding a component to a non-focused entity does not give the local player vision (`Perspective.lua:177-227`).
- The handlers are per client and per locally focused entity. Changes made there are visual; they do not replicate, so they must never decide authoritative gameplay outcomes.
- `getAttribute` default handling is not validation: a typo in an attribute name is easy to miss. Use `Perspective.Attribute.*` constants and check `changedAttributes` / `getListAttribute` caching if a change does not appear.
- `TILE_REVEAL_ALL` is gated by `tileInfo.hideFromPerspective` and illumination is separate from reveal (`Perspective.lua:277-337`); setting all-reveal does not automatically brighten every tile. `itemGrantTileVision.illuminate` is the documented brightness switch.
- A temporary item effect (carrots) is reset at the next `gameStateLevel`; do not build permanent vision on `temporaryLevelTileVision`.
- Docs mark several limit components “unused”. Declaring them is not evidence that they work; the live paths in `Perspective.lua` and `PerspectiveItem.lua` are the ones above.

## Open questions

- No game run was performed. Claims above are docs-declared or source-reviewed.
- The docs return type of `getTargetPosition` (integer) disagrees with the source (x, y). The source was read; a game test was not.
- The enum holes at 12–13 and the relationship of `InstantReplay.Perspective` handling to the `instantReplay` handler order were not traced.
- The docs' complete rules for merging multiple local players (per-client group ordering and tie behaviour) were read only in outline in `Perspective.lua:131-175`.
- Wiki has no dedicated vision/Perspective reference; the Torch of Foresight figure is wiki-only and may include non-Perspective light behaviour.

## Official-mod examples (v0.14.0 — static source review only)

- **RC full-vision recipe.** In `event.objectUpdatePerspective` order `tileVision`, set `TILE_ILLUMINATED_GROUPS={isFloor=true,isWall=true}`, `TILE_REVEAL_ALL=true`, `OBJECT_VISIBILITY_GROUPS={visibility=true}`, `OBJECT_UNSILHOUETTE_GROUPS={silhouette=true}`, `CONTENTS_VISIBILITY_GROUPS={_none=true}`; then `perspective.update()` + `vision.updateInstantly()` only on change. [RC study](../../official-mod-studies/rc.md)

## Sources read

- Docs: `modules/necro.game.system.Perspective/` (`Attribute`, query getters); `components/necro.game.data.component.item.PerspectiveItemComponents/`; `components/necro.game.data.component.character.PerspectiveComponents/`; `events/object/#event-objectUpdatePerspective`; `events/holder/#event-holderUpdatePerspective`; `events/other/#event-perspectiveUpdated`; `modules/necro.client.replay.InstantReplay/#enum-Perspective`.
- Lua: `scripts/necro/game/system/Perspective.lua:1-453`; `scripts/necro/game/item/PerspectiveItem.lua:1-100`; `scripts/necro/game/character/Focus.lua:60`; `mods/NecroEdit/EditorController.lua:52-57`.
- Wiki: `Torch of Foresight`; `Multiplayer`; `Menu` (wiki-only context).
- Related: [Visibility](../game-mechanics/visibility.md), [Lighting](../game-mechanics/lighting.md), [Segments](../game-mechanics/segments.md), [Spectating](../game-mechanics/spectating.md), [Topic index](../../topic-index.md).
