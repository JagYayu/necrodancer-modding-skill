---
topic: level-editor
title: Level editor
group: technical-concepts
coverage: covered
---

# Level editor

**Coverage:** covered · **Group:** Technical concepts · **Snapshot:** v4.2.1-b5713

## What this covers

The bundled **NecroEdit** level editor: its game mode, shared settings, extension points, editor components and save format. This page is a map of source-only evidence for a bundled mod, not an officially documented public API; treat names and line numbers as snapshot-specific.

## Verified notes

- **Documentation boundary.** No generated NecroEdit module page exists in the cleaned docs; searching the manual for "level editor" finds only `docs: components/necro.game.data.component.core.LevelEditorComponents/`. That page documents game-core entity components usable by any prototype: `editorName` (localized display name; otherwise `friendlyName`), `editorHidden`, `editorAdvanced` (hidden until “Show advanced objects”), `editorCategoryCrate`/`editorCategoryChest`/`editorCategoryTrap`/`editorCategorySpecial`, `editorPriceTagAutoLink`, `editorLinkParentEntity` (with `children`), and `editorLinkChildEntity` (`parent=0`).
- **What ships.** The editor is a bundled source mod at `mods/NecroEdit/` (47 files: `NecroEdit.lua` plus `EditorAudio`, `EditorBoss`, `EditorBrush`, `EditorCamera`, `EditorCategory`, `EditorChoreography`, `EditorCommand`, `EditorComponents`, `EditorController`, `EditorCustomRules`, `EditorEnemyTweaks`, `EditorEntities`, `EditorFileMenu`, `EditorGenerator`, `EditorInput`, `EditorLevelOptions`, `EditorLinkedEntities`, `EditorMarker`, `EditorMenu`, `EditorMultiUser`, `EditorMusic`, `EditorPanel`, `EditorPermissions`, `EditorPreview`, `EditorRemotePreview`, `EditorRoom`, `EditorSearchFilter`, `EditorSegment`, `EditorSelection`, `EditorSerializer`, `EditorShape`, `EditorSnapshot`, `EditorState`, `EditorSymbol`, `EditorTool`, `EditorUI`, `EditorUIKeyHint`, `EditorUILevelList`, `EditorUISidePanel`, `EditorUndo`, object/Reflector and more). No `mod.json` is present in the dump directory. Lists are from the dump tree, not API docs.
- **Mode registration (`mods/NecroEdit/NecroEdit.lua:1-124`).** `defaultDungeon = "mods/NecroEdit/res/defaultDungeon.xml"` (line 12). `gameSession.registerMode` (16-37) defines id `NecroEdit_LevelEditor` with `generatorOptions = {type=dungeonLoader.GENERATOR_TYPE, fileName=defaultDungeon}`, `seedMode=gameSession.SeedMode.OPTIONAL`, `progressionEnabled=false`, `isLevelEditor=true`, `levelTransitionsEnabled=false`, `bossSplashes=false`, `levelCounterHUD=false`, `depthPriceMultiplier=false`, `seedHUD=false`, `pauseOnAutoSave=false`, `autoPause=false`, `autoMuteMusic=true`, `checksumIgnoreArgs=true`, `recordReplays=false`, `logSeed=false`, `itemDepletionLimit=math.huge`, `allowRestart=false`, and `snapshotRetentionCount = gameMod.isPermissive() and 500 or 100`.
- **Room types and network extensions.** `NecroEdit.lua:39-58` defines `RoomType.sequence`: `EDIT=1 {edit=true, roomListKey="edit", modeID=MODE_ID}`, `PLAY_LEVEL=2 {play=true, autoDelete=true, roomListKey="play", modeID=dungeonLoader.MODE_ID}`, `PLAY_DUNGEON=3 {play=true, autoDelete=true, mergeLevels=true, ...}`. Lines 60-73 extend `netplay.MessageType` with `UNDO, REDO, STEP_UNDO, UNDO_STACK_SIZE, NEW_ROOM, JOIN_ROOM, DELETE_ROOM, CLEAR_ROOMS, MOVE_ROOM, RENAME_ROOM, PREVIEW, DOWNLOAD`; lines 79-95 extend `RoomAttribute` with values such as `PARENT_ROOM_ID`, `ROOT_ROOM_ID`, `ROOM_LIST`, `TYPE`, `UID`, `LEVEL_DATA`, `LEVEL_CHECKSUM`, `LEVEL_NAME`, `COMMIT_TURN`, `CREATOR`, `MODIFY_COUNT`, `MODIFY_UPDATE_DONE` and `INIT_MODIFY_COUNT`.
- **Shared setting and helpers.** `activeSettingID = "mod.NecroEdit.active"` and the shared setting `active` (transient, hidden) are at `NecroEdit.lua:97-105`. `isActive()` returns that setting (107-109); `isServerActive(roomID)` reads `serverResources.getResourceData(roomID, netplay.Resource.GAME_SETTINGS)[activeSettingID]` (111-114). Settings preset load/save callbacks skip this active flag (116-122).
- **How the editor opens.** `scripts/necro/game/data/trap/LobbyTriggers.lua:222-233` registers the lobby trigger `TriggerOpenLevelEditor` with `trapStartRun={mode="NecroEdit_LevelEditor"}`, `trapRequireModeUnlock={mode="LEVEL_EDITOR"}`, `trapInhibitPreemptiveAction={}` and `trapLoadMod={modName="NecroEdit"}`. `scripts/necro/game/data/resource/GameDLC.lua:147` registers the `NecroEdit` bundle. Core code checks `currentLevel.getMode().isLevelEditor`: e.g. `scripts/necro/client/Input.lua:315` selects `controls.Context.EDITOR`, and `scripts/necro/client/AutoSave.lua:330,344` skips autosave.
- **Editor components (`mods/NecroEdit/EditorComponents.lua:9-46`).** Registers `NecroEdit_lightSource`, `NecroEdit_actionFilter`, `NecroEdit_placeholder`, `NecroEdit_movable`, `NecroEdit_replaceableEnemy`, `NecroEdit_saleShield` (depends on `sale`), `NecroEdit_serializable` (`active=true`), `NecroEdit_nonPickable`, `NecroEdit_overrideFields` (`values` table), `NecroEdit_marker` (`type`, default spawn), `NecroEdit_levelOptionsContainer` (`characterOverride`, `noItems`, `healthOverride`, `music` default zone/floor 1, `boss`, `safe`), `NecroEdit_attachmentOffset` (`offsetX/Y/Z` floats), `NecroEdit_contentsVisible`, and `NecroEdit_choreograph` (`entityID target`, `focused`). These are editor-private names; do not depend on them from an unrelated mod.
- **Eligibility rules for editor listing (source-reviewed).** `mods/NecroEdit/EditorCategory.lua:75-80` adds the filters `NecroEdit_serializable`, `!editorHidden` and `sprite` before `ecs.prototypesWithComponents`, so a prototype is listed only when it has all three. `EditorEntities.lua:43-45`: serializable means `entity.NecroEdit_serializable.active` and not a player-controlled entity (`entity.controllable.playerID ~= 0`). Friendly name fallback order is `editorName`, `friendlyName`, then `name` (`EditorEntities.lua:27-29`). User settings `enableGrouping` (default true) and `showAdvancedObjects` (default true) are at `EditorCategory.lua:41-60`.
- **Source-only extension events (not in the docs event list).** `event.NecroEdit_categoryInit` (handlers include `tiles` at `EditorCategory.lua:203`, `zoneEnemies` 250, `entities` 263, `sort` 420); `event.NecroEdit_categoryFilter` (`neutral` 469, `exactEntityType` 482, `attributeSetter` 498, `textLabel` 529, `searchFilter` 549); `event.NecroEdit_spawn` (an `entitySelector.new(...)` in `EditorEntities.lua:18-24` with order keys `actability`, `apparition`, `soulFollower`, `serializable`, `attributes`; handlers at 88-124); and `event.NecroEdit_ui` (ordered selector at `EditorUI.lua:43`; toolbar 608, hoverText 658, saveIndicator 699, keyHint at `EditorUIKeyHint.lua:43`, sidePanel at `EditorUISidePanel.lua:695`).
- **Save files.** `EditorSerializer.lua:38-48` serialises an entity as `{type=entity.name, x, y, attributes=overrideFields.values, price=priceTag}`; `saveLevel` (54+) builds `{entities, tileMapping, segments, markers}` and visits `segment.MAIN`/`segment.SECRET_ROOM` (63+). `EditorFileMenu.lua:270-274` opens the searchable menu `NecroEdit_editorFile`; line 201 lists `dungeonFile.list()` and lines 219-245 also include `.xml`/`.necrolevel` files from `ext/dungeons` and `ext/downloaded_dungeons`. File I/O is in `scripts/necro/client/custom/DungeonFile.lua`: extension `.necrolevel` (12-13), `loadFromString` 58, `loadFromFile` 79, `loadFromStorage` 83, `saveToString` 122, `saveToStorage` 126, `exists` 130, `delete` 134, `openDirectory` 138, `list` 142, `resolvePath` 152. `EditorFileMenu.lua:29-31` keeps `lastEditedDungeon`; it opens with `{selection=..., save=true}` (40-43).

