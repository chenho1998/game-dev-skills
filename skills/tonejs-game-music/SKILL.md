---
name: tonejs-game-music
description: Code-made and adaptive music and sound for browser games with Tone.js 15 - starting audio on first input, instant hit sounds, beat-synced loops, music layers that fade with gameplay, pitch-varied SFX, stingers on the next bar, procedural engine hum, and offline rendering of audio for trailers. Use when a web game needs music or sound written in code, or music that reacts to play.
---

# Tone.js for game music and sound

Tone.js (MIT) wraps the Web Audio API with synths, samplers, effects and a musical clock (the Transport). Checked Dec 2026: `tone` 15.1.22. `npm i tone`, then `import * as Tone from 'tone'`.

What music to write (layers, voices, stings, theme versions) is in `game-audio`. Bus layout, volume sliders and loudness targets are in `audio-design`. This skill is the Tone.js way to build them.

## 1. Start audio on the first input

Browsers keep audio silent until the player clicks, taps or presses a key. Put `await Tone.start()` in the handler of the first input (the title screen's Play button). Anything scheduled before it resolves is silent or mistimed.

```js
playButton.addEventListener('click', async () => { await Tone.start(); startGame() }, { once: true })
```

## 2. Two clocks: know which one a sound needs

- `Tone.now()` = audio time **plus lookAhead** (0.1 s by default). Good for music: events are scheduled a little ahead so they never glitch.
- `Tone.immediate()` = audio time **now**. Use it for hit sounds, jumps and UI clicks, or they land 100 ms late and the game feels mushy.
- Calling `triggerAttackRelease(note, dur)` with no time uses `now()`, so pass `Tone.immediate()` explicitly for player-triggered sounds.
- Lower the lookahead for the whole game if needed: `Tone.getContext().lookAhead = 0.05`. Don't set 0 if music runs on the Transport (more glitches under load).
- In Transport callbacks, **always schedule with the `time` argument**, never `now()`: JavaScript timers are late, the `time` value is sample-accurate.

## 3. Sound effects

```js
const sfx = new Tone.Players({ coin: '/sfx/coin.mp3', hit: '/sfx/hit.mp3' }).toDestination()
await Tone.loaded()
function play(name) {
  const p = sfx.player(name)
  p.playbackRate = 0.92 + Math.random() * 0.16   // small pitch spread so repeats don't sound robotic
  p.start(Tone.immediate())
}
```
- Code-made impacts with no files: `new Tone.MembraneSynth()` (thump), `new Tone.NoiseSynth()` (hiss, snare, explosion with a filter), `new Tone.MetalSynth()` (clank, coin ring).
- Impact = a low body (under ~80 Hz) plus a short high click, peaking a frame after the visual contact, never before.
- Monophonic synths cut off their previous note. For overlapping hits use `new Tone.PolySynth(Tone.Synth)` or one synth per sound.

## 4. Music on the Transport

```js
const t = Tone.getTransport()
t.bpm.value = 110
const bass = new Tone.MonoSynth().toDestination()
new Tone.Sequence((time, note) => { if (note) bass.triggerAttackRelease(note, '8n', time) },
                  ['C2', null, 'C2', 'G1', null, 'C2', 'Eb2', null], '8n').start(0)
t.start()
```
- Time values: `'4n'` quarter note, `'8n'` eighth, `'1m'` one bar, `'+0.5'` half a second from now, `'@1m'` next bar (quantized).
- Ramp tempo with the game: `t.bpm.rampTo(140, 4)` during the last 30 seconds of a timer.
- Pause with the game: `t.pause()`; resume with `t.start()`.

## 5. Adaptive layers (music that grows with the action)

Loop all layers from bar 0 in sync, start the extra ones muted, then fade volume with play:

```js
const layers = Object.fromEntries(['base', 'drums', 'lead'].map(n =>
  [n, new Tone.Player({ url: `/music/${n}.ogg`, loop: true }).toDestination().sync().start(0)]))
layers.drums.volume.value = -Infinity; layers.lead.volume.value = -Infinity
await Tone.loaded(); Tone.getTransport().start()

function setIntensity(level) {                         // call when danger changes, not every frame
  layers.drums.volume.rampTo(level >= 1 ? 0 : -60, 1.5)
  layers.lead.volume.rampTo(level >= 2 ? 0 : -60, 1.5)
}
```
- All layer files: same tempo, same length in whole bars, exported with the tails trimmed so the loop is seamless.
- Fades of 1–2 s for music; ramp to -60 dB rather than straight to `-Infinity` (a hard jump clicks).
- **Stinger on the beat:** `Tone.getTransport().scheduleOnce(time => sting.start(time), '@1m')` waits for the next bar so it lands musically. Duck the bed under it (`bed.volume.rampTo(-9, 0.05)` then back in ~0.2 s).
- Muffled music behind a pause menu or underwater: route the music through `new Tone.Filter(20000, 'lowpass')` and ramp `frequency` to ~800 Hz.

## 6. Procedural engine and ambient sound

A scooter or car engine with no samples: a `Tone.FatOscillator` (sawtooth) into a lowpass `Tone.Filter`; map speed to `oscillator.frequency.rampTo(40 + speed * 3, 0.1)` and to filter cutoff. Wind or crowd: `Tone.Noise('pink')` through a filter with a slow `Tone.LFO` on the cutoff.

## 7. Mixing in Tone.js

- Route by group with `Tone.Channel` or `Tone.Gain` nodes (music, sfx, ui) into the destination, so settings sliders change one gain each (see `audio-design` for the slider curve).
- Master volume: `Tone.getDestination().volume.value` (decibels). Mute: `Tone.getDestination().mute = true`.
- Share one reverb (`new Tone.Reverb({ decay: 2, wet: 0.2 })`) between sounds instead of one per sound.
- A `Tone.Limiter(-1)` on the master stops clipping when many hits stack.
- In-game loudness targets come from `audio-design` (about -18 LUFS handheld/mobile, -24 LUFS TV/PC). The -14 LUFS figure that video guides quote is for trailers and social clips, not the game.

## 8. Offline render for trailers

`await Tone.Offline(({ transport }) => { /* build the same synths and schedule */ transport.start() }, 12)` returns an audio buffer of 12 seconds rendered faster than real time, the same every run. Use it to make the trailer's soundtrack from the game's own music code and the same timing file as the picture (see `agent-3d-studio`).

## Performance and gotchas

- Create synths and effects once at load; never `new` them per hit. Dispose (`.dispose()`) what a level stops using.
- `Tone.Sampler` pitch-shifts a few recorded notes across the keyboard; use it for real instruments instead of loading every note.
- Convert MIDI to Tone's JSON with `@tonejs/midi` when a composer hands over MIDI.
- On mobile, phones in silent mode may mute Web Audio; tell the player in the settings screen.
- Test the first sound after the Play click on Safari and on a phone: that is where audio starting goes wrong.
