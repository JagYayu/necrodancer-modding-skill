# HyperRando — Marukyu's schema-hook randomizer (HyperRando v1.3.2)

**Evidence:** static source review on 2026-12-18, Synchrony v4.2.1-b5713 snapshot. No game run, no internet. Original read-only copy: `official-mods/hyperrando_io_2217612-132-8ghb/` (removed after study). Mod-root-relative paths below; `dump:` means the decompiled game Lua. All 8 Lua files (2,242 lines) were read. Treat this as architecture evidence, not a tested safety guarantee.

## What it is

- A multi-file randomizer that **does not register an ExtraMode**. It mutates existing entity prototypes at the `entitySchemaLoadEnemy` / `entitySchemaLoadItem` stages and gates itself with `hyperRandomity ~= Randomity.NOT` (`HyperRando.lua:258-260`). It declares no dependencies and has no randomizer-modifier dependency.
- It is instructive for: a self-gated `settings.entitySchema` option layer, name-seeded private RNG, recursive prototype merging with rollback-style save/restore, and large random systems that add explicit repair and watchdog code.

## Module map (all `.lua` auto-load)

| File | Role | Gate / note |
|---|---|---|
| `HyperRando.lua` (1094) | settings, components, schema/runtime hooks, RNG helpers, free-item extras | always loaded; returns module table |
| `HyperBoss.lua` (309) | boss liveness, fight-end gating, anti-softlock, intro sounds | mostly gated; intro accumulation and Golden Lute / conductor fixes are unconditional (`:232-246,269-309`) |
| `HyperItems.lua` (406) | item prototype randomization | `isActive() and randomizeItems` (`:299,327`) |
| `HyperSpell.lua` (58) | 25 placeholder spells → real spell at cast time | uses core module |
| `HyperFixes.lua` (162) | unconditional engine-behaviour patches: animation, rendering, sound, limits, spawn lockout | no `isActive` checks |
| `HyperSafety.lua` (62) | unconditional spawn caps, currency-drop sanitizers, parry limit | no `isActive` checks |
| `HyperSounds.lua` (88) | enemy name + suffix → valid sound-group name | pure helper |
| `HyperZones.lua` (63) | enemy name → zone 1–5, default 2 | pure helper |

Why all files run: `ModScriptProvider.lua:75-93,130-147` auto-loads every `.lua` recursively; `ScriptLoader.loadAll` loads each (`scripts/core/ScriptLoader.lua:111-113,472-489`). So a module file's top-level registrations happen even if no `require` mentions it. `require "HyperRando.HyperRando"` just returns the shared table (`HyperRando.lua:1,1094`). Optional Ping support uses `pcall(require, 'Ping.Ping')` and only registers markers when present (`HyperBoss.lua:3,69-106`).

## Activating it: settings, not a mode

- `Randomity` is a six-tier enum: `NOT=0, QUITE=1, VERY=2, EXTREME=3, HYPER=4, GRADUAL=5` (`HyperRando.lua:58-89`; display names `:91-98`). Tiers carry per-level tuning data: e.g. QUITE `randomAI=10, randomAIDir=2, randomAIPattern=10, randomSpell={5,2,1}, enemyMerge={25,5,1}, randomCoins=1000, itemEnemyMerge=10000` (`:60-66`).
- `hyperRandomity = settings.entitySchema.enum{ id="randomity", enum=Randomity, default=QUITE, order=45, cheat=false }` and `hyperRandoSeed = settings.entitySchema.number{ id="seed", default=0, minimum=0, order=250, editAsString=true }` (`:143-172`). Keys are `mod.HyperRando.seed` and `mod.HyperRando.randomity` (`:209-210`). **Default is QUITE, so enemy randomization is on by default.**
- **Item randomization is a second switch, off by default:** `randomizeItems = settings.entitySchema.bool{ id="items", name="Randomize items", default=false }` (`HyperItems.lua:128-149`). Hidden booleans `hyperRandoFreePotion` / `hyperRandoFreeItem` also default false (`HyperRando.lua:174-188`).
- `settings.entitySchema` is shared scope with Tag.ENTITY_SCHEMA (`Settings.lua:381-384`). Changing such a setting triggers `entitySchemaReload.reload` → `contentLoader.load()` → `contentLoad` (`EntitySchemaReload.lua:32-40`; `ContentLoader.lua:5-20`). The `contentLoad` reset order runs before entitySchema and is used to clear caches (`HyperRando.lua:340-344`; `HyperSpell.lua:56-58`). This is the mechanism that makes a new seed re-randomise prototypes (static reading; actual timing untested).
- The run seed is written at `event.runSettingsInit` order `randomizer`: `ev.settings[mod.HyperRando.seed] = ev.seed or 0` (`HyperRando.lua:262-266`). That mirrors the stock Randomizer's `RunSettings` key (`modifier/Randomizer.lua:22-33`; `RunSettings.lua:31-50`; `RemoteSettings.lua:21-39`). *Inferred:* replicas see the seed through the stock settings sync. The mod has **no net or replay code**; replay compatibility was not tested.

