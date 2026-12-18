---
topic: settings
title: Settings
group: technical-concepts
coverage: covered
---

# Settings

**Coverage:** covered · **Group:** Technical concepts · **Snapshot:** v4.2.1-b5713

## What this covers

Mod options and persisted settings: scope, layers and effective value resolution, factory options, DynamicGlobal binding, visibility and remote override flow. Use this for user options, synchronized gameplay settings and settings that survive a reload.

## Verified notes

- **Three scopes.** `SHARED` is host-controlled and synchronized to clients; `USER` is the local Options scope and must not affect gameplay; `OVERRIDABLE` combines both and may be enforced per client by the host (zoom is the documented example). Evidence: docs: modules/necro.config.Settings/. Scope values in source: `USER=2`, `SHARED=1`, `OVERRIDABLE=3` (`scripts/necro/config/Settings.lua:16-20`).
- **Layer precedence is scope-specific.** From highest to lowest, `USER` = `SCRIPT_OVERRIDE, LOCAL, IMPORT, DEFAULT`; `SHARED` = `SCRIPT_OVERRIDE, REMOTE_OVERRIDE, IMPORT, DEFAULT`; `OVERRIDABLE` = `SCRIPT_OVERRIDE, REMOTE_OVERRIDE, LOCAL, IMPORT, DEFAULT`. Layer values are `DEFAULT=1, IMPORT=2, LOCAL=3, REMOTE_PENDING=4, REMOTE_OVERRIDE=5, SCRIPT_OVERRIDE=6`. `computeEffectiveValue` walks `data.layers` in order and takes the first non-nil value. Evidence: `Settings.lua:41-81`; `scripts/necro/config/SettingsStorage.lua:191-205`.
- **The factory categories.** `settings.shared`, `settings.user`, `settings.overridable` create settings in the matching scope; `settings.entitySchema` is the shared entity-schema category; `settings.group` aliases the overridable group. `settings.prefixAll(prefix)` installs a script key prefix. Evidence: `Settings.lua:381-389`; `settingsStorage.setCurrentScriptKeyPrefix` at `SettingsStorage.lua:579-589`; generated keys join mod, optional namespace, script prefix and key (or a script/global name fallback), `SettingsStorage.lua:78-108`.
- **Factory shape and useful options.** A factory takes a table, typically `id`, `name`, `default`, plus type-specific fields. `settings.user.bool{id="myMod.showTrail", name="Show trail", default=true}` is the canonical shape. Source `makeCategory` defaults include: `type="any"`; visibility `HIDDEN` for an `any` setting and `VISIBLE` otherwise; `writeLayer` `LOCAL`; a shared-scope `cheat` option defaulting to true; `tag` (numeric -> `{tag}`); and `autoRegister` is handled by the storage. Evidence: `Settings.lua:130-379`; `SettingsStorage.lua:591-600`.
- **Typed factory details from source.** `choice` builds a fixed list, `bool` has false/true choices and coercively treats any non-false/nil default as true; `enum` requires an `enum=EnumObject` and fails with `Missing 'enum' parameter for enumeration setting` or `'enum' parameter must be an enumeration (defined via 'system.utils.Enum')`; `number` defaults to 0 step 1; `percent` is a NUMBER in the 0..1 range formatted as percent with step 0.01; `time` uses microseconds (`deserializer = timer.microseconds`, `serializer = timer.toMicroseconds`, default step one second); `string` defaults to empty; `color` is a number defaulting to -1. Evidence: `Settings.lua:130-379`. See [Enumerations](enumerations.md) for enum values passed to `enum=`.
- **The result is a DynamicGlobal placeholder — or, with autoRegister, a key string.** Without autoRegister, `settings.user.bool{...}` returns a placeholder. Assigning it to a **module-level global** such as `showTrail = ...` makes the loader bind that global to the registered setting; reading the global then returns the current effective value. Assigning to a `local` (or a field) never reaches ScriptLoader's global-assignment callback and therefore does not register/bind the setting. This is the exact failure from the Aftertone acceptance. With `autoRegister = true`, `settingsStorage.register` calls `settingsRegistry.define(parameters.id, nil, parameters)` immediately: the script global is stored under the literal id (dots are allowed in that storage), and the factory returns the **key string**, not a boolean. Built-ins use that local as a key for `settingsStorage.get(key)` (e.g. `RunSettings.lua:6-13`). Do not write `if key then ... end` on an autoRegister return value. Evidence: `scripts/system/utils/DynamicGlobal.lua:52-76, 94-119`; `scripts/necro/config/SettingsStorage.lua:78-112, 591-600`; field report 2026-12-18; see [preflight.md](../../preflight.md) `2.
- **`register` and key generation.** `settingsStorage.register(parameters)` deep-copies the parameters, marks `updatePending`, and calls the settings registry; `settingsRegistry` is a DynamicGlobal registry whose `nameFormat` is `generateSettingsKey`. The generated key is built from mod name, optional namespace, the script key prefix and either explicit `id` or a script/global fallback (`SettingsStorage.lua:78-112, 591-600`). Prefer an explicit, stable `id`; changing a generated key is changing the persisted setting.
- **Where the option is shown and searched.** `ModSettings.lua:9-27` registers a virtual group with id `mod.<namespace>` and name `mod.displayName or mod.info.displayName`; field settings join that tree. `generateSettingsKey` (`SettingsStorage.lua:78-108`) makes the internal key `mod.<namespace>.<id>`. The settings menu groups by key prefixes and filters on the displayed label (`scripts/necro/menu/settings/SettingsMenu.lua:513-590`). Field-confirmed Aftertone path: **Options root → Mod Options → the group named by the mod display name**. Ctrl+F from a game-options submenu returned nothing; going back to the Options root and searching the display name showed both settings. A zero-hit search from inside a subpage is a scope issue, not proof of failed registration.
- **Reading and writing values.** `settingsStorage.get(key)` (no layer) returns the effective value from the registry; `settingsStorage.get(key, layer)` returns the raw value in that layer and may be nil. `settingsStorage.set(key, value, layer)` defaults to `LOCAL` and updates the effective value; `setValue` requires a numeric layer (`Invalid settings layer ...`). `getDecisiveLayer` defaults to `DEFAULT`; `listKeys` excludes restricted or non-settable entries. Effective changes also run the data setter and fire the tagged-setting selector with `{key, value}` (`SettingsStorage.lua:229-257, 334-356`).
- **Access and visibility.** Visibility values are `RESTRICTED=0, HIDDEN=1, ADVANCED=2, VISIBLE=3`; accessing a restricted setting raises `Setting '<key>' is inaccessible` (source `SettingsStorage.checkAccess`). Use `ADVANCED` or `HIDDEN` for dangerous or developer knobs rather than displaying them prominently. Evidence: `Settings.lua:28-33`; docs: modules/necro.config.Settings/.
- **Remote override flow is host-authoritative.** Source `RemoteSettings.hasPermissions` requires `playerList.isHost()`, the replay not ready, and no `netplay.RoomAttribute.READ_ONLY_SETTINGS`. `upload()` serializes the `REMOTE_PENDING` layer and calls `resources.uploadIfChanged(Resource.GAME_SETTINGS, 'settings', data)`; resource/client-ready events load incoming data into `REMOTE_OVERRIDE`; `reset()` clears it. On `clientDisconnect` pending remote values are cleared when `autoResetOnDisconnect` is set (id `misc.other.resetCustomRulesOnDisconnect`). Evidence: `scripts/necro/config/RemoteSettings.lua:1-101`. Do not use this as a license to write clients' layers directly; choose the documented scope.
- **Real documented example.** `eval.enableDebugConsole` is an overridable enum setting: `settings.overridable.enum{id="debugConsole.enabled", name="Enable debug console", enum=eval.EnableMode, default=OFF, visibility=ADVANCED}`, read by `eval.isEnabled()`. Evidence: `scripts/necro/debug/DebugEval.lua:16-32, 33-40, 66-70`. Audio channel settings in `scripts/necro/audio/AudioChannel.lua:20-24` show the module-level global binding pattern.

