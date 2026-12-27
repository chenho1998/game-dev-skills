---
name: remotion-trailers
description: Remotion 4 for making game trailers, Steam/itch.io store clips, social promos and portfolio videos from React code. Use when a game (web or Unity) needs a video built from screenshots, gameplay captures, logo, text and music, rendered to MP4 by an agent.
---

# Game trailers with Remotion

Remotion renders React components frame by frame into video. Very active (v4.0.550, Dec 2026).

**Licence:** free for individuals and companies of up to 3 people; bigger companies need a paid licence. A solo developer's own games qualify. Before using it for a client, check the client's size against the licence FAQ on remotion.dev. Never buy a licence or accept terms without the user. Official agent skills: `npx skills add remotion-dev/skills` (leave out its `remotion-license` purchasing skill).

## Start

```bash
npx create-video@latest --yes --blank --no-tailwind trailer
cd trailer
npx remotion studio        # live preview, keep it open while editing
```

Needs Node; rendering downloads Remotion's own headless browser and uses its bundled ffmpeg tooling.

## Core rules (from Remotion's own skills)

- Animate with `useCurrentFrame()` + `interpolate()` or `spring()`. **CSS transitions, CSS keyframes and Tailwind animate classes do not render**; convert them.
- Get `fps` from `useVideoConfig()` and write timing as seconds × fps (`from={2 * fps}`).
- Keep `useCurrentFrame()` in the smallest component that needs it.
- Use the `scale`, `translate`, `rotate` CSS properties; clamp interpolations: `{ extrapolateLeft: 'clamp', extrapolateRight: 'clamp' }`.
- Assets go in `public/`, referenced with `staticFile('gameplay.mp4')`. Video/audio: `<Video>` and `<Audio>` from `@remotion/media`; images: `<Img>` or `<CanvasImage>`.

```tsx
import { AbsoluteFill, Sequence, useCurrentFrame, useVideoConfig, interpolate, spring, staticFile, Img } from 'remotion'
import { Video, Audio } from '@remotion/media'

export const Trailer = () => {
  const { fps } = useVideoConfig()
  return (
    <AbsoluteFill style={{ background: '#0b0b10' }}>
      <Audio src={staticFile('theme.mp3')} />
      <Sequence durationInFrames={3 * fps}><Logo /></Sequence>
      <Sequence from={3 * fps} durationInFrames={6 * fps}><Video src={staticFile('round.mp4')} /></Sequence>
      <Sequence from={9 * fps}><CallToAction /></Sequence>
    </AbsoluteFill>
  )
}

const Logo = () => {
  const frame = useCurrentFrame(); const { fps } = useVideoConfig()
  return <AbsoluteFill style={{ placeItems: 'center' }}>
    <Img src={staticFile('logo.png')} style={{ scale: spring({ frame, fps, config: { damping: 200 } }) }} />
  </AbsoluteFill>
}
```

Register it in `Root.tsx` with `<Composition id="Trailer" component={Trailer} durationInFrames={30 * 15} fps={30} width={1920} height={1080} />`. Scene cuts with effects: `TransitionSeries` from `@remotion/transitions`.

## Render

```bash
npx remotion compositions                     # list ids
npx remotion render Trailer out/trailer.mp4   # always pass the id
npx remotion render Trailer out/trailer.mp4 --props='{"title":"Snorefire"}'
npx remotion still Trailer out/capsule.png --frame=60
```

Make one composition per format with shared scenes: 1920×1080 (Steam, YouTube), 1080×1920 (TikTok, Reels, Shorts), 1080×1080 (feeds).

## Trailer recipe

1. Hook in the first 2 s: the most dramatic moment (the revolver click, the dragon waking), not the logo.
2. 3–5 short gameplay beats of 2–4 s each, each with a 3–6 word caption.
3. One line on what makes the game different; player count and platform.
4. Logo, release date or "Play free" and the URL, held for 3 s.
5. 30–60 s total for store pages; 15–20 s for social. Mix music below captured sound effects.

Capture gameplay first (screen recording of the web build, or Unity Recorder for Tapau Run), trim clips, then compose.

For deterministic shot capture from the game (replays, `?t=` seeking), one timing file for picture and sound, a fresh-eyes reviewer and `frame_checks.py` (loop seam, flicker, brand colour, contact sheet), see `agent-3d-studio`. FFmpeg in agent runs: always `-nostdin` and bt709 colour tags.
