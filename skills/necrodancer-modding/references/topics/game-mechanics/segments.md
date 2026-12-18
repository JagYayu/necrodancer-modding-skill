---
topic: segments
title: Segments
group: game-mechanics
coverage: covered
---
# Segments

**Coverage:** covered · **Group:** Game mechanics · **Snapshot:** v4.2.1-b5713

## What this covers

The rectangular tile regions called segments: the `necro.game.tile.Segment` ID/bounds API, the level-load and resize handlers that keep the rectangles alive, the `SegmentVisibility` camera filter, and the components and events that key off segment membership. Related: [Perspective](../game-mechanics/perspective.md), [Level generation](../game-mechanics/level-generation.md), [Level completion](../game-mechanics/level-completion.md), [Spectating](../game-mechanics/spectating.md).

## Verified notes

- **ID and rectangle API (docs).** `Segment` exposes `getSegmentIDAt(x, y)`, `getBounds(id)`, `getRect(id)`, `contains(id, x, y)`, `getSegmentBoundsAt(x, y)`, `getShared(x1, y1, x2, y2): integer?`, `add(x, y, width, height)`, `setBounds`, `expand(id, rect)`, `remove(id)`, `clearAll()` and `getCount()` (docs: `modules/necro.game.tile.Segment/`). The docs note that `getShared` never returns the `NONE` segment, which contains the whole level.
- **Storage and constants (source).** The live table is a per-level snapshot variable, `segments = snapshot.levelVariable({})`; `NONE=0`, `MAIN=1` and `SECRET_ROOM=2` (`scripts/necro/game/tile/Segment.lua:8-11`). A point is inside a rectangle only on its half-open range (`x >= x0 and x < x0 + w`, likewise y) (`Segment.lua:13-15`). `getSegmentIDAt` scans from index 1 and returns the first match or `NONE` (`17-29`); `getBounds` returns zeros when the ID is not present (`31-40`).
- **IDs are list positions (source).** `add` sets `id = #segments + 1` after storing `{x, y, width, height}`, calls `ensureLevelContainsSegment` and returns the ID (`Segment.lua:81-94`). `remove(id)` is `table.remove` and therefore renumbers every later segment (`117-119`); `clearAll()` replaces the table (`121-123`); `getCount()` is `#segments` (`125-127`). A stored ID is only valid until the list is edited.
- **Bounds maintenance (source).** `ensureLevelContainsSegment` unions the whole-level rectangle `segments[0]` with the new segment, then calls `tile.setLevelBounds` (`Segment.lua:75-79`). At level load the `loadSegmentBoundingBoxes` handler copies each `level.segments[i].bounds` into the live table; if the level has a `borderTile`, each boundary is expanded by one tile on every side (`129-144`). On `event.tileMapSizeChange`, `segments[0]` is set to the whole level and every existing segment is intersected with the new extent (`145-156`). The loader is registered at the `segments` order (`scripts/necro/game/level/LevelLoader.lua:10-56`), so a runtime `segment.add` made earlier in the same `levelLoad` can be overwritten or measured against a stale tile map.
- **Shared queries (source).** `getShared(x1, y1, x2, y2)` finds the segment containing both points and returns its ID, or nil when the points do not share a named segment (`Segment.lua:61-73`). `getSegmentBoundsAt` resolves a point to its rectangle (`57-59`); `getRect` returns a copy for callers that must not mutate live bounds (`42-49`).
- **Builders use it (source).** Secret-room generation calls `segment.add` (`scripts/necro/game/level/SecretRoomGeneration.lua:51,53`). Lobby generation's `addRoom` computes the old rectangle with `segment.getBounds(segment.getCount())` and then adds the next one (`scripts/necro/game/data/level/LobbyGeneration.lua:314-321`). A CryptArena compass asks `segment.getSegmentIDAt` for the tile under an entity (`mods/CryptArena/CryptArena/game/item/Compass.lua:13-15`).
- **The visibility filter (docs).** `SegmentVisibility.Mode` is `EVERYONE`=1, `MAIN_FLOOR`=2, `SECRET_SHOP`=3 or `CryptArena_PVP_VICTORY`=4, with `getCurrentMode()`, `isVisible(entityOrSegmentID)`, `isVisibleAt(x, y)` and `update()` (docs: `modules/necro.game.vision.SegmentVisibility/`). Source: the visible set starts with `NONE` (whole level); `EVERYONE` collects the segments of all focused entities, `MAIN_FLOOR` uses the minimum segment ID and `SECRET_SHOP` the maximum (`scripts/necro/game/vision/SegmentVisibility.lua:20-64`). The local co-op setting is `camera.segmentVisibility.localCoop` (name “Local co-op focus mode”, default `EVERYONE`, hidden in the UI); the spectator setting is `camera.segmentVisibility.spectator` (name “Spectator focus mode”, default `MAIN_FLOOR`, under `video.camera.segmentVisibilitySpectator`) (`65-80`). The mode comes from the spectator setting when `spectator.isActive()` is true (`82-84`). `isVisible` accepts an entity table or a segment ID and falls back to the whole-level segment (`86-92`); `update` evaluates the mode function over `focus.getAll(focus.Flag.SEGMENT_VISIBILITY)` (`98-106`).
- **Components that reference segments (docs).** `spellcastTeleportToSegment` has a `segment` field default 1 (“Picks the destination inside a given segment”, `SpellcastComponents`); `apparitionSpawnSegmentCheck`, `spawnableCasterSegmentTangibility`, `pingableSegmentOverride`, `trapSegmentImmunity` (immune to destruction outside the main segment) and `visibilityIgnoreSegments` (visible across segments) exist in the component reference. `Level.Segment` in the level data has `bounds` (a `Rectangle`), `tiles` (tile indices) and optional `wires` (`scripts/necro/game/level/LevelLoader.lua` docs page; `LevelLoader.lua:10-56` is the loader ordering).

