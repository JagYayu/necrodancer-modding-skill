---
topic: menus
title: Menus
group: technical-concepts
coverage: covered
---

# Menus

**Coverage:** covered · **Group:** Technical concepts · **Snapshot:** v4.2.1-b5713

## What this covers

Building and opening menus through `event.menu` handlers: the `Menu` and `Menu.Entry` descriptor fields, how `menu.open` picks a handler, filtering, selection preservation, popups, and close callbacks. Use this for settings screens, prompts and in-game dialogs.

## Verified notes

- **Manual surface.** `docs: modules/necro.menu.Menu/` (51 headings) documents the `Menu` fields and `Menu.Entry` fields. `Menu` includes `name`, `arg`, `entries: Menu.Entry[]`, `escapeAction`, `returnCallback`, `closeCallback(menu)`, `renderCallback(menu)`, `tickCallback(menu, new?)`, `closeOnLevelChange`, `closeOnRunReset`, `ignoreCloseAll`, `backgroundOpacity` (default 0.6), `compact`, `lockSelection`, `popup`, `dismissable`, `searchable`, `searchText`, `selection`, `textEntryActive`, `autoEdit`, `mouseControl`, `closeButton`, `screenRect`, `screenAlignY` (0.5), `frameOpacity` (1) and sizing/padding fields.
- **Entry fields (docs-declared).** `label` (string or function), `id`, `action()` for the primary action and `specialAction()` for the alternate action, `enableIf`, `selectableIf`, `hidden`, `hideIfDisabled`, `sound` (default `UIStart`), `leftSound`/`rightSound` (`UIToggle`), directional `leftAction`/`rightAction`/`upAction`/`downAction`/`mouseDownAction`, `icon`, `font` (`UI.Font.MEDIUM`), `color`, `selectedColor`, `fontSize` (12), `fontScale` (2), `alignX`/`alignY`, `maxWidth`, `height`, `minY`, `sticky`, `hasDropdown`, `hideDropdown`, `searchImmunity`, `cursorBounce`, `selected`, plus the text-entry callbacks (`textEntry`, `textEntryToggle`, `textEntryGet`, `textEntrySet`, `textEntryKeyboardPrompt`, `textEntryMultiLine`, `textEntryCursor`, `textEntryKeyboardMode`).
- **Handler registration.** `docs: events/menu/` lists the `event.menu` handlers, including mod-namespaced names such as `CharacterSkins_characterSkins` and `NecroEdit_editorFile`. Source: `scripts/necro/menu/Menu.lua:51` builds `menuSelector = enumSelector.new(event.menu)`, so the handler selector key is the menu name. Handlers receive an event table and must assign `ev.menu`; `initializeMenu` (Menu.lua:1441-1554) then fires `menuSelector` with `ev` containing `arg`, `update`, `uniqueID`, `searchText` and `menuName` (1444-1452).
- **Descriptor processing.** After the handler returns, `initializeMenu` shallow-copies `ev.menu`, copies its `entries` (or `{}`), removes entries that are `hidden` or are `hideIfDisabled` while not enabled (1470-1472), and when a search string is active filters entries by lowercase label unless they set `searchImmunity`, highlighting via `textFormat.highlightSearchQuery` (1474-1488). On a re-initialization it preserves the selected id, `textEntryActive`, scroll and search state (1502-1515); on first open it applies the default selection and `autoEdit` (1516-1534). It stores `name`, `arg` and key-repeat state, lays entries out, and calls `tickCallback(newMenu, true)` (1542-1544).
- **Re-running the handler.** `menu.update()` (Menu.lua:1796-1798) re-runs `initializeMenu` for the current menu with `ev.update=true`; `menu.updateAll()` (1804-1816) re-initializes the whole stack and popup; `updateMenu` is at 1788-1794 and `reopenCurrent` at 1800-1802. Do not assume a handler runs only once.
- **Opening and closing.** `menu.open(menuName, arg)` (1774-1786) calls `initializeMenu(menuName, arg)`; if the descriptor has `popup=true` it becomes the popup layer, otherwise it becomes the top of the menu stack. `close()` (1864-1874) calls the top menu's `closeCallback` and pops, while `closePopup` (1876-1880) and `closeNamed` (1882-1894) target those cases. When a stack remains after closing, the new top's `returnCallback` runs; when the stack empties the system UI is hidden (`Menu.lua:1842-1846`). `closeAll` (1849-1862) runs `runCloseCallback` for each stack menu whose conditionally-evaluated `ignoreCloseAll` is not truthy (`not eval(currentMenu.ignoreCloseAll)`).
- **Canonical simple example (source-reviewed).** `scripts/necro/menu/generic/MessageBox.lua:7-33` registers `event.menu.add('messageBox', 'messageBox', function(ev) ev.menu = { lockSelection = true, entries = {}, popup = type(ev.arg) == 'table' and ev.arg.popup or nil }; ... end)` and builds an OK entry whose action calls `menu.close()`. Copy this shape for a first menu; `MainMenu.lua:24` is a larger stack menu.
- **Menu-specific close policy (docs fields).** `closeOnLevelChange` / `closeOnRunReset` control automatic closing; `ignoreCloseAll` survives `closeAll`; `dismissable` defaults to `true` on mobile and `false` elsewhere; `escapeAction` handles Escape. `returnCallback` is for returning from a submenu, not for final close—use `closeCallback` for the latter.

