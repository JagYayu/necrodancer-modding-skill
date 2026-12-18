# Drift — Marukyu's pseudo-real-time car (Drift v1.1.0)

**Evidence:** static source review on 2026-12-18, Synchrony v4.2.1-b5713 snapshot. No game run, no internet. Original read-only copy: `official-mods/drift_io_5935529-110-6j9h/` (removed after study). Both Lua files were read in full: `Drift.lua` (1,292 lines), `FixAttachmentRenderer.lua` (126). `dump:` means decompiled game Lua. The carrying architecture is source-reviewed; **none of the multiplayer/replay behaviour was executed**.

## The idea

Drift gives a player a car with a continuously integrated velocity/steering model that looks real-time, while the authoritative game stays turn-based. The trick is a strict split:

1. a **local per-tick predictor** mutates private car state and emits at most a few turn actions;
2. the three custom system actions own every shared move, damage and facing change;
3. an **unreliable visual state broadcast** carries high-rate car x/y/vx/vy to other clients — it is rendering, not gameplay authority.

`Drift_Car` is a normal player-template custom entity (`Drift.lua:298-305`), so the standard player pipeline still supplies its normal fields. There is no new character-selection UI or custom character registration in the mod.

## 1 · Setup and data-driven pieces

- `carBody` (`Drift.lua:169-269`) gives a 115×84 sprite at scale .5, z order 20, health 10/10, cursed weapon/shovel slots, item bans, SLIDE tween, `castOnDeath` explosion, and `actionFilter.ignoreActions` for all eight ordinary directions (`:187-198`). That `ignoreActions` is the active movement bypass (`Drift_actionFilter` is dead; its handler is commented at `:1089-1100`). `carHead` is always hidden and carries the attachment-copy animation (`:292-296`). Initial inventory is `Drift_Tires` plus `Torch2` (`:199-201`).
- `Components.register` (`:134-166`) defines six components. `Drift_car` holds `frame:int` and tuning floats: `acceleration=.075`, `reverse=.025`, `steer=.05`, `frictionNeutral=.95`, `frictionForward=.99`, `frictionBackward=.90`, `frictionSteer=.99`, `stuckTime=2` (`:135-145`). Others: sprite scale, attachment copy, a dead action-filter component, particle freeze, equipped-item acceleration multiplier (default .2, `:163-165`).
- `carVolume` is `Settings.user.percent` default .5, step .1, slider max 1 (stored max 10) — client-local (`:95-103`). Also registered: persistent `Drift_Skid` render buffer/ring index (`:77-79`), sound group, and netplay message enum `Drift_Car` via `Netplay.MessageType.extend` (`:406`).
- Physics is data: `tileSchemaBuild` adds `Drift_physics={frictionOverride=1, accelerationFactor=.3}` to slippery tiles (`:1132-1141`); named-entity loads give `FeetBootsLeaping` 1.2 and `FeetBootsLunging` 1.8 acceleration multipliers (`:1143-1153`); `entitySchemaLoadEntity` (order mystery, seq −1) patches travel traps and supplies collision/tween fields (`:1115-1130`). The loop then consumes these generic fields (`:554-564`).

## 2 · The per-tick local integrator

- **Private state is plain Lua**: `cars[playerID] = {x,y,vx,vy,r,c,t,lm,lfrm,tp,stk,skd}` (`Drift.lua:105-127,130`), reset per level (`:448-459`). It is **not** a registered/snapshot component and is never serialized. `soundLoops` is another per-player Lua table (`:132,616-631`). Only `Drift_car.frame` (and engine facing) is ECS-visible.
- **One tick handler:** `event.tick.add('car', {order='input',sequence=-1}, ...)` (`:770`). It runs only while `GameClient.isLoggedIn()` and `GameState.isPlaying()`, loops only over `LocalCoop.getLocalPlayerIDs()` (`:771-776`), and skips if the entity lacks `Drift_car`/`position` or is intangible (`:774`). Tick order is `input` then `turn` (`dump:scripts/necro/cycles/Tick.lua:59-71`).
- **Frame accounting:** read `ev.deltaTicks` (whole 60 Hz ticks) and `Tick.getFloatDeltaTicks()` (`:777`). Engine: `deltaTicks=floor((remainderTime+deltaTime)*60)` and `getFloatDeltaTicks()=deltaTime*60` (`dump Tick.lua:121-127,159-161`). Call `tickCarPhysics` once per whole tick; while looping subtract one from a reduced-delta and call `checkCarCollision(...,1)`; after the loop call collision with the remaining fraction (`Drift.lua:780-788`). This is a variable-frame-rate-friendly fixed substep loop.
- **Physics update** (`:546-632`): reads tile `Drift_physics`, multiplies acceleration by equipped-item multipliers; calls `Controls.getHeldActions(LocalCoop.getControllerID(playerID))` only when input is not blocked (`:568-569`); applies Confusion; first LEFT/RIGHT steers, first UP/DOWN accelerates (`:570-595`), friction scales velocity (`:609-610`); `Freeze.isFrozen` sets friction 0 (`:605-607`); audio pitch/volume and skid opacity are local effects (`:612-631`).
- **Collision** (`:721-768`): integrate `car.x += vx*delta`; convert pixel to tile with `floor(x/24 + .5)` clamped to ±1 around the entity tile (`:722-726`). A blocking wall may reflect velocity and queue `Drift_O`; a SOLID target reduces velocity and queues `Drift_M` at most once per .05 s; no `entity.position` is written here. Persistently stuck beyond `stuckTime*60` ticks (120 by default) snaps the visual position back to the entity tile (`:755-763`).

