---
name: postprocessing
description: Screen effects for three.js/R3F games with pmndrs postprocessing 6.39 and @react-three/postprocessing 3. Use for bloom, depth of field, colour grading, tone mapping, outlines, SSAO, vignette and stylised looks without killing fps.
---

# Postprocessing for games

`postprocessing` merges many effects into one `EffectPass` (fewer render passes than three's own `EffectComposer`) and draws with one full-screen triangle. `@react-three/postprocessing` wraps it as JSX.

## Setup in R3F

```jsx
import { EffectComposer, Bloom, ToneMapping, Vignette, SMAA } from '@react-three/postprocessing'
import { ToneMappingMode } from 'postprocessing'

<Canvas gl={{ antialias: false, stencil: false, depth: false, powerPreference: 'high-performance' }}>
  <Scene />
  <EffectComposer multisampling={0} enabled={quality !== 'low'}>
    <Bloom mipmapBlur luminanceThreshold={1} intensity={0.8} />
    <ToneMapping mode={ToneMappingMode.AGX} />
    <Vignette offset={0.3} darkness={0.6} />
    <SMAA />
  </EffectComposer>
</Canvas>
```

## Rules

- Renderer: `antialias: false` (the composer handles AA via `multisampling` or `<SMAA>`/`<FXAA>`).
- **Tone mapping goes last** as `<ToneMapping>`; keep the renderer's own `toneMapping` at `NoToneMapping` while the composer runs, otherwise colours are clamped to 0–1 before bloom sees them.
- For HDR-correct bloom and no colour banding in gradients/fog, use `frameBufferType={HalfFloatType}` on the composer.
- **Selective glow without `SelectiveBloom`:** set bloom `luminanceThreshold={1}` and give glowing materials `emissive` with `emissiveIntensity` > 1 (or `toneMapped={false}` colours above 1). Only those parts bloom.
- `mipmapBlur` bloom looks smoother and costs little.
- Order inside the composer = order applied. Typical: SSAO → DepthOfField → Bloom → colour grading (HueSaturation/BrightnessContrast/LUT) → ToneMapping → Vignette/Noise → SMAA.
- `resolutionScale` / `height` props on expensive effects (bloom, DOF) render them at lower resolution.
- SSAO and depth of field are the expensive ones. Drop them first on weak devices (`PerformanceMonitor` or `performance.current`).
- Turn the whole composer off on low quality with `enabled={false}` instead of unmounting.

## Effects available (React components)

Bloom, SelectiveBloom, DepthOfField, Autofocus, TiltShift/TiltShift2, SSAO, ToneMapping, BrightnessContrast, HueSaturation, LUT (colour-grade file), ColorAverage, Sepia, Vignette, Noise, ChromaticAberration, Glitch, Pixelation, Outline (selection highlight), GodRays, LensFlare, ShockWave (explosions), Scanline, DotScreen, Grid, ASCII, Halftone, Kuwahara (painterly), Linocut, Ramp, Water, Sharpness, ColorDepth, LensDistortion, Texture, SMAA, FXAA, Depth.

## Recipe: "sunset glow" look

Warm directional light low on the horizon + fog in the sky colour + Bloom (threshold 1, emissive sun/lanterns) + HueSaturation slight warm shift + AGX tone mapping + soft Vignette. Add DepthOfField only for cutscenes or photo mode.

## Recipe: outline selected objects

Wrap with `<Selection>`, mark targets with `<Select enabled={hovered}>`, add `<Outline blur edgeStrength={3} />` in the composer.