## How to do it

1. Register a handler with a unique mod-scoped name: `event.menu.add(handlerName, menuName, function(ev) ev.menu = { ... } end)`. `handlerName` is the ordering key; `menuName` is what `menu.open(menuName, arg)` looks up. The two are often the same string.
2. Build `entries` with `label` plus `action = function() ... end`. Call `menu.close()` for dismissive entries; call `menu.open('otherMenu', arg)` for submenus. Keep state in closures or in `ev.arg`; the handler re-runs with `ev.update=true` on every update.
3. Call `menu.open('myMenu', arg)` from a key handler, item effect or another menu. `ev.arg` is that `arg`; `ev.arg` may be a table.
4. Use `popup=true` only for modal layers opened on top of an existing menu. Otherwise push a normal stack menu and rely on `returnCallback` when it closes back to a parent.
5. Test Escape, close-all, level change and the mobile dismiss path; then show the menu over the states you expect a player to be in (no test was run in this research pass).

## Minimal example

```lua
local menu = require("necro.menu.Menu")

event.menu.add("myMod_hello", "myMod_hello", function(ev)
    local text = type(ev.arg) == "table" and ev.arg.message or "Hello"
    ev.menu = {
        lockSelection = true,
        entries = {
            { label = text },
            { label = "Close", action = function() menu.close() end },
        },
    }
end)

-- menu.open("myMod_hello", { message = "Hello from a mod" })
```

Structure follows `MessageBox.lua:7-33`; the menu was not opened in the game in this pass.

## Pitfalls and review checks

- Handler name versus menu name: `event.menu.add` takes the handler key first, and `menu.open` resolves the selector by the second argument (menu name). A mismatch opens nothing.
- Handlers run again on `menu.update()`/`updateAll()` with `ev.update=true`; do not register events, allocate persistent state or push menus inside them.
- Entries are filtered after your handler runs (`hidden`, `hideIfDisabled`, active search). Give entries an `id` if you rely on selection preservation across updates.
- `returnCallback` belongs to the menu that is being returned to; it is not called when the stack empties (`Menu.lua:1842-1846`). Use `closeCallback(menu)` for final cleanup.
- Menus are client-side presentation; never use menu state to authorise gameplay actions.
- `popup=true` only overlays an existing menu; using it with an empty stack is not the stack path. Prefer normal stack menus for standalone screens.
- Prefer `menu.close()` in `action`; closing all menus blindly can also close system dialogs.

## Open questions

- The manual's generated page does not describe every field default; the defaults above are those printed in the field tables. Re-read `docs: modules/necro.menu.Menu/` for fields used beyond the common set.
- No menu was opened in the running game during this research pass; all flow statements are from `Menu.lua`.
- Mod names shown as namespaced handler examples (`CharacterSkins_characterSkins`, `NecroEdit_editorFile`) were not exercised here.

## Official-mod examples (v0.14.0 — static source review only)

- **Lobby entry via trap rewrite (RC).** `RCLevel.lua:54-102` finds `trapStartRun` at (-1,2), deletes `trapOpenMenu` at (3,2), spawns `TriggerStartRun` there with `trapStartRun.mode = MODE_ID`, sets `trapConfirmation.active=true`, `bestiaryEntityType='Coda'`, `messageKey='rollbackText'`, and registers that text-pool entry. It hooks `lobbyGenerate`, a system action, and a one-shot tick — **unconditional**, likely affects other modes while loaded. [RC study](../../official-mod-studies/rc.md)

## Sources read

- Manual: `modules/necro.menu.Menu/`; `events/menu/` (`event.menu`, `event.menuSettingsEntry`).
- Lua: `scripts/necro/menu/Menu.lua:51,1441-1554,1774-1894`; `scripts/necro/menu/generic/MessageBox.lua:7-33`; `scripts/necro/menu/game/MainMenu.lua:24`.

Related: [Settings](settings.md) · [HUD](hud.md) · [Input](input.md) · [Topic index](../../topic-index.md)
