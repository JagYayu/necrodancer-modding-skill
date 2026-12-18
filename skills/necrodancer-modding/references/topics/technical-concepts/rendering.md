---
topic: rendering
title: Rendering
group: technical-concepts
coverage: covered
---

# Rendering

**Coverage:** covered · **Group:** Technical concepts · **Snapshot:** v4.2.1-b5713

## What this covers

Client-side drawing: the `necro.render.Render` vertex-buffer and transform model, the documented mod buffers, `necro.render.UI` text, the camera and drawing helpers in `necro.render.DrawUtils`. Use it for HUD/overlay or world-space visuals. Rendering callbacks run per frame and per client; they are not a place to mutate gameplay state.

## Verified notes

### Buffers, transforms and `Render`

- `render.TILE_SIZE = 24`; `render.SPRITE_DECAL_Z = -1000`; `render.Transform` is `NONE=0, CAMERA=1, UI=2, EDITOR=3`; `render.Group` is `GAME=1` (scripts/necro/render/Render.lua:41-51). The default transform is CAMERA (L175).
- `render.Buffer` is an ordered sequence. Mod-relevant ids with their documented descriptions: `CUSTOM=8` ("Z-ordered, camera-transformed render buffer for mods"), `TEXT_LABEL=6`, `UI_HUD=20`, `BACKGROUND=9`, `FLOOR=10`, `MERGE_TARGET_GAME=11` ("cannot be drawn to directly"), `UI_MENU=25`, `UI_CUSTOM=29` ("Unordered, camera-independent render buffer for mods"), `UI_OVERLAY=30`, `UI_DEBUG=32`; the full 32-entry list is in scripts/necro/render/Render.lua:52-135 and the enum table at docs: `modules/necro.render.Render/#enum-Buffer`. Other buffers (WALL, OBJECT, SHADOW, PARTICLE, ATTACHMENT, HEALTH_BAR, FLYAWAY, etc.) exist but are owned by the built-in renderer.
- `render.getBuffer(bufferID)` returns a `VertexBuffer` for a numeric id, lazily creating it; a non-number is returned unchanged (Render.lua:159-172). `render.setTransform(transformID, matrix)` stores the transform in `camOptions` and calls `gfx.updateCamera`; `getTransform` returns it or an identity matrix; `setCameraOptions`/`getCameraOptions` replace the option table (L177-198). The UI transform is initialized at startup with identity matrices and no shake (L344-355).
- Geometry helpers: `objectRect(x, y, w, h)` → `(24*x - w/2, 24*y - h, w, h)`; `tileCenter(x, y)` → `(24*x, 24*y)`; `tileRenderingOrigin(x, y)` → `(24*(x-0.5), 24*(y-1))`; `tileCorner(x, y, corner)` → `24*(x+corner[1]), 24*(y+corner[2])`; `tileRect(x, y, w, h)` (L200-220). `render.getTileAt(x, y)` inverse-transforms a screen point through the CAMERA transform and returns the tile coordinates (L232-236; docs: `modules/necro.render.Render/#func-getTileAt`). `render.getVideoLatency()` reads the `latency.video` user setting (default 0, range −2.5..2.5) (L29-40,228-230).
- Buffer lifecycle is in `event.renderUI`: `initializeVertexBuffers` clears every buffer whose `render.Buffer.data[id].persist` is not set (and resets buffer transforms while a reinitialization is pending); `finalizeVertexBuffers` sets each buffer's camera from `data.transform or CAMERA`, sorts unless it has a `mergeTarget` or `sort == false`, merges the GAME group buffers into `MERGE_TARGET_GAME`, renders the rest, then sets the global view transform (L246-329). So anything drawn to a normal buffer must be re-drawn each frame.
- `event.render` runs the world render pipeline (handler order includes camera, moveAnimations, spriteAnimations, spriteEffects, tileMap, objects, etc. — see docs: `events/render/#event-render`); `event.renderUI` runs the UI pipeline (docs: `events/render/#event-renderUI`). Both are documented as rendering events. The overview states that gameplay state (ECS fields and gameplay globals) is only safe to change during `event.turn`, `event.gameStateLevel` or `event.gameStateReset`; "out-of-turn" includes tick, client messages, visual updates and rendering. It explicitly says non-gameplay state such as `entity.sprite.x` is safe to change during `event.render` (docs: `overview/#in-turn-vs-out-of-turn`).
- Rollback can briefly show speculative visuals: the overview's rollback-artifacts section says animation and sound use per-turnID tracking to avoid restarting; expect a visual to be corrected after rollback (docs: `overview/#rollback-artifacts`).
- `render.drawTextInWorld(args)` is deprecated: the source marks it `Use UI.drawText instead` and defaults `args.buffer` to `TEXT_LABEL` before calling `ui.drawText` (Render.lua:222-226,238-240).