## How to do it

1. Do not use the editor path for an ordinary content mod; item/enemy mods do not need NecroEdit. If the task is to make an entity *appear in* the editor, use the documented game-core editor components above on the prototype (and ensure it has a sprite).
2. To hook editor behaviour, first read `mods/NecroEdit/NecroEdit.lua` and the specific `Editor*.lua` file; search for the mode enum and component names with `source.py` in the current dump.
3. Guard editor-only integrations with `currentLevel.getMode().isLevelEditor`, or with the shared active flag via the helpers in `NecroEdit.lua:107-114`, and make the integration optional.
4. Inspect editor/room data through the helper files; avoid depending on undocumented fields until an editor save round-trip proves them.
5. If changing mode registration or room types, understand the dungeon-generator options and multiplayer message extensions first—these are private to the bundled editor.

## Minimal example

No standalone runnable example was validated. The smallest useful reference is `mods/NecroEdit/NecroEdit.lua:16-58` (mode registration and the room-type enum). A read-only guard for other mods:

```lua
local currentLevel = require("necro.game.level.CurrentLevel")

if currentLevel.getMode().isLevelEditor then
    -- editor-only integration goes here
end
```

The guard follows the field read by core scripts (`Input.lua:315`, `AutoSave.lua:330`); it was not exercised in the game here.

