---
name: itch-publish
description: Publish games on itch.io - project setup for HTML5 (playable in the browser) and downloadable builds, butler push with one channel per platform, version numbers, CI with an API key, embed settings for web games (size, fullscreen, mobile, SharedArrayBuffer), devlogs, and check_web_build.py to catch the classic web-build breakages (index.html in a sub-folder, absolute /asset paths, letter-case mismatches) before uploading. Use when shipping a jam game, a web prototype or a downloadable build to itch.io.
---

# itch.io publishing

## Project setup (in the itch.io dashboard, by the account owner)

- **Kind of project**: *HTML* for browser games (Chen's web games), *Downloadable* for Unity desktop builds; both can coexist (web build plus downloads).
- **Pricing**: free, paid, or "no payments" for jam entries; payment and payout settings are the owner's.
- **Embed options** for HTML: viewport size (match the game's aspect: 1280×720 or 960×540 for landscape), *Fullscreen button* on, *Mobile friendly* if it works on phones (and the orientation), *Automatically start on page load* off unless the game has no audio (browsers block audio before a click anyway).
- *SharedArrayBuffer support* only if the build needs threads (Unity WebGL with multithreading, some WASM engines); it changes the page's isolation headers and can break third-party embeds.
- Visibility stays *Draft* or *Restricted* until you've played the uploaded build on itch.io itself.

## Check the web build first

```bash
python check_web_build.py dist/          # or the .zip you're about to upload
```
Catches, before players do:
- **index.html not at the top level** (zipping the folder instead of its contents).
- **Absolute URLs** (`/assets/index.js`): itch serves the game from a sub-path, so they 404. With Vite set `base: "./"`; with other bundlers use relative public paths.
- **Letter-case mismatches** (`Logo.png` in code, `logo.png` on disk): fine on Windows and macOS, broken on itch's servers.
- Referenced files that don't exist, and files you might not want public (source maps, `.env`, `.psd`, `.blend`).
- Total size and the largest files.

Tested 28 Dec 2026 on a fixture Vite-style build: it flagged the absolute script path, the case mismatch, a missing audio file and a public source map; after the fixes the zipped build passed; a zip containing the folder itself was flagged with the fix in the message.

## butler: push builds from the command line

[butler](https://itch.io/docs/butler/) uploads only what changed and lets players' itch app patch quickly.
```bash
butler login                                         # once, opens a browser (owner's account)
butler push dist chenho/tapau-run:html5 --userversion 0.4.0
butler push build/Windows chenho/tapau-run:windows --userversion 0.4.0
butler push build/Linux   chenho/tapau-run:linux   --userversion 0.4.0
butler status chenho/tapau-run                       # processing state per channel
```
- **One channel per platform**, named so itch can tag it: names containing `windows`/`win`, `linux`, `mac`/`osx`, `android`, `html5`/`web` get the platform set automatically (check the upload's platform tick boxes once in the dashboard).
- `--userversion` (or `--userversion-file VERSION`) shows a real version to players instead of a build number.
- Push a folder, not a zip, for downloadable builds (butler diffs files); for HTML5 a folder works too.
- `--if-changed` skips the push when nothing changed; `--dry-run` shows what would happen.
- Exclude junk with `--ignore` patterns (`--ignore "*.pdb" --ignore "*_DoNotShip"`); butler already skips `.git` and some system files.
- Check `butler -V` and `butler push --help` for the flags in your version.

## CI (GitHub Actions)

- Create an API key in itch.io settings (owner) and store it as the `BUTLER_API_KEY` repository secret; butler reads it from the environment, no login step.
- Download butler from itch's own broth server (`https://broth.itch.zone/butler/linux-amd64/LATEST/archive/default`), or pin a specific version instead of LATEST for reproducible CI.
```yaml
- name: push to itch
  env: { BUTLER_API_KEY: "${{ secrets.BUTLER_API_KEY }}" }
  run: |
    curl -L -o butler.zip https://broth.itch.zone/butler/linux-amd64/LATEST/archive/default
    unzip -q butler.zip && chmod +x butler
    python check_web_build.py dist
    ./butler push dist chenho/tapau-run:html5 --userversion "$(cat VERSION)" --if-changed
```
Push to a test project (or keep the page restricted) from CI; flip to public by hand.

## Web build tips for itch

- Keep the first load small (under ~30 MB, less for jam games); load extra levels after the first screen.
- Unity WebGL: Brotli compression works on itch; if the page shows a decompression error, enable *Decompression Fallback* in Player Settings.
- The game runs in an iframe: test fullscreen, pointer lock and keyboard focus inside the embed (click to focus), and that the page doesn't scroll when the player presses Space or arrow keys (`preventDefault` on game keys).
- Saves in `localStorage` are per itch subdomain and can be blocked when third-party storage is blocked; offer export/import for long games (`save-systems`).
- Audio unlock on the first click (`audio-design`).

## Page and launch

- Cover image (630×500), 3–5 screenshots or GIFs (`gifenc-share-gifs`), a one-line pitch saying what the player does, controls listed, tags and genre.
- Devlogs for each update: players who follow get notified, and devlogs help discovery.
- Jams: submit the itch page to the jam before the deadline; keep the jam build frozen and post fixes as a separate upload or after voting.

Related: `steam-publish`, `unity-build-pipeline`, `web-game-playtest` (test the build before pushing), `save-systems`, `game-launch-playbook`.