### `necro.render.UI` — text and HUD helpers

- `ui.drawText(args)` requires one table argument and an `args.font` table; it errors with `"Invalid argument (expected table, got '...')"` or `"Invalid font specified (expected table, got '...')"` otherwise (scripts/necro/render/UI.lua:162-169). It copies the font table, overlays the other args, applies uppercase when `textInfo.uppercase`, scales `outlineThickness` by `size / args.font.size`, and chooses `render.getBuffer(args.buffer) or graphics.getBuffer() or render.getBuffer(UI_LEGACY)` (L171-193). With a visible `backgroundColor` it also draws a rect behind the text; it returns the `buffer.drawText(textInfo)` text bounds (L195-212).
- `ui.measureText(args)` is the same path with `noDraw = true` (L219-223). Docs: `UI.drawText(args): VertexBuffer.TextBounds`, `UI.measureText(args): VertexBuffer.TextBounds` (`modules/necro.render.UI/`). `ui.Font` is a table of font presets (`SYSTEM`, `SMALL`, `MONO_SMALL`, `DIGITS`, `MEDIUM`, `LARGE`, `VECTOR`); e.g. `UI.Font.MEDIUM.size` is 12 (docs enum table; UI.lua:60-148).
- `ui.getScaleFactor()` reads the `video.hud.scaleFactor` user setting (default 2, min 0.5, max 4, step 0.5; UI.lua:32-41,400-406). Built-in HUD text passes `size = font.size * ui.getScaleFactor()`, e.g. scripts/necro/client/Countdown.lua:119-127. `ui.setUppercaseEnabled`, `ui.isUppercaseEnabled`, `ui.upper` control the all-caps setting (UI.lua:42-48,225-235).
- `ui.drawMenuFrame(args)` defaults the buffer to `UI_MENU` and draws the frame, corners, border and optional scroll hints (UI.lua:383-398). `ui.getRhythmicBounce(exponent, bounceTime, bounceScale)` reads `beatmap.getPrimary()` and `music.isPaused()` to return a beat-driven bounce factor (L408-422). `ui.colorizeText`/`colorizeQuantity` are aliases for text-format helpers (L237-238).

### Camera and DrawUtils

