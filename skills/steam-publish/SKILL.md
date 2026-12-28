---
name: steam-publish
description: Ship a game on Steam with SteamPipe - what the owner sets up in Steamworks, app and depot build scripts, what not to upload, uploading with steamcmd to a beta branch, testing, promoting to default, CI with a dedicated build account, store page and release checklist, and check_steam_build.py to check scripts and content before uploading. Use when preparing a Steam build, automating uploads, or a build on Steam is missing files.
---

# Steam publishing

## One-time setup (the account owner does these)

These involve money, legal agreements and account security, so they're the owner's job, not an agent's:
1. Steamworks partner account, tax and bank forms, and the app credit (a fee per game).
2. The app's **App ID** and **depots** (Steamworks → App Admin → SteamPipe → Depots). Usually one depot per OS: App ID + 1 for Windows, + 2 for macOS, + 3 for Linux.
3. Launch options (Installation → General): the executable path per OS, as it sits inside the depot (`TapauRun.exe`).
4. A **build account**: its own Steam login, given only the permissions needed to upload builds and set them live on branches, guarded by Steam Guard, and used by scripts and CI. Never the owner's main account.
5. Download the Steamworks SDK; uploads run from `sdk/tools/ContentBuilder`.

## Build scripts

`ContentBuilder/scripts/app_build_1234560.vdf`:
```
"AppBuild"
{
	"AppID" "1234560"
	"Desc" "Tapau Run 0.4.0 build 57"      // shows in the Steamworks build list
	"BuildOutput" "..\output\"
	"ContentRoot" "..\content\"
	"SetLive" "beta"                        // a branch you made in Steamworks; never "default"
	"Depots"
	{
		"1234561"                            // Windows depot
		{
			"FileMapping" { "LocalPath" "windows\*" "DepotPath" "." "recursive" "1" }
			"FileExclusion" "*.pdb"
			"FileExclusion" "*_DoNotShip*"
			"FileExclusion" ".DS_Store"
		}
		"1234563"                            // Linux depot
		{
			"FileMapping" { "LocalPath" "linux\*" "DepotPath" "." "recursive" "1" }
		}
	}
}
```
- Put each platform's build in its own folder under `content/`.
- `FileExclusion` for debug symbols (`*.pdb`, `.dSYM`), Unity's `*_BurstDebugInformation_DoNotShip` and `*_BackUpThisFolder_ButDontShipItWithYourGame` folders, OS junk, and anything with keys or passwords.
- `Desc` with the game version and build number makes the Steamworks build list readable.
- Larger games can move each depot into its own `depot_build_<id>.vdf` and reference it: `"1234561" "depot_build_1234561.vdf"`.

## Check before uploading

```bash
python check_steam_build.py scripts/app_build_1234560.vdf --platform windows
```
Parses the scripts (including separate depot scripts), resolves every FileMapping against the content folder, and reports file count, size and largest files per depot, files that usually shouldn't ship, whether an executable exists for the platform, depot ids that don't follow the app id, `SetLive "default"`, `Preview "1"` and missing paths. No login and no network. Exit 1 on problems.

Tested 28 Dec 2026 on a fixture Unity Windows build: it found the `.exe`, applied the `*.pdb` exclusion, flagged a `.DS_Store` and Unity's Burst `DoNotShip` folder until they were excluded, then passed; `SetLive "default"` and a Linux depot with no Linux executable were flagged; a broken script exited 2. (Testing caught a real parser bug: Valve's scripts write paths like `"..\output\"`, where the backslash is not an escape.)

## Upload

```bash
cd sdk/tools/ContentBuilder
builder/steamcmd.exe +login "$STEAM_BUILD_USER" +run_app_build ../scripts/app_build_1234560.vdf +quit      # Windows
builder_linux/steamcmd.sh +login "$STEAM_BUILD_USER" +run_app_build "$(pwd)/scripts/app_build_1234560.vdf" +quit
```
- The first login asks for the password and a Steam Guard code; steamcmd then caches the login (`config/config.vdf`). That file is a credential: never commit it, and treat it as a secret in CI.
- Set `"Preview" "1"` for a dry run that lists files without uploading.
- SteamPipe uploads only changed chunks. Keep files stable between builds (don't rename or repack everything) so players' patches stay small.

## Test, then go live

1. Upload to the `beta` branch (password-protected in Steamworks → Builds).
2. On a clean machine or account: opt into the branch, install, launch from Steam, play the first minutes, check Steam overlay, achievements and cloud saves if used.
3. Promote: in Steamworks → Builds, set the tested build live on `default`, then publish. Steam doesn't let build scripts set the default branch live, which keeps an automated upload from reaching every player.
4. Keep the previous build's number in the release notes so you can roll back by setting it live again.

## CI

- A runner (self-hosted is easiest, since Steam Guard must be cached) with the SDK, the build account's cached `config.vdf`, and the username in a secret.
- Steps: build the game (`unity-build-pipeline`), copy into `content/<platform>`, update `Desc` with the version and commit hash, run `check_steam_build.py`, then `steamcmd +run_app_build` to the beta branch. Going live stays a person's click.
- The `game-ci/steam-deploy` GitHub Action wraps this; it needs the cached `config.vdf` contents as a secret.

## Steamworks API in the game

- Unity: Steamworks.NET or Facepunch.Steamworks; web/Electron: steamworks.js. Initialise early; if Steam isn't running, restart through Steam (`SteamAPI_RestartAppIfNecessary`) in release builds.
- `steam_appid.txt` (with the App ID) next to the executable only for local testing; don't ship it.
- Achievements and stats are defined in Steamworks first, then set from code; test them on the beta branch.
- Steam Cloud: set the save path in Steamworks (Auto-Cloud) and keep the versioned, backed-up save rules from `save-systems`.

## Store and release checklist

- Store page: capsule images in every required size, 5+ screenshots, a trailer (`remotion-trailers`), short description that says what the player does, tags, content survey, system requirements.
- "Coming soon" page early to collect wishlists; Steam requires the page to be visible for a period before release, and review of the page and the build before launch: check the current rules and timelines in Steamworks docs before planning a date.
- Release: build approved, price set, launch discount decided, release time, and a day-one patch plan.
- Steam Deck: test controller input and text size (`game-ui-ux`); request Deck verification.

## Gotchas

- Launch option paths are case-sensitive on Linux and macOS.
- Uploading the Unity `_Data` folder without the `.exe` (or the reverse) gives "missing executable" for players: the checker's executable test catches the first.
- A depot not added to the package (Steamworks → Packages) uploads fine but players never get it.
- Builds on a branch with no password are visible to anyone who knows the branch name.

Related: `unity-build-pipeline`, `unity-build-size`, `itch-publish`, `save-systems`, `game-launch-playbook`, `remotion-trailers`.
