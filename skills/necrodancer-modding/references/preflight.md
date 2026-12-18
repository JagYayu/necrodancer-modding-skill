# Preflight and field lessons — settings, namespaced components, persistence

**Status:** after-action record from the independent **Aftertone** acceptance, reported fixed and working on 2026-12-18. It records eight traps that survived the v0.10 documentation and the fixes the player/session actually made. It is not a new source-of-truth API page: confirm names with `docs.py` + `source.py` as usual. Sources at the bottom.

Use this page **before calling a mod finished**, and use its evidence ladder before reporting.

## 1. Run the local preflight first

```text
python scripts/preflight_mod.py deliverable/MyMod
python scripts/preflight_mod.py deliverable/MyMod --strict   # warnings also fail
```

The checker is a small stdlib text scanner; it never runs Lua. It reviews:

- `mod.json` parses and folder name = namespace;
- `settings.<scope>.<factory>` calls assigned to a local without `autoRegister=true`, or discarded without it (both fail to register);
- `components.register` keys, their final namespaced names, and suspicious bare-name references;
- string resource paths `mods/<namespace>/...` resolution against the mod directory.

It cannot prove that a setting appears in the menu, that the game loads the mod, or that gameplay numbers are right. It also cannot know whether an `autoRegister` local is being used as a key (`settingsStorage.get`) or wrongly as a boolean — read warnings. The result has three states: **ERROR** (fix and re-run), **WARN** (review), **PASS**. A green preflight is only the first rung of §9.

## 2. Setting registration — two valid styles, one silent failure

**What happened (field-confirmed):** the first Aftertone build used `local echoHudSetting = settings.user.bool{...}` without `autoRegister = true`. Both settings never appeared. No registration occurred, but nothing threw until a later logic mistake was noticed.

**Why:** without `autoRegister`, the factory returns a DynamicGlobal placeholder. It is registered/bound only when that placeholder is assigned to a **module-level global**, because the script loader's global-assignment callback picks it up (`DynamicGlobal.lua:52-76`; `SettingsStorage.lua:591-600`). A `local` or table field keeps the placeholder forever — and a non-empty placeholder/key is always truthy, so `if echoHudSetting then` is not a setting read.

**Recommended, field-confirmed pattern in Aftertone:**

```lua
local settings = require "necro.config.Settings"

-- At file scope: do NOT write 'local' in front of these names.
echoHudSetting = settings.user.bool({
    id = "aftertone.echoHud",
    name = "Aftertone: Echo HUD",
    desc = "Show the echo meter.",
    default = true,
    order = 20,
})
echoSoundsSetting = settings.user.bool({
    id = "aftertone.echoSounds",
    name = "Aftertone: Echo Sounds",
    desc = "Play quiet feedback sounds.",
    default = true,
    order = 21,
})

-- Later, in a handler or drawing function: read the current value, not `if echoHudSetting then`.
-- if echoHudSetting then ... end
```

The final working build reads both globals once right after declaration and logs their values (`default=true`); that makes the binding a load-time check. Reading them later in a callback is the actual use.

**Alternative — `autoRegister = true`:** this registers immediately through `settingsRegistry.define(parameters.id, ...)`; it does not return a live value. Its return value and any local holding it are the **setting key string** (built-ins do exactly this: `local overridesKey = settings.shared.table{autoRegister=true, id=...}` then `settingsStorage.get(overridesKey, ...)`, `RunSettings.lua:6-13`). So this is valid registration but not a boolean switch:

```lua
local settings = require "necro.config.Settings"
local settingsStorage = require "necro.config.SettingsStorage"
local echoHudKey = settings.user.bool({
    autoRegister = true,
    id = "aftertone.echoHud",
    name = "Aftertone: Echo HUD",
    default = true,
})
local echoHudEnabled = settingsStorage.get(echoHudKey) -- current value
-- Do NOT write: if echoHudKey then ...   (that is a non-empty string)
```

Pick one style. `autoRegister=true` plus a module-level assignment is redundant and was not the field-tested shape. `preflight_mod.py` flags a local without `autoRegister` and reminds you that an `autoRegister` local is a key string.

Evidence: `scripts/necro/config/SettingsStorage.lua:78-108, 110-112, 591-600`; `scripts/system/utils/DynamicGlobal.lua:52-76, 94-119`; field report 2026-12-18.

## 3. Where a mod setting appears — and why Ctrl+F can lie

Field-confirmed in Aftertone: the two default-ON booleans appeared under **Options → Mod Options (the section headed by the mod display name, “AFTER TONE / 余音”)** and defaulted checked. Searching from the ordinary game-options submenu with Ctrl+F found nothing; going back to the **Options root** and searching `Aftertone` showed both.

Source basis: `scripts/necro/config/ModSettings.lua:9-27` registers a virtual group with id `mod.<namespace>` and name `mod.displayName or mod.info.displayName`; field settings join its tree. `generateSettingsKey` (`SettingsStorage.lua:78-108`) makes the internal key `mod.<namespace>.<id>` (so the field id above is not the top-level search key). `SettingsMenu.lua:513-590` groups by key prefixes and matches the displayed name/label text.