- `camera.Mode` values (from `CameraTarget.Mode`): `FIXED=1, TRACK_LOCAL_PLAYER=2, TRACK_ALL_PLAYERS=3, MAP_OVERVIEW=4, REVEALED_MAP_OVERVIEW=5, TRACK_ARENA=6` (scripts/necro/render/CameraTarget.lua:160-190). The camera mode setting defaults to `TRACK_LOCAL_PLAYER` (Camera.lua:27-34); `zoomFactor` is `settings.overridable.number` default 2, 0.25–4 (L35-44).
- `camera.setModeOverride(override)`: if a turn is active or the level is loading it writes the snapshot level variable `modeOverride`; otherwise it writes `clientModeOverride` (Camera.lua:70-71,282-288). `getModeOverride()` prefers the client override, `getMode()` returns override or the settings mode or TRACK_LOCAL_PLAYER (L290-304). `setClientModeOverride`, `getModeOverride`, `getClientModeOverride`, `getViewCenter`, `getViewSize`, `getViewRect`, `getViewScale`, `transformRect`, `transformPoint`, `snapToTarget`, `resetSnapAvailability`, `applyRelativeShift`, `setLockedWhilePaused`, `isLockedWhilePaused`, `getVisibleTileRect`, `isTileOnScreen` are all at L294-366.
- The camera is advanced from `event.render`'s `camera` handler each frame (unless paused and `lockedWhilePaused`): `camera.updateTarget()` then `camera.adjust(room.getTempoMultiplier())`; it snaps on `gameStateLevel`, `focusedEntityTeleport`, `fastForwardComplete` and window resize (Camera.lua:368-434). `snapToTarget` only runs when `cameraSnapAvailable ~= false`; the per-turn handlers set that flag so a second snap in the same turn is limited (`cameraSnapTurns`, L80,330-342,368-377).
- `necro.render.DrawUtils` provides the read/write crop helpers `cropLeft/Right/Top/Bottom`, `cropHorizontal`, `cropVertical`, `cropRect`, `outlineRect`, and `getPrimaryColor` (scripts/necro/render/DrawUtils.lua:10-190; docs module page). Their arguments use the "visual" table shape produced by the engine; read the function you call before passing fields.

## How to do it

1. **Fixed HUD/overlay**: use `event.renderGlobalHUD` (documented HUD pipeline) or `event.renderUI`. Draw with `ui.drawText` and pass `buffer = render.Buffer.UI_HUD` or `UI_OVERLAY` explicitly; scale `size` with `ui.getScaleFactor()` (UI.lua:32-41; Countdown.lua:119-127). Use `ui.measureText` for layout.
2. **World-space visuals**: draw in an `event.render` handler to `render.Buffer.CUSTOM`, converting tile positions with `render.tileCenter`/`tileRect`/`tileRenderingOrigin` (Render.lua:200-220). Don't write to `MERGE_TARGET_GAME` (docs: `#enum-Buffer` description).
3. Read the current camera via `camera.getViewRect()` / `camera.getViewScale()` and transform with `camera.transformPoint` rather than assuming screen coordinates (Camera.lua:306-328).
4. Keep rendering read-only for gameplay: read `entity.sprite.*`/animation state, never set ECS gameplay components there (docs: `overview/#in-turn-vs-out-of-turn`). Trigger sound/menu actions from turn events instead.
5. Keep per-frame work small: buffer contents are cleared each frame unless the buffer is marked persist (Render.lua:246-263), so cache only your own derived data.

## Minimal example

```lua
local UI = require "necro.render.UI"
local Render = require "necro.render.Render"
local gfx = require "system.gfx.GFX"

-- HUD text: shape mirrors scripts/necro/client/Countdown.lua:119-127
event.renderGlobalHUD.add("MyMod_drawTag", { order = "spectator", sequence = -1 }, function(ev)
  UI.drawText({
    alignX = 0.5,
    buffer = Render.Buffer.UI_OVERLAY,
    font = UI.Font.MEDIUM,
    size = UI.Font.MEDIUM.size * UI.getScaleFactor(),
    text = "MyMod loaded",
    x = gfx.getWidth() * 0.5,
    y = gfx.getHeight() * 0.8,
  })
end)
```

All names and fields are used by built-in UI code (Countdown.lua:119-127; UI.lua:162-213); `spectator` is a documented `renderGlobalHUD` order (docs: `events/render/#event-renderGlobalHUD`). The snippet is static and was not executed for this pass.

## Pitfalls and review checks

