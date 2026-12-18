---
topic: extra-modes
title: Extra modes
group: game-mechanics
coverage: covered
---
# Extra modes

**Coverage:** covered · **Group:** Game mechanics · **Snapshot:** v4.2.1-b5713

## What this covers

The `ExtraMode` module: the enum of gameplay modifiers (No Return, Hard, Phasing, Randomizer, Mystery, No Beat, Double Tempo and others), how a mode is stored as a settings key, how `isActive` differs from `isActiveInCurrentRun`, the `_SEEDED` enum extensions, and how a mode module hooks the run. Related: [Tempo changes](../game-mechanics/tempo-changes.md), [Level generation](../game-mechanics/level-generation.md), [Item bans](../game-mechanics/item-bans.md), [Characters](../game-content/characters.md), [Settings](../technical-concepts/settings.md), [Enumerations](../technical-concepts/enumerations.md).

## Verified notes

- **Data model (source).** `scripts/necro/game/data/modifier/ExtraMode.lua` (440 lines) requires `system.utils.Enum` as `enum`, plus `Settings`, `SettingsStorage` and `RemoteSettings`. The `ExtraMode.Type` enum rows (`39-230`) carry fields `key` (`gameplay.modifiers.*`), `i18n`, `descriptionI18n`, `value`, `modeID`, `order`, `visible`, `unlock`, `available` and `shrine`. The docs page `modules/necro.game.data.modifier.ExtraMode/` lists the enum values and the public functions; the source rows are where the key/order/unlock fields live.
- **Settings-backed, with remote sync.** `getEffectiveSettingsValue(key)` (`351-359`) reads `settingsStorage.get(key, Layer.REMOTE_OVERRIDE)` and falls back to the default. `isActive(mode)` (`361-365`) is `available ~= false and data.key and value == (data.value == nil or data.value)`. `setActive(mode, active)` (`367-380`) writes `settingsStorage.set(key, value, Layer.REMOTE_PENDING)` and then calls `remoteSettings.upload()`. A mode is therefore not a module-level boolean; it is a settings value whose effective value can be overridden remotely. `getGameModeID(mode)` (`413-415`) returns `mode.modeID or 'AllZones'`; `isActiveInCurrentRun(mode)` (`347-349`) is `isActive(mode) and currentLevel.getMode().id == getGameModeID(mode)`.
- **Visibility, availability, unlocking and listing.** `isAvailable(mode)` is `available ~= false` (`339-341`); `isVisible` (`343-345`); `isUnlocked` (`407-411`); `listAvailableModes()` (`393-405`, with `compareModes` at `382-391`); `getDisplayName` (`323-337`), `getStaircaseI18nKey` (`315`), `getDescriptionI18nKey` (`319`); `isSeeded` (`417-419`). `ExtraMode.lua` also runs `event.runSettingsInit` order `"initExtraModes"` (`421-427`) and `event.levelComplete` order `"unlockExtraModes"` (`428-438`).
- **`_SEEDED` variants are generated, not hand-written.** `seedableModes` (`232-293`) lists seedable modes, and a loop at `295-313` does `ExtraMode.Type.extend(mode.id .. '_SEEDED', enum.data({order = 20, key = keyPrefix .. (mode.key or mode.name), seeded = true, modeID = seeded and 'AllZonesSeeded' or nil, visible = not seeded, ...}))`. The docs enum confirms `NO_RETURN_SEEDED`=14, `HARD_SEEDED`=15, `PHASING_SEEDED`=16, `RANDOMIZER_SEEDED`=17, `MYSTERY_SEEDED`=18, `NO_BEAT_SEEDED`=19. A handler that matches one mode by id must decide whether it also applies to its seeded sibling.
- **Enum values (docs).** Non-seeded modes: `NONE`=0, `DANCEPAD`=1, `STORY`=2, `ALL_CHARACTERS`=3, `ALL_CHARACTERS_AMPLIFIED`=4, `DEATHLESS`=5, `CUSTOM`=6, `LEVEL_EDITOR`=7, `NO_RETURN`=8, `HARD`=9, `PHASING`=10, `RANDOMIZER`=11, `MYSTERY`=12, `NO_BEAT`=13, `DOUBLE_TEMPO`=20, `CHARACTER_LOCK`=21, `FRIENDLY_FIRE`=22, `LOW_PERCENT`=23, `ALL_CHARACTERS_SYNCHRONY`=24, `ALL_CHARACTERS_MODDED`=25, `ENSEMBLE`=26; CryptArena adds `27-36` (`MODE_LAST_ONE_DANCING`, `MODE_DEATHMATCH`, `TREASURE_HUNT`, `SEASON_HALLOWEEN`, `SEASON_CHRISTMAS`, `SEASON_NONE`, `LEVELGEN_LARGE`, `LEVELGEN_SMALL`, `LEVELGEN_HALLOWEEN`, `LEVELGEN_CHRISTMAS`). The ids are sparse; always use the enum, never the number.
- **Representative mode implementations (source).** `HardMode.lua`: setting id `gameplay.modifiers.hard`, order 20 (`20-26`); `isEnabled` requires `gameDLC.isAmplifiedLoaded()` (`28-30`); it reacts to `event.levelSequenceUpdate` by setting `options.hardMode` (`32-36`); and it has a `hardModeMinibosses` `levelLoad` handler (from `78`). `PhasingMode.lua`: id `gameplay.modifiers.phasing`, order 30; `event.entitySchemaLoadPlayer` adds `extraModePhasingInnateItem` (`28-32`); on `objectSpawn` it calls `inventory.grantInnate(...)` unless `currentLevel.isSafe()` (`33-43`); there is an `extraModePhasingRowOrder` (`44-54`). `Randomizer.lua`: id `gameplay.modifiers.randomizer`, order 40; a transient seed (`22-27`) is set in `runSettingsInit` (`29-33`). `MysteryMode.lua`: id `gameplay.modifiers.mystery`, order 50, with a transient `.effective` field (`11-26`), `runSettingsInit` (`28-32`), and `noMystery`/`forceMystery` lists (`34-47`). `NoReturn.lua`: id `gameplay.modifiers.noReturn`, order 10 (`18-24`), registers `NoReturnModeSquare`/`NoReturnShrineSquare` entities (`45-59`) and has `isEnabled` (`82-84`). Docs also list `ExtraModeComponents` (e.g. `extraModeNoReturnInnateItem`) and a `TriggerComponents` field `interactableToggleExtraMode { int extraModeID }`.
- **Wiki cross-check.** The wiki page “Extra Modes” (13,427 chars, 24 headings) groups modes as Multi-Character Modes, Gameplay Modes (Dance Pad, Deathless, No Return, Hard, Phasing, Randomizer, Mystery), Rhythm Modes (No Beat, Double Tempo, Irregular Rhythm) and Additional Rules (Character Lock, Friendly Fire, Low Percent). Its Double Tempo entry describes it as acting like Bolt with half- and full-beat inputs, stacking with Bolt/Coda to 4× (nicknamed “Boltolt”), holding a key as a constant input, and mentions Shrine of Pace. Only that section's prose was read; other wiki descriptions were not used as API evidence.

