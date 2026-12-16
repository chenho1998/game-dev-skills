---
name: konva-canvas
description: Konva 10 (and react-konva 19) 2D canvas scene graph for browser games and editors. Use for a card table or board drawn on canvas, many sprites with per-shape click/drag events, drag and drop with snapping, tweens on canvas shapes, and exporting the table as an image.
---

# Konva for canvas games

MIT, active, no licence key. Scene graph: `Stage` (one per canvas area) > `Layer` (each is its own canvas) > `Group` > shapes (`Rect`, `Circle`, `Image`, `Text`, `Path`, `Sprite`...). Each shape has its own events, drag, transforms and cache.

Use Konva when DOM cards get slow (hundreds of objects, particles) or you need canvas export. For a handful of cards, DOM + Motion/Anime.js is simpler and more accessible.

## Setup

```js
import Konva from 'konva'
const stage = new Konva.Stage({ container: 'table', width: 960, height: 540 })
const board = new Konva.Layer()        // static: felt, slots, logo
const pieces = new Konva.Layer()       // moving: cards, dice, chips
stage.add(board, pieces)

const card = new Konva.Image({ image: img, x: 100, y: 300, width: 90, height: 126, draggable: true, offsetX: 45, offsetY: 63 })
card.on('dragend', () => onDrop(card.id(), card.position()))
pieces.add(card)
```

React: `import { Stage, Layer, Image, Group } from 'react-konva'` with the same props as JSX; keep game state in React or a store and render from it.

## Moving things

- One-off tween: `card.to({ x: 400, y: 120, rotation: 360, duration: 0.5, easing: Konva.Easings.EaseOut, onFinish })`.
- Full control: `new Konva.Tween({ node, duration, easing, ...props })` then `.play()`, `.reverse()`, `.reset()`.
- Per-frame: `new Konva.Animation(frame => { die.rotation(frame.time * 0.6) }, pieces).start()`; stop it when done.
- Konva's tweens are enough for most games; Anime.js can also tween node attributes through `onUpdate`.

## Drag and drop rules

- `dragBoundFunc(pos)` keeps cards on the table; snap on `dragend` by finding the nearest slot and tweening there.
- Move the dragged node to a top layer or call `moveToTop()` so it draws above others.
- Game logic validates the drop; on an illegal move tween the card back.

## Performance

- Split static and moving things into separate layers; never more than 3–5 layers.
- `listening(false)` on decorations; `perfectDrawEnabled(false)` on shapes with fill + stroke.
- `cache()` complex groups (a card built from many shapes) so they draw as one bitmap.
- `layer.batchDraw()` is automatic in recent versions; avoid redrawing the whole stage each frame.
- Lower `Konva.pixelRatio` on weak phones if fill rate is the limit.
- Responsive: scale the stage (`stage.scale({ x: s, y: s })`) to fit the container instead of re-laying out every shape.

## Extras

- `Konva.Transformer` gives resize/rotate handles (level or deck editors).
- `stage.toDataURL({ pixelRatio: 2 })` exports a screenshot of the table (pairs with `gifenc-share-gifs`).
- Debug with the konva-devtool browser extension; the Chrome inspector only shows a canvas.