- Render callbacks fire every frame on every client; they are not simulation events and can differ between clients. Don't make damage, pickup or score decisions there (docs: `overview/#in-turn-vs-out-of-turn`).
- `Render.drawTextInWorld` is deprecated and forwards to `UI.drawText`; use `UI.drawText` directly with an explicit buffer (Render.lua:222-240).
- `ui.drawText` needs `args.font` as a table and errors loudly otherwise; do not pass plain strings for `font` (UI.lua:162-169).
- `render.getBuffer(numericID)` creates buffers on demand (Render.lua:159-172); only documented mod buffers (`CUSTOM=8`, `UI_CUSTOM=29`) are intended for mods. `MERGE_TARGET_GAME` cannot be drawn to (docs enum table).
- Buffer contents are cleared during `event.renderUI` initialization every frame (Render.lua:246-263); retaining a buffer across frames without redrawing leaves it empty.
- `camera.setModeOverride` behaves differently during a turn/level load vs. outside it (snapshot variable vs client override) (Camera.lua:282-288). Do not set camera state from a render handler and expect it to be simulation state.
- `render.getTileAt` uses the CAMERA transform; make sure the camera transform is set before using it for mouse hit tests (Render.lua:232-236).
- Rendering is non-gameplay state: the overview explicitly allows `entity.sprite.x` changes in `event.render`, but anything that affects the simulation must be done in `event.turn` / `gameStateLevel` / `gameStateReset` (docs: `overview/#in-turn-vs-out-of-turn`).
- No visual was verified in-game for this pass; treat layout claims as source-reviewed only.

## Open questions

- The full field list accepted by `VertexBuffer.drawText`/`buffer.draw` was not read (only the fields used by built-in callers such as Countdown.lua); check `system.gfx.VertexBuffer` before passing exotic fields.
- The generated docs do not describe most `Render`/`UI`/`Camera`/`DrawUtils` functions beyond signatures; behavior above comes from the cited source.
- `Render.Buffer` has 32 ids; only the mod-relevant/illustrative ones are listed here. Consult docs: `modules/necro.render.Render/#enum-Buffer` for the full table.
- No screenshot or render-change verification was performed for this pass.

## Official-mod examples (v0.14.0 — static source review only)

- **RC's text/sprite overlay** uses `event.render` order `worldLabels`, `ui.drawText` + `textFormat.icon`, sprite/line/grid/beat-bar/outline/phantom records, and entity anchoring via `visualExtent.getPosition`. `activeRCTexts` is snapshot state while fade/render caches live in `script.persist`; changed fields are diff-patched. [RC study](../../official-mod-studies/rc.md)
- **Internal-looking tricks, do not generalise:** `RCVision` double vision re-enters `renderGame.draw()` inside `event.renderUI` (`renderGame` seq 1), saves quad counts for 14 buffers, and rewrites vertex x coordinates via `buffer.read/write` (`RCVision.lua:74-106`). [RC study](../../official-mod-studies/rc.md)
- **Persistent custom vertex buffer (Drift).** Registers `Drift_Skid` and writes skid marks through a ring index; render-only, cleared per level. [Drift study](../../official-mod-studies/drift.md)

## Sources read

- Manual: `modules/necro.render.Render/` (Buffer/Transform enums, getTileAt), `modules/necro.render.UI/` (font enum, signatures), `modules/necro.render.Camera/`, `modules/necro.render.DrawUtils/`; event anchors `events/render/#event-render`, `#event-renderUI`, `#event-renderGlobalHUD`, `#event-renderPlayerHUD`; `overview/#in-turn-vs-out-of-turn`, `#rollback-artifacts`.
- Lua: `scripts/necro/render/Render.lua` (1-230, 232-357); `scripts/necro/render/UI.lua` (1-60, 149-243, 383-424); `scripts/necro/render/Camera.lua` (1-100, 250-436); `scripts/necro/render/CameraTarget.lua` (160-190); `scripts/necro/render/DrawUtils.lua` (10-190); `scripts/necro/client/Countdown.lua` (108-137); `mods/CryptArena/CryptArena/game/render/ArenaInfo.lua` (145-170).
- No game log/observation for this pass.

Related: [HUD](hud.md) · [Animations](animations.md) · [Audio](audio.md) · [Topic index](../../topic-index.md)
