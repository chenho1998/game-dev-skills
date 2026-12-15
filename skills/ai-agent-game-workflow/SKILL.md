---
name: ai-agent-game-workflow
description: How to get a coding agent (Codex CLI, Claude Code) to build a game reliably — repo setup, instruction files, task size, verification. Use when starting a game repo meant to be built mostly by an AI agent.
---

# AI agent game workflow

Coding agents (OpenAI Codex CLI, Claude Code) can write most of a small web game, but only when the project gives them rails. "One evening, never coded" works for a toy; a game that earns money still needs the loop below.

## Tools

- **Codex CLI** (`openai/codex`): local terminal agent. Install `npm i -g @openai/codex` or `brew install --cask codex`; run `codex`, sign in with a ChatGPT plan or an API key. Reads `AGENTS.md`. Add MCP servers with `codex mcp add <name> -- <command>`.
- **Claude Code**: same role; reads `CLAUDE.md` and `.claude/skills/*/SKILL.md`. Add MCP with `claude mcp add`.
- **Blender MCP** lets either agent build and edit 3D scenes (see `blender-for-games`).

## Repo setup for agents

1. Put this skills folder in the repo (`.claude/skills/` for Claude Code; link or copy key rules into `AGENTS.md` for Codex).
2. Instruction file (`AGENTS.md` / `CLAUDE.md`), short:
   - stack + pinned versions (from `web-3d-game-stack`)
   - commands: `npm run dev`, `npm run build`, `npm run assets`, `npm test`
   - architecture rules: state outside React, mutate in `useFrame`, physics owns bodies, no objects created per frame
   - folder map: `src/game/` logic, `src/scenes/`, `public/models/` (optimised only), `raw-assets/`
3. Game design doc in `docs/` the agent can read: core loop, controls, win/lose, one level described in words.

## Task size and order

- One mechanic per request: "player capsule moves with WASD and jumps", then "camera follows", then "coins with sensor pickup", then "HUD". Each must run before the next.
- Grey-box first (boxes and capsules), real art last. Art changes shouldn't touch gameplay code.
- Ask for tunable numbers in one `config.ts` (speed, jump, gravity) so feel can be tuned without the agent.

## Verify every step

- Run it. Agents can't feel game feel; you must play each step.
- Ask the agent to add `<Physics debug>`, an fps counter (drei `<Stats>`/`<Perf>` from r3f-perf) and a `?debug` URL flag.
- Ask for a production `npm run build` and test it on a weak laptop and a phone.
- Commit after every working step so a bad change is one revert away.

## Shipping a web game

Host the static build on itch.io, GitHub Pages, Netlify or Vercel. itch.io handles payments and "pay what you want" for HTML games. A Steam release needs a desktop wrapper (Electron/Tauri) and the Steam fee.

## Reality check on viral "one evening, $1,500" posts

Treat income claims as marketing. A reply on the source post said the video looks like the commercial game *Where Winds Meet*. The tools are real and free; the result depends on design, art, testing and marketing.
