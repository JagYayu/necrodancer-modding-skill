---
topic: visibility
title: Visibility
group: game-mechanics
coverage: covered
---
# Visibility

**Coverage:** covered · **Group:** Game mechanics · **Snapshot:** v4.2.1-b5713

## What this covers

Per-entity visibility as computed by the `visibility` component and `Visibility.lua`: `visible`, `revealed` and `fullyVisible`, the `objectReveal` event, proximity and segment rules, and the field-of-view/light queries in `Vision.lua` that feed reveal. Light emission itself is on [Lighting](../game-mechanics/lighting.md); enemy aggro gating is on [Activation](../game-mechanics/activation.md).

## Verified notes

- **State fields (docs).** `visibility.visible` (boolean, default false), `visibility.revealed` (default true), `visibility.fullyVisible` (default false) (`docs: components/necro.game.data.component.vision.VisibilityComponents/#comp-visibility`). They answer different questions: `revealed` is the permanent 'seen at least once' flag, `visible` is recomputed display state, `fullyVisible` is a convenience result for sprites.
- **Reveal is a one-way transition with an event.** `Visibility.reveal(entity)` sets `visibility.revealed = true` and fires `objectReveal` only when it was false (`scripts/necro/game/vision/Visibility.lua:67-73`). `Visibility.updateRevealed()` runs on `event.frame`: for entities with both `visibilityRevealWhenLit` and `visibility`, when `gameObject.tangible`, not yet revealed, and `vision.isVisibleAndLit(x, y)` is true, it sets `revealed = true` and fires reveal (`Visibility.lua:75-86`). Because it is per frame, revealing and re-hiding are not symmetric; `reveal` does not clear `visible`.
- **The visual selector order.** `visibilitySelector` (`Visibility.lua:33-63`) runs: visibleWhenRevealed, visibleOnRevealedTile, visibleByProximity, hiddenUntilProximity, silhouetteDefault, visibleByPerspective, instantReplay, unsilhouetteByPing, silhouetteShadowed, unsilhouetteByPerspective, silhouetteByPerspective, hiddenByPickupSuppression, hiddenByTileBrightness, hideEntities, hiddenByClientState, visibilityCopyFromParent, hiddenByDefault, minimapVisibility, segmentVisibility, soulFollowers, renderRadius, unsilhouetteIntangible, silhouetteIntangible, visibilityNoReturn, fullyVisible, healthBarVisibility, playerNameVisibility, rowMap, updateSuspendableCache. It is fired from `event.updateVisuals` at order `visibility` (`Visibility.lua:380`).
- **The base visible flag follows revealed.** `visibleWhenRevealed` sets `visibility.visible = visibility.revealed`; `visibleOnRevealedTile` can set true for entities on a revealed tile; `hiddenByDefault` later forces false for `visibilityAlwaysHidden` (`Visibility.lua:93-108`, `354-361`). `visibilityAlwaysVisible` makes the entity visible by perspective (`138-144`). Many later handlers can add other cases or hide again, so a direct write to `.visible` is overwritten on the next visual update.
- **`fullyVisible` and past visibility.** At its slot, `fullyVisible = visible and revealed and sprite.visible and vision.isLit(position)` (`Visibility.lua:362-369`). On each turn, `pastVisibility.wasVisible` is set to `isVisible(x, y) and (revealed or isLit(x, y))` (`370-379`). Docs `pastVisibility.wasVisible` defaults false.
- **Proximity sight and hiding.** `proximityVision` sources with a radius (docs default 4) make entities that have `visibilityVisibleOnProximity` visible in a radius using the `UNSILHOUETTE` FoV mask (`Visibility.lua:175-208`). `hiddenUntilProximity.hidden` (default false) hides the entity until a nearest player with `proximityReveal` (docs default distance 1, inclusive max L2) comes close; the per-frame handler then clears `hidden`, plays its `sound` and shows a voice notice (`Visibility.lua:229-236`, `261-277`).
- **Other visibility rules.** `hiddenByTileBrightness` hides an entity when the light level and effective brightness at its position are both 0 (`Visibility.lua:237-248`). `visibilityHideEntities` hides other entities on the same tile (the component takes a `component` string). `visibilityIgnoreSegments` skips `segmentVisibility`; without it, the handler requires `gameObject.tangible` and `segmentVisibility.isVisible(entity)` (`285-292`). `renderRadius` hides entities beyond the perspective's `OBJECT_VISION_RADIUS` squared. Intangible entities lose silhouettes unless `silhouetteForceWhileIntangible` (`313-331`). `visibilityCopyFromParent` copies `visible` and silhouette state from the attachment parent (`333-353`).
- **Spawn rules.** `hideUntilLit` on spawn sets `revealed = false` for entities with `visibilityRevealWhenLit`, and fires reveal when `revealed` is true after that (`Visibility.lua:393-409`). `visibilityNoAmbushReveal` exists in the docs; its behaviour is not described here because the handler body was not reread for this page.
- **Query functions (docs).** `vision.isVisible(x, y[, mask])` asks whether the tile is currently in a player's field of view; `vision.isRevealed` asks whether it has been visible and sufficiently lit; `vision.isVisibleAndLit` combines the two and is the condition the docs give for enemy aggro; `vision.getLightLevel` is affected by light sources but not by visibility or revelation; `vision.isLit` compares against the reveal threshold (`docs: modules/necro.game.vision.Vision/`). The source uses bit masks: `FoV.DEFAULT 1`, `UNSILHOUETTE 2`, `INVISIBLE 4` (`docs: modules/necro.game.vision.Vision/#enum-FoV`).
- **Field-of-view rebuild (source-reviewed).** `updateFieldOfView` clears the FoV with `fovClear(all)`, adds a small circle where an active `visionRaycast` source is opaque and a raycast otherwise, adds a circle for each active `visionRadial` (radius field), calls `fovReveal()`, then clears `INVISIBLE` (`Vision.lua:286-323`). `queueFieldOfViewUpdate` sets a pending flag and the flush clears it before recomputing (`325-333`). Change vision components and queue the update; do not expect the map to change synchronously in the same callback.
- **Gameplay framing (wiki).** The wiki's Aggro and Activation page says a monster aggros when its tile is both revealed and illuminated: revelation needs line of sight to the tile, illumination needs enough light. It notes the Nightmare shadow exception (`wiki: Aggro and Activation`, https://necrodancer.miraheze.org/wiki/Aggro_and_Activation). The source's `isVisibleAndLit` and `visibilityRevealWhenLit` are the matching API hooks.
- **No game-observed claims.** This page is docs-declared and source-reviewed; no run was executed.