**Verification path (use this fixed path, not trial-and-error):**

1. From the pause/Options menu, go to the **Options root**, press Ctrl+F and search the mod's display name or the setting's displayed name.
2. Confirm the two entries exist, show descriptions and are checked by default. Then open the mod's group and re-check without search.
3. A zero-hit search from a subpage is **not proof** that registration failed. First go to the root, then suspect code only if the setting data itself is missing.
4. Report UI confirmation separately from code tests; a screenshot proves this screen at this time, not the gameplay effect.

If the options really do not exist: re-run `preflight_mod.py`, look for the first load error in the log, and inspect whether the declaration is in an auto-loaded Lua file (see `scripting-contract.md`). Do not add hidden console hacks or touch config files to force it.

## 4. Custom components: register with the short name, then use the final namespaced name

**Field error string (keep the spelling when searching):**

```text
Aftertone/Aftertone.lua:152: Attempt to access invalid component aftertoneEchoRing on Aftertone_EchoRing. Did you mean itemCommon?
```

`components.register` runs every component name through `scriptMetaInfo.validateAndPrefix` exactly like entity names (`scripts/necro/game/data/Components.lua:242-279`; `ScriptMetaInfo.lua:69-89`). Registering `aftertoneEchoRing` in namespace `Aftertone` makes the real component **`Aftertone_aftertoneEchoRing`**. Field names (`echo`, `count`) are not prefixed. The final working Aftertone uses e.g. `local RING_COMPONENT = "Aftertone_echoRingState"`, then the same constant in the entity table, `filter = RING_COMPONENT`, and `ev.item[RING_COMPONENT]`. Mixing short and final names shows up only when a ring is equipped — at runtime, repeatedly.

**Complete working-shaped skeleton** (Aftertone pattern; adapt the event):

```lua
local components = require "necro.game.data.Components"
local customEntities = require "necro.game.data.CustomEntities"

-- If you write the namespace yourself, the name must start with MyMod_.
local ECHO_RING_STATE = "MyMod_echoRingState"
components.register({
    [ECHO_RING_STATE] = {
        components.field.int("echo", 0),
        components.field.int("lastMultiplier", 1),
    },
})

customEntities.extend({
    template = customEntities.template.item(),
    name = "EchoRing",                  -- final entity id: MyMod_EchoRing
    components = {
        friendlyName = { name = "Echo Ring" },
        itemSlot = { name = "ring" },
        [ECHO_RING_STATE] = {},
    },
})

event.inventoryEquipItem.add("myModResetEcho", { filter = ECHO_RING_STATE }, function(ev)
    local comp = ev.item[ECHO_RING_STATE] -- final component name, not the short one
    comp.echo = 0
end)
```

Check every name use: the entity definition key, `filter = ...`, bracket reads/writes, and any string passed to a query. For a bare registration name like `sparkleCounter`, the final name is `MyMod_sparkleCounter`; either compute it once and use that only, or write the exact full name in the constant as shown. Do not rename fields; only the component name is prefixed. Handler names are also auto-prefixed and generally should not be written with the prefix yourself (`scripting-contract.md`).

`preflight_mod.py` prints every detected `components.register` final name and warns where a bare name remains as a literal or `.field` access. Computed/dynamic names may need manual review.

## 5. “It loaded” is not “it is still enabled after restart”

Full-quit/relaunch trap seen in the field: the mod loaded and the settings looked registered during one run, then after a full exit it was gone with **no [error]**. That means it was not in the startup target list. Live reload (hot code reload) also does not test persistence.

The enabled target list exists in several persisted stores in this snapshot:

- `SynchronyOptions.lua` (`settingsStorage.defaultConfigFileName`, `SettingsStorage.lua:45`);
- the per-user `SynchronyUser_<SteamID>.lua` (`SettingsStorage.lua:63-73`);
- the legacy `userconfig.json` (`wos.game.mods.list`) when that file is present.

All three held Aftertone after the user's in-game fix. If a restore touches only one store, another stale list excludes the mod at startup. A game left open keeps its in-memory list and can write it back on exit, overwriting an external repair.

**Read-only diagnostic (run after a full exit + restart):**

```text
python scripts/enable_diagnostic.py Aftertone
python scripts/enable_diagnostic.py Aftertone --config-dir <NecroDancer config dir> --log <NecroDancer.log>
```

It compares the relevant stores (global options, the newest `SynchronyUser_<id>.lua`, legacy JSON), prints their timestamps and whether the mod/version is listed, lists other older profile files only as information, then shows the last `[ModLoader]` Mounting/Unmounting lines for the name and any later error lines mentioning it. It is read-only and does not edit anything. A missing entry means “persisted-list mismatch”, not “Lua crashed”.

