---
name: game-loop
description: How an agent turns one prompt ("make me a game about...") into a finished small game - read the person's design and game skills first, match the effort to the ask, get to a first playable fast, play it yourself on a repeatable route, find the one part worth playing twice and make it great, checkpoint progress so long runs survive interruptions (checkpoint.py), and hand over a game with how to play, what's done and what isn't. Use whenever asked to build a whole game, not just a feature.
---

# Game loop: from a prompt to a game

## 0. Read first

Before planning anything for Chen, read `chenho1998/web-design-taste` (visual rules) and the relevant skills in this repo (`web-3d-game-stack` routes to the rest). The person's own taste and stack beat generic defaults.

## 1. Understand the ask

- Restate the game in one sentence: who you are, what you do, what makes it fun. If the prompt is a feeling ("something relaxing about cats"), turn it into a verb ("arrange sleeping cats so none of them wake up").
- Match the effort to the ask: "a quick game" is a single HTML file in an hour; "a game for my site" is a small project with a title screen; "a game I can publish" needs saves, settings, polish and a build.
- Pick the stack the person already uses (their web stack, or Unity for Tapau Run-style work). From a blank folder: Vite + TypeScript, and canvas 2D or three.js depending on whether it's 2D or 3D (`game-engine-choice`).
- A look described with references ("like a cosy 90s handheld") becomes rules: palette, resolution, shapes, font (`game-art-style`, `create-game-assets`).
- Ask at most one question, and only if a wrong guess would waste the whole build. Otherwise pick, say what you picked, and go.

## 2. First playable, fast

The first goal is something you can *play*, not something that looks finished:
1. The core verb works with keyboard and touch (`prototype-fast`: only the verb is real).
2. A goal and a fail state, so a round can end.
3. Restart in one key or tap.
Save a checkpoint the moment this works.

## 3. Checkpoints (`checkpoint.py`)

Long runs get interrupted, and a "small improvement" sometimes breaks everything. Checkpoint every working state:
```bash
python checkpoint.py save "first playable: tilt works, knives fall, R restarts"
python checkpoint.py list
python checkpoint.py diff 3                  # what changed since checkpoint 3
python checkpoint.py restore 3               # roll back; the current state is checkpointed first
```
Snapshots go in `.checkpoints/` (add it to `.gitignore` in git repos; commit real progress as well) and every save and restore is logged in `PROGRESS.md`. When a session resumes, read `PROGRESS.md` and the last checkpoint's note before touching code.

Tested 28 Dec 2026: saving skipped `node_modules`; `diff` reported the changed and newly added files; `restore` put the old file back, removed the newly added one, and first saved the current state as a safety checkpoint so nothing was lost.

## 4. Play it yourself, on a route

- Write a short route you can repeat: "start, collect 3 coins, hit one obstacle, finish a round, restart, play a second round". Run it after every meaningful change, by hand in the browser or with `web-game-playtest`.
- Always play the **second round**: restart bugs (timers not reset, enemies doubled, music playing twice) hide there.
- Check at phone size and with touch, not only on a desktop window.
- Look at frame time once there are lots of things on screen (`performance-optimization`).

## 5. Find the part worth playing twice

After the first playable, ask: what moment made you want another go? A near miss, a combo, a perfect landing, a clever placement. Spend most of the remaining effort making that moment better (feel, sound, a bit of challenge around it), not on adding features:
1. Tune the numbers around it (`game-feel`, a `TUNE` object).
2. Add feedback (tier 1–2 of `game-feel`, sounds from `audio-design`).
3. Add one twist that reuses the verb (faster, a new pattern, a combo) rather than a new system.
4. Only then the shell: title, results, best score saved (`save-systems`), settings for sound.

Write down what you tried and kept or dropped in `PROGRESS.md`, one line each.

## 6. Finish properly

A game is handed over when:
- It starts from a clean clone with one command (`npm install && npm run dev`), or opens as a single file.
- Title → play → end → play again works with keyboard, mouse and touch.
- There are no console errors on a full round.
- Text is readable on a phone, audio starts after the first tap, and the page doesn't scroll when playing.
- `README.md` says how to run it, the controls, and what's next.

## 7. Hand over

Tell the person, briefly: what the game is now, how to play (link or command), the moment you focused on, what you'd do next, and anything not done or not tested (for example "sound untested on iPhone"). Show a screenshot or a short GIF (`gifenc-share-gifs`).

## Long creative runs

When given hours ("keep improving it"), work in rounds of: pick one direction (from the strongest moment), change, play the route, keep or roll back with checkpoints, log it. Every few rounds, step back: play from the title like a new player and fix the first thing that's confusing. Stop adding when new rounds stop making the strongest moment better, and polish instead.

## Gotchas

- Building menus, shops and progression before the verb is fun.
- Judging the game from screenshots; play it.
- Random level content without a seed makes bugs impossible to reproduce (`procedural-gen`).
- One huge file is fine for a tiny game; past ~800 lines split by system (input, game state, rendering, audio) so later changes stay safe.

Related: `prototype-fast`, `ai-agent-game-workflow`, `game-engineering-rigor`, `game-verification-harness`, `web-game-playtest`, `game-feel`, `game-docs`.
