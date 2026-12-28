---
name: save-systems
description: Save games that never lose progress - state as plain versioned data, stable ids instead of references, migrations from old versions, checksums, crash-safe writes with a backup, autosave timing, slots and cloud saves, for web games (localStorage/IndexedDB) and Unity (persistentDataPath, File.Replace, PlayerPrefs only for settings). Tested TypeScript save module included. Use when adding saving, changing the save format, or after a player loses a save.
---

# Save systems

Losing a player's progress is the fastest way to lose the player. The rules below exist because each one has eaten someone's save.

## Rules

1. **Save plain data, not objects.** A save is JSON-like data: numbers, strings, lists, ids. Never serialise scene objects, ScriptableObject references, class instances or array indexes. Refer to content by a stable id (`"kapcai"`, `"level_3"`), and keep ids even when names change.
2. **Every save has a version number** from day one, and every change of shape gets a migration from the previous version. Migrations are pure functions `old → new`, chained 1 → 2 → 3, tested with real old saves kept in the repo.
3. **Never overwrite the only copy.** Write a new file next to the old one, keep the last good save as a backup, then swap. A crash, battery death or closed tab mid-write leaves a readable copy.
4. **Detect damage.** A checksum (or a JSON parse plus validation) tells a broken save from a good one, so the loader can fall back to the backup instead of crashing or silently starting fresh.
5. **Refuse saves from newer versions**, don't "fix" them: a player who downgrades or opens an old build must not have their save rewritten into the old shape.
6. **Save the inputs, not the outputs** where you can: the run's seed instead of the generated level (`procedural-gen`), the card game log or state instead of the screen.
7. **Settings and progress are separate.** Settings (volume, language, key bindings) can reset without harm; progress can't. Different files or keys.

## Files here (TypeScript, tested)

- `save.ts`: `SaveV3` shape, `migrations`, `encode`/`decode` with checksum, validation and version checks, `write` (temp → backup → main), `load` (main, then temp, then backup, else fresh, with the problems listed), `throttled` autosave.
- `save.test.ts`: `node save.test.ts`.

Tested 28 Dec 2026: a save round-tripped exactly; a version-1 save migrated to version 3 and kept the player's music setting; a save from a newer version was refused and the file left alone; the main save was cut off at 32 different points and every time the loader recovered the backup; a hand-edited coin count was caught by the checksum.

## Web games

- `localStorage`: synchronous, ~5 MB per site, strings only. Fine for small saves (use `save.ts` as is). Writes are atomic per key, but a multi-key save isn't, hence the backup key.
- IndexedDB for bigger saves or binary data (the `idb-keyval` package wraps it in `get`/`set`). Make a small `Store` adapter; the logic stays the same.
- Browsers can clear storage (private mode, "clear site data", iOS Safari after 7 days without a visit for some storage types). Call `navigator.storage.persist()` once after the player has progress, and offer **export/import** (a copyable code or a downloaded file) for anything they'd be sad to lose.
- Itch.io and portals embed games in iframes; storage is per game origin and can be blocked if third-party storage is blocked. Test in the actual embed.
- Save on `visibilitychange` (tab hidden) and `pagehide`; `beforeunload` isn't reliable on mobile.

## Unity

```csharp
using System.IO;
using UnityEngine;

public static class SaveFile
{
    static string PathFor(string slot) => Path.Combine(Application.persistentDataPath, $"{slot}.json");

    public static void Write(string slot, string json)
    {
        string path = PathFor(slot), tmp = path + ".tmp", bak = path + ".bak";
        File.WriteAllText(tmp, json);                       // 1. write the new save beside the old one
        if (File.Exists(path)) File.Replace(tmp, path, bak); // 2. swap, keeping the old as backup
        else File.Move(tmp, path);
    }

    public static string Read(string slot, System.Func<string, bool> isValid)
    {
        foreach (var p in new[] { PathFor(slot), PathFor(slot) + ".tmp", PathFor(slot) + ".bak" })
            if (File.Exists(p)) { var text = File.ReadAllText(p); if (isValid(text)) return text; }
        return null;                                         // caller starts a fresh save
    }
}
```
- Data as `[System.Serializable]` plain classes; `JsonUtility` handles simple types fast but not dictionaries or polymorphism; Newtonsoft (`com.unity.nuget.newtonsoft-json`) handles more (watch IL2CPP stripping: `unity-build-pipeline`).
- `PlayerPrefs` for settings only. It's the registry on Windows and a plist on macOS, has size limits on WebGL, and has no backup.
- `Application.persistentDataPath` is per platform (Android app storage, iOS Documents, WebGL IndexedDB). On WebGL, reload the page after saving and check the save is still there before shipping.
- Don't save on the main thread mid-gameplay with big files: build the JSON (fast), write with `File.WriteAllTextAsync` or a background thread, and never let two writes overlap (queue them).
- Steam Cloud / iCloud / Google Play saved games sync a file; your versioning and backup rules still apply, plus a conflict rule (newest `savedAt`, or ask the player when both changed).

## When to save

- Autosave at natural moments: end of a delivery, level complete, purchase, settings closed, app paused (`OnApplicationPause(true)` on mobile; `OnApplicationQuit` isn't called when the OS kills the app).
- Throttle frequent triggers (coins collected) to every few seconds, but always flush on pause or quit.
- Show a small saving icon for saves the player triggers; never block input.

## Check it

- Unit tests like `save.test.ts`: round trip, every migration from saved fixture files, truncation at many points, newer version refused.
- Kill the game during a save (force-quit the app, close the tab) a few times; progress must come back.
- Keep one save file from every released version in `tests/saves/` and load them all in CI.

## Gotchas

- Floating-point drift: store money and counts as integers (sen, not RM 1.20).
- Dates: store ISO strings or Unix ms, not local time strings.
- Renaming an enum value or content id breaks old saves silently; map old ids in a migration.
- Cheating: client-side saves can always be edited. Checksums catch damage, not determined players; anything that matters (leaderboards, purchases) is checked on a server.

Related: `procedural-gen` (seeds), `card-game` (state and logs), `unity-scriptableobjects` (content ids), `game-verification-harness`.