## How to do it

1. To force an NPC to appear, call `Visibility.reveal(entity)` (fires `objectReveal` once), then let the next `updateVisuals` pass compute `visible`. If it should also survive hiding rules, give it `visibilityAlwaysVisible` or an appropriate flag combination; `.visible` is not persistent state.
2. To make a custom entity visible through walls use `visibilityAlwaysVisible`; to hide it use `visibilityAlwaysHidden`; to hide it only until the player is close use `hiddenUntilProximity`. Match fields and names to the component page before adding them to a definition.
3. For a custom reveal condition add a handler to `event.objectReveal` for side effects (spawn, sound, UI). For per-tile sight checks use `Vision.isVisible(x, y, Vision.FoV.UNSILHOUETTE)` and `Vision.isLit(x, y)`; do not compare light levels to a hard-coded number.
4. If you change vision components (`visionRaycast.active`, `visionRadial.radius`), call the queue helper shown in [Lighting](../game-mechanics/lighting.md) or let the owning built-in update do it. Avoid editing `revealed` behind `reveal`'s back if a listener must fire.

## Minimal example

```lua
local Visibility = require "necro.game.vision.Visibility"
local Vision = require "necro.game.vision.Vision"

-- Source-inferred shape, not run in-game.
if not entity.visibility.revealed then
    Visibility.reveal(entity) -- fires objectReveal once
end

if Vision.isVisibleAndLit(entity.position.x, entity.position.y) then
    -- the reveal-on-frame rule for visibilityRevealWhenLit entities can apply
end
```

## Pitfalls and review checks

- `revealed` is permanent once set by `Visibility.reveal`/`updateRevealed`; there is no built-in `unreveal` call in the API used here. Do not use it as a 'currently on screen' check. `isVisible` is the current FoV question.
- `visual.visible` is recomputed every `updateVisuals` from `revealed` and the full handler chain. Writing it in a non-handler is usually lost; use component flags or a handler with a known order.
- `revealed` can be true for an entity that is currently invisible, and an entity can be in FoV but not lit. The wiki explicitly separates revealed from illuminated; both matter for aggro.
- `updateRevealed` requires tangibility and runs per frame. An intangible entity does not reveal; see [Tangibility](../game-mechanics/tangibility.md).
- `fullyVisible` additionally requires `sprite.visible` and `isLit`, so it is stricter than `visible`. Do not publish UI based on it unless that is what you mean.
- Changing a vision component without queueing the FoV update leaves `isVisible` stale. Directly editing the int arrays would race the module's cache.
- `proximityReveal.distance` is inclusive and L2-squared; using a plain Manhattan radius gives a different shape.

## Open questions

- The exact cadence of `event.updateVisuals` (how many visual passes per frame) was not measured; this page only establishes that the selector is fired from it.
- The handler bodies for `visibilityNoAmbushReveal`, instant replay, ping and soul-follower paths were not read in detail; only their order slots are listed.
- No game run was performed; claims are docs-declared and source-reviewed.

## Sources read

- Docs: `modules/necro.game.vision.Visibility/` (`#func-reveal`, `#func-updateRevealed`, `#func-getVisibleSuspendableEntities`); `modules/necro.game.vision.Vision/` (FoV enum and query functions); `components/necro.game.data.component.vision.VisibilityComponents/` and `components/necro.game.data.component.vision.VisionComponents/`; `events/object/#event-objectReveal`.
- Source: `scripts/necro/game/vision/Visibility.lua:1-428`; `scripts/necro/game/vision/Vision.lua:1-347`; `scripts/necro/game/vision/SegmentVisibility.lua:1-108`.
- Wiki: Aggro and Activation, https://necrodancer.miraheze.org/wiki/Aggro_and_Activation; Ghost, https://necrodancer.miraheze.org/wiki/Ghost (phasing behaviour, not central to this page).
- Related: [Lighting](../game-mechanics/lighting.md), [Activation](../game-mechanics/activation.md), [Tangibility](../game-mechanics/tangibility.md).
