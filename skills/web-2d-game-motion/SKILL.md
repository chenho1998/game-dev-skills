---
name: web-2d-game-motion
description: Master skill for animation in 2D browser games (card, dice and party games such as Snorefire and Last Chamber), their sites and their promo media. Read first when a web game needs card flips, dice rolls, screen shake, score counters, a canvas table, designer animations, shareable GIFs or a trailer; it says which sub-skill to open.
---

# 2D web game motion (master skill)

Use when: a DOM, SVG or canvas game in the browser (PWA, itch.io, own site), or the marketing around any game. For 3D scenes use `web-3d-game-stack` instead. Unity games (Tapau Run) only use `remotion-trailers` and `gifenc-share-gifs` for marketing.

## Pick the tool

| Job | Tool | Sub-skill |
|---|---|---|
| UI and game animation in a React app (cards, menus, layout changes, drag to reorder) | Motion 15 (`motion/react`) | `motion-react` |
| Same jobs without React, or SVG paths, text effects, timelines on DOM/canvas objects | Anime.js 5 | `animejs` |
| Many sprites on a canvas, drag and drop with hit testing, a board or table editor | Konva 10 (+ react-konva 19) | `konva-canvas` |
| Hand-made animations from a designer (After Effects or a Lottie library): win bursts, mascots, loaders | lottie-web 5.13 | `lottie-web` |
| "Share this round" GIF made in the player's browser | gifenc 1.0 | `gifenc-share-gifs` |
| Trailer, store clip or social promo made from code | Remotion 4 | `remotion-trailers` |

**One tweening engine per project.** Motion for React projects, Anime.js otherwise. Never add Shifty, Ola, TweenJS or a second engine: they repeat what these do (TweenJS has had no code change since 2021).

## Known-good versions (checked Dec 2026)

```bash
npm i motion@^15          # React or plain JS
npm i animejs@^5          # no framework
npm i konva@^10 react-konva@^19
npm i lottie-web@^5.13
npm i gifenc@^1
npx create-video@latest --yes --blank --no-tailwind trailer   # Remotion 4
```

## Game feel recipes (tool-neutral)

- **Card flip:** two faces in one wrapper, `rotateY` 0 → 180 over 300–400 ms, `backface-visibility: hidden` on both faces, `perspective` on the parent. Swap data at 90°.
- **Deal:** cards fly from the deck position to their slot with a 40–60 ms stagger; ease-out; a tiny rotate overshoot reads as "thrown".
- **Dice roll:** 600–900 ms of fast random faces (swap the face every 50–80 ms), then a spring settle on the real result. Decide the result first (server or seeded RNG), animate second.
- **Revolver cylinder:** rotate by `360 / chambers × steps` plus extra full turns, long ease-out (1.2–2 s), a click sound per chamber passed, then a 150 ms pause before the reveal.
- **Hit / loss:** screen shake 6–10 px decaying over 250–350 ms, a white or red flash at 0.3 opacity for 80 ms. Never shake text the player must read.
- **Score change:** roll the number (tabular numerals) over 400–700 ms; float a "+250" label up 24 px and fade.
- **Turn change:** one clear move (spotlight or slide) per turn. Players should always see whose turn it is without reading.

## Rules

- Animate `transform` and `opacity` only; never width, top or left in the game loop.
- Game logic owns state; animations read it. Never wait on an animation's end to change game state in a multiplayer game. Use `await` on animations only for local presentation order.
- Keep total feedback under ~1 s per action so fast players are not blocked; let a tap skip or speed up long sequences.
- Respect `prefers-reduced-motion`: swap shakes, spins and flies for short cross-fades; keep result reveals.
- Game moments may bounce and overshoot. The game's site and menus follow the motion rules in `web-design-taste` (no bounce, 150–450 ms).
- Test on a mid-range Android phone; aim for 60 fps with 20+ moving cards.
