---
name: audio-design
description: Game audio implementation and mixing - bus layout (music, SFX, UI, voice, ambience), volume sliders that feel even, ducking music under voice and big moments, voice limits and stealing, variation so repeated sounds don't tire, spatial sound, loudness targets, mobile and browser rules (unlock on first tap), and Unity AudioMixer setup. Tested Web Audio mixer included. Use when wiring sound into a game, building audio settings, or when the mix is muddy, too loud or repetitive.
---

# Audio design (implementation and mix)

For the creative side (what the music should do, layered themes, stings) see `game-audio`; for making music in code see `tonejs-game-music`. This skill is how sound gets into the game and sits together.

## Bus layout

```
music ─► duck ─┐
sfx ───────────┤
ui ────────────┼─► master ─► limiter ─► output
voice ─────────┤
ambience ──────┘
```
- Players get sliders for **master, music, sfx** (and voice if there's dialogue). Settings write the bus gain only.
- Ducking and pause effects act on separate nodes (`duck`), so they never overwrite the player's setting.
- A gentle limiter on the master stops clipping when twenty things explode at once.

## Files here (TypeScript, tested)

`mixer.ts`: `Mixer` (Web Audio buses, `unlock()` on first gesture, `setVolume(bus, slider)`, `load(name, urls)` with several clips per sound, `play(name, { bus, priority, maxVoices, loop, pan })`, `duckMusic()`, `pauseFilter()`), plus pure helpers `sliderToGain`, `admit` (voice limiting) and `vary` (clip, pitch and volume variation). `node mixer.test.ts` runs the helper tests; the `Mixer` class is type-checked against the browser's Web Audio types but wasn't run here (no browser in this environment).

Tested 28 Dec 2026: the slider maps 20/40/60/80/100% to −48/−36/−24/−12/0 dB, an even 12 dB per step (a plain linear gain of 0.5 is only −6 dB, so the bottom half of a linear slider does almost nothing); a fifth coin sound stole the oldest low-priority one and couldn't steal a higher-priority one; 5,000 varied plays never repeated a clip back to back and stayed within ±80 cents.

## Rules for each sound

| Kind | Variation | Voices | Notes |
|---|---|---|---|
| Footsteps, coins, hits | 3–5 clips, ±50–100 cents, ±2 dB | 3–6 | short, mono, no reverb baked in |
| UI clicks | 1–2 clips, tiny pitch change | 2 | on the `ui` bus so pause effects don't touch them |
| Engine, wind, crowd | loop, pitch/volume follow speed or intensity | 1 per source | crossfade two loops (low/high rpm) by speed |
| Explosions, crashes | 2–3 clips | 2–3 | duck music 3–6 dB for a moment |
| Voice lines | none | 1 per speaker | duck music 8–12 dB while speaking; subtitles always |
| Music | n/a | 1–2 (for crossfades) | `game-audio` for structure |

- **Priority**: player sounds > enemies near the player > distant world. When voices run out, drop distant and low-priority sounds first.
- **Cool-downs**: the same sound starting within 30–50 ms of itself just gets louder and phases; skip or merge it.
- Combo and streak sounds rise in pitch per step (a semitone is `2^(1/12)`).

## Loudness

- Mix to a target and check with a meter: about −16 to −14 LUFS integrated for the whole game on mobile and web, peaks below −1 dBTP. Music usually sits 6–10 dB under important SFX.
- Normalise source files consistently (e.g. SFX peaks at −3 dBFS, music around −16 LUFS) so in-game gains are small adjustments, not rescue.
- Listen on phone speakers and cheap earbuds as well as good headphones: phone speakers lose everything below ~200 Hz, so the impact of a hit needs some mid-range "crack", not only bass.

## Browser rules

- Audio starts **suspended** until the player taps, clicks or presses a key. Call `mixer.unlock()` from the first input handler (the Start button). Don't try to auto-play music on load.
- iOS: the silent switch mutes Web Audio in some versions; test on a device. Long audio files decode slowly: stream music with an `<audio>` element through `createMediaElementSource`, decode short SFX into buffers.
- Formats: `.ogg` (Opus/Vorbis) and `.mp3`/`.m4a` fallback; AAC/M4A is safest for iOS Safari. Keep SFX under ~100 KB each.
- Pause audio when the tab is hidden (`visibilitychange` → `ctx.suspend()`), resume on return.

## Spatial sound

- Web: a `PannerNode` per 3D source (`panningModel: "HRTF"` for headphones, `"equalpower"` is cheaper), listener on the camera; or three.js `PositionalAudio`. Set `refDistance` and `rolloffFactor` so sounds fade over the distances the game uses.
- 2D and top-down: stereo pan by screen x (`StereoPannerNode`) plus volume by distance is enough.
- Don't spatialise UI, music or the player's own voice.

## Unity

- **AudioMixer** asset with groups mirroring the buses above; expose each group's *Volume* parameter and set it with `mixer.SetFloat("MusicVol", Mathf.Log10(Mathf.Max(slider, 0.0001f)) * 20f)` (same idea as `sliderToGain`: sliders map to dB).
- Ducking: *Duck Volume* effect on the Music group with a send from the Voice group, or snapshots (`snapshot.TransitionTo(0.2f)`) for pause and underwater.
- AudioSource per emitter; pool sources for frequent one-shots instead of `AudioSource.PlayClipAtPoint` (it creates a GameObject each call).
- Import settings: see `unity-build-size` (Vorbis for music, ADPCM for short SFX, mono where possible, streaming for music).
- Audio keeps playing at `Time.timeScale = 0`; pause it yourself (`AudioListener.pause = true`, with UI sources set to `ignoreListenerPause`).

## Check it

- A sound list (spreadsheet or JSON): every event in the game, its clips, bus, priority, voice limit. Missing events are where the game feels dead.
- Play a busy minute and record it: listen for clipping, sounds that drown others, and repetition.
- Turn each slider to 0: that bus must go fully silent; at 100% nothing distorts.

Related: `game-audio` (music and sound direction), `tonejs-game-music`, `game-feel` (impact moments), `unity-build-size`.