## How to do it

1. Query by tile coordinate: `local id = Segment.getSegmentIDAt(x, y)`. Treat `Segment.NONE` (0) as “outside every named segment” and check it before `getBounds`. Use `Segment.contains` when you already hold an ID, or `getSegmentBoundsAt` when the point is the only thing you have.
2. Test co-membership with `Segment.getShared(x1, y1, x2, y2)`; nil means the points are not in the same named segment. This is the safe way to compare two locations without storing transient IDs.
3. To add a region at runtime, call `Segment.add(x, y, w, h)` after the `segments` load order has run — for example from a `levelLoad` handler at order `secretRoom` or `customLevelTweaks` (order list in `LevelLoader.lua:10-56`). To make the region part of the level data instead, add a `Level.Segment` entry to the `ev.segments` array during level generation; `loadSegmentBoundingBoxes` reads `level.segments[i].bounds` on load (`Segment.lua:129-144`).
4. For camera filtering, call `SegmentVisibility.isVisible(entity)` / `isVisibleAt(x, y)` or read `getCurrentMode()`. The visible set is recomputed by the engine from `updateVisuals`; it is a local visual filter, not a gameplay permission.

## Minimal example

```lua
local Segment = require "necro.game.tile.Segment"

-- Source-inferred (not run in-game).
local id = Segment.getSegmentIDAt(x, y)
if id ~= Segment.NONE then
    local bounds = Segment.getBounds(id)          -- x, y, width, height
    local shared = Segment.getShared(x, y, x2, y2) -- same named segment, or nil
end

local newID = Segment.add(24, 12, 6, 6)           -- after the "segments" load order
```

## Pitfalls and review checks

- `remove` renumbers IDs; never cache segment IDs across a removal or rebuild. `clearAll` also invalidates them. Re-query by coordinates after structural edits.
- `add`, `setBounds` and `expand` have no return path for stale input: `setBounds` silently ignores a missing ID (`Segment.lua:96-107`). Validate `getBounds` before geometry work.
- `segments[0]` is the whole-level rectangle, not an ordinary segment: it is not returned by `getSegmentIDAt` and is excluded from `getShared`. Do not loop from 0 when you mean “named segments”.
- Runtime edits made before `loadSegmentBoundingBoxes` (order `segments`) can be overwritten by the copied `level.segments` bounds; edits after the load do not modify the stored level data. Protect the `borderTile` one-tile expansion when you hand-compute bounds.
- `SegmentVisibility` is per-client. `isVisible` answers a visibility question for that client's camera, not whether a trap or enemy effect should apply. Use `visibilityIgnoreSegments` / the specific gameplay component for rules.
- The local-co-op and spectator camera modes have different defaults (`EVERYONE` versus `MAIN_FLOOR`), and the effective mode changes while spectating (`SegmentVisibility.lua:65-84`). Test with a spectator and with two local players when hiding a room depends on it.
- `isVisible` accepts either an entity table or an ID (`SegmentVisibility.lua:86-92`); do not pass a prototype or a numeric entity ID and expect a lookup.

## Open questions

- No game run was performed; the statements are docs-declared or source-reviewed.
- The relationship between `Level.Segment.tiles` and the runtime segment rectangles (who paints tiles, how `wires` are interpreted) was not traced beyond the `LevelLoader` documentation and the `loadSegmentBoundingBoxes` handler.
- `Minimap.getMainSegmentRect` / `getMappedSegments` exist but were not read; `SegmentVisibility.Mode.CryptArena_PVP_VICTORY` and its mode function were only seen in the enum and source.
- The docs list no detailed `Segment` function descriptions; the geometry semantics above come from source.
- There is no dedicated wiki page for segments; wiki room/level pages were not relied on for API claims.

## Sources read

- Docs: `modules/necro.game.tile.Segment/`; `modules/necro.game.vision.SegmentVisibility/`; `modules/necro.game.level.LevelLoader/` (`Level.Segment`, `Level.Data`); component hits `spellcastTeleportToSegment`, `trapSegmentImmunity`, `visibilityIgnoreSegments`, `apparitionSpawnSegmentCheck`, `spawnableCasterSegmentTangibility`, `pingableSegmentOverride`.
- Lua: `scripts/necro/game/tile/Segment.lua:1-158`; `scripts/necro/game/vision/SegmentVisibility.lua:1-108`; `scripts/necro/game/level/LevelLoader.lua:10-95`; `scripts/necro/game/level/SecretRoomGeneration.lua:51,53`; `scripts/necro/game/data/level/LobbyGeneration.lua:314-321`; `mods/CryptArena/CryptArena/game/item/Compass.lua:13-15`.
- Related: [Perspective](../game-mechanics/perspective.md), [Level generation](../game-mechanics/level-generation.md), [Level completion](../game-mechanics/level-completion.md), [Spectating](../game-mechanics/spectating.md), [Topic index](../../topic-index.md).
