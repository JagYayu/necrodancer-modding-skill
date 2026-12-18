---
topic: characters
title: Characters
group: game-content
coverage: covered
---
# Characters

**Coverage:** covered · **Group:** Game content · **Snapshot:** v4.2.1-b5713

## What this covers

The playable-character prototype pipeline: the two-entity player (body and head), the `PlayableCharacters` load hooks that fill in stats, sprites and lobby metadata, and the seams a mod uses to add a character or tweak a named one. Entity/schema mechanics live in [Entities](../technical-concepts/entities.md); enemies and bosses are on [Enemies](enemies.md) and [Bosses](bosses.md). Wiki context, wiki-only and not an API contract: the player chooses a character in the lobby and each has a unique ability ([Characters](https://necrodancer.miraheze.org/wiki/Characters)).

## Verified notes

- **A character is two entity prototypes.** `entityGenerator.generatePlayer(data)` appends a second `params.headEntity` object, fires `playerLoadSelector` and returns `params.entities` (`scripts/necro/game/data/EntityGenerator.lua:202-211`). Index 1 is the body definition, index 2 the head definition. The player load chain is `common, graphics, sounds, animation, extra, overrides, namedOverrides, dancepad, phasing` (`EntityGenerator.lua:44-54`).
- **Built-in data table.** `local characters = { [0] = { name = "Cadence", ... }, ... }` starts at `scripts/necro/game/data/player/PlayableCharacters.lua:361`; a record supplies `name`, `health`, body/head texture paths, `bestiaryFocus` and a `components` table. Melody's record (`:405-458`) also carries `playableCharacterUnlockable`, `playableCharacterUnlockOnRunCompletion.character = "Cadence"` and a banned-item `components` entry (`itemBanWeaponlocked = itemBan.Type.FULL`). The `PlayableCharacters.ID` bitmask enum (`:29-44`) has 14 values (Cadence 1, Melody 2, Aria 3, Dorian 4, Eli 5, Monk 6, Dove 7, Coda 8, Bolt 9, Bard 10, Nocturna 11, Diamond 12, Mary 13, Tempo 14); the documented mirror is `docs: modules/necro.game.data.player.PlayableCharacters/`.
- **What the generator sets per record (`:1535-1659`).** `friendlyName` from `characterData.name`; when `characterData.id` exists, `playerXMLMapping.id = id` and `leaderboardCharacterID.id = id + 1`; `playableCharacter = { lobbyOrder = (characterData.id or 0) - 10000 }`; `health = { health = characterData.health or 6, maxHealth = ... }`; `progressionBonusHealth` when health is 4; `bestiary.image` = `ext/bestiary/bestiary_<lowercased name>.png` with `bestiaryFocus` (or `{0,0}`); default sprites `ext/entities/char<id>_armor_body.png` / `..._heads.png`; `cloneSprite` and positional offsets (`12 - ceil(w/2) + offset`, `15 - ceil(h/2) + offset`, `rowOrder.z`); `headOffset` attachment settings; `initialInventory.items` from `characterData.items` through `naming.generateNameFromXML`; `inventoryCursedSlots`; and finally `utils.mergeTablesRecursive(entity, characterData.components)`. These are the exact fields a custom character has to supply for itself (below).
- **Load handlers (`:1687-1725`).** `event.entitySchemaLoadPlayer` adds `addCommonCharacterComponents` (order `common`), `addCharacterGraphics` (`graphics`), `addCharacterSounds` (`sounds`) and `addCharacterSpecificData` (`overrides`). Inside the `overrides` handler the schema name becomes `ev.data.customName or data.name or "Character" .. data.id`; `ev.headEntity.name = ev.entity.name .. "Head"`; `ev.entity.characterWithAttachment.attachmentType = ev.headEntity.name`. With a `customName` it also writes `textCharacterSelectionMessage` as `"<suffix> mode!"` (suffix from `name:match("[^_]*$")`). Last, the `namedOverrides` slot fires the enum selector `event.entitySchemaLoadNamedPlayer` with `characterData.name` (`:27`). Docs: `docs: events/entitySchema/#event-entitySchemaLoadPlayer` and `#event-entitySchemaLoadNamedPlayer`.
- **Named-character hooks are keyed by display name.** Real registrations: `{key = "Dove", sequence = -1}` in `mods/Sync/item/SynchronyBalance.lua:94`; `"Dove"` in `mods/Sync/enemy/ShockMonkey.lua:145`; `"Aria"` in `mods/Amplified/AmplifiedTweaks.lua:37`. So "Aria" here means the vanilla character-entry name, not an entity type id.
- **Lobby selection is component-driven.** `playableCharacter` is documented as "Adds this entity to the lobby's character selection room" with `pendingPlayerID` (int, 0) and `lobbyOrder` (const float, 0) (`docs: components/necro.game.data.component.character.CharacterComponents/#comp-playableCharacter`). `playableCharacterNonSelectable` "Disallows selecting this character, but retains it for skin selection" (`...#comp-playableCharacterNonSelectable`). At runtime the roster is `ecs.getEntityTypesWithComponents({"playableCharacter", "!playableCharacterNonSelectable"})` (`scripts/necro/game/character/Player.lua:253-258`; related accessors `getCharacterType`, `setCharacterType`, `isCharacterSpawned` at `:241-251`). Lobby generation sorts those types by `lobbyOrder` then name (`scripts/necro/game/data/level/LobbyGeneration.lua:1001-1024`); the selection screen does the same and takes `entity.bestiary.image` cropped by focus (`scripts/necro/client/CharacterSelector.lua:74-117`).
- **Custom characters.** `customEntities.template.player(xmlID)` returns `{typeName = "player", generator = entityGenerator.generatePlayer, xmlGetter = gameXML.getCharacterData, xmlArg1 = xmlID}` (`scripts/necro/game/data/CustomEntities.lua:39-46`). `customEntities.extend(parameters)` (`CustomEntities.lua:48-110`): validates the template (`xmlGetter`); prefixes `name` via `validateAndPrefix`; calls the generator; then for `i, definition in ipairs(definitions)`, if `not preserveMappingComponents` it runs `entityGenerator.removeMappingComponents(definition)` and clears `npcUnlockable`, `playableCharacterUnlockable` and `playableCharacterDLC` (`:94-100`); otherwise `components[i]` is `mergeTablesRecursive`-merged into definition `i` (`:102-104`); then `modifier(definition, i)` may replace it (`:106`). `customEntities.register` is documented as load-time only (`docs: modules/necro.game.data.CustomEntities/`); the manual page for `extend` has the parameter fields `name`, `template`, `components`, `data`, `preserveMappingComponents`, `modifier`.
- **Custom-character exemplar.** `mods/Sync/character/Suzu.lua:129-200` registers `Sync_Suzu` with `template = customEntities.template.player()` and two component tables: body `friendlyName`, `sprite`, `positionalSprite`, `shadow`, `rowOrder.z = 11`, `playableCharacter = { lobbyOrder = 3 - 9900 }`, `leaderboardCharacterID = { id = 17 }`, `bestiary`, `initialInventory.items = {"ShovelBasic", "Sync_WeaponLance", "Bomb"}`, `inventoryCursedSlots`, `inventoryBannedItems`, `traitSmallerShops` and `playableCharacterDLC = { dlc = "Synchrony" }`; the head `sprite` sits in the second table. `Klarinetta.lua:469`, `chaunter/Chaunter.lua:13` and `Coldsteel.lua:695` are further `template.player()` callers. Because `components[1]` and `components[2]` override the generated body/head by position, this ordering is the key authoring constraint.

## How to do it

1. Pick the seam. New playable character: `customEntities.extend` with `template = customEntities.template.player()`. Tweak an existing named one: add a handler to `event.entitySchemaLoadNamedPlayer` under its display name (for example `"Aria"`) and edit the passed entity (or `ev.headEntity`). Tweak all characters: `event.entitySchemaLoadPlayer`.
2. Let `validateAndPrefix` give the id its namespace prefix: pass a bare name like `"Echo"` and expect `MyMod_Echo` in the console and in `ev.entity.name`. A mismatching explicit prefix is rejected.
3. Write the two component tables in body-then-head order. On the body put `friendlyName.name`, `health`, `playableCharacter.lobbyOrder` (sort key, lower first), `leaderboardCharacterID.id` (choose an unused value), `bestiary.image` plus `focusX`/`focusY`, `sprite.texture`/`width`/`height`, `initialInventory.items` and optionally `inventoryCursedSlots`. Put the head `sprite` in table 2.
4. Add extra components by putting them inside the same per-entity table; to keep the default DLC/unlock flags, pass `preserveMappingComponents = true`. A `modifier(definition, i)` callback receives the generated definition and its 1-based index and can return a replacement.
5. Preflight: confirm both textures exist under the `mods/<namespace>/gfx/...` game resource path, then enter the lobby and check that the entry is listed and selectable. This reference has no game-recorded character test; see [Troubleshooting](../technical-concepts/debugging.md).

## Minimal example

Source-derived, not run in the game. Replace the texture paths; `MyCharMod` is the mod namespace.

```lua
-- mods/MyCharMod/Character.lua
local customEntities = require "necro.game.data.CustomEntities"

return {
  name = "MyCharMod",
  version = "1.0.0",
  setup = function()
    customEntities.extend({
      template = customEntities.template.player(),
      name = "Echo",                                  -- -> MyCharMod_Echo
      components = {
        {                                             -- entities[1]: body
          friendlyName = { name = "Echo" },
          health = { health = 4, maxHealth = 4 },
          playableCharacter = { lobbyOrder = -9897 },
          leaderboardCharacterID = { id = 40 },
          bestiary = { image = "mods/MyCharMod/gfx/bestiary_echo.png", focusX = 12, focusY = 14 },
          sprite = { texture = "mods/MyCharMod/gfx/echo_body.png", width = 25, height = 28 },
          initialInventory = { items = { "ShovelBasic", "Bomb" } },
        },
        {                                             -- entities[2]: head
          sprite = { texture = "mods/MyCharMod/gfx/echo_head.png", width = 25, height = 28 },
        },
      },
    })
  end,
}
```

## Pitfalls and review checks

- **Index, not name.** `components[1]` and `components[2]` are body and head in that order (generator `:202-211`, merge loop `:102-104`). A one-table character leaves `ev.headEntity` unmodified; a swapped pair puts the head sprite on the body.
- **No numeric `id` means generated defaults.** A `template.player()` without an id runs `addCharacterSpecificData` with an empty record: health falls back to 6, `playableCharacter.lobbyOrder` to `-10000` and the bestiary path to the unknown image. Set them explicitly; Suzu does.
- **Lobby listing requires `playableCharacter`.** Without it the type is not returned by `getPlayableCharacterTypes()` (`Player.lua:253-258`). `playableCharacterNonSelectable` keeps the proto out of the roster but retains it for skin selection (docs).
- **Sort ties.** `lobbyOrder` equality falls back to name ordering (`LobbyGeneration.lua:1001-1024`, `CharacterSelector.lua:74-117`); do not rely on registration order.
- **Unlock/DLC fields are stripped.** Unless `preserveMappingComponents = true`, `npcUnlockable`, `playableCharacterUnlockable` and `playableCharacterDLC` are cleared and `removeMappingComponents` runs (`CustomEntities.lua:94-100`). Re-add only the fields you intend.
- **Named filter is the character entry name**, e.g. `"Dove"` or `"Aria"` (`SynchronyBalance.lua:94`, `ShockMonkey.lua:145`, `AmplifiedTweaks.lua:37`), not `"player"` and not an enum value.
- **The `customName` message rewrite** uses `string.match("[^_]*$")` (`PlayableCharacters.lua:1687-1725`); a custom name that contains underscores gets only the final segment in the default "mode!" text.
- No game run or log for a custom character is recorded in this workspace; all behaviour above is docs-declared or source-reviewed.

## Open questions

- What exactly `entityGenerator.removeMappingComponents` deletes, and whether any removed mapping is required by the lobby UI: the function body was not read.
- Whether arbitrary `leaderboardCharacterID.id` values are validated or collide in leaderboard storage: not checked.
- Whether a brand-new character needs a dedicated portrait/asset beyond `bestiary.image` and the two sprites to render in `CharacterSelector`: not tested in the lobby.
- How the new character interacts with save data / daily runs / unlock checks: unresolved; look at the leaderboard and lobby-generation callers.

## Sources read

- Manual: `docs: modules/necro.game.data.player.PlayableCharacters/`; `docs: components/necro.game.data.component.character.CharacterComponents/#comp-playableCharacter`; `#comp-playableCharacterNonSelectable`; `docs: events/entitySchema/#event-entitySchemaLoadPlayer`; `#event-entitySchemaLoadNamedPlayer`; `docs: modules/necro.game.data.CustomEntities/`.
- Lua: `scripts/necro/game/data/player/PlayableCharacters.lua:27, 29-44, 361, 405-458, 1450-1725`; `scripts/necro/game/data/EntityGenerator.lua:44-54, 202-211`; `scripts/necro/game/data/CustomEntities.lua:39-110`; `scripts/necro/game/character/Player.lua:241-258`; `scripts/necro/game/data/level/LobbyGeneration.lua:1001-1024`; `scripts/necro/client/CharacterSelector.lua:74-117`; `mods/Sync/character/Suzu.lua:129-200`; `mods/Sync/item/SynchronyBalance.lua:94`; `mods/Sync/enemy/ShockMonkey.lua:145`; `mods/Amplified/AmplifiedTweaks.lua:37`.
- Wiki: Characters (wiki-only context, https://necrodancer.miraheze.org/wiki/Characters).
- Game log / observation: none for this page.
