---
topic: hud
title: HUD
group: technical-concepts
coverage: covered
---

# HUD

**Coverage:** covered · **Group:** Technical concepts · **Snapshot:** v4.2.1-b5713

## What this covers

HUD rendering and layout: slot rectangles, the `HUD.drawSprite`/`HUD.drawText` helpers, the `event.renderGlobalHUD` and `event.renderPlayerHUD` pipelines, layout definitions and custom HUD elements. Use this for counters, badges and overlays that must follow the game's HUD grid. It is a draw layer only; use it together with [Rendering](rendering.md) and [Events](events.md).

## Verified notes

- **Manual surface (docs-declared).** `docs: modules/necro.render.hud.HUD/` lists `getSlotRect`, `drawSprite`, `drawText`, `setSlotCount`, `setMargins`, `getSlotCount`, `getScaleFactor`, `getLayoutCount`, `getLayout(index)`, `getActiveLayout`, `getGlobalLayout`, `getLayoutGridSize`, `getMirrorMode`, `isReflected`, `getActiveLayoutIndex`, `isOverscanEnabled` and `getOverscanMargins`, plus the `MirrorMode` and `MirrorSlotMode` enumerations. `docs: modules/necro.render.hud.HUDLayout/` defines the `Element` enum (`screen`, `currency`, `health`, `spells`, `equipment`, `minimap`, `timer`, `grooveChain`, `heartbeat`, `damageCountdown`, `subtitles`, `network`, `playerList`, `CryptArena_ScoreDisplay`, and more) and `SizePolicy`: `EXACT=1`, `GROW=2`, `PARENT=3`. `scripts/necro/render/hud/HUDLayout.lua:83` declares the enum.
- **Slot geometry is source-reviewed.** `scripts/necro/render/hud/HUD.lua:187-218`: `getSlotRect(args)` defaults to `rect={0,0,1,1}`, `slot={1,1}`, `element=HUDLayout.Element.SCREEN`; it calls the current layout's `getSlot(element, slot[1], slot[2])`, scales the slot rect by the active `effectiveScale`, and maps a fractional `rect` inside it. An unknown element or slot returns `{0,0,0,0}`. `HUD.lua:246-254` delegates `setSlotCount`/`setMargins` to the active layout; `getSlotCount` (255-262) returns two numbers.
- **Draw helpers (source-reviewed).** `HUD.lua:220-228`: `drawSprite(args)` draws to `args.buffer or render.Buffer.UI_HUD` with fields `image`, `imageRect`, `z`, `color`, and a rect from `getSlotRect(args)`. `HUD.lua:230-244`: `drawText(args)` also derives its slot rect, defaults `buffer=UI_HUD`, `font=ui.Font.MEDIUM`, `alignX=0`, `alignY=0`, computes `size=(args.scale or 1)*effectiveScale*font.size`, `x`/`y` from the slot rect plus `alignX/Y` and `offsetX/Y`, and `maxWidth`/`maxHeight` scaled from arguments or the slot; then calls `ui.drawText(args)`. It writes those computed fields back into `args` (the table is mutated).
- **Two render pipelines with an explicit order.** `scripts/necro/render/hud/HUD.lua:139-149` builds the player selector (`event.renderPlayerHUD`) with order keys `initLayout`, `currency`, `healthBar`, `spells`, `charms`, `equipment`, `grooveChain`, `heartbeatIndicator`, `damageCountdown`; lines 150-174 build the global selector (`event.renderGlobalHUD`) with `initLayout`, `beatBars`, `heartbeat`, `currency`, `players`, `sharedEquipment`, `grooveChain`, `winStreak`, `winCount`, `timer`, `levelCounter`, `targetPointer`, `ping`, `subtitles`, `runSummary`, `spectator`, `minimapOffsetHUD`, `minimapOffsetTouch`, `minimap`, `textOverlay`, `bossSplash`, `playerList`, `network`. `docs: events/render/` repeats those orders together with the built-in handler names (for example `players: renderPlayerHUDs`, `textOverlay: textOverlay`).
- **Who calls what.** `HUD.lua:466-472` registers `renderHUD` on `event.render` at order `hud` and skips drawing when not in a game, during fast-forward, or when `currentLevel.getMode().enableHUD == false`. `HUD.lua:473-480` registers `renderPlayerHUDs` on `event.renderGlobalHUD` at order `players`: it walks `focus.getAll(focus.Flag.HUD)` and calls `renderHUD(index, entity)`. `renderHUD` (431-464) sets up the global layout for the global pass and each player layout in the player pass (`playerHUDSelector.fire(entity, entity.name)`). It restores the previous layout/scale afterward. `HUD.lua:491-502` rebuilds HUD elements on `event.startup` and `event.eventHandlersChanged`, and drops overscan caches on window/viewport change. `hudEnabled` is the overridable setting `enabled` (“Show HUD”) with default `true` (HUD.lua:130-136).
- **Layouts.** `HUDLayout.lua:107-116` defines `SCREEN` (`sizePolicy={PARENT,PARENT}`, `slotSize={480,270}`); lines 135-158 define `CURRENCY` (`blocking=true`, `parent=TOP_ROW_SPACER`, `placement=BOTTOM_RIGHT`, `origin=TOP_RIGHT`, `slotCount={2,2}`, `slotSpacing={2,0}`, `slotSize={25,24}`, `margins={0,5,6,5}`); lines 159-184 define `HEALTH` (`blocking`, `parent=CURRENCY`, `placement=TOP_LEFT`, `origin=TOP_RIGHT`, `slotCount={5,2}`). `HUD.lua:408-419` applies `MirrorMode.REFLECTED` only when two focused entities exist. Layout registration (`HUDLayout.lua:564-587`) is source-reviewed only: `register(element)` validates and namespaces `element.name`, extends the `Element` enum, adds an `event.collectHUDElements` handler under `element.name` that copies the definition and adds it to `ev.elements[elem.name]`, and returns the prefixed name. `updateElements` (556-562) re-runs `collectHUDElementsSelector`; `new(screenRect)` (589-599) defaults to `gfx.getScreenRect()`. `docs: events/other/` shows `event.collectHUDElements` order `builtIn:addDefaultElements` and `custom:CryptArena_ScoreDisplay`.
- **Existing HUD widget hook example.** `scripts/necro/render/hud/HealthBarHUD.lua:86-91` registers `event.renderPlayerHUD.add("renderHealthBar", {filter="healthBarHUD", order="healthBar"}, function(entity) ... end)`. `scripts/necro/render/hud/BeatBarHUD.lua:273` is the `beatBars`/`renderBeatIndicators` counterpart.
- **Data-driven HUD components (docs-declared).** `docs: components/necro.game.data.component.graphics.HUDComponents/` covers, among others, `hudTextOverlay.text`, `hudHideSlots.hidden` (a set keyed by item slot names or `Action.Special` values), `inventoryHUDUnequippedItemOpacity.opacity` (default 0.3), `itemStackQuantityLabelHUD` (`minimumQuantity=0`), `itemActivablePromptHUD.text` (“Press arrow key to throw”), `weaponAmmoCounterHUD`, `itemComboableCounterHUD`, `itemRegenerationKillCounterHUD` and `inventoryVirtualControlsHintHUD`. Check the generated page for required companion components before copying one.

