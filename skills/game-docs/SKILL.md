---
name: game-docs
description: Keep a game's design and technical docs small, current and useful to both people and coding agents - a one-page GDD, an ARCHITECTURE file, one design note per feature (rules, numbers, edge cases), a dated decision log, one home per fact, and check_docs.py to find missing sections, broken links, leftover TODOs and numbers that disagree between files. Templates included. Use when starting a game project, before handing work to an agent, or when docs and game have drifted apart.
---

# Game docs

Docs exist so that you, a collaborator or an agent can make the next change correctly without asking. That means short, specific and current, not complete. A 2-page GDD that's true beats a 40-page one nobody updates.

## What to write, and when

| File | Write it | Holds |
|---|---|---|
| `docs/GDD.md` | after the prototype is kept (`prototype-fast`) | what the game is: pitch, loop, controls, goals, progression, scope |
| `docs/ARCHITECTURE.md` | when the first real code lands | how it's built: stack, folders, state, budgets, tests, release |
| `docs/features/<name>/design.md` | before building each feature | its rules, numbers and edge cases |
| `docs/DECISIONS.md` | every time a choice is made that someone could later question | date, decision, why, what else was considered |
| `AGENTS.md` / `CLAUDE.md` (repo root) | with the first agent task | how to run, test and check the game; links to the files above (`ai-agent-game-workflow`) |

## Rules

1. **One fact, one home.** A number or rule lives in exactly one file; others link to it. Two copies drift: `check_docs.py` flags the same named value with different numbers in different files.
2. **Numbers in data, docs point to them.** Once tuning lives in a config or ScriptableObject, the doc says "see `config/vehicles.json`" rather than repeating the values.
3. **Write rules as testable sentences**: "An order fails when its timer reaches 0, even mid-delivery" rather than "orders have time limits".
4. **Every feature lists its edge cases**: what happens on crash, quit, disconnect, zero money, full inventory, two things at once. That's where bugs live, and where agents guess wrong.
5. **Mark what's proven.** Next to a claim, note how you know: `(playtest 2026-12-20, 5 players)` or `(not tested)`.
6. **Delete what's dead.** Cut features from the docs when they're cut from the game; history lives in git and the decision log.

## Templates

**GDD.md**
```markdown
# <Game name>
## Pitch
One or two sentences: who you are, what you do, why it's fun.
## Core loop
The 10-60 second loop, then the session loop, then the long loop.
## Controls
Per platform (keyboard, touch, pad).
## Goals and failure
How you win, lose, score; what a good run looks like.
## Progression
What unlocks, when, and why the player cares.
## Scope
In for 1.0 / later / never. Target platforms, session length, price model.
```

**ARCHITECTURE.md**
```markdown
# Architecture
## Stack
Engine or libraries with versions (link web-3d-game-stack or the Unity version).
## Structure
Folders and what lives where; the main modules and who talks to whom.
## Data and state
Where game state lives, how it's saved (save-systems), content as data.
## Performance budget
Target devices, fps, draw calls, memory, download size.
## Testing
Commands to run tests and checks; what CI runs.
## Build and release
How to build each platform and where it's published.
## Open questions and risks
```

**features/<name>/design.md**
```markdown
# <Feature>
Why it exists in one line (which player problem or goal).
## Rules
Numbered, testable sentences.
## Numbers
Values or a link to the data file; units always.
## Edge cases
What happens when ... (each with the expected result).
## Done when
How we'll know it works: tests, playtest result, metric.
```

**DECISIONS.md**
```markdown
| Date | Decision | Why | Alternatives |
|---|---|---|---|
| 2026-12-20 | Unity for Tapau Run | phone performance and Humanoid retargeting | three.js (lighter, but no animation retargeting) |
```

## Check the docs: `check_docs.py`

```bash
python check_docs.py docs/            # --strict also fails on warnings
```
Reports missing GDD and ARCHITECTURE sections, features without a `design.md` or without Rules / Numbers / Edge cases, decision rows without a date, broken relative links, TODO/TBD/FIXME counts, and named values ("max speed", "base tip", "starting coins"…) that appear with different numbers in different files. Exit 1 on problems.

Tested 28 Dec 2026 on a fixture docs folder: it found the missing Scope and Performance budget sections, an empty feature note, a broken link, an undated decision, a TODO, and "max speed" written as 12 m/s in the GDD but 14 m/s in the delivery feature note.

## Working with agents

- Point the agent at the feature's `design.md` in the task, not the whole GDD.
- Ask the agent to update the feature note in the same change as the code ("docs and code in one commit"), and run `check_docs.py` in CI.
- When an agent asks a question the docs should have answered, add the answer to the right file.

Related: `ai-agent-game-workflow`, `game-engineering-rigor`, `prototype-fast`, `game-loop`.