## Pitfalls and review checks

- Absence from the generated manual is not evidence that a NecroEdit helper is a stable public API. Treat every `Editor*.lua` name as source-only and version-fragile.
- The editor extends netplay message types and room attributes; single-player editing does not prove multiplayer editing works. Be conservative around custom network state.
- Line numbers will move when the bundled editor changes. Re-run `source.py search` before quoting them.
- Do not reuse the `NecroEdit` namespace or its `NecroEdit_*` element/type names from another mod.
- Gating by the shared active setting alone is not enough in multiplayer; the source also provides `isServerActive(roomID)`.

## Open questions

- No public NecroEdit API has been established; only the game-core `LevelEditorComponents` page is documented. Ask the user before relying on editor internals for a real mod.
- No editor UI, save round-trip or multiplayer edit session was exercised in the game during this research pass.
- The exact file count and list are snapshot facts for this dump, not a contract.

## Sources read

- Manual: `components/necro.game.data.component.core.LevelEditorComponents/`; docs search returned no NecroEdit module page.
- Lua: `mods/NecroEdit/NecroEdit.lua:1-124`; `mods/NecroEdit/EditorComponents.lua:9-46`; `EditorCategory.lua:41-80,203-549`; `EditorEntities.lua:18-45`; `EditorSerializer.lua:38-63`; `EditorFileMenu.lua:29-43,201-274`; `EditorUI.lua:43-699`; `scripts/necro/game/data/trap/LobbyTriggers.lua:222-233`; `scripts/necro/game/data/resource/GameDLC.lua:147`; `scripts/necro/client/Input.lua:315`; `scripts/necro/client/AutoSave.lua:330,344`; `scripts/necro/client/custom/DungeonFile.lua:12-152`.

Related: [Menus](menus.md) · [Interoperability](interoperability.md) · [Events](events.md) · [Topic index](../../topic-index.md)
