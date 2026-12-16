---
name: lottie-web
description: lottie-web 5.13 player for After Effects animations exported as JSON (Bodymovin) or taken from a Lottie library. Use for designer-made one-off effects in games and sites: win bursts, character idles, mascots, loaders, celebration screens.
---

# Lottie for web games

MIT. Mature and stable: last code change Nov 2024, so treat it as finished software, not a moving target. Use it when an artist hands you an animation; code-driven motion is better done with `motion-react` or `animejs`.

## Load and control

```js
import lottie from 'lottie-web/build/player/lottie_light'   // light build: SVG only, no expressions, much smaller

const anim = lottie.loadAnimation({
  container: document.querySelector('#win-burst'),
  renderer: 'svg',          // 'svg' sharpest; 'canvas' faster for many instances (use lottie_light_canvas)
  loop: false,
  autoplay: false,
  path: '/anim/win-burst.json',   // or animationData: importedJson
})

anim.addEventListener('DOMLoaded', () => anim.playSegments([0, 48], true))
anim.addEventListener('complete', () => anim.goToAndStop(0, true))
```

- Controls: `play()`, `pause()`, `stop()`, `setSpeed(n)`, `setDirection(1 | -1)`, `goToAndStop(frame, true)`, `goToAndPlay(frame, true)`, `playSegments([from, to], forceFlag)`, `destroy()`.
- Use segments for states inside one file (idle 0–60, snore 61–120, wake 121–150) instead of many files.
- `destroy()` on screen change; leftover instances keep timers and memory.

## Builds

`lottie` (full, supports expressions), `lottie_light` (SVG, no expressions), `lottie_canvas`, `lottie_light_canvas`, `lottie_html`, `lottie_canvas_worker`. Start with `lottie_light`; switch to full only if the file uses After Effects expressions.

## Asset rules

- Ask the artist for: shape layers (no raster effects), no expressions if possible, 30 fps, frame ranges named per state, fonts converted to shapes.
- Keep JSON under ~200 KB per animation; strip unused assets; host JSON with gzip/brotli.
- Images inside a Lottie file are base64 and bloat it; prefer vector.
- Check the licence of any free Lottie downloaded from a library before shipping it in a paid game.

## Performance

- Many simultaneous copies (confetti per player): use the canvas renderer, or one shared animation.
- Pause animations that are off screen (`IntersectionObserver`), and when the tab is hidden.
- Reduced motion: show a still frame (`goToAndStop(lastFrame, true)`) instead of playing.
