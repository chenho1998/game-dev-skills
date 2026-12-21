---
name: game-engineering-rigor
description: Work like a careful senior engineer on a game codebase (poteto's pstack, adapted for games). Pick a playbook for the task (bug, feature, prototype, refactor, investigation), name the data shape before code, reproduce before fixing, prove the change on the real build, and check what else it could break. Use for any non-trivial change to Snorefire, Last Chamber, Kitten Boom, Tapau Run or a web 3D game, and whenever an AI agent writes game code.
---

# Game engineering rigor

Go deep before going fast: less code, every line traced to evidence, every claim proved on the running game. Start each task by restating the goal and the smallest change that meets it.

## Pick the playbook

| Task | Playbook |
|---|---|
| Something is broken (desync, stuck turn, physics jitter, crash) | Bug fix |
| New mechanic, card, mode, screen | Feature |
| "Which feels better?" (layout, juice, timing, art style) | Prototype |
| Cleanup with no behaviour change | Refactor |
| "How does X work / why is it like this?" | Investigation (read-only, no code change) |
| Slow frame, long load, big bundle | `game-perf-measurement` |
| Big multi-part change, or work left running unattended | Multi-phase plan |

### Bug fix

1. **Reproduce it yourself** on the real surface: the browser build with Playwright (`game-playtesting`, `web-game-playtest`), a Unity play-mode test, or a script that calls the game logic. Ask the user only for what the harness truly can't reach. If it won't fire, synthesize the trigger: seed the RNG, force the card order, drop the frame rate, add a second client.
2. **Binary-search the cause.** List the hypotheses, take the split that removes the most, get runtime evidence (logs, state dumps, a replay of the inputs), eliminate. Don't guess; instrument and read the state as it runs.
3. **Fix the root cause**, the first place the game did something wrong. If the bad state should never exist (a player with -1 cards, two turns at once), a clamp or guard where it surfaced hides the bug; find what produced it. Fix every place with the same fault.
4. **Failing check first.** When a cheap test exists (pure rules function, reducer, seeded shuffle), write the test, see it fail for the right reason, then fix. Skip it when the test would need a brittle harness; use the repro script instead. A bad test is worse than none.
5. **Verify on the same surface.** The original repro now passes. "Inconclusive" or "passes in unit tests only" is not a pass.
6. Commit the failing repro before the fix so history shows both. Report: what broke, root cause, fix, the before/after repro output.

### Feature

1. Read the code the feature touches.
2. **Name the data shape first** (see Model the domain below), then the function signatures and module layout, before any logic.
3. Split the work: what must happen first, what can run in parallel (separate files or layers), what state is shared. Avoid two agents or systems writing the same state; split it rather than locking it.
4. Build in small units that each end in a check (a test, a playtest step, a screenshot), and commit each.
5. When several shapes are valid, build 2–3 and compare instead of arguing.
6. Verify on the running game. Report what you built, what you chose and why, and open decisions.

### Prototype

The one place where speed beats polish. The prototype is a throwaway instrument for one decision.
1. Name the decision (which dice animation, which card density, which camera, how long the revolver spin lasts). No decision, no prototype.
2. Build in a scratch folder, not in the game source, with the lightest stack that shows it: plain HTML/JS or a tiny scene.
3. Put the variants **behind one switcher** (keys 1–3 or buttons), each labelled, so they can be felt back to back.
4. Capture evidence: screenshots or a short GIF per variant, measured timings.
5. Hand over the decision plus the scratch path. The real build then follows Feature. Say plainly the prototype is throwaway.

### Refactor

Behaviour stays the same; prove it with the same tests and playtest before and after. Delete dead code and old paths first, then build on the simpler base. Migrate every caller to the new API and delete the old one in the same change; no compatibility layers left behind.

### Multi-phase plan

Break into phases that each end in a playable, verified state. Keep a decision log (`decision.tsv`: what, why, evidence, result) so the work can be reviewed after stepping away. Converge on the target design; don't keep throwaway in-between states alive.

## Principles (game examples)

**Shape the code**
- **Laziness.** Smallest change that solves it. Bias to deletion. No layer, manager class or event bus until two real users need it.
- **Model the domain.** A state machine for game phases (`lobby → dealing → turn → resolve → gameOver`) instead of booleans like `isDealing && !isPaused`. Cards and dice faces as data rows plus one effect interpreter, not an if/else per card. A second boolean that must stay in sync with the first is the warning sign.
- **Make illegal states unrepresentable.** Typed unions for actions and phases; parse network messages and save files at the boundary, trust internal types after that.
- **Boundaries.** Validation and error handling at the edges (network, save/load, input, config). Game rules stay pure functions: `(state, action) → state`. That makes them testable, replayable and safe for multiplayer.
- **Idempotent operations.** Reconnects, retries and double-clicks must land in the same state: action ids, "apply once" checks, saves written to a temp file then renamed.
- **Experience first.** Three polished mechanics beat ten rough ones. Feedback, transitions and error states are part of the feature, not a later pass.
- **Exhaust the design space** for a new interaction with no precedent: prototype 2–3, then pick.
- **Build the lever.** For repeated work (100 card definitions, balancing runs, asset renames) write the script or generator, not the edits. The script is what a reviewer reruns.

**Prove it**
- **Prove it works.** Run the game and look at the real thing. "It compiles", a self-report or a cached screenshot doesn't count. When a check fails, suspect the check before the game.
- **Test behaviour, not implementation.** Assert what a player or caller can see (who won, cards in hand, score) through the public API. A test that still passes when you break the rule proves nothing; one that fails when only internals change is pinned to the code.
- **Attack the premise.** Two fixes on the same assumption failed? Write the assumption down and test it directly before a third.
- **Explain the number.** Every perf claim gets the `game-perf-measurement` checklist.

**Work with agents**
- **Never block on the human** for reversible work: try it, show the result. Always pause for the irreversible: deploys (Snorefire's main auto-deploys to Render), force-pushes, deleting saves or player data, store submissions.
- **Encode lessons in structure.** The second time an agent makes the same mistake, turn the rule into a type, a lint whose message names the fix, a test, or a script. Docs last. Keep a table in AGENTS.md / CLAUDE.md of rule → what enforces it.
- Say no when it's the right answer. A recommendation is a judgment, not agreement.

## Before merging: blast radius

Listing callers is not the job. Find what grep won't show.
1. Read the diff, including behaviour it changes without saying so.
2. Find **the one fact the change is safe because of** ("this only runs on the host", "the shuffle seed is unchanged so replays still match").
3. Look where grep stops: save-file and network message formats, other clients on an older build, Unity serialized fields and prefabs, animation event names, asset names that code looks up, timing (frame order, `useFrame`, `FixedUpdate`, await order).
4. **Prove that fact by running code**: a small script or test calling the real function. A convincing write-up without proof counts as unproven.
5. Hand back: what changed, the safety fact (proven or unproven), real risks with file:line, what you cleared, and the cheapest test that would catch the real bug.

## Reply format

Short plain sentences. Lead with what changed for the player or developer. Label each claim measured, inferred or guess. Never hand the human a check you could run yourself.

Related: `game-verification-harness` (drive the real game), `game-perf-measurement`, `game-playtesting`, `ai-agent-game-workflow`, `card-game`.