## How to do it

1. Decide ownership first. Anything that can change simulation must be `shared` or server-controlled `overridable`; keep `user` settings local and presentational (or they will cause desyncs).
2. Declare at module top level: `local settings = require "necro.config.Settings"`, then a module-level global such as `showTrail = settings.user.bool{ id = "myMod.showTrail", name = "Show trail", default = true }`. Do not bind it to a local. Alternative: `local key = settings.user.bool{autoRegister=true, id="myMod.showTrail", name="Show trail", default=true}`, then read with `settingsStorage.get(key)` (the local is the key string, not a boolean). Pick one style. Evidence: field-confirmed global style in Aftertone; the key-string return is shown by `DynamicGlobal.define` returning `parameters.name` and built-in `RunSettings.lua:6-13`.
3. Check units and types: enum requires a real Enum object, percent is 0..1, time is microseconds, color is a number and class is an int-like enum. Choose `visibility` (`ADVANCED`/`HIDDEN`) deliberately.
4. Read the effective value through the bound global, or `settingsStorage.get(key)`. When changing in code use the documented storage helper and layer; beware that `get(key, layer)` is the raw layer (nil possible), not the effective value.
5. Validate shared values on the host and make clients derive the same state from synchronized settings. Test a reload and (for shared/overridable) a host change on a second client.
6. After enabling, verify the UI from the **Options root** by Ctrl+F for the mod display name, then open its group: check both settings exist and the default is checked. A missing result from inside an options submenu is not evidence; see [preflight.md](../../preflight.md) `3.

## Minimal example

```lua
local settings = require "necro.config.Settings"

-- Module-level global: no "local" here. This is the field-confirmed shape.
showTrail = settings.user.bool{
    id = "myMod.showTrail",
    name = "Show trail",
    default = true,
}