## 3 · The only shared-simulation boundary: three actions

`CustomActions.registerSystemAction` returns `(actionID, fire)` where `fire(playerID,args)` is `GameInput.add`. The callback runs later at the `turn` custom-actions order, once per matching entry in `ev.actionMap[id]` (`dump scripts/necro/game/data/CustomActions.lua:43-87`). Payloads are small numeric arrays and therefore travel in the normal action/replay buffer. Drift calls no RNG (`Drift.lua:3-69`).

- **`Drift_M`** (`:640-688`; `abilityFlags=BEGIN_BOSS_LEVEL`): args `{targetX,targetY,cronchSpeed}`. In the callback, hit attackable characters on the target tile (`Attack.getAttackableEntitiesOnTile` + `Attack.mask(CHARACTER, DEFAULT)`), try to knock solid blockers aside with a guarded `Move.relative(...,KNOCKBACK)` (helper `:634-638`), damage blockers that fail to move, call `Character.performAction` then `Character.handleActionResult`, and if still not there call `Move.absolute(..., Move.Type.UNCHECKED)` (`:649-684`). This is the authoritative tile step.
- **`Drift_O`** (`:691-705`; queued at `:742`): `Damage.inflict` self for `args[1]` with `killerName='Reckless Driving'` and mirrored facing. The only self-damage path.
- **`Drift_F`** (`:707-719`; queued at `:891`): sets `entity.Drift_car.frame=args[1]` and logical `Facing.setDirection(entity, Action.counterRotation(dir))`, where `dir=floor(frame/frameCount*8+.5)%8+1`. It is how visual heading periodically becomes legal turn state.

**Turn integration is plumbing, not magic:** `allowedSpecialActions` includes BOMB, THROW, ITEM_1/2, SPELL_1/2 (`:1029-1036`); `objectCheckAbility` strips BEATMAP/ACTIVATE_OBJECT/OVERRIDABLE bits for those car actions (`:1038-1043`); `updateActivation` marks `ev.isPlayerTurn=true` and `ev.Drift_carTurn[playerID]` when a Drift_M appears (`:1045-1056`); the `carTraps` handler (order traps, seq −1) calls `Trap.processPendingTrap` for active cars then sets `trappable.immuneTurnID=-3` so the normal pass does not double-trigger (`:1058-1087`). HUD beat bars are skipped for car players and `objectUpdateRhythm.autoPlay=true` (`:1155-1177`). `clientAddInput` at order beatmap seq 1 rewrites `ev.time=ev.beatmap.getCalibratedMusicTime()` **only** for these Drift actions/specials on a car (`:1179-1185`) — a surgical opt-out of beat timing, not global input disabling.

## 4 · Visual heading, animation and transport

- `event.animateObjects` (order custom, `:875-898`) computes a frame from `car.r` during normal play, sets the sprite frames, and if local + frame changed + .15 s elapsed queues `Drift_F`. During replay it instead reads `entity.Drift_car.frame` (`:881-885`).
- `event.render` `moveAnimationsCar` (`:900-910`) sets `spriteExtrapolatable.animID = VertexAnimation.linear(car.vx*60, car.vy*60, 1)` and copies the animID to the shadow. `event.renderEffects` places sprite/shadow/visualExtent from pixel car state but returns early during replay (`:961-991`). Skid marks use a persistent vertex buffer (`:307-350,810-860`); freeze particles, follower item placement and camera override are other client-only layers (`:1223-1256,946-958,469-493`).
- **Unreliable broadcast only.** Every live tick, a local car sends `{x,y,vx,vy,r, Timer.getGlobalTime(), CurrentLevel.getUniqueID(), skd}` with `GameClient.sendUnreliable` (a co-op sub-player also puts its playerID at index 0; `:790-795`). `event.serverMessage` accepts its room and table message, re-stamps/rejects coop IDs, and rebroadcasts via `ServerSocket.sendUnreliable(..., ServerRooms.playersInRoomExcept(roomID, ev.playerID))` (`:993-1004`). A `clientMessage` accepts only a table, numeric ID, matching level unique ID and a newer per-sender clock (`car.c < clockTime`), copies x/y/vx/vy/r via tonumber, records receive time `car.t` and skd (`:1007-1025`). **No ack, resend, server physics or range validation.** `car.t` is written but never read. The only smoothing is the linear velocity extrapolation. It is not authoritative state.

## 5 · Replay and rollback — weak points to notice

- `isReplaying()` = `InstantReplay.isActive() or ReplayPlayer.isActive()` (`Drift.lua:402-404`). Branches: replay reads saved `Drift_car.frame` (`:881-885`), skips `renderEffects` car placement (`:962-964`), excludes InstantReplay from car camera (`:474`).
- It replaces `clientAddAction` / `clientRejectAction` `deferRollbackTurn` handlers with a no-op for `Drift_car` characters (`:1264-1274`). This only bypasses the built-in **off-screen rollback deferral delay** (`dump scripts/necro/client/RollbackDeferral.lua:34-53`), making a car roll back immediately. **It is not rollback and does not resynchronise cars.**
- `cars` is not snapshotted, not persisted and not saved. Only ECS `Drift_car.frame`/`facingDirection` and the recorded actions carry replay-facing state. After a rollback there is no handler to resync `car.x/y/vx/vy/r` (only non-continuous `objectMove` calls `handleCarTeleport`, `:863-873`). Correct replay correctness is inferred from saved frame/Drift_F + branches, not game-tested.
- **Do not call the integrator deterministic or rollback-aware.** It reads frame history (`deltaTicks`) and wall-clock `Timer.getGlobalTime()` for the .05 s move throttle and .15 s spin throttle (`:744-749,886-891`). Only floored/integer consequences enter actions. `handleCarTeleport` (order focus seq -1, filtered Drift_car+controllable) snaps to the tile on non-continuous moves, guarded per turn ID (`:863-873`).

## 6 · Static cautions / unresolved questions

- **Possible initial tile-vs-pixel mismatch:** `getCar` seeds `x/y` from `entity.position.x/y` (`Drift.lua:360-361`), while the rest divides by 24 and multiplies by 24 on teleport (`:725-726,869-870`). `placeCars` runs after engine player placement (`:461-467`; `dump Player.lua:447-453`). No test confirmed whether a later path fixes this; verify in-game before assuming a start state.
- The tick lacks an `isReplaying` guard (`:770-771`); whether normal ReplayPlayer playback satisfies its logged-in/isPlaying conditions is untested. No rollback resync for the local model; network under loss/latency and all gameplay rules are unverified.
- `FixAttachmentRenderer.lua` is a **full copy** of Synchrony's `renderDirectionalItemAttachments` (`dump mods/Sync/item/SlotShield.lua:681-767`, add at `:746`) with one meaningful addition: `anim = holder.spriteExtrapolatable.animID` (line 100). It overrides the already-namespaced handler `Sync_renderDirectionalItemAttachments` (`:105-126`). Handler-name prefixing differs for event.add and event.override (`dump scripts/necro/event/Event.lua:61-79`). This is fragile across upstream updates, not a stable extension point.
- Do not claim `Drift_actionFilter`, `phys_*` functions, `sleep`, `worldPos`, the commented player-name block, etc. are active; do not cite Drift as disabling rollback, being seeded, multi-player-tested or replay-verified.

## Reusable patterns

1. **Real-time toy = local predictor + turn commands.** Mutate only private scratch state in `event.tick`; turn action callbacks own all shared effects (`Drift.lua:640-719,770-788`).
2. **Use `CustomActions.registerSystemAction` as a queue.** `(id, fire)` → later `turn` callback; small primitive arrays travel in the normal action/replay buffer.
3. **Use engine ticks properly:** `ev.deltaTicks` whole steps + `getFloatDeltaTicks()` remainder (`:777-788`).
4. **Bypass beat timing surgically:** whitelist actions, rewrite `ev.time` in `clientAddInput` for only car actions, set autoPlay/activate bit changes and HUD flags (`:1029-1043,1045-1056,1155-1185`).
5. **Reconcile to grid via `objectMove`** after teleports, de-duped by turn ID (`:863-873`).
6. **Treat high-rate packets as cosmetic:** include level unique ID + per-sender ordering, send unreliable, rebroadcast room-scoped. Do not copy this if gameplay state depends on it (`:790-795,993-1025`).
7. **Plan replay from the start:** store only ECS-visible replay facts, branch on `isReplaying`, no-op rollback-deferral only, and verify what is missing in a rollback.

## Read next

[Official-mod studies index](index.md) · [Actions](../topics/technical-concepts/actions.md) · [Timing](../topics/technical-concepts/timing.md) · [Networking](../topics/technical-concepts/networking.md) · [Replays](../topics/technical-concepts/replays.md) · [Animations](../topics/technical-concepts/animations.md) · [Synchronization](../topics/technical-concepts/synchronization.md)

**Full research record (workspace only, not shipped):** `research/official-mod-studies/drift.md` — 81 lines, detailed per-function anchors and open questions.