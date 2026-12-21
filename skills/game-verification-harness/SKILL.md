---
name: game-verification-harness
description: Generate a per-game verify skill (verify-<game>) that tells any agent how to launch the game, check it's healthy, drive it like a player, capture proof and clean up, plus a feature map of what to test. Adapted from poteto's pstack create-verification-skill. Use once per game repo (Snorefire, Last Chamber, Tapau Run, arcade) so every later change can be proved on the real build.
---

# Game verification harness

Every game repo needs a scripted way to run the real game and prove behaviour. This skill writes that as a skill inside the game repo (`.claude/skills/verify-<game>/`), read cold by the next agent mid-task. `game-playtesting` is the play-and-report loop; this is the per-repo setup it runs on.

## 1. Learn the repo (ask the user only what you can't see)

- **Surface:** browser game (canvas/WebGL/DOM), multiplayer server plus clients, Unity desktop/mobile build, CLI tool.
- **Run:** the repo's own dev/start command, ports, env vars, seed data. Multiplayer: how to start the server and two or more clients.
- **Drive:** existing Playwright/Cypress specs or Unity test runner first. Otherwise Playwright for web (DOM buttons by role/label; for canvas, a debug hook such as `window.__game` that exposes state and test actions), Unity play-mode tests or DeskDive on a test machine for Unity builds.
- **Observe:** screenshots, short GIFs, console logs, state dumps from the debug hook, network messages, save files.
- **Isolate:** can two instances run side by side (ports, rooms, save folders)? If not, say so and never drive the user's own session.
- **Determinism:** a way to fix the RNG seed and the deal so a bug repeats.

If the game doesn't build or start, fix that or report it precisely before generating anything.

## 2. Write the skill

`.claude/skills/verify-<game>/SKILL.md` with frontmatter (`name`, `description` naming the game, surface and when to use it) and real commands from this repo, no placeholders:

- **Launch:** exact command and how to tell it's ready (a log line, the lobby screen visible, a ready flag on the debug hook). Reach a playable state from an empty save. Include teardown.
- **Doctor:** one read-only check that the instance is worth driving: server up, right build, port ours, clients connected.
- **Drive:** the recipe with real selectors, debug-hook calls or test commands. Prefer stable handles (ARIA labels, data-testid, hook functions) over screen coordinates.
- **Evidence:** what proves a change: drive the real player path (not internal setters), capture the action and the resulting state, check side effects (score saved, message reached the other client), keep proof files in a named folder.
- **Cleanup:** stop only what the run started (by its own process id), delete scratch rooms and saves, keep the evidence.
- **Helpers:** any script shipped is executable and its command is shown in the skill.

## 3. Seed the feature map

`.claude/skills/verify-<game>/features/README.md` plus one file for each of the top 3–5 player-facing features (join a room, deal, take a turn, win/lose, settings, save/load). Each file: what it is, how a player reaches it, how to drive it, what proves it works, known flaky spots.

## 4. Prove the generated skill

Run it end to end once: launch, doctor, drive one feature, capture evidence, clean up, then confirm the evidence still exists. Fix what fails and run cleanup after every failed try.

## 5. Keep it honest

When features change, update the matching feature file in the same change. Every so often, drive each mapped feature once and fix the map where it's wrong.

Related: `game-playtesting`, `web-game-playtest`, `game-engineering-rigor`.