-- Alternative: auto-register immediately, then read the returned key.
-- local settingsStorage = require "necro.config.SettingsStorage"
-- local showTrailKey = settings.user.bool{ autoRegister = true, id = "myMod.showTrail", name = "Show trail", default = true }
-- local showTrailNow = settingsStorage.get(showTrailKey)   -- key string, not a boolean
```

Factory shape from `Settings.lua:130-389`. The global assignment is the binding mechanism (`SettingsStorage.lua:110-112, 591-600`); after an Aftertone build made a `local` without autoRegister, both settings silently failed to register. Use the global style or the autoRegister key string, not a local placeholder. A user setting must stay cosmetic or it can desync.
Factory shape from `Settings.lua:130-389`. The assignment is to a global, not a local (`SettingsStorage.lua:110-112, 591-600`). Not run; a user setting must stay purely cosmetic or it will desync.

## Pitfalls and review checks

- Using `settings.user` for anything in the simulation can produce different client states. Use `shared`, or host-controlled `overridable`.
- `local x = settings.user.bool{...}` without autoRegister never registers the setting — the placeholder-to-global binding is the mechanism. Keep declarations at file scope. `local x = settings.user.bool{autoRegister=true,...}` registers, but x is a key string and truthy; read `settingsStorage.get(x)`. Preflight catches both forms (`../scripts/preflight_mod.py`).
- `get(key, layer)` is raw layer data and can be nil; `get(key)` is the effective value. Writing a layer is not the same as changing all layers/selections.
- `id`/`treeKey` mistakes create orphan settings; use a stable, explicit id and verify it against generated settings docs. Changing ids breaks saved values.
- `percent` uses the 0..1 range, not 0..100; `time` serializes microseconds. Passing 30 instead of 30000000 is a common unit bug.
- Enum setting declaration needs `enum=` and will error without a real Enum (`Settings.lua:130-379`); see [Enumerations](enumerations.md).
- Do not mutate `REMOTE_OVERRIDE` from clients or call host-only `RemoteSettings.upload` without checking permissions; the source is authority here, not UI screenshots.

## Open questions

- The full set of factory methods and every formatting option was not enumerated exhaustively here; the generated Settings module page and source `makeCategory` are the lookup.
- Aftertone field-confirmed two `user.bool` settings rendering checked by default, visible in the mod display-name group, and searchable from the Options root in this snapshot. Other factory types (enum, time, table, action), per-user association variations, and every `treeKey` layout have not been UI-tested. Use the `Options root` path in `preflight.md` `3.
- The `autoRegister=true` plus reload interaction was read statically here; the field-confirmed Aftertone fix used module-level globals without autoRegister. Re-test after a full restart if you choose the autoRegister style.

## Official-mod examples (v0.14.0 — static source review only)

- **Entity-schema setting change reloads prototypes (HyperRando).** `settings.entitySchema.number/enum/bool` are shared + Tag.ENTITY_SCHEMA; a change triggers `entitySchemaReload.reload` → `contentLoader.load()` → `contentLoad`, whose `reset` order clears caches. It seeds via `event.runSettingsInit`: `ev.settings[mod.HyperRando.seed] = ev.seed or 0`. Its `randomizeItems` bool is an independent default-false switch; the randomity default is QUITE. [HyperRando study](../../official-mod-studies/hyperrando.md)
- **Client-level presentation overrides (RC).** `settingsStorage.set('video.hud.enabled', false, settings.Layer.SCRIPT_OVERRIDE)` and `video.discoFloor` suppress default UI in RC's presentation mode. Restore-on-mode-exit was not tested. [RC study](../../official-mod-studies/rc.md)
- **Client-local volume (Drift).** `carVolume` is a `Settings.user.percent` default .5; the physics factors come from tile/entity schema fields, not global settings. [Drift study](../../official-mod-studies/drift.md)

## Sources read

- Manual: modules/necro.config.Settings/, SettingsStorage/, RemoteSettings/, SettingsPresets/, necro.menu.settings.SettingsMenu/menu docs.
- Lua: scripts/necro/config/Settings.lua:16-89, 130-389; scripts/necro/config/SettingsStorage.lua:45,63-73,78-112,191-257,334-356,579-600,762-810,868-916,967-977; scripts/system/utils/DynamicGlobal.lua:52-76,94-119; scripts/necro/config/ModSettings.lua:9-27; scripts/necro/menu/settings/SettingsMenu.lua:513-590; scripts/necro/config/RemoteSettings.lua:1-101; scripts/necro/debug/DebugEval.lua:16-70; scripts/necro/audio/AudioChannel.lua:20-24; scripts/necro/config/RunSettings.lua:6-13.
- Field: independent Aftertone acceptance report, 2026-12-18; see [preflight.md](../../preflight.md) and the corrected `SettingsStorage.lua:591-600` / `DynamicGlobal.lua:94-119` paths.
- Cross-check: [Enumerations](enumerations.md), [Synchronization](synchronization.md), [Debugging](debugging.md).

Related: [Enumerations](enumerations.md) · [Synchronization](synchronization.md) · [Debugging](debugging.md) · [Topic index](../../topic-index.md)
