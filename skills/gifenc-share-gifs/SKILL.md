---
name: gifenc-share-gifs
description: gifenc 1.0 fast pure-JS GIF encoder for making shareable GIFs of game moments in the player's browser (or in Node for store and social assets). Use for "share this round" buttons, replay clips, highlight GIFs from a canvas game, and Steam or itch.io GIFs.
---

# Shareable GIFs with gifenc

MIT, 9 KB, stable (v1.0.3). Browser or Node, ESM and CJS. About twice as fast as gif.js; can run in web workers.

## Encode frames from a canvas

```js
import { GIFEncoder, quantize, applyPalette } from 'gifenc'

async function canvasToGif(frames, width, height, delayMs = 66) {   // frames: array of RGBA Uint8ClampedArray
  const gif = GIFEncoder()
  for (const rgba of frames) {
    const palette = quantize(rgba, 256)            // per-frame palette; or quantize once for steadier colours
    const index = applyPalette(rgba, palette)
    gif.writeFrame(index, width, height, { palette, delay: delayMs })   // repeat: 0 (default) = loop forever
  }
  gif.finish()
  return new Blob([gif.bytes()], { type: 'image/gif' })
}

// grab a frame: ctx.getImageData(0, 0, w, h).data
// DOM game? draw it to a canvas first (render the round's state to an offscreen canvas), or record from a canvas game directly.
```

- `quantize(rgba, maxColors, { format })`: `"rgb565"` default, `"rgb444"` smaller and faster, `"rgba4444"` for transparency.
- `writeFrame(index, w, h, { palette, delay, transparent, transparentIndex, repeat })`. `repeat: -1` plays once.
- `gif.bytes()` copies the result; `gif.bytesView()` gives a view without copying.

## Making it good

- **Size:** 480 px wide (or 360 for chat apps), 12–15 fps, 2–4 seconds. Larger GIFs balloon fast.
- **Steady colours:** build one palette from a few sample frames and reuse it, so flat game art doesn't flicker.
- **Keep a ring buffer** of the last ~3 s of frames during play (downscaled), then encode on "share" only.
- **Workers:** encode in a Web Worker so the game doesn't stutter; send `bytesView().buffer` back as a transferable.
- **Share:** `navigator.share({ files: [new File([blob], 'round.gif', { type: 'image/gif' })] })` when `navigator.canShare` allows it; otherwise a download link.
- Add a small watermark (game name and URL) on the last frames; it's free marketing.
- For high-quality trailers or MP4 clips use `remotion-trailers` instead; GIF is for quick sharing.

## Limits

No dithering, no interlacing, 256 colours per frame. Gradients and photos band; flat cartoon game art looks fine.