## Hook order and the randomization pipeline

- **Enemy pre hook** (`HyperRando.lua:346-352`, order `randomizer`, seq 1): returns if inactive / recursive / deterministic-listed after `chance(9,10)`, else sets `ev.hyperRandoRandomized = true`. Deterministic list: `crate, bell, conductor_battery, conductor_prop, frankensteinway_prop` (`:190-204`).
- **Enemy post hook** (`:819-948`, order `postProcess`, seq −1000): returns unless the pre marker set, non-recursive, `ev.entities` non-empty; then `resetChannel(ev.entity.name)` (`:824`) and all randomization happens here. This is deliberately before the default sequence-0 postProcess handlers. Full order keys: `randomizer, common, graphics, bestiary, animation, stats, tweens, visualExtents, ai, sounds, overrides, namedOverrides, enemyPools, mystery, upgrades, postProcess` (`EntityGenerator.lua:9-26`).
- **Item hooks** (`HyperItems.lua:298-304,326-388`): pre at order `common` seq 1, post at order `itemBans` seq 1000. Item order list ends `weaponPostProcess, itemBans, uncertainty, mystery` (`EntityGenerator.lua:27-43`).
- Main enemies pass: roll AI type / pattern / directions (`:859-872`), merge traits (`:877-893`), damage tweaks (`:895-903`), spells (`:930-932`; `:410-456`), voices (`:934-936`); per-variant finalization runs `fixAnimations` → `fixEverything` (`addMissingComponents` + `fairAndBalanced` + `fixErrors`) → `fixLowHealthConvert` → next-variant `transformable` (`:938-947`).
- **Type lists are hand-coded**, not pools: `enemyTypes`, `minibossTypes`, `shopkeeperTypes`, `bossTypes`, `specialTypes` (`:294-323`); subtype lookup via `gameXML.getEnemyData`; AI enums via `utils.sortedPairs(ai.Type)` except two; spells are the only ECS enumeration, `ecs.getEntityTypesWithComponents{'spellcast'}` (`HyperSpell.lua:39`, own placeholders excluded `:42`). It never edits pools or registers pool entries. Duplicate entries in the static lists act as accidental weights (`:295-297`).

## Private name-seeded RNG channel

- `resetChannel(index)` (`HyperRando.lua:220-252`): string index hashes as `sum(i * 13 * string.byte(index,i))`; state is `{random={state1=index, state2=seed, state3=seed}}`, then 10 throws of `rng.int(1, channel)` scramble it. This exact table shape is accepted by engine `rng.int` (`scripts/necro/game/system/RNG.lua:56-75`, cf. `makeChannel` `:115-129`).
- `roll(n)=1+rng.int(n,ch)`, `chance(a,b)=rng.int(b,ch)<a` (`:268-274`); `randomChances(chances, fn, arg)` treats **each array entry as an independent percentage roll** (`:706-715`), not exclusive weights. `randomCoins` and `itemEnemyMerge` are 1-in-N (`HyperItems.lua:342,368`).
- The channel is a **plain local table**, not a snapshot variable or network state; `contentLoad` resets it to nil so every helper lazily re-seeds (`:206,238-244,269,340-344`). `rng3Get` spell selection is a pure hash: `rng3Get(seed+i, hyperRando.getSeed(), index*100+10, #types)` (`HyperSpell.lua:35-50`).
- **Determinism caveats (important):** the pre-hook `chance(9,10)` gate runs at order `randomizer` **before** the name-based reset at post; whether a deterministic-list enemy gets randomized depends on shared channel history. This name-seeded guarantee covers the post sequence only, assumes the same call sequence/order on all peers, and has no snapshot restore. The mod does not claim general determinism.

## Merging prototypes without corrupting the schema

