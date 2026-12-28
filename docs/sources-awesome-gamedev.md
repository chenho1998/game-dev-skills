# Sources: Unity, systems, card games and shipping skills

## History

- 16 Dec 2026: Chen shared gamedev-skills/awesome-gamedev-agent-skills (Apache-2.0). 24 of its skills were copied in unchanged (commit 70affc7; game-loop refreshed to 2edd54a on 22 Dec).
- 28 Dec 2026: Chen asked for them to be rewritten as our own ("Rewrite them too"). All 24 folders and `third_party/awesome-gamedev-agent-skills/` were removed and replaced by skills with the same names, written from scratch. Only the list of skills and their topics was looked at; the upstream text, code and examples were not reused. A 7-word phrase comparison against the old copies found at most 1.4% overlap per skill, all of it API boilerplate (`using UnityEngine; ...`) or a few generic phrases that were reworded.
- The new versions are aimed at Chen's stack: Unity 6 (6.3 LTS) for Tapau Run, TypeScript for web games, and the card and party games. The old copies leaned on Godot examples.
- The old copies remain in this repo's git history before this rewrite.

## Tests (28 Dec 2026)

TypeScript files were run with Node 22.24 (type stripping) and type-checked with `tsc --strict` (TypeScript 5.9). Python scripts were run with Python 3 (Pillow 13 for `asset_tool.py`). Fixtures were built for each checker. Several tests failed first and found real bugs, which were fixed; those are noted below.

- unity_check.py: results on 3-test XML with 1 failure + empty XML → failure with file:line, 'no tests ran', exit 1; project fixture → missing .meta, orphan .meta, missing local package, unpinned git package, test asmdef found, exit 1; non-project → exit 2
- build_size.py log: synthetic Unity Build Report (new vs old) → categories, largest 3, grew list (8k skyline new +21.3 MB), over 150 MB budget by 14.3, exit 1. scan: fixture project → 8192 texture over 2048 limit (default platform), Android-overridden texture not flagged, Read/Write mesh, PCM decompress-on-load WAV, Resources+StreamingAssets listed, exit 1
- procedural-gen sweep.test.ts (node 22): pinned mulberry32 outputs; 70/25/5 table within 1% over 100k; bag; rooms/bsp/caves 500 seeds each deterministic + one connected region + floor ratio bounds. First run failed: caves seed 6 floor 0.20 -> added reject-and-retry; 104/500 seeds retry. tsc strict OK
- game-ai ai.test.ts: A* path on handmade map; A* cost = Dijkstra on 338 random weighted grids (4- and 8-way), 68% of the expansions; first run found stale-duplicate expansions -> closed set added; FSM transitions incl. outside request; sight cone/LOS; hearing memory; arrive settles at target (first try oscillated: steering needs a response time -> documented). tsc strict OK
- ai-behavior-trees bt.test.ts: scripted world; reactive selector halts patrol when attack starts; cooldown limits shots; flee pre-empts and stops when hp recovers (first version's memory sequence never re-checked hp -> made sequence reactive, added sequenceMem); timeout halts an endless chase; sequenceMem doesn't re-tick walk; utility picks take order / charge / eat, stickiness keeps current on near tie (0.506 vs 0.450) but a clear winner takes over. tsc OK
- card-game cards.test.ts: determinism; Poke→Block→Block chain on the stack resolves LIFO, poke lands; trigger on damage; 2000 4-player bot games: card count invariant every turn, every game ends, seat win rates 26.4/24.1/25.0/24.4%, median 40 turns. tsc OK
- save-systems save.test.ts: round trip; v1→v3 migration keeps player settings; newer-version save refused and file kept; main save truncated at 32 points always recovers backup; hand-edited coins detected by checksum; throttled autosave count. tsc OK
- game-feel feel.test.ts: trauma shake big/small x12.5, decays <1 s; two overlapping 80 ms hit-stops freeze 5 frames (extend not stack); spring peak 1.093 vs 1.092 at 144/30 fps; approach() identical at 30/144 fps while naive lerp differs (9.58 vs 10.00); squash keeps volume. tsc OK
- audio-design mixer.test.ts: slider->dB even 12 dB per 20% (linear 0.5 only -6 dB), voice stealing by priority/age, 5000 varied plays with no repeats and rate within ±80 cents. Mixer class type-checked against DOM lib (not run: no browser here; Playwright browser download is blocked in this environment)
- performance frame_stats.py: synthetic 60 s run with a 48 ms spike every 2.5 s and a slow stretch → 24 hitches, 'repeat every 2.52 s' detected, 1% low 25.6 fps, change vs clean run, exit 1; clean CSV run passes (after adding 10% timer slack: first version failed a clean run at p95 17.6 ms). Pool reuse: 1000 gets made 10 objects. frame_recorder.ts/pool.ts tsc OK
- create-game-assets asset_tool.py (Pillow 13): fixture art folder → 4096 background over limit, coin with 2% fill, blurry upscaled pixel sprite (semi-transparent pixels), exact duplicate found; crisp 32px sprite passes after making --min-fill 0.25 (first threshold 0.5 flagged normal character sprites); contact sheet renders crisp vs blurry side by side; manifest → files with no entry, stale entry, AI asset missing tool, CC BY-NC flagged (first version missed 'CC BY-NC' with spaces -> normalised)
- web-game-playtest plan.test.mjs: example plan validates and expands (repeat 3, drag 400 ms into 25 moves ending on the last point); bad plan gives 7 clear errors; toPixels maths. playtest.mjs syntax-checked only: Playwright browsers can't be downloaded in this environment
- steam-publish check_steam_build.py: fixture ContentBuilder (Unity Windows build): first run of the parser failed on Valve-style paths ("..\output\" is not an escape) -> fixed; flags .DS_Store and Burst DoNotShip folder, excludes *.pdb, finds the .exe, lists sizes; with exclusions added → pass; SetLive default and no linux executable flagged; unbalanced script → exit 2
- itch-publish check_web_build.py: fixture Vite-style build → absolute /assets URL, Logo.png vs logo.png case mismatch, missing audio, public source map; fixed build zipped → pass; zip of the folder (nested index.html) → clear problem
- game-docs check_docs.py: fixture docs → missing GDD/ARCHITECTURE sections, feature without Rules/Numbers/Edge cases, broken link, 'max speed' 12 m/s vs 14 m/s conflict across files, undated decision row, TODO count; exit 1
- game-loop checkpoint.py: save skips node_modules; diff shows changed + added files; restore brings back the old file, removes the added one, and first saves the current state as a safety checkpoint (extra.js kept there); PROGRESS.md log written


## Not tested here

- Unity C# snippets: no Unity install in this environment, so they were written against the Unity 6 API but not compiled. Compile them in the project (`unity_check.py` + batch mode) when first used.
- `playtest.mjs` and the `Mixer` class: no browser could be installed here (browser downloads are blocked), so they were syntax- and type-checked only.
- steamcmd uploads, butler pushes and store pages: no accounts were used.