## How to do it

1. Choose the pipeline: `event.renderGlobalHUD` for one screen overlay, `event.renderPlayerHUD` for per-player elements (the handler receives the player entity; see `HealthBarHUD.lua:86-91`).
2. Register a unique handler name and an existing order key from `HUD.lua:139-174`—`textOverlay` is the last-class global overlay slot, `healthBar`/`grooveChain` are player slots. `docs: events/render/` lists the built-in handlers sharing each order.
3. Get geometry with `hud.getSlotRect({element=..., slot={x,y}, rect={0,0,1,1}})`. Use a fresh table for `hud.drawText` because it mutates its argument. Fall back to a zero-rect check when the element is unavailable (for example during menus or with HUD disabled).
4. Read only safe state: display values from components/entities or synchronized resources. Do not decide damage, pickups or score in a render callback (`docs: overview/#in-turn-vs-out-of-turn`).
5. Test at several resolutions and with mirror/co-op layouts; confirm the handler is not drawing while paused, in fast-forward, or when the mode sets `enableHUD=false`.

## Minimal example

```lua
local hud = require("necro.render.hud.HUD")
local hudLayout = require("necro.render.hud.HUDLayout")
local ui = require("necro.render.UI")

event.renderGlobalHUD.add("myMod_readyBadge", { order = "textOverlay" }, function(ev)
    local r = hud.getSlotRect({ element = hudLayout.Element.TIMER, slot = { 1, 1 } })
    if r[3] == 0 then return end
    hud.drawText({
        text = "READY", rect = r,
        font = ui.Font.SMALL, fillColor = { 1, 1, 1, 1 },
        alignX = 1, alignY = 0.5, scale = 1,
    })
end)
```

The calls match the docs signatures and the source field handling in `HUD.lua:230-244`; this snippet was not loaded or shown in the game in this pass.

## Pitfalls and review checks

- `drawText` overwrites fields of the table you pass; do not reuse a shared settings/argument table across frames.
- `getSlotRect` returns all zeros for a missing element/slot—guard before using `x/y` or dividing by width.
- `setSlotCount`/`setMargins` change the *active* layout (source-reviewed at `HUD.lua:246-254`); do not assume they persist across layout rebuilds.
- HUD is per-client presentation. Mirror mode and the two-player reflection path can move your widget; test with the relevant layouts rather than assuming screen fractions.
- `hud.drawText`/`drawSprite` default to the `UI_HUD` buffer; overlays that must appear over menus may need a different buffer (compare `FramerateHUD.lua:21-36`).
- Custom `HUDLayout.register` and `event.collectHUDElements` paths are source-inferred and version-sensitive; verify in the current game before shipping a new layout element.

## Open questions

- The generated HUD pages are partly description-light; argument contracts here come from the source ranges cited above. Read them again for this game version.
- No HUD callback was run or captured in the live game during this research pass.
- Persistence of custom `Element` registrations across layout rebuilds or hot reload was not tested.

## Official-mod examples (v0.14.0 — static source review only)

- **RC suppresses default HUD through script overrides**, sets `video.hud.enabled=false` via `settings.Layer.SCRIPT_OVERRIDE`, overrides `renderSpectatorHUD`, and draws its own page counter into a cleared `UI_HUD` buffer. Its text/beat-bar overlays are documented in [Rendering](rendering.md) and the [RC study](../../official-mod-studies/rc.md).

## Sources read

- Manual: `modules/necro.render.hud.HUD/`, `modules/necro.render.hud.HUDLayout/`, `components/necro.game.data.component.graphics.HUDComponents/`, `events/render/`, `events/other/` (`event.collectHUDElements`).
- Lua: `scripts/necro/render/hud/HUD.lua:130-174,187-262,408-502`; `scripts/necro/render/hud/HUDLayout.lua:83,107-184,556-599`; `scripts/necro/render/hud/HealthBarHUD.lua:86-91`; `scripts/necro/render/hud/BeatBarHUD.lua:273`; `scripts/necro/render/hud/FramerateHUD.lua:21-36`.

Related: [Rendering](rendering.md) · [Menus](menus.md) · [Events](events.md) · [Topic index](../../topic-index.md)