## How to do it

1. **Check what is active.** In a run use `ExtraMode.isActiveInCurrentRun(ExtraMode.Type.PHASING)`; outside a level or in a menu use `ExtraMode.isActive(mode)`. The former also requires the current level's game mode id to equal `getGameModeID(mode)` (`347-349`), so it is the one for content hooks that must not leak into other runs.
2. **Turn an existing mode on or off.** `ExtraMode.setActive(ExtraMode.Type.RANDOMIZER, true)` goes through the settings layer with `Layer.REMOTE_PENDING` and triggers a remote-settings upload (`367-380`), so it is a settings-screen-style action, not a per-frame toggle. Read `getEffectiveSettingsValue` (`351-359`) if you need the raw setting, and check `isAvailable`/`isUnlocked` before offering the toggle.
3. **Match seeded variants.** If your code keys on `ExtraMode.Type.PHASING`, also consider `ExtraMode.Type.PHASING_SEEDED` (and the other `_SEEDED` ids). The loop at `295-313` generates those enum rows; you can test `mode.seeded` or `isSeeded(mode)` (`417-419`).
4. **Add a mode definition.** Follow the source's own extension call: `ExtraMode.Type.extend(modeId, enum.data({...fields from `39-230`...}))`. Supply at least a `key` (settings path), `order`, and the visible/available/unlock fields in the same shape as the neighbouring rows (`39-230`); the seeded loop shows the exact field table used for generated variants. Confirm with `ExtraMode.isActive` that `value` matches the stored setting (`361-365`).
5. **Hook behaviour in your own module.** There is no single “on mode enabled” event in the docs page. The built-ins hook ordinary events and gate on their own `isEnabled` helper: see `HardMode.lua:32-36` (`levelSequenceUpdate`) and `PhasingMode.lua:28-43` (`entitySchemaLoadPlayer`, `objectSpawn`). Use `isActiveInCurrentRun` at the point of use; do not edit the shared ExtraMode enum's field values at runtime.

## Minimal example

```lua
local ExtraMode = require "necro.game.data.modifier.ExtraMode"

-- Source-inferred, not run in-game: decide whether the current mode is Phasing
-- (the _SEEDED variant is a separate enum value — handle it explicitly).
local phasingActive = ExtraMode.isActiveInCurrentRun(ExtraMode.Type.PHASING)
    or ExtraMode.isActiveInCurrentRun(ExtraMode.Type.PHASING_SEEDED)

-- Settings-screen-style toggle; this is a remote-pending settings write (367-380).
ExtraMode.setActive(ExtraMode.Type.RANDOMIZER, true)
```

