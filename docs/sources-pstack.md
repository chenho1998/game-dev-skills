# Sources: pstack (engineering rigor)

Origin: Chen asked on 21 Dec 2026 to review pstack from GitHub. pstack is Lauren Tan's (poteto) skill set, maintained in [cursor/plugins](https://github.com/cursor/plugins/tree/main/pstack) (MIT, © 2026 Lauren Tan). Read at commit `6e5454d` (20 Dec 2026). The many GitHub repos named pstack (backnotprop/pstack, michael-denyer/pstack-claude, open-pstack and others) are ports or mirrors of it for other agents; the upstream was read instead. Not to be confused with `peadar/pstack`, the Linux stack-trace tool.

No files were copied. The three skills here are rewritten for games, keeping the method and dropping the Cursor-specific parts.

| pstack part | Became |
|---|---|
| poteto-mode: bug fix, feature, prototype, refactoring, investigation, multi-phase plan playbooks | game-engineering-rigor, playbooks |
| 23 principles (laziness, model the domain, boundaries, idempotent, experience first, prove it works, test behaviour, attack the premise, encode lessons) | game-engineering-rigor, principles with game examples |
| blast-radius, tdd, correct | game-engineering-rigor, bug fix step 4 and "before merging" |
| benchmark-checklist, perf-issue and hillclimb playbooks, show-me-your-work | game-perf-measurement |
| create-verification-skill, maintain-verification-skill | game-verification-harness |

## Left out on purpose

- Model routing per role, review panels across vendors, `/setup-pstack`, subagent spawning rules (tied to Cursor and specific models)
- PR babysitting, shipping stacks, worktree cleanup, Bugbot and Cursor automations (`benny`)
- Formal verification and TLA+/Lean (`statechart`, `create-formal-verification-skill`): too heavy for these games
- Writing skills (`unslop`, `technical-writing`, `no-prose`), catch-up videos (`ketchup`), `automate-me`, `make-bot-ui`, `teach`, `reframe`, `typescript-best-practices`: not game-specific
- Visual parity playbook: kept only the idea (baseline screenshots, diff not eye) in spirit; no game here migrates UI pixel-for-pixel yet
