---
name: animejs
description: Anime.js 5 animation engine for games and sites without React (DOM, SVG, CSS, canvas or plain JS objects). Use for timelines, staggers, springs, draggable cards, SVG path drawing and morphing, text splitting and per-frame tweens of game objects.
---

# Anime.js for games

MIT, 75k stars, v5 (coming from v4 or v3? the v3 `anime({ targets })` call is gone; see the v5 release notes before porting old code). Works on CSS selectors, DOM nodes, SVG, and any JS object, so it can tween canvas sprite properties too.

## Core API (checked against 5.0.1 type definitions)

```js
import { animate, createTimeline, stagger, createSpring, createDraggable, utils } from 'animejs'

animate('.card', {
  x: 320,
  rotate: { from: -180 },
  duration: 600,
  delay: stagger(50, { from: 'center' }),
  ease: 'outQuint',          // names: in/out/inOut + Quad, Cubic, Quart, Quint, Expo, Back, Elastic...
  loop: false,
  onComplete: () => {},
})
```

- Params: `duration`, `delay`, `ease`, `loop`, `alternate`, `reversed`, `autoplay`, `playbackRate`, `composition`, `modifier`, callbacks `onBegin`, `onUpdate`, `onLoop`, `onComplete`.
- `stagger(value, { from: 'first' | 'center' | 'last' | 'random' | index, grid: [cols, rows], axis, ease, reversed, start })`. Grid stagger makes ripples across a card grid.
- Springs: `ease: createSpring({ mass, stiffness, damping, velocity })` or the simpler `{ bounce, duration }`.
- Controls on the returned animation: `play()`, `pause()`, `restart()`, `reverse()`, `seek(ms)`, `revert()`, and `.then()` to await it.

## Timelines (round sequences)

```js
const tl = createTimeline({ defaults: { duration: 400, ease: 'outCubic' } })
tl.add('.deck', { scale: [1, 1.05, 1] })
  .add('.card', { x: 0, y: 0, delay: stagger(60) }, '-=200')   // overlap by 200 ms
  .add('.banner', { opacity: [0, 1] }, '+=150')                // gap of 150 ms
```

Positions: absolute ms, `'+=n'`, `'-=n'`, `'<'` (with previous start), `'<<'`, or a label string.

## Game objects on canvas

Animate a plain object, then draw it in your loop:

```js
const sprite = { x: 0, y: 0, scale: 1 }
animate(sprite, { x: 200, scale: 1.2, duration: 500, ease: 'outBack' })
// in your render loop: ctx.drawImage(img, sprite.x, sprite.y, w * sprite.scale, h * sprite.scale)
```

## Dragging cards

`createDraggable('.card', { container: '.table', snap: 120, releaseEase: 'outElastic', onGrab, onRelease, onSettle })`. Read the drop position in `onRelease` and let game logic decide the slot.

## Other useful parts

- Screen shake: `animate('.stage', { x: [0, -8, 8, -5, 5, 0], duration: 300, ease: 'linear' })`.
- SVG: `svg.createDrawable` for line drawing, `svg.morphTo` for shape morphs, `svg.createMotionPath` to move along a path (a dice path across the table).
- Text: `splitText` / `text` helpers for per-letter reveals of round titles.
- `createScope({ root })` groups animations so `scope.revert()` cleans them up when a screen unmounts.
- `utils.random`, `createSeededRandom` (repeatable shuffles in replays), `utils.clamp`, `utils.mapRange`, `utils.lerp`.
- `waapi.animate` uses the browser's Web Animations API for cheap CSS-only motion off the main thread.

## Rules

- One engine per project (see `web-2d-game-motion`).
- `revert()` or scope cleanup when leaving a screen, or old tweens keep running.
- Reduced motion: check `matchMedia('(prefers-reduced-motion: reduce)')` and swap to opacity fades.
