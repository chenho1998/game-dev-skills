---
name: unity-build-pipeline
description: Make Unity builds from a script and from CI - a BuildPlayer method that fails loudly, batch-mode command lines, Unity 6 Build Profiles, scripting defines per build, IL2CPP code stripping and link.xml, Addressables content before the player, version numbers, and GitHub Actions with GameCI. Use when an agent or CI must produce Android, iOS, WebGL or desktop builds of a Unity game without someone clicking Build.
---

# Unity build pipeline

## A build method that fails loudly

```csharp
#if UNITY_EDITOR
using System.Linq;
using UnityEditor;
using UnityEditor.Build.Reporting;
using UnityEngine;

public static class Builds
{
    // Unity -batchmode -nographics -projectPath . -buildTarget Android -executeMethod Builds.Android -logFile build/android.log
    public static void Android() => Run(BuildTarget.Android, "build/Android/TapauRun.aab", aab: true);
    public static void WebGL()   => Run(BuildTarget.WebGL, "build/WebGL");
    public static void Windows() => Run(BuildTarget.StandaloneWindows64, "build/Windows/TapauRun.exe");

    static void Run(BuildTarget target, string path, bool aab = false)
    {
        EditorUserBuildSettings.buildAppBundle = aab;
        PlayerSettings.bundleVersion = System.Environment.GetEnvironmentVariable("GAME_VERSION") ?? PlayerSettings.bundleVersion;
        if (int.TryParse(System.Environment.GetEnvironmentVariable("BUILD_NUMBER"), out int n))
            PlayerSettings.Android.bundleVersionCode = n;

        var options = new BuildPlayerOptions
        {
            scenes = EditorBuildSettings.scenes.Where(s => s.enabled).Select(s => s.path).ToArray(),
            locationPathName = path,
            target = target,
            options = BuildOptions.None,          // add BuildOptions.Development for test builds
        };
        BuildReport report = BuildPipeline.BuildPlayer(options);
        var sum = report.summary;
        Debug.Log($"BUILD {sum.result} {target} size={sum.totalSize / 1048576f:F1}MB time={sum.totalTime} errors={sum.totalErrors}");
        if (Application.isBatchMode) EditorApplication.Exit(sum.result == BuildResult.Succeeded ? 0 : 1);
    }
}
#endif
```
- Put it in an `Editor` folder (or an Editor-only asmdef).
- `EditorApplication.Exit(code)` makes CI see the failure. Without it a failed build can still exit 0. Because the method exits Unity itself, don't pass `-quit`.
- Pass `-buildTarget` on the command line too: Unity then starts on that platform and compiles scripts with its defines, instead of switching platform mid-run (slow, and `#if UNITY_ANDROID` code compiles wrong).
- Log the summary line in a fixed format so a script can grep `BUILD Succeeded`.

## Build Profiles (Unity 6)

Unity 6 replaces the Build Settings window with **Build Profiles** (File → Build Profiles): assets that each hold a platform, scene list, scripting defines and player-setting overrides. Make one per shipping variant (`Android-Release`, `Android-Dev`, `WebGL-Itch`). From code:
```csharp
var profile = AssetDatabase.LoadAssetAtPath<UnityEditor.Build.Profile.BuildProfile>("Assets/Settings/Build Profiles/Android-Release.asset");
var report = BuildPipeline.BuildPlayer(new BuildPlayerWithProfileOptions
    { buildProfile = profile, locationPathName = "build/Android/TapauRun.aab", options = BuildOptions.None });
```
Check the exact command-line flags for building a profile without a script in `Unity -help` for your version; the method above works everywhere.

## Scripting defines

Set per profile (or `PlayerSettings.SetScriptingDefineSymbols(NamedBuildTarget.Android, "STORE_BUILD;ANALYTICS")`). Use them for store-only code, cheats in dev builds, and analytics keys. Changing defines triggers a recompile; set them before the build call in a separate step or in the profile.

## IL2CPP stripping and link.xml

IL2CPP (required for iOS, standard for Android) strips code that looks unused. Code reached only by reflection, JSON deserialisers or `SerializeReference` can be removed, and the build crashes at runtime with `MissingMethodException`.
```xml
<!-- Assets/link.xml -->
<linker>
  <assembly fullname="Game.Data" preserve="all"/>
  <assembly fullname="Newtonsoft.Json"><type fullname="Newtonsoft.Json.Converters.StringEnumConverter" preserve="all"/></assembly>
</linker>
```
Or mark single types with `[UnityEngine.Scripting.Preserve]`. Keep *Managed Stripping Level* at Minimal or Low until a dev build on device passes; raise it only to save size, then retest.

## Addressables

If the game uses Addressables, build content **before** the player, or the player ships pointing at stale bundles:
```csharp
UnityEditor.AddressableAssets.Settings.AddressableAssetSettings.BuildPlayerContent(out var result);
if (!string.IsNullOrEmpty(result.Error)) { Debug.LogError(result.Error); EditorApplication.Exit(1); }
```
(Or tick *Build Addressables on Player Build* in Addressables settings.)

## CI (GitHub Actions with GameCI)

[GameCI](https://game.ci) runs Unity in Docker. It needs a Unity licence in repository secrets (`UNITY_LICENSE` for Personal, or `UNITY_EMAIL`/`UNITY_PASSWORD`/`UNITY_SERIAL` for Pro); setting those up is the account owner's job.
```yaml
name: build
on: { push: { branches: [main] } }
jobs:
  android:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with: { lfs: true }
      - uses: actions/cache@v4
        with: { path: Library, key: Library-Android-${{ hashFiles('Packages/packages-lock.json') }} }
      - uses: game-ci/unity-builder@v4
        env: { UNITY_LICENSE: "${{ secrets.UNITY_LICENSE }}", UNITY_EMAIL: "${{ secrets.UNITY_EMAIL }}", UNITY_PASSWORD: "${{ secrets.UNITY_PASSWORD }}" }
        with: { targetPlatform: Android, buildMethod: Builds.Android }
      - uses: actions/upload-artifact@v4
        with: { name: android, path: build/Android }
```
Pin action versions as shown and check GameCI's docs for the current major version. Cache `Library/` or every run reimports everything (often 10+ minutes). Android signing: keystore as a base64 secret, decoded in a step, passwords as secrets, never committed.

## Before calling a build done

1. Exit code 0 and the `BUILD Succeeded` line in the log.
2. Size compared with the last build (`unity-build-size`).
3. It launches: install the dev build on a device (or open the WebGL build in a browser) and play the first minute.
4. Versions bumped: `bundleVersion` for players, `bundleVersionCode` (Android) / build number (iOS) always increasing for stores.

## Gotchas

- Batch mode can't open a project that's already open in an Editor.
- Scenes not in the scene list (or the profile) aren't in the build; `SceneManager.LoadScene` by name then fails at runtime only.
- WebGL: set *Compression Format* and whether the host sends the right `Content-Encoding` header (itch.io handles Brotli/Gzip; some hosts need *Decompression Fallback*).
- iOS builds produce an Xcode project; the IPA needs a Mac with Xcode and signing.

Related: `unity-build-size`, `unity-csharp-scripting` (batch-mode tests before building), `steam-publish`, `itch-publish`.