**Rules:** use the in-game **Customize → Mods** switch (or the user's own fix); do not hand-edit these files as a shortcut. If recovering from backup: ensure the game is fully closed, restore the whole verified backup(s) from the same moment (not one file), parse JSON; re-read all active stores; then boot. Never use string concatenation/splicing to add a record — a single extra brace will corrupt the file. This is a separate acceptance level: a successful live reload does not prove it.

Source anchors: `scripts/necro/mod/Mods.lua:29-34`; `SettingsStorage.lua:762-810, 868-916, 967-977`; field report and our file read 2026-12-18. Exact key paths/localized names may drift across versions; this snapshot is v4.2.1-b5713.

## 6. Diagnostic ideas that do not belong in a mod

In the Aftertone debugging loop, these all wasted attempts:

- subscribing `event.error` / `event.cycle` → **`Event type 'cycle' is inaccessible`** (ordinary mods cannot subscribe to those internals). Read the supported event pages; use `log.info`/`log.warn` with a `Mod:` prefix and the normal log.
- relying on `rawget` in the mod sandbox — it is not a global provided there.
- `require "system.events.Events"` during load — circular-dependency risk.

Use supported `log` / `print` lines and the log tail. For live-game diagnostics use documented public helpers/fields; do not probe internal modules just because the dump has them. The actual fix needed no custom event subscriber: the log from `log.info` and re-reading the reported error was enough.

## 7. Screenshot / window fallback on Windows (tool-layer note)

The Aftertone session hit `window.getScreenshot()` → `WINDOW_CHANGED` repeatedly, and once the game window was partly off-screen after a resize. A workable fallback was:

1. get the window handle from the OS, use the UI Automation native `Transform.Move` / `Transform.Resize` patterns to bring the window fully on-screen and smaller;
2. capture the desktop with PowerShell `System.Drawing` `CopyFromScreen` (make the capture process DPI-aware first; a 200%-scaled 4K display reported 1920×1080 to a DPI-unaware process and cropped the image);
3. send window-directed arrow/Enter keys and read the cropped screenshot.

This is environment-specific, not an API contract or gameplay evidence. Prefer `window.getScreenshot()` normally; when it keeps failing, do not repeat it more than twice. Ask the user to bring the window forward if permitted, or use the fallback if the tool exposes it. Never claim a menu was seen without an actual image/log/observation. On high-DPI Windows also check that the crop uses physical pixels and that `read_image` downscaling did not hide text — crop before viewing.

## 8. Evidence ladder — report one rung at a time

| Rung | Claim you may make | What supports it |
|---|---|---|
| 1. Source-reviewed | “the code says/should ...” | docs page + Lua path:line (say **source-reviewed, not game-tested**) |
| 2. Preflight | “static checks passed” | `preflight_mod.py` output; never a gameplay claim |
| 3. Installed | “files at the live mods path match the workspace hashes” | install hash list / `install_mod.py` |
| 4. Loaded this boot | “the log says Mounting ... and the mod's registration line printed” | log line with time; errors searched |
| 5. UI-confirmed | “the two settings are visibly checked and the group is visible” | screenshot/user report for exactly that screen/time |
| 6. Gameplay-confirmed | “this specific effect happened in game” | user report/log/screenshot per property; not implied by any higher-level claim |

Persistence needs **two separate boots**: after enabling, fully exit and relaunch; confirm the mount again and `enable_diagnostic.py` (settings default-ON only means the code default; it does not prove a saved setting). “It works once” is not “it persists”. In the Aftertone round the user confirmed: persistence after restart, both settings visible/default-on/group searchable from the Options root, and no HUD component errors after the fix. The actual combat numbers, drop distribution, cooldown behaviour, sound levels and HUD layout were **not** all tested. Report exactly that boundary; the assistant should not upgrade “user says the mod is fixed” to “we measured every number”.

Honest report templates:

- `Static preflight: PASS (0 errors, N warnings). Not yet loaded in the game.`
- `The log shows NecroSkillDemo mounted and registered this boot; not yet verified in the settings UI.`
- `User confirmed the two settings in the Options root and persistence after a full restart. Damage and drop rates remain source-reviewed only.`

## Sources read (2026-12-18)

- Field report from the Aftertone acceptance session (user relay, 07:41) and the fixed Aftertone `Aftertone.lua` in `D:/dsh-workspaces/necrodancer-acceptance-02/Aftertone/` (workspace outcome, not bundled); error strings quoted above are from that report.
- Lua: `scripts/necro/config/SettingsStorage.lua:45,63-73,78-112,591-600,762-810,868-916,967-977`; `scripts/system/utils/DynamicGlobal.lua:52-76,94-119`; `scripts/necro/config/ModSettings.lua:9-27`; `scripts/necro/menu/settings/SettingsMenu.lua:513-590`; `scripts/necro/game/data/Components.lua:242-279`; `scripts/system/mod/ScriptMetaInfo.lua:69-89`; `scripts/necro/mod/Mods.lua:29-34`; `scripts/necro/config/RunSettings.lua:6-13`.
- Docs: modules/necro.config.Settings/ (autoRegister), overview/#filtering, overview/#components, overview/#live-reloading-and-variables.
- Files checked on this machine after the fix: `SynchronyOptions.lua`, `SynchronyUser_76561198215495324.lua`, `userconfig.json` (all list `Aftertone`, version 1.0.0); log line `[ModLoader] [info] Mounting unpacked mod Aftertone v1.0.0` at 07:36:20, no later unmount. That is field evidence for this run only.
