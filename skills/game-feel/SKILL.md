---
name: game-feel
description: Game feel ("juice") - make actions read and land with anticipation, impact and follow-through - screen shake from trauma, hit-stop, squash and stretch with springs, frame-rate-independent smoothing, particles, sound, haptics and camera, in tiers from minimum to lavish, plus how to keep it accessible. Tested TypeScript helpers and Unity notes included. Use when a game works but feels flat, floaty or unresponsive.
---

# Game feel

Feel is the time between pressing a button and believing it worked. It comes from three beats on every important action:

1. **Anticipation**: a tiny wind-up before (a squash before a jump, a flash before an attack). 50–100 ms, or it feels laggy.
2. **Impact**: the moment it lands, stacked senses at once: a sound, a flash, shake, a freeze of a few frames, particles.
3. **Follow-through**: settling after (overshoot and bounce back, dust, a number popping up and fading).

Responsiveness comes first: input to visible reaction within one frame. No amount of juice fixes a jump that starts 100 ms late.

## Files here (TypeScript, tested)

`feel.ts`: `Shake` (trauma that decays; shake = trauma², so small hits are subtle and big ones punch), `HitStop` (freeze frames that extend on overlapping hits instead of adding up), `Spring` (damped spring for squash/stretch, UI pops and bouncy follow), `squash(s)` (volume-keeping scale), `approach(current, target, halfLife, dt)` (smoothing that feels the same at any frame rate). Test: `node feel.test.ts`.

Tested 28 Dec 2026: a full-trauma hit shook 12.5× harder than a 0.3 hit and stopped within a second; two overlapping 80 ms hit-stops froze 5 frames at 60 fps, not 10; the spring peaked at 1.093 at 144 fps and 1.092 at 30 fps; `approach` gave identical results at 30 and 144 fps, while a plain `x += (target - x) * 0.1` reached 9.58 at 30 fps and 10.00 at 144 fps after one second (the classic "feels different on a fast phone" bug).

## Tiers: add in this order

| Tier | Add | Why first |
|---|---|---|
| 1. Must | instant response, a sound per action, a visual change per action (flash, scale pop), clear hit/miss | without it the game reads as broken |
| 2. Good | hit-stop on big impacts (40–100 ms), small shake, particles on hit and land, squash/stretch, pitch variation on repeated sounds | makes impacts land |
| 3. Rich | camera kick and zoom on big moments, slow motion on a final hit, haptics, trails, screen flash, numbers that pop | delight; easy to overdo |
| 4. Lavish | chromatic aberration, bloom bursts, freeze-frame cut-ins | only where the game's style wants it |

Spend tier 2–3 effort on the 3–5 actions the player does most (for a delivery game: accelerate, near-miss, delivery complete, crash, tip).

## Recipes

- **Hit-stop**: freeze gameplay time (not UI, not audio) for 2–6 frames on heavy hits; scale with damage. Use `HitStop.update(realDt)` to get the time scale; drive animation with scaled time and the camera shake with real time.
- **Shake**: add trauma 0.2–0.4 for small hits, 0.6–1 for crashes. Shake the camera's offset and roll a little, not its position in the world (so physics and aiming stay stable). Use noise, not random jumps per frame.
- **Squash and stretch**: on landing, set the spring to 0.75 (squash) and let it bounce back; on jump, stretch to 1.2. Apply to a visual child, never to the collider.
- **Overshoot**: UI panels, coins and score counters arrive with a spring (zeta 0.4–0.6) instead of a linear tween.
- **Pitch and volume variation**: ±5–10% pitch and ±2 dB on repeated sounds (footsteps, coins); for streaks, step the pitch up (combo).
- **Near-miss**: a whoosh, a brief slow-down (0.8× for 150 ms) and a "+close call" pop: free excitement in a traffic game.
- **Numbers**: damage or tip numbers pop with a spring scale, drift up, fade; colour by meaning (gold for tips, red for loss).
- **Coins to counter**: the coin flies to the HUD counter along a curve, the counter pops when it arrives.

## Web (three.js / React Three Fiber)

```ts
const shake = new Shake(0.25, 2);
useFrame((state, dt) => {
  const o = shake.update(Math.min(dt, 0.05));                 // clamp long frames (tab switch)
  camera.position.copy(baseCamPos).add(new THREE.Vector3(o.x, o.y, 0)); // or offset a camera rig child
  camera.rotation.z = THREE.MathUtils.degToRad(o.angleDeg);
});
```
Particles: `three-quarks-vfx`. Sound: `tonejs-game-music` and `audio-design`. Haptics: `navigator.vibrate(30)` works on Android browsers only, not iOS Safari; treat it as a bonus.

## Unity

- Shake: Cinemachine **Impulse Source** on the thing that hits, **Impulse Listener** on the camera; or apply `Shake` to a camera child's local position.
- Hit-stop: set `Time.timeScale = 0` for a few frames using real time (`Time.unscaledDeltaTime`); animators that should keep moving use *Unscaled Time*; keep `Time.fixedDeltaTime` consistent when you slow down (`fixedDeltaTime = 0.02f * timeScale`) or physics stutters in slow motion.
- Rumble: `Gamepad.current?.SetMotorSpeeds(low, high)` and reset to 0 after; mobile `Handheld.Vibrate()` is all-or-nothing, a native plugin gives short taps.
- Tweens: DOTween or LitMotion for pops and overshoot; or the `Spring` class ported to C#.

## Accessibility and restraint

- Settings: screen shake slider (0–100%), flashes off, reduce motion (also respect `prefers-reduced-motion` on the web). Big flashes must stay under 3 per second.
- Juice should never hide information: shake small during precise aiming, never shake the HUD.
- If everything is loud, nothing is: keep tier 3 for the big moments.

## Check it

- Record the screen at 60 fps and step frame by frame: count the frames from input to first reaction (target 0–1) and the hit-stop length.
- Playtest with juice off and on; if players can't tell when they hit, tier 1 is missing.
- Run on a slow phone: effects use `approach`/springs with real dt so they look the same.

Related: `audio-design`, `three-quarks-vfx`, `web-2d-game-motion`, `postprocessing` (bloom bursts), `unity-animation`, `game-ui-ux`.