## Pitfalls and review checks

- **`isActive` is not “this run uses it”.** `isActive` only compares the setting value (`361-365`); `isActiveInCurrentRun` additionally matches `currentLevel.getMode().id` to `getGameModeID(mode)` (`347-349`). Use the latter for in-run logic to avoid applying a mode's effects in another mode's level.
- **`isActive` returns false without an available key.** Its first conjunct is `available ~= false` and `data.key` (`361-365`). A new enum row without a settings `key` or with `available = false` never becomes active, even if a UI toggle is shown.
- **Generated `_SEEDED` rows are easy to forget.** They are separate enum values (14-19) with their own `seeded` flag and derived `modeID` (`295-313`); a `PHASING`-only check silently misses the seeded Phasing mode.
- **The setting is remote-pending.** `setActive` writes `Layer.REMOTE_PENDING` and calls `remoteSettings.upload()` (`367-380`) rather than assigning a local boolean. Do not expect the change to be synchronously visible on every consumer or to persist through your own settings writes.
- **DLC gating exists per mode.** `HardMode.isEnabled` requires `gameDLC.isAmplifiedLoaded()` (`28-30`). “ExtraMode active” and “effect enabled” are different questions for modes with extra prerequisites; use their own `isEnabled` where one is exported.
- **`isAvailable`, `isVisible` and `isUnlocked` are distinct.** They are separate predicates (`339-345, `407-411`); a visible-but-locked mode still has a settings value. Offer UI choices based on all three and let `listAvailableModes` (`393-405`) do the ordering.
- **State can be transient.** `Randomizer.lua` keeps a transient seed (`22-27`), `MysteryMode.lua` a transient `.effective` value (`11-26`); these are recalculated in `runSettingsInit` (`421-427`). Do not cache them across runs.
- **Double Tempo and tempo changing are separate mechanisms.** The extra mode's enum is `DOUBLE_TEMPO`=20; the note that it stacks with Bolt/Coda to 4× is wiki prose, not an API guarantee. For beat/timing changes see [Tempo changes](../game-mechanics/tempo-changes.md).

## Open questions

- No game run was performed; all statements are docs-declared or source-reviewed.
- The `ExtraMode.Type` row fields were only read by name and use, not as a complete typed schema for third-party mode definitions; if you add a mode, mirror an existing row exactly.
- The `seedableModes` list and the full `295-313` loop body (beyond the snippet in the research notes) were not re-read field by field.
- The `HardMode`/`Phasing`/`Randomizer`/`Mystery`/`NoReturn` modules were inspected only at the cited lines; their remaining hooks were not traced.
- The wiki “Extra Modes” page was read only for its headings and Double Tempo section; other prose remains unverified here.
- `listAvailableModes` ordering and the `unlockExtraModes` handler body were not read in detail.

## Official-mod examples (v0.14.0 — static source review only)

- **Not an ExtraMode (HyperRando).** Its only gate is `hyperRandomity ~= Randomity.NOT`; it registers no ExtraMode and does not require the stock Randomizer modifier. **An actual custom mode (RC)** uses `gameSession.registerMode` with `VoidLevel.GENERATOR_TYPE`, disabled progression and no replays — a presentation mode, not a new playable game mode. [HyperRando study](../../official-mod-studies/hyperrando.md) · [RC study](../../official-mod-studies/rc.md)

## Sources read

- Docs: `modules/necro.game.data.modifier.ExtraMode/` (`Type` table, function list); `components` `ExtraModeComponents` and `TriggerComponents` (`interactableToggleExtraMode`) as described in the research notes.
- Lua: `scripts/necro/game/data/modifier/ExtraMode.lua:39-230,232-293,295-313,315-337,339-345,347-349,351-359,361-365,367-380,382-405,407-411,413-419,421-427,428-438`; `scripts/necro/game/data/modifier/HardMode.lua:20-36,78`; `PhasingMode.lua:28-54`; `Randomizer.lua:22-33`; `MysteryMode.lua:11-47`; `NoReturn.lua:18-24,45-59,82-84`.
- Signature cards: `ExtraMode` functions at `ExtraMode.lua:315-419` (lookup list).
- Wiki: “Extra Modes” page — headings and Double Tempo section only (13,427-char page, 24 headings).
- Related pages: [Tempo changes](../game-mechanics/tempo-changes.md), [Level generation](../game-mechanics/level-generation.md), [Item bans](../game-mechanics/item-bans.md), [Characters](../game-content/characters.md), [Settings](../technical-concepts/settings.md), [Enumerations](../technical-concepts/enumerations.md).
