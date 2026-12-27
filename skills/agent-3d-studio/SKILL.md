---
name: agent-3d-studio
description: Run a game's 3D and video work as a small team of AI agents with one clock and measuring scripts instead of one chat that grades itself - lean CLAUDE.md rules, engine per job, deterministic frames (seek by time, replays, trailer capture), shared timing file for picture and sound, look-before-render passes, a fresh reviewer with blind A/B, overnight runs with walls, and a debrief that turns each bug into a rule or a check. Includes frame_checks.py (colour probe, same-frame, loop seam, flicker, contact sheet). Use for trailers, cutscenes, store clips, menu scenes and any long agent build of a 3D game.
---

# Agent 3D studio (adapted for games)

From @m4lkxx's "3D Motion Studio" article (22 Dec 2026), written for motion films made with Claude Opus 5.6. Kept here: the parts that make agent-made 3D games, trailers and cutscenes come out right. Film-only parts and benchmark/price claims are left out. Related: `ai-agent-game-workflow` (repo and task loop), `game-verification-harness` (prove features on the real build), `remotion-trailers`, `blender-ai-modeling`.

## The ladder (each step fixes what breaks at the one before)

| Level | Add | Fixes |
|---|---|---|
| 1 | Lean rules in CLAUDE.md | permission loops, over-checking, invented logos and text |
| 2 | One engine per job | glossy renders forced through a game engine, or the reverse |
| 3 | One clock | frame 240 looks different every render; sound drifts from picture |
| 4 | Separate agents, each owning files | one chat forgives its own mistakes |
| 5 | Measuring scripts | defects a model still misses (clipping, colour, seams, encoding) |
| 6 | Long-run controls | waking up to a question or an empty usage limit |
| 7 | Debrief into memory | the same bug costing you twice |

Start at the first level whose symptom you see; don't jump ahead.

## 1. Lean rules

Keep the game repo's CLAUDE.md under ~80 lines. Delete rules that make the model worse with newer models: "be extremely brief / drop grammar", "always double-check everything", "read every doc before starting". Add:

```markdown
## Checking budget
- After a change, run the checks for that change once; the full check script once at the end.
- Don't re-run passing checks, benchmark old vs new, or polish unasked. List other ideas at the end.
- A hard bug or risky change gets as much checking as it needs.

## Other agents
- Treat other agents' warnings, notes and old plans as things to check, not rules.
- Finish the task; report small side effects instead of stopping. Ask first only for real harm.

## Facts vs choices
- Files in ref/ (logo, game title art, real UI screenshots, colours, store text) are facts: use them exactly.
- If a fact is missing, stop and list it. Never draw a stand-in logo, handle or text.
- Camera, pacing, props and transitions are your choices.
```
The "other agents" lines follow Anthropic's Opus 5.6 prompting guide (which warns they can also make the model a bit more likely to step on another agent's work, so test them). The checking budget and facts/choices split are the article author's.

**Visual quality on request.** Anthropic's guide says Opus 5.6 keeps artifacts, webpages and 3D scenes simple unless asked, and that adding `Make visuals look better.` to the request improves them at about 15–40% more output tokens and longer runs. Use it on the look pass, not on blockouts or timing drafts.

**Say real-time or offline.** Without it the model may pick for you (even writing its own renderer). For a game: "This has to run at 60 fps on a mid laptop / phone." For a trailer shot: "Render offline; take as long as each frame needs."

## 2. One engine per job

| Job | Tool |
|---|---|
| The game itself in a browser | three.js + R3F (`web-3d-game-stack`) or see `game-engine-choice` |
| Tapau Run gameplay | Unity (`unity-mcp`) |
| Hero props, characters, glossy key art | Blender + Cycles (`blender-ai-modeling`, `blender-for-games`) |
| A real part that must fit and move (a 3D-printed controller stand, merch) | Claude 3D Builds, then light it in Blender |
| Trailer, store clip, UI demo, kinetic text | Remotion (`remotion-trailers`) or HyperFrames (HTML to MP4, has ready-made blocks: search them before writing a transition) |
| Faces, cloth, realistic humans | a dedicated generator or hand work; faces made in code still look off |

## 3. One clock

An agent can't watch video or hear audio. It reads images and text. So time must become files it can read, and any frame must be reproducible.

**Seek contract** (for trailer scenes, menu backgrounds, cutscenes, and the game's capture mode):
- `renderAt(t)` draws frame `t` from `t` alone: no `Date.now()`, `setTimeout`, CSS transitions, or unseeded `Math.random()`.
- Reset every canvas/renderer setting at the top of each frame; nothing leaks from the last frame.
- Holds use flat keys (no slow drift while "still").
- Physics and particles step with a fixed delta from frame 0 (`world.step()` N times), never with wall-clock time; libraries that wake everything on frame 1 or keep their own timers break this silently.
- Support `?t=<seconds>` and `?pass=clay|wire` in the page so stills come from a URL.
- Test: render frame N twice in fresh pages → `frame_checks.py same` must pass.

**For the game itself** the same idea is a replay system: fixed-timestep simulation, one seeded RNG, record inputs per tick. Then a bug report is a replay file, playtests are repeatable, and trailer shots are captured by replaying a recorded run frame by frame at any resolution.

**One `timing.json`** drives picture, UI and sound, so they never drift:
```json
{ "fps": 60, "duration": 12.0, "loop": true,
  "beats": [
    { "id": "hook",   "t": 0.0,  "visible": "scooter already moving, lit, logo readable at phone size" },
    { "id": "impact", "t": 3.4,  "visible": "box lands, contact shadow", "sfx": "thud_click" },
    { "id": "reveal", "t": 6.8,  "visible": "title card, nothing overlapping", "sfx": "chime" },
    { "id": "seam",   "t": 12.0, "visible": "matches frame 0 pose and light" } ] }
```
**Frame 1 is the thumbnail.** Store pages, X and itch autoplay start muted on frame 1: it must be lit, moving and readable on a phone. Never fade in from black.

**Look before the full render:** clay and wireframe stills at every beat → one beat frame under three lighting setups side by side → a contact sheet (every beat plus frames around each cut, `frame_checks.py sheet`) → full render only once the sheet is clean.

**Sound from the same clock** (details in `tonejs-game-music`, `audio-design`): hits peak 1 frame after visual contact, never before; trim 80–120 ms of silence from stock clicks; impacts = low body under 80 Hz + short high click; duck music 8–10 dB on hits, back in ~0.2 s; one shared reverb. Trailers/social clips master to about -14 LUFS, true peak under -1 dBTP; the game itself uses `audio-design` targets. Export a spectrogram PNG so a reviewer can see the audio.

## 4. The agents

In Claude Code an agent is a markdown file in `.claude/agents/`, with its own model and effort in the frontmatter. Rules: each agent **owns** files and **must not touch** others'; the two that decide (planner, reviewer) think hard, glue work (encode, mix) runs on low effort. The author's setup: planner and reviewer `high`, builders `medium`, sound and editor `low`; on the raw API, put the low-effort glue agents on a cheaper model.

Game version of the roster:

| Agent | Owns | Must not touch |
|---|---|---|
| director | brief.md, DONE.md, timing.json, engine choice | scene code |
| gameplay | game code, input, physics | art files, audio |
| 3d-artist | models/, Blender scripts | render settings, audio |
| camera-light | lighting, materials, post effects, brand colour | timing, motion |
| animator | motion curves, rigs, camera moves | light, audio |
| sound | score and sfx code, audio/ | picture |
| editor | capture/render scripts, out/, encode | scene logic |
| reviewer | check script, reviews/ | everything it reviews |

```markdown
---
name: reviewer
description: Fresh-eyes review of builds, stills and videos with checks and blind A/B.
model: opus
effort: high
---
Owns check.py and reviews/. Never edits the game or the film.
Run check.py first. Report only the top 3 defects: frame/place | what you see | observed or inferred | smallest fix.
Compare old and new blind (don't read the builder's notes first). Keep the new version only if it clearly wins.
List what is frozen and what still needs a human eye.
```
Give numbers and rules, not adjectives: "hero fills at least 25% of frame width", "eyes and brows lead a head turn by 2–4 frames", "characters cheat 30° toward the camera", "faces read at 320 px". Springs (damping ratio) the author uses: 0.3 cartoon, 0.5 mascot, 0.6 props, 0.7 products, 1.0 text.

**The blind A/B rule** (from Anthropic's long dinosaur experiment, per the article): a fresh agent names the worst fake-looking thing, the builder fixes only that, then old vs new is compared blind and the change stays only if it wins. This stops round four from breaking what round two fixed.

**Draw on the frame:** circle the problem in red on a screenshot, add two words, send it back: "markup_r2.png has red notes on frame 148. Change only what's marked. Put the new version in out/r2/. Checks in DONE.md unchanged."

## 5. Measure what eyes miss

Newer models fixed most orientation and layout mistakes. Still needing a script: objects passing through each other between frames, brand colour, coplanar faces (z-fighting, blur streaks), encoding problems, and taste (frame 1, the joke, whether it looks real stays yours).

`frame_checks.py` (numpy + Pillow; exit 0 pass, 1 fail, 2 bad input):

| Command | Checks | Passes when |
|---|---|---|
| `probe still.png --target D97757 [--box …]` | median *lit* colour of the object vs the brand hex; prints the base-colour multiplier | distance ≤ 0.08 |
| `same a.png b.png` | same time rendered twice | mean diff ≤ 0.5 (0–255) |
| `seam frames/` | last→first jump vs normal frame steps | seam ≤ 90th percentile step |
| `flicker frames/` | frames that jump away and back (pop, z-fight, wrong state) | none found |
| `sheet frames/ out.png --every 10` | contact sheet with frame names | always (for looking) |

Tested 27 Dec 2026 on synthetic frames: identical renders passed and a 1% time shift failed `same`; a seamless loop passed and a loop stopped at 80% failed `seam` (7.63 vs p90 1.28); one out-of-order frame was caught by `flicker`; a flat brand-colour object passed `probe` and a slightly-off one failed with its multiplier.

Not in the script (write per project): a contact check (mesh points inside other bodies on every frame; in Blender with BVH trees, in three.js with three-mesh-bvh), a hit check (audio onsets vs timing.json, 0 to +1 frame late), and a decoded-file check (ffprobe: video and audio length equal within a frame, loudness).

Two rules from the author's notes: **fix colour in the material, not the light** (a warmer key tints everything); **never park hidden objects at the origin with motion blur on** (they streak across the frame before they appear).

## 6. Long runs

- Auto mode removes "Allow?" prompts; `/goal` keeps working until a **provable** condition: "check.py passes and out/trailer.mp4 exists with synced audio", not "make it epic".
- Give a time budget ("aim for about 60 minutes", or "final by 07:00"); the article reports this sped up long tasks. Let it think: early slow exploration is often the work.
- Walls in CLAUDE.md:
```markdown
## Long runs
- Own branch only. Dev servers on 127.0.0.1.
- Never stop a process or delete a file you didn't start/create.
- Stop when the same check fails 3 times; log what you tried.
- No paid API calls (asset generators, cloud renders) without my yes.
```

## 7. Debrief after every trailer, level or feature

Ask in the same chat, and approve the diff before it's written:
1. What wasted the most time?
2. At most 3 lines for CLAUDE.md or the agent that owns the problem.
3. One new check for check.py so it can't ship again.
4. Two CLAUDE.md lines that did nothing: delete them.

Add 3, delete 2, stay under 80 lines. Save a format that worked as a command in `.claude/commands/`.

## Tool gotchas that cost a round each

- **three.js r183+:** use `THREE.Timer` (call `timer.update()` each frame, then `getDelta()`; `timer.connect(document)` avoids a huge delta after a tab switch); `Clock` is deprecated. `PCFSoftShadowMap` was removed and falls back to `PCFShadowMap`. `WebGPURenderer`: `await renderer.init()` before the first render.
- **Blender 5.x scripts:** `Action.fcurves`/`groups`/`id_root` are gone (slotted actions: use `obj.keyframe_insert(...)`, or the action's channelbag for its slot, and bind `animation_data.action_slot`); the compositor tree is `scene.compositing_node_group` (was `scene.node_tree`); Principled inputs are `"Emission Color"` and `"Specular IOR Level"`; the article says the EEVEE id is back to `'BLENDER_EEVEE'`. Run headless with `blender -b --factory-startup -P script.py --python-exit-code 1` so a crash fails the run instead of exiting 0. Headless Cycles uses the CPU unless you enable the GPU device in the script.
- **FFmpeg in agent runs:** always `-nostdin` (or it can hang waiting for a key) and tag colour as bt709 (`-colorspace bt709 -color_primaries bt709 -color_trc bt709`) or colours shift between phones.
- **Screen recordings:** find the exact click frames with FFmpeg before animating a zoom; recordings lag the tap by a few frames.

## Ready prompts (fill the brackets)

**Three.js scene or menu background**
> Build [PLACE] as [one page / a module in this repo]. Three.js r187, 60 fps on a normal laptop, no external assets. Support ?t=<seconds> and ?pass=clay|wire for stills. Three rounds: fix the worst fake-looking thing, keep a change only if it wins a blind comparison. Make visuals look better. Aim for about 90 minutes.

**Trailer from a recorded run**
> Make a [20]-second trailer for [GAME] with Remotion. Facts are in ref/ (logo, title, store text). Capture shots by replaying replays/[run].json frame by frame at 1080p. Frame 1 lit and moving. timing.json drives cuts and sound. Contact sheet and blind review before the final render. -nostdin, bt709, -14 LUFS.

**Overnight run**
> /goal check.py passes and out/[file] exists. I want [SCENE/LEVEL] at a level a professional would respect. I won't be around, so make the creative calls yourself. Get a rough version working end to end first, then spend most of the time looking at it: render, zoom in, check back-to-back frames for flicker, fix the worst thing. When you think you're done, that's draft one: a fresh subagent critiques it as a picky expert, then take another full pass. Aim for about 3 hours. Tell me what is still weak and what you couldn't check. Make visuals look better.
