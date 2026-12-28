---
name: prototype-fast
description: Prototype a game idea in hours, not weeks, and decide honestly whether to keep it - a one-page BRIEF.md with the question the prototype must answer, only the core verb made real (grey boxes for everything else), a time box, a playtest with someone else, and a keep / kill / retune decision written down. Also how to grow a kept prototype into a vertical slice. Use at the start of any new game idea (tofu dodge, memory shooter, new mini games) or when a project has lost its fun.
---

# Prototype fast

A prototype is an experiment that answers one question: **is this fun enough to build?** Everything that doesn't help answer it is waste, however nice it looks.

## 1. Write BRIEF.md first (10 minutes)

```markdown
# Brief: Tofu Dodge
Question: is dodging a knife by tilting a wobbly tofu fun for 2 minutes?
Core verb: tilt left/right (tofu squashes and slides)
One-line loop: knives fall in patterns -> tilt to dodge -> survive longer -> faster patterns
Time box: 3 hours to playable, 1 hour of tuning
Fake: art (grey cube + red lines), menus (none), sound (2 placeholder beeps), scoring (a timer)
Success looks like: a tester asks for "one more go" without being asked; median run > 45 s after 3 tries
Kill if: dodging feels random, or the best strategy is standing still
Platform: web (Vite + three.js or canvas), keyboard + touch
```
The **question** and **success / kill** lines are the point. Write them before coding so the decision can't drift to "it's pretty, let's keep going".

## 2. Only the verb is real

Spend the time on the thing the player does every second: its controls, timing, response and feedback (`game-feel` tier 1). Everything else is a stand-in:
- Grey boxes and primitive shapes; one colour for "danger", one for "good".
- No menus: the game starts when the page loads, `R` restarts.
- Tuning values in one object at the top of the file (or a debug panel such as `lil-gui` / `leva`) so you can change speed, gravity and spawn rate while playing.
- Fake the systems around the verb: a timer instead of scoring rules, three hand-placed patterns instead of a generator.
- Use the tools you're fastest with, even if the final game will use others.

```ts
const TUNE = { tiltSpeed: 7, wobble: 0.35, knifeEvery: 0.9, knifeSpeed: 9, speedUpEvery: 15 };
```

## 3. Time box it

Set a timer for the brief's time box. When it rings, stop building and playtest whatever exists. A prototype that "needs one more day" usually means the verb isn't fun yet, and more features won't fix that.

## 4. Playtest with someone else

You're the worst judge of your own prototype. Give it to one or two people with no explanation beyond the controls, and watch:
- Do they understand what to do within 30 seconds?
- Do they play again without being asked?
- What do they try that the game doesn't support (that's a feature idea)?
- When do they stop, and what do they say?
Write it down straight after: times, quotes, moments of delight and confusion. Agents can run the same path for bugs (`web-game-playtest`), but fun needs a person.

## 5. Keep, kill or retune: write the decision

```markdown
## Decision (2026-12-28)
Result: median run 38 s after 3 tries; 2 of 3 testers replayed unprompted; standing still worked in pattern B.
Decision: retune once (remove pattern B, add a slight drift) and test again tomorrow.
```
- **Keep**: it met the success line. Move to a vertical slice.
- **Retune**: close, with one clear reason it missed. Allow one or two retune rounds, each with its own test.
- **Kill**: it hit a kill condition, or two retunes didn't move it. Keep the brief and notes in an `ideas/` folder; killed prototypes often donate a mechanic to a later game.

## Growing a kept prototype: the vertical slice

A vertical slice is a short stretch of the game (one level, one round, the first 5 minutes) at near-final quality in every discipline: art, sound, UI, feel, onboarding. It tests whether the *finished* game will be good and gives you something to show.
1. Rewrite rather than extend the prototype code if it was hacky; the prototype answered its question, it doesn't have to survive (`ai-agent-game-workflow` for a clean repo setup).
2. Lock the art direction on one hero asset (`create-game-assets`, `game-art-style`).
3. Build the slice end to end: title → play → result → play again.
4. Playtest it with new people; measure the same success line as the prototype plus first-session retention signals (`game-launch-playbook`).

## Gotchas

- Don't prototype two questions at once ("is the dodge fun *and* does the shop work?"); one question per prototype.
- Juice can make a weak verb look fun in a GIF; test with juice off once.
- "Players will like it once there's progression" is a retune hypothesis, not a reason to keep a verb nobody enjoys.
- Keep each prototype in its own folder or repo with its BRIEF.md and decision, so you can find what was tried.

Related: `game-loop` (an agent building a full small game from a prompt), `game-feel`, `game-idea-research`, `game-docs`, `web-game-playtest`, `ai-agent-game-workflow`.
