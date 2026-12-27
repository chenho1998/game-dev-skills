---
name: game-audio
description: Sound and music design for small games (web card, dice and party games such as Last Chamber and Snorefire, and Unity games such as Tapau Run). Read before adding music, sound effects, character "voices", fail or win stings, or mobile audio handling. Covers a one-line sound brief, layered music that fades in only when something happens, instrument voices instead of voice acting, vintage filtering, a reusable theme melody, and Web Audio code.
---

# Game audio for small games

Source: a teardown of how Don't Starve does its music (article by @benshandebiao, Dec 2026), turned into rules. Numbers marked *start* are starting points to tune by ear, not rules.

## 1. Write a sound brief before any sound

- One sentence: "This game sounds like ___ from ___." Example for Last Chamber: "a smoky 1950s back-room card den". For Tapau Run: "a KL night market heard through a scooter helmet".
- Pick 3–5 allowed instruments or timbres. Every new sound must come from that list. This is what makes many sounds feel like one game.

## 2. Characters "speak" with an instrument, not a voice

- Give each main character one instrument: big or old characters low (tuba, bass clarinet), small or young high (flute, glockenspiel).
- Record a 1–2 s seamless loop. Play it while the speech bubble is on screen, stop when it closes.
- Randomise pitch ±1–2 semitones per line so it never sounds like a repeat.
- No voice acting means no re-recording for translations (EN, BM, ZH all reuse it).

## 3. Music only comes in when something happens, and never restarts

- Two layers of equal length, loop 30–60 s (*start*): a quiet **base** layer and an **action** layer.
- Start both at the same moment and keep them running. Only move their volume. Never stop and restart a layer: it then always replays the same opening bars.
- Player acts → action layer fades in over 1–2 s. Player idle 3–5 s → it fades out over 1–2 s (*start*).
- 2–3 key moments (last 10 s of a timer, a bullet chamber coming up, a boss) get a 1–3 s sting instead of a pop-up. Duck the music under the sting. Leave at least 10 s between stings; skip stings during the busiest moments.
- Carry the music across rounds and levels instead of restarting it each round. Aim for one full rise and fall a little shorter than a round.

## 4. Fail sounds can go against the mood

- Games where players lose often: a comic 1 s fail sting (deflated trombone "wah-wah-wah", an out-of-tune jingle), then straight to "Play again". Only if the visuals have some humour too.
- Decide for fail and danger: *with* the mood or *against* it, and write one line why.

## 5. Make "old" sounds come from somewhere

- Vintage radio or gramophone: high-pass ~300 Hz, low-pass ~3–4 kHz, crackle 25–30 dB below the music (*start*).
- Use it only on sounds that have a source in the world: a radio in the kopitiam, a TV, a shop speaker, the menu jukebox.

## 6. One theme, many versions

- Write a 4–8 s melody people can hum and give it one meaning (e.g. "you won").
- Versions: title (full), win (10–20 % faster, up a fourth), loss (20–30 % slower, last two notes a semitone down), menu (vintage-filtered).

## Mobile and web rules

- Many players keep sound off. Every audio cue needs a visual cue too.
- Phone speakers lose most sound below ~200 Hz. Double bass lines an octave up (200–500 Hz) so they still read.
- Avoid constant crackle or noise beds on phones: they sound like a fault.
- Browsers only start audio after the first tap: create or resume the `AudioContext` inside that tap.
- Pause audio when the tab is hidden; pause before a rewarded ad and resume when it closes.
- Mono, 96–128 kbps, mp3 or m4a (AAC) for the widest support. Load music after the first screen is up; reuse sound-effect buffers instead of creating new players.
- Always test on a real iPhone and a mid-range Android phone.

## Web Audio: two layers, volume only

```js
const ctx = new AudioContext();               // create or resume inside the first tap
const load = async (url) => ctx.decodeAudioData(await (await fetch(url)).arrayBuffer());

const [baseBuf, actionBuf] = await Promise.all([load('/music/base.m4a'), load('/music/action.m4a')]);
const master = ctx.createGain(); master.connect(ctx.destination);

function layer(buffer, startGain) {
  const gain = ctx.createGain();
  gain.gain.value = startGain;
  const src = ctx.createBufferSource();
  src.buffer = buffer; src.loop = true;
  src.connect(gain).connect(master);
  return { src, gain };
}
const base = layer(baseBuf, 0.5);
const action = layer(actionBuf, 0);
const t0 = ctx.currentTime + 0.05;
base.src.start(t0); action.src.start(t0);     // same start time keeps them in sync

function fadeTo(g, value, seconds) {
  const now = ctx.currentTime;
  g.gain.cancelScheduledValues(now);
  g.gain.setValueAtTime(g.gain.value, now);   // pin the current value first
  g.gain.linearRampToValueAtTime(value, now + seconds);
}

let idleTimer;
export function onPlayerAction() {
  fadeTo(action, 0.6, 1.5);
  clearTimeout(idleTimer);
  idleTimer = setTimeout(() => fadeTo(action, 0, 1.5), 4000);
}

export function playSting(buf) {              // duck music under a short cue
  fadeTo({ gain: master.gain }, 0.35, 0.15);
  const s = ctx.createBufferSource(); s.buffer = buf; s.connect(ctx.destination); s.start();
  s.onended = () => fadeTo({ gain: master.gain }, 1, 0.6);
}

document.addEventListener('visibilitychange', () => (document.hidden ? ctx.suspend() : ctx.resume()));
```

Character voice with random pitch, and a vintage filter:

```js
export function voice(buf) {                  // returns stop(); call it when the bubble closes
  const s = ctx.createBufferSource();
  s.buffer = buf; s.loop = true;
  s.detune.value = (Math.random() * 4 - 2) * 100;   // ±2 semitones, in cents
  s.connect(ctx.destination); s.start();
  return () => s.stop();
}

export function vintage(node) {               // node → high-pass → low-pass → output
  const hp = new BiquadFilterNode(ctx, { type: 'highpass', frequency: 300 });
  const lp = new BiquadFilterNode(ctx, { type: 'lowpass', frequency: 3500 });
  node.connect(hp).connect(lp).connect(master);
}
```

## Unity (Tapau Run)

Same rules with Unity parts: two `AudioSource`s on loop started with the same `PlayScheduled` time, faded through `AudioMixer` snapshots (`TransitionTo(1.5f)`); a Low Pass and High Pass effect on a "Radio" mixer group for in-world radios; ducking with a Duck Volume effect fed by the stings group.

## Free material

- Instruments: free SoundFonts such as GeneralUser GS (has muted trumpet, tuba, reed organ). Read its licence file before shipping.
- Effects and crackle: Freesound. Check each sound's licence; CC0 needs no credit, CC BY needs credit, avoid NC for paid games.

## Checklist (one output per step)

1. Sound brief: one sentence + 3–5 instruments. Does every current sound fit?
2. Event list: at most 10 events, each marked sound / silent / first time only. Would the most common action annoy after 100 plays?
3. Voice table: character → instrument, high or low. Can someone tell who speaks with eyes closed?
4. Music rules: when each layer comes in, goes out and how long it fades. Would you mute it after 30 minutes?
5. Mood: fail and danger, with or against, and why.
6. Theme: 4–8 s melody plus title, win, loss and menu versions. Can you hum it after closing the game?
7. Texture and size: sourced sounds filtered; files mono and compressed; music loaded late. Does music stutter on first load on a real phone?

Building these rules in a browser game with Tone.js (instant hit sounds, beat-synced layers, stingers on the next bar, code-made engine sound, offline render for trailers): `tonejs-game-music`.