- **Enemy hybridizer** (`HyperRando.lua:580-671`): recursion guard if shared `recursion` set → error string `"Recursion detected with ...!"`; sets `recursion=true` and `ev.hyperRandoRecurse=true`. Copies `utils.fastCopy(ev.entities)`, sets false-valued fields to nil on copies, adds missing components (`:596-604`). Saves `origEv={entity,entities,data}` (`:610-614`). Fires **only the named-enemy subselector** on a synthetic `ev`: `event.entitySchemaLoadNamedEnemy.fire(utils.mergeTables(ev, {entity=entities[1], entities=entities, data=...}), enemyType)` (`:616-624`), not the full `entitySchemaLoadEnemy` common pipeline. Restores the saved fields (`:626`); for any copied entity name not already seen, appends another fast copy to `ev.entities` (new variants), then recursive-merges while preserving the variant's original `name` (`:628-644`). Recombines friendly names (`:646-667`); clears the guards (`:669-670`). This saves/restores the *arguments table*, not `snapshot.restore`.
- **`mergeWithItem`** (`HyperItems.lua:226-276`): pcall-wrapped `event.entitySchemaLoadItem.fire(...)`, then clears original `itemConsumeOnPickup`, `itemDamageOnPickup`, `itemLimitTileVisionRadius`, restores ev, recursive-merges copies preserving name and concatenates short name/hint word lists. **Footgun:** on pcall failure it logs `Failed to merge %s into %s: %s`, resets only `ev.hyperRandoRecurse`, and returns **without restoring `ev`** (`:250-254`); the un-exercised path is inferred from in-place `mergeTables`. Enemy merge has no pcall.
- **Repair after mutation** (`HyperRando.lua:461-563`): `fairAndBalanced` ORs `attack.Flag.DEFAULT` into attack flags, removes conversions, caps `audioLoop.volume`, filters clone/tangibility/explosion spells, adds a no-retaliation marker, etc.; `fixErrors` repairs LUTE_HEAD / CONDUCTOR_PHASE2 AI; `components.registerDependency` adds companion components (`:1000-1004`). `addMissingComponents` fills defaults (`:379-394`). These are project repair rules, not universal recipes. Use flag helpers (`attack.Flag.check/mask`) instead of magic numbers.
- **Spell indirection**: register 25 `commonSpell.registerSpell('HyperSpell'..i, {HyperRando_spellcastRandom={index=i}, spellcastUseFacingDirection={}})` (`HyperSpell.lua:27-32`); on `event.spellcast` order `spawnEntity`, `pcall(spell.cast, ev.caster, getRandomSpell(...))` (`:52-54`; `Spell.lua:60-70,124`). This is an alternative to hand-writing many spell variants.

## Safety/correction code — what it is, and is not

1. **Re-entry guards:** `recursion` + `ev.hyperRandoRecurse`; pre marker `ev.hyperRandoRandomized`; spawn-recursion lockout in `HyperFixes.lua:148-162`.
2. **Save/restore around recursive fires and copies:** `origEv` restore; name preservation; `pcall` islands (with the item failure caveat above).
3. **Watchdogs and budgets (all static):** spawn cap 100 per entity name per level (`HyperSafety.lua:9-18`); third parry skipped (`:52-61`); per-turn caps 500 spell casts / 5000 damage events (`HyperFixes.lua:103-131`); boss anti-softlock: >50 global-activation turns disables shields, >100 kills bosses (`HyperBoss.lua:108-151`); no-retaliation flag resets each turn (`HyperRando.lua:994-998`).
4. **`override` as suppression:** an override that simply returns without calling `func(ev)` suppresses the stock handler; otherwise inactivity must explicitly call `func(ev)`. Not all handlers do (`HyperRando.lua:972-978,1013-1030`).
5. **Do not assume Randomity=NOT turns everything off.** `HyperFixes.lua` and `HyperSafety.lua` never require the core or check `isActive`; their caps apply globally. Core also has unconditional hooks: screenFlashGlobal `:1013-1015`, attackOnPartialMove `:1017-1021`, parryCooldownFix `:972-978`, animateObjects frame wrap `:965-970`, fixBlademasterAnims `:1023-1030`, potion helper hooks `:1079-1092`.
6. **Not a proof of safety.** No game run, no multiplayer/replay verification, no cleanup of plain Lua state after snapshots. Treat these as examples of defensive design you must still test.

## Do-not-claim checklist

- It is not an `ExtraMode` and does not require the stock Randomizer modifier; it also does not disable it. With both on they share schema hooks — outcome untested.
- Randomity=Nothing is not a full off switch; item randomization is off by default; GRADUAL falls back to VERY for items (`HyperItems.lua:333-339`).
- Its arrays are **not weights**; name-seeded RNG holds only for the post-hook sequence; channel is not snapshotted. No net/replay code exists; multiplayer/replay parity is inferred from stock settings, not observed.
- It does not use pools; static lists are hand-coded. Do not call dead blocks active (`if false` animation copy `HyperRando.lua:751-768`; `cryOnReveal` unused).
- Do not say all merges are pcall-safe or that item merge errors roll back correctly (see above).

## Read next

[Official-mod studies index](index.md) · [Events](../topics/technical-concepts/events.md) · [Settings](../topics/technical-concepts/settings.md) · [Synchronization](../topics/technical-concepts/synchronization.md) · [Enemies](../topics/game-content/enemies.md) · [Items](../topics/game-content/items.md) · [Components](../topics/technical-concepts/components.md) · [Bosses](../topics/game-content/bosses.md) · [Spells](../topics/game-content/spells.md)

**Full research record (workspace only, not shipped):** `research/official-mod-studies/hyperrando.md` — 212 lines, with a complete API/enumeration inventory and per-topic destination table.