---
topic: animations
title: Animations
group: technical-concepts
coverage: covered
---

# Animations

**Coverage:** covered · **Group:** Technical concepts · **Snapshot:** v4.2.1-b5713

## What this covers

Presentation animation state: `necro.render.AnimationTimer` (per-entity/animation start times and factors), `necro.render.level.Animations` (sprite-frame selection and the `event.animateObjects` handlers), `necro.render.level.MoveAnimations` (move tweens), `system.gfx.VertexAnimation`, and the graphics animation components that drive them. This is visual state only — the simulation outcome is already decided by actions.

## Verified notes

### `AnimationTimer` — the shared animation clock

- State is three tables plus a scalable clock: `animationTurns[animationName][entityID] = turnID` and `animationTimes[turnID][animationName][entityID] = time`, with `globalAnimationTimer = timer.newScalable()` and `animationTimeScale = 1` (scripts/necro/render/AnimationTimer.lua:23-37). `animationTurns`, `animationTimes`, the timer, `timerSuspended` and `animationTimeScale` are `script.persist` (L35-37). Only `animationTurns` is in snapshot save/load (`event.snapshotSave`/`snapshotLoad`, L318-323); `animationTimes` is not.
- `animationTimer.play(entityID, animationName)` stores `animationTurns[animationName][entityID] = turn.getCurrentTurnID()` and returns that turn ID; if `currentAnimationTimes` is nil it returns 0 without recording (AnimationTimer.lua:118-135). `getTime(entityID, animationName)` looks up the start turn and returns `currentAnimationTime - recordedStartTime`; if the animation was never played for that entity it returns the whole `currentAnimationTime` (L147-178). `getReferencedAnimationTime(entityID, turnID, animationName)` is the manual-turn-id variant (docs say it is similar to `getTime` but avoids a lookup).
- `overrideTime(entityID, animationName, offset)` sets that entity's time in the current animation bucket to `currentAnimationTime + offset` (L137-145). `isPlayingInTurn(entityID, animationName, turnID)` tests whether that animation is recorded for the entity in the given turn (default current turn) (L180-184). `getFactor(entityID, animationName, duration)` = `getTime/duration`; `getFactorClamped` = `min(getTime/duration, 1)` (L186-198; docs signatures). `getScale()` = `animationTimeScale` (L186-188). `reset()` clears `animationTurns` and `animationTimes`; `resetAfter(thresholdTurnID)` removes entries whose turnID is *greater than* the threshold (L93-112).
- `generateFallbackID(animationName)` exists for animations not tied to an entity: "Animations that are not associated with an entity should use this to generate an id that can be passed to .play() and .getTime()" (docs: `modules/necro.render.AnimationTimer/#func-generateFallbackID`). It allocates from `nextID = snapshot.runVariable({})` and skips existing entity ids by adding 16 (L27,75-91).
- Deprecated aliases still exported but marked via `deprecation.mark`: `playAnimation(entityID)` → `play(entityID, "offBeat")`, `getAnimationTime`, `getAnimationFactor(Clamped)`, `playNamedAnimation = play`, `playReferencedAnimation`, `getReferencedAnimationFactor(Clamped)` (L200-239). Use `play`, `getTime`, `getFactor`, `getFactorClamped` in new code.
- Render/turn wiring (L240-326): `event.renderUI`'s `updateAnimationTimer` sets `currentAnimationTime = globalAnimationTimer.getTime()` (with freeze-frame handling), then cleans old `animationTimes` using `threshold = turn.getSimulationTargetTurnID() - turn.getTurnIDForTime(10)` (L30,43-65,240-263); `finalizeAnimationTimer` calls `gfx.setAnimationTiming(scale, freezeStart)`. On `event.turn`, `overrideAnimationTimer` allocates `animationTimes[ev.turnID]` only when not fast-forwarding and the current turn is above the retention threshold, and — while replaying — advances `currentAnimationTime` by `turn.getTurnTimestamp(ev.turnID - turn.getSimulationTargetTurnID())` (L267-279). `gameStateLevel` pauses and resets; `gameStateUnpause` sets `animationTimeScale = room.getTempoMultiplier()`; `clientRoomAttribute` TEMPO_MULTIPLIER updates it too; `clientRequeueAction` moves a turn's animationTimes to the new turn id (L281-317).

### Sprite-frame selection (`necro.render.level.Animations`)

- `Animations.apply(animationName, animationFunc, extraFilter)` iterates `ecs.entitiesWithComponents({animationName, "spriteSheet", extraFilter})`, calls `animationFunc(entity)` to get `(active, variant)`; if active it writes `entity.spriteSheet.frameX = getAnimationFrame(entity, animationName, variant, nil)` (scripts/necro/render/level/Animations.lua:307-327). `animations.getAnimationFrame(entity, animationName, variant, fraction)` uses the explicit `fraction` if given, otherwise `offBeat`-style timing if the animation defines it, otherwise a cached index from `animation.times` at the current global animation fraction (L283-301).
- `animations.offBeat(firstFrame, numFrames, duration, hold)` builds `{frames = ..., times = (i-1)/numFrames, offBeat = {duration=duration, loop = (hold == nil), hold = hold}}` (L264-281). `animations.reverse(animation)` reverses `animation.frames` (L258-262). These are simple data constructors; the manual lists them with no prose (`modules/necro.render.level.Animations/`).
- `event.animateObjects` has a fixed ordered handler list beginning `normal, directional, targetProximity, parity, blink, positionParity, parry, provoke, stasis, tell, ...` and ending with `... randomVariant, wired, sleep, rowWrap, wireAnimation, textureShift, textureShiftSuspendable, sound` (L19-60). The built-in handlers key off animation components: e.g. `normalAnimation` (L340-346), `directionalAnimation` + `facingDirection` (L347-354), `tellAnimation` + `beatDelay` (L355-364), `stunAnimation` + `stun` (L365-374), `parityAnimation` (L375-383), `blinkAnimation` (L384-...); more handlers exist for parry, target-proximity, provoke, stasis, move-result, spawn-prep, clonk-tell, actionDelay, charge, grab, trapActivation, trapFail, shrine, HUD, custom and others (L400-640). The docs component catalogue is `components/necro.game.data.component.graphics.AnimationComponents/`.

### Move tweening (`MoveAnimations`) and vertex animation

- `MoveAnimations.Type` is a sequence: `HOP=1` (maxHeight 12), `BOUNCE=2` (bounciness 1, cancelable, exponent 0.5, maxHeight 6), `SLIDE=3` (exponent 2), `QUARTIC=4` (exponent 4), `BOUNCE_FLAT=5` (bounciness 1, cancelable, exponent 0.75), `MULTI_HOP=6` (multiPart), `FAST_HOP=7` (exponent 3, maxHeight 12) (scripts/necro/render/level/MoveAnimations.lua:77-105; docs enum values).
- `MoveAnimations.play(entity, tweenType, x, y)` requires `entity.tween` (returns silently without one). It sets `tween.turnID = animationTimer.play(entity.id, "tween")`; for `MULTI_HOP` it stores midpoint x/y and `multiPart=true`; otherwise it stores bounciness, maxHeight (scaled down by horizontal distance), exponent and `sourceX/sourceY`, and registers/cancels tweens (`cancelableTweens`, `canceledTweens`) (L113-150). `MoveAnimations.cancel(entity)` sets `entity.tween.turnID = -1` (L152-154).
- `MoveAnimations.animateHop(x1, y1, x2, y2, factor, bounciness, maxHeight, exponent)` returns `x, y, height`; it clamps `factor` at 1 and uses the curved `heightFactor` (L29-46). The render handler `moveAnimations` is registered on `event.render` (L354-357), i.e. the tween only changes sprites/vertex animation, not simulation positions.
- `system.gfx.VertexAnimation` exposes `transientLinear`, `transientLinearFreezable`, `linear`, `tween(dx,dy,duration,factor,bounce,maxHeight,exponent)` and `flatten(animID)`; the Lua bodies return `0`/`animID` unless `bridge.gfx.anim` provides native implementations (scripts/system/gfx/VertexAnimation.lua:5-31). `MoveAnimations` uses `vertexAnimation.tween` for its hop animation ids (L50-59).
- Rollback: the overview says animations and sounds track whether they have been played within each turnID so resimulation does not restart them (docs: `overview/#rollback-artifacts`); AnimationTimer's `animationTimes[turnID]` bookkeeping (above) is that per-turn memory. Animations remain visual and may differ transiently during speculation.

## How to do it

1. First look for a built-in animation component (`normalAnimation`, `directionalAnimation`, `tellAnimation`, `blinkAnimation`, ...) and let its `event.animateObjects` handler draw it; only add custom code when no component fits (Animations.lua:340-400).
2. To start/track your own animation, call `AnimationTimer.play(entity.id, animationName)` in a turn-safe event and read `AnimationTimer.getTime(entity.id, animationName)` / `getFactorClamped(entity.id, animationName, duration)` in a render handler. The manual's signatures are `(entityID, animationName)` — pass the numeric id, not the entity table (AnimationTimer.lua:118-122,170-198).
3. For an effect not attached to any entity, allocate an id with `AnimationTimer.generateFallbackID(name)` and use it with `play`/`getTime` (docs quote above; L75-91).
4. Use `Animations.apply(name, func, extraFilter)` from your own `event.animateObjects` handler or set `spriteSheet.frameX` yourself; use `Animations.offBeat` to build frame timing and `Animations.reverse` for reversed frames (L258-327).
5. For a movement tween, call `MoveAnimations.play(entity, MoveAnimations.Type.HOP, x, y)` only after the simulation has already moved the entity; it writes `entity.tween`/vertex animation, not `entity.position` (L113-150).

## Minimal example

```lua
local AnimationTimer = require "necro.render.AnimationTimer"

-- call from a turn-safe handler when a custom visual effect starts
AnimationTimer.play(entity.id, "myFlash")

-- later, in a render handler / animation component:
local t = AnimationTimer.getTime(entity.id, "myFlash")
local f = AnimationTimer.getFactorClamped(entity.id, "myFlash", 0.25)
```

Static sketch only (not run in-game for this pass); names come from `AnimationTimer` docs/source. Applying the factor to a sprite (setting `spriteSheet.frameX`, etc.) is left to your own animation code.

## Pitfalls and review checks

- `AnimationTimer.getTime` returns `currentAnimationTime` (not 0) when the animation was never started for that entity (AnimationTimer.lua:170-178). Check `isPlayingInTurn` or arrange a `play` first.
- `play` returns 0 and records nothing while `currentAnimationTimes` is nil: this happens during fast-forward (`event.turn` handler skips allocation when `fastForward.isActive()`) and left the retention window (L267-273,118-121).
- Animation state is presentation only. Do not trigger damage, drops or score from an animation factor; the overview puts rendering/visual state outside gameplay state (docs: `overview/#in-turn-vs-out-of-turn`).
- `getFactor` is not clamped and can exceed 1; use `getFactorClamped` for interpolation (L192-198).
- `resetAfter(thresholdTurnID)` removes only entries with turnID *greater than* the threshold (L100-112) — not "at or after". `reset()` clears everything (L93-98).
- Deprecated names (`getAnimationTime`, `playAnimation`, ...) are marked and may behave differently from the current API (`playAnimation` hard-codes `"offBeat"`); prefer `play`/`getTime`/`getFactor` (L200-239).
- `MoveAnimations.play` silently does nothing if the entity has no `tween` component (L113-118); and `MoveAnimations.cancel` writes `entity.tween.turnID`, so it also needs that component (L152-154).
- `VertexAnimation` Lua functions are bridge stubs (`return 0`) when no native gfx bridge exists (VertexAnimation.lua:5-31); don't build gameplay logic on their return ids.
- The animation time is scaled by `room.getTempoMultiplier()` (set on unpause and on `clientRoomAttribute` TEMPO_MULTIPLIER) (L291-308); don't compare it to wall-clock seconds.

## Open questions

- No animation was visually verified in the game during this pass; all claims are source/manual-based.
- The complete `AnimationComponents` schema and every `event.animateObjects` handler (L340-640) were only sampled; read the component page and the handler body for the specific animation you extend.
- The exact caching/variant semantics in `getAnimation`/`computeAnimationFrameIndex` (Animations.lua:130-257) were not read in full.
- Whether `AnimationTimer.resetAfter` is safe for mod-authored custom timers in all rollback/seek flows was not tested.

## Official-mod examples (v0.14.0 — static source review only)

- **Talk-level rollback-safe animation (RC).** Identity `(entityID, turnID, animationName)`; start times live in a per-client animation buffer outside snapshot state and are kept when a move is re-simulated; stateful particles use stable IDs in client state. [RC study](../../official-mod-studies/rc.md)
- **Velocity extrapolation and replay (Drift).** `VertexAnimation.linear(car.vx*60, car.vy*60, 1)` feeds `spriteExtrapolatable.animID` (and attachments); during replay the sprite frame is read from ECS `Drift_car.frame` instead. [Drift study](../../official-mod-studies/drift.md)

## Sources read

- Manual: `modules/necro.render.AnimationTimer/` (incl. `generateFallbackID` text), `modules/necro.render.level.Animations/`, `modules/necro.render.level.MoveAnimations/` (Type enum), `modules/system.gfx.VertexAnimation/`; `overview/#rollback-artifacts`; component page title `components/necro.game.data.component.graphics.AnimationComponents/`.
- Lua: `scripts/necro/render/AnimationTimer.lua` (whole file: 23-328); `scripts/necro/render/level/Animations.lua` (19-70, 258-400, sampled 400-640); `scripts/necro/render/level/MoveAnimations.lua` (1-160, 354-359); `scripts/system/gfx/VertexAnimation.lua` (whole file).
- No game log/observation for this pass.

Related: [Rendering](rendering.md) · [Audio](audio.md) · [Timing](timing.md) · [Topic index](../../topic-index.md)
