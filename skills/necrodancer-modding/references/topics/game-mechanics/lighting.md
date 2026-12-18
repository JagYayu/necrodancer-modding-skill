---
topic: lighting
title: Lighting
group: game-mechanics
coverage: covered
---
# Lighting

**Coverage:** covered · **Group:** Game mechanics · **Snapshot:** v4.2.1-b5713

## What this covers

How light is emitted and tracked: the `lightSource` dependency and `lightSourceUpdate` selector, `lightSourceRadial` and `LightSource.setRadius`, holdable and shrine/darkness gates, the light map calls in `Vision.lua`, `shadowSource`, and wall torches. It distinguishes light from field-of-view and per-entity visibility, which are on [Visibility](../game-mechanics/visibility.md).

## Verified notes

- **The dependency component (docs).** `lightSource` is the marker that fires `lightSourceUpdate` whenever necessary (on move, tangible, equip, and so on); the docs say all components that grant light or vision should declare it as a dependency. `lightSourceRadial` is the emitter: `innerRadius 0`, `outerRadius 0`, `active false`, and a constant `brightness` equal to `vision.BRIGHTNESS_LIGHT_SOURCE` (25500, `Vision.lua:46`). Its radii and active field are protected; use `LightSource.setRadius` and `LightSource.update` (`docs: components/necro.game.data.component.vision.LightComponents/#comp-lightSource`, `#comp-lightSourceRadial`).
- **`LightSource.setRadius` is the safe setter.** If the entity has no `lightSourceRadial` it returns; if the source is active it first calls `vision.removeLightSource(entity.position, entity.lightSourceRadial)`, then writes `innerRadius`/`outerRadius`, then re-adds when active (`scripts/necro/game/vision/LightSource.lua:32-47`). Removing first is what keeps the light map from retaining the old volume.
- **`LightSource.update` recomputes gates.** It fires the selector with `{entity = entity, previousPosition = entity.position}` (`LightSource.lua:25-30`). Its orders are setHolder, old, activation, position, shrine, holdable, grooveChain, despawn, darkness, new, shadow (`LightSource.lua:11-23`). Key handlers: `subtractOldRadialLight` removes at `ev.previousPosition` (`57-62`); `activateRadialLight` sets `lightSourceRadial.active = entity.gameObject.tangible` (`137-142`); `activateShrineLight` requires `entity.shrine.active` (`143-151`); `activateHoldableLight` ORs in `item.equipped` (`152-157`); `updateHoldableLightRadius` chooses the Held or Dropped radius from whether `ev.holder` exists (`158-169`); `disableDespawnedRadialLight` clears active for a despawned entity (`170-177`); `addNewRadialLight` adds at the current position (`186-191`); `shadow` calls `vision.rebuildShadowMap` (`192-195`).
- **The built-in light gates are state, not advice.** Tangibility, active shrine, despawn and darkness all modify the same `active` field, in order. `activateRadialLight` assigns rather than ORs, so it is the base value. A custom handler that sets `active` without respecting these slots can be overwritten by the next `LightSource.update`.
- **Darkness.** The `darkness` handler applies when the run state has `darknessShrineActive`: it leaves `active` true only for an equipped item (`entity.item and entity.item.equipped`) or a `lightSourceIgnoreDarkness` entity; all other active sources are turned off (`LightSource.lua:178-185`). The docs describe `lightSourceIgnoreDarkness` as preventing this disable. The wiki's Shrine of Darkness page says activation removes wall torches and stops future levels generating them, matching the intended effect (`wiki: Shrine of Darkness`, https://necrodancer.miraheze.org/wiki/Shrine_of_Darkness).
- **Holdable light.** `lightSourceRadialHoldable` carries `innerRadiusHeld 0`, `outerRadiusHeld 0`, `innerRadiusDropped 0`, `outerRadiusDropped 0`. When held it applies the Held pair; when dropped, the Dropped pair. `ev.holder` is resolved from `entity.item.holder` (`LightSource.lua:51-56`). Without `lightSourceRadialHoldable` the helper is a no-op and the plain radii remain.
- **Light is added by value.** `vision.updateRadialLightSource(...)` calls `visionAccel.lightApplyRadial(x - levelX, y - levelY, innerRadius, outerRadius, multiplier)`; `vision.addLightSource` adds `+brightness` and `removeLightSource` adds `-brightness` (`Vision.lua:250-268`). `clearLightSources` resets the light range of the map (`270-274`). The docs warn that an add/remove pair must match exactly (position, radii, brightness), otherwise light stays on the map after the source is gone.
- **What `isLit` queries.** `vision.getLightLevel(x, y)` is the light level from nearby sources, independent of visibility/revelation; `vision.isLit(x, y)` compares it with the reveal threshold; `vision.getEffectiveBrightness(x, y)` reads a separately modifiable brightness map (`Vision.lua:179-216`; `docs: modules/necro.game.vision.Vision/`). `isVisibleAndLit` (used to reveal enemies) combines this with FoV; see [Visibility](../game-mechanics/visibility.md).
- **Light is not vision.** `visionRadial` grants nearby vision even through walls; `visionRaycast` gives line-of-sight. `lightSourceRadial` only lights tiles. The docs' `lightSource` dependency applies to both kinds, but a light source without any vision component does not make a tile visible (`docs: components/necro.game.data.component.vision.VisionComponents/#comp-visionRadial`, `#comp-visionRaycast`).
- **`shadowSource` (docs + source).** `radius 0`, `active true`; it darkens tiles and silhouettes entities around the holder and has no gameplay effect (`docs: components/necro.game.data.component.vision.LightComponents/#comp-shadowSource`). `vision.rebuildShadowMap` clears shadow, and for each tangible active `shadowSource` adds a circle clipped to the segment; the `SHADOW_INVERT` perspective flips it (`Vision.lua:105-127`).
- **Triggers beyond `LightSource.update`.** The module registers `objectMove` `moveLightSource`, which fires the selector with `previousPosition = {x = ev.prevX, y = ev.prevY}` and updates raycast/radial vision with queued FoV updates when active (`LightSource.lua:214-241`); equip/unequip and pickup handlers update folds and vision; `objectTangible` enables raycast vision and `objectIntangible` disables it (`277-292`); `visionRadialGrooveChain` sets the radius to `radiusBase + radiusMultiplier * multiplier` (`300-336`); `tileMapSizeChange` clears and re-adds radial sources (`343-351`).
- **Wall torches.** `WallLights.lua` is a small helper for the `wallLight` fixtures: `add(x, y)` spawns `tileTypes.getTilesetWallLight(zoneID)` if it has `gameObject`; `remove(x, y)` deletes every `wallLight` entity on the tile (`scripts/necro/game/vision/WallLights.lua:17-31`). It is not the light map itself. `wallLight` is the marker component.

## How to do it

1. To create a radial light, include `lightSource` and `lightSourceRadial` in the entity (with `brightness` left at the constant unless you know the scale) and call `LightSource.setRadius(entity, inner, outer)` to set the radii. Then call `LightSource.update(entity)` after changing state, or let move/equip events trigger it.
2. To vary a carryable item's light while held, add `lightSourceRadialHoldable` with the Held/Dropped radii; to survive the darkness shrine add `lightSourceIgnoreDarkness`; to exempt a shrine's own light from shrine activation check its `shrine.active` state.
3. To ask about the map use `Vision.isLit(x, y)` or `Vision.getLightLevel(x, y)`. Do not compare against raw integers: the threshold is an internal value (`revealThreshold`), exposed only through `isLit`.
4. For a custom light source outside `lightSourceRadial`, call `Vision.addLightSource` and later `Vision.removeLightSource` with the exact same arguments, or track your own list and clear it. Prefer the built-in component path.

## Minimal example

```lua
local LightSource = require "necro.game.vision.LightSource"
local Vision = require "necro.game.vision.Vision"

-- Source-inferred shape, not run in-game.
if entity.lightSourceRadial then
    LightSource.setRadius(entity, 1, 4) -- removes old light, writes radii, re-adds
    LightSource.update(entity)
end

if Vision.isLit(x, y) then
    -- lit by the current light map
end
```

## Pitfalls and review checks

- Directly assigning `lightSourceRadial.innerRadius`/`outerRadius` while the source is active leaves the old volume in the light map. Use `setRadius`, which removes before writing, or manually remove-add with identical fields.
- `vision.addLightSource`/`removeLightSource` calls must be paired with the same position, radii and brightness. An unmatched remove leaves residual light (explicit docs warning). Calling `clearLightSources` is a blunt reset that also removes everyone else's light, so do not use it casually.
- `lightSourceRadial.active` is protected and recomputed by `LightSource.update` from tangibility, shrine state, equipment, despawn and darkness. Setting it directly without the expected components will be undone on the next update.
- Radii are protected too; `LightSource.setRadius` silently does nothing when the entity lacks `lightSourceRadial`. Check the component before relying on it.
- Light does not grant visibility. A lit tile can still be outside all FoV; use `Vision.isVisible` / `isVisibleAndLit` when that is the question.
- The `lightSource` dependency is what wires movement/tangible/equip updates. Adding only `lightSourceRadial` to a custom entity can leave the source static until something calls `LightSource.update`.
- `shadowSource` is visual only; do not treat its darkening as light suppression for gameplay or targeting.
- No game run was performed; this page is docs-declared and source-reviewed.

## Open questions

- The light falloff implemented in `visionAccel.lightApplyRadial` (native accumulator) was not inspected; the API-level observations here do not describe its curve.
- Which exact combination of `Brightness` and `revealThreshold` makes a tile 'lit' is not stated numerically in this page; `Vision.isLit` is the supported query.
- No game run validated the light map after shrine activation, holdable swaps or a save/load round-trip.

## Sources read

- Docs: `modules/necro.game.vision.LightSource/` (`#func-update`, `#func-setRadius`); `modules/necro.game.vision.Vision/` (`addLightSource`, `removeLightSource`, `getLightLevel`, `isLit`, `getEffectiveBrightness`); `components/necro.game.data.component.vision.LightComponents/` (`#comp-lightSource`, `#comp-lightSourceRadial`, `#comp-lightSourceRadialHoldable`, `#comp-shadowSource`, `#comp-lightSourceIgnoreDarkness`, `#comp-wallLight`); `components/necro.game.data.component.vision.VisionComponents/#comp-visionRadial`, `#comp-visionRaycast`.
- Source: `scripts/necro/game/vision/LightSource.lua:1-353`; `scripts/necro/game/vision/Vision.lua` (light and shadow sections; `isLit`/`getLightLevel`); `scripts/necro/game/vision/WallLights.lua:1-33`.
- Wiki: Shrine of Darkness, https://necrodancer.miraheze.org/wiki/Shrine_of_Darkness; Aggro and Activation, https://necrodancer.miraheze.org/wiki/Aggro_and_Activation (illumination requirement).
- Related: [Visibility](../game-mechanics/visibility.md), [Tangibility](../game-mechanics/tangibility.md), [Activation](../game-mechanics/activation.md).
