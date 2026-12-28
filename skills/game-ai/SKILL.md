---
name: game-ai
description: Game AI architecture - choosing between a state machine, behaviour tree, utility AI or GOAP for a character, senses (sight cone, line of sight, hearing events), steering (seek, arrive, flee, separation with a force budget), and pathfinding (A* on grids or graphs vs an engine navmesh). Tested TypeScript A*, FSM, senses and steering included. Use when designing enemies, NPCs, traffic, customers or bots.
---

# Game AI

Good game AI is readable and fair, not smart. The player should be able to tell what an enemy is doing and why, and beat it by learning it.

## Pick the decision model

| Model | Best when | Gets hard when |
|---|---|---|
| **State machine (FSM)** | 3–8 clear modes (patrol, chase, search, flee); most enemies, traffic, a boss phase | many states all need the same exit (hit, stun) → use outside requests (see `agents.ts`) or a hierarchy |
| **Behaviour tree** | ordered plans with fallbacks ("open door, else find key, else wait") and many designers editing | it's used to pick between many equal options → utility |
| **Utility AI** | choosing the best of many options by score (which customer to serve, which job a villager does) | scores need tuning; give designers a debug view |
| **GOAP / planners** | NPCs combine actions in new orders to reach goals | rarely worth it in small games; hard to debug |

Most games combine them: a utility or FSM layer picks *what* to do, a behaviour tree or plain code does *how*. See `ai-behavior-trees-utility-ai` for trees and utility.

## Files here (TypeScript, tested)

- `astar.ts`: generic `astar(graph, start, goal)` with a binary heap, `maxExpand` to give up, and `gridGraph(w, h, walkable, { diagonal, cost })` with no corner cutting.
- `agents.ts`: `Fsm` (enter/update/exit, outside `request()`, transition log), `canSee` (range, cone, line of sight), `Hearing` (gameplay posts noises; agents ask what they heard), steering `seek`/`arrive`/`flee`/`separate` and `combine` (priority under a budget).
- `ai.test.ts`: `node ai.test.ts`.

Tested 28 Dec 2026: A*'s path cost equalled Dijkstra's on 338 random weighted grids (4- and 8-way) while expanding 68% as many nodes; the FSM ran patrol → chase → search → patrol and an outside stun; sight was refused outside the cone and behind a wall; `arrive` settled on the target with no overshoot. Two bugs were found by the tests and fixed: stale heap entries were being expanded twice (now skipped with a closed set), and steering oscillated until the velocity change was divided by a response time.

## State machine rules

- One state active; each state decides its own exit in `update`, outside events (`hit`, `stunned`, `level ended`) come in with `request()` and win.
- Transitions happen once per tick, at one place, so `exit` and `enter` always pair up.
- Keep the transition log in debug builds and show the current state above the agent's head. Most "AI bugs" are visible instantly that way.
- Add a minimum time in a state (or cool-downs) so agents don't flicker between chase and search on the edge of sight.

## Senses

- **Sight** = range + cone + line of sight (a raycast). Check it a few times a second, not every frame, and stagger agents.
- **Hearing**: gameplay calls `hearing.post({ at, loudness, time, kind })` for horns, gunshots, footsteps; loudness is how far it carries. Agents ask `heardBy(position, now)`. Never make each agent poll every sound source.
- **Memory**: store "last seen at" and "time last seen", and search there before giving up. A guard that forgets instantly feels stupid; one that never forgets feels unfair.
- Give the player tells: a "?" when an enemy hears something, "!" when it sees you, a short delay before it acts.

## Steering

Each behaviour returns the change in velocity it wants. Divide by a response time (0.1–0.3 s) to get an acceleration, then `combine(maxAccel, avoid, separate, goal)` spends the budget in priority order, so avoiding a wall can't be outvoted by chasing the player. `arrive` slows inside `slowRadius` so agents stop instead of orbiting. For crowds add `separate` from neighbours (use a spatial grid to find them, not all-pairs).

## Pathfinding

- **Grid A\*** for tile games, small maps and procedural levels (also the connectivity check in `procedural-gen`). Manhattan heuristic for 4-way, octile for 8-way. Higher cell costs (mud, roads for pedestrians) bend paths without blocking.
- **Navmesh** for 3D levels: Unity `unity-navmesh`; on the web, `recast-navigation-js` (WebAssembly build of Recast/Detour) or `three-pathfinding` for simple meshes.
- **Waypoint graphs** for traffic and pedestrians on roads: A* over intersections, then follow lanes with steering.
- Path in the background or spread over frames when many agents re-path; cache paths to common goals (flow fields when hundreds of agents share one goal).
- Smooth grid paths by skipping waypoints that have line of sight to a later one ("string pulling").
- `maxExpand` returns `null` for unreachable or too-far goals instead of freezing the frame; treat `null` as "can't get there" in the decision layer.

## Difficulty and fairness

- Tune with numbers the player can feel: reaction delay, aim error, view range, how long they remember. Not hidden health bonuses.
- Limit how many enemies attack at once (an "attack token" pool): crowds feel fair when two attack and the rest circle.
- Rubber-banding (AI speeds up when behind) is fine in racing if it's mild and never lets the AI cheat past physics.

## Check it

- Unit tests for decisions and paths (like `ai.test.ts`); a debug overlay in the game (state, path, sight cone, last seen point); a playtest where you only watch the AI for a minute and write down every move you couldn't explain.

Related: `ai-behavior-trees-utility-ai`, `unity-navmesh`, `procedural-gen`, `game-feel` (tells and reactions), `three-mesh-bvh` (fast line-of-sight raycasts on the web).
