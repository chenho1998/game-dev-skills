---
name: game-engine-choice
description: Pick the engine before line one - three.js/React Three Fiber, PlayCanvas, Babylon.js, Godot, Bevy or Unity - by what the game needs (browser vs native, team skills, physics, editor, AI-agent support). Includes what an AI agent can drive in each (MCP bridges, llms.txt docs) and the traps of each. Use when starting a new game or when a game outgrows its current engine.
---

# Choosing a game engine

Chen's current games: card/party games in the browser (DOM/canvas, `web-2d-game-motion`), 3D web games on three.js + React Three Fiber (`web-3d-game-stack`), Tapau Run in Unity. Default to those. Switch only when a row below is a real need, not a curiosity: a mid-project engine change usually costs more than it saves.

## One-line picks

| The game needs… | Pick | Why |
|---|---|---|
| 2D cards, dice, menus, party games in a tab | DOM/canvas + Motion/Konva | no 3D engine needed; fastest load |
| A 3D world people open in a browser, written mostly in code by an agent | **three.js + R3F** (+ drei, Rapier) | biggest ecosystem and most AI training data; you pick each piece |
| Browser 3D with a visual editor, many artists, or Gaussian splats | **PlayCanvas** | hosted editor + engine, WebGPU/WebGL2, strong splat support |
| Browser 3D with batteries included (physics, audio, GUI, inspector) | **Babylon.js** | one package does it all; good for people who don't want to assemble libraries |
| A native desktop/mobile/console-style game, free, with an editor | **Godot 4** | small download, scenes and nodes, GDScript or C#, web export too |
| Thousands of simulated things in Rust, code-only | **Bevy** | ECS and Rust speed; expect breaking changes |
| Mobile 3D with stores, ads, big asset store (Tapau Run) | **Unity 6 LTS** | already in use; MCP bridge and copied Unity skills here |
| Open worlds, realistic humans, film-quality light | Unreal (not covered here) | heavy; its MCP ships with the editor |

## Each engine in brief

**three.js (r187) + React Three Fiber 9.** A renderer, not an engine: you add physics (Rapier), particles (three.quarks), audio (Tone.js or Web Audio), UI (React DOM). Pin `three` 0.182–0.187 while using `postprocessing` and three.quarks. `THREE.Timer` replaces the deprecated `Clock`; `PCFSoftShadowMap` was removed (falls back to `PCFShadowMap`); with `WebGPURenderer`, `await renderer.init()` before the first frame. Skills: `web-3d-game-stack` and its sub-skills, `drei-game-helpers`, `three-quarks-vfx`, `tonejs-game-music`.

**PlayCanvas (engine 2.x, MIT).** `npm i playcanvas` or `npm create playcanvas@latest`. Entity-component model (`entity.addComponent('render' | 'camera' | 'light' | 'rigidbody' …)`), `app.on('update', dt => …)`. Prefers WebGPU with WebGL2 fallback; clustered lighting, post effects (bloom, SSAO, TAA), GPU particles, ammo.js physics, state-based animation, gamepad input, 3D positional sound, glTF + Draco/Meshopt/Basis streaming. For agents it publishes `llms.txt` indexes of its guides and API: point the agent at those instead of letting it guess. The hosted editor is a separate service with its own account and terms.

**Babylon.js (9.x, Apache-2.0).** Full engine: PBR materials, physics (Havok plugin), spatial audio, GUI, node material editor, Inspector for live debugging, Playground for quick tests. Use the ES module packages (`@babylonjs/core`) so the bundle tree-shakes; the CDN builds are for learning only.

**Godot 4 (MIT).** Scenes made of nodes, signals, GDScript (Python-like) or C#. Exports to desktop, mobile and web. Godot MCP (Coding-Solo/godot-mcp, `claude mcp add godot -- npx @coding-solo/godot-mcp`) lets an agent launch the editor, run the project in debug mode, read its console output, create scenes and add nodes, and fix UID references (4.4+). The full Godot skill set lives in awesome-gamedev-agent-skills (not copied here).

**Bevy (Rust, MIT/Apache-2.0).** Data-driven ECS, fast, compiles to WebAssembly. Early stage: a release with breaking API changes about every few months, sparse docs. Agents often write code for an older Bevy: pin the version in `Cargo.toml` and have the agent read that version's examples (`git checkout` the release tag) before writing systems. Turn on its fast-compile setup.

**Unity 6 LTS.** Tapau Run. Agent bridge: `unity-mcp`. Code patterns: the copied `unity-*` skills.

## How to decide in 15 minutes

1. Write the one sentence the game is ("deliver food on a scooter through a Malaysian city on phones").
2. Mark hard needs: platform (tab, phone store, Steam), physics depth, number of moving things, who makes art, offline or online multiplayer.
3. Pick from the table; if two fit, build the same 30-second test scene (move a character, collide, one effect) in both with the agent, and compare frame time on the weakest target device and how many fixes the agent needed.
4. Record the choice and the reason in the game repo's design doc (`game-docs`) so later agents don't drift to another engine.

## Traps

- Mixing engines in one game (three.js menus inside a Babylon game) doubles everything; don't.
- A "single HTML file" three.js world is fine for a jam or a demo; split it into modules before it passes a few hundred lines.
- Engine MCP bridges can run arbitrary code inside the editor; keep the project in git and read risky commands first.
