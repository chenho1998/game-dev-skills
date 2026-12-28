---
name: unity-build-size
description: Make a Unity build smaller with evidence - set the size limit for the store, read the Build Report to see what ships, scan import settings for the usual culprits (huge or uncompressed textures, PCM audio, Read/Write meshes, Resources folder), fix the biggest category first, and compare builds. Includes build_size.py and platform notes for Android, iOS, WebGL and Steam. Use when a Unity build is too big or grew unexpectedly.
---

# Unity build size

## 1. Know the limit

| Target | What's limited | Practical goal |
|---|---|---|
| Google Play | AAB base download ≤ 200 MB compressed; bigger content via Play Asset Delivery | under 150 MB for a casual game; every 6 MB costs installs on mobile data |
| App Store | ~200 MB is the cellular download prompt; app size up to 4 GB | under 200 MB |
| WebGL (itch.io, web portals) | first load time; portals often cap around 50–250 MB | under 30 MB compressed for the first load, load the rest later |
| Steam | no real limit; patch size matters | keep files stable so updates are small (see `steam-publish`) |

Store limits change; check the store's current page before relying on a number.

## 2. Measure what ships

After any build (batch mode or Editor), the Editor log holds a **Build Report**: size per category and every asset sorted by size.
```bash
python build_size.py log ~/Library/Logs/Unity/Editor.log --top 15 --budget-mb 150
python build_size.py log build/android.log --previous build/android_last.log     # what grew
```
`build/android.log` is whatever you passed to `-logFile`. Keep the log of every release build so you can compare.

The category numbers are *uncompressed* user assets; the final APK/AAB/WebGL file is compressed, so it's smaller. Use the report to find causes, the file size to check the limit.

Tested 28 Dec 2026 with a synthetic report: a new 8k skyline texture showed up as the top growth (+21.3 MB) and the build failed a 150 MB budget by 14.3 MB.

## 3. Find the causes without the Editor

```bash
python build_size.py scan . --platform Android --max-texture 2048
```
Reads `.meta` import settings (using the platform override when one is set) and flags: textures above the limit or uncompressed, Read/Write enabled meshes and textures (doubles their memory), PCM or decompress-on-load audio over 1 MB, and everything in `Resources/` and `StreamingAssets/` (always shipped, whether used or not). Exit 1 if anything is flagged. Tested on a fixture project: each planted problem was found, and a texture with a correct Android override was left alone.

## 4. Fix the biggest category first

**Textures** (usually the winner)
- Max Size per platform: 2048 for big hero textures, 1024 for props, 512 or less for UI icons on mobile. A 4096 texture is 4× a 2048 one.
- Compression: ASTC on Android and iOS (6×6 for colour, 4×4 for normals and UI that needs crispness); DXT/BC on desktop. Turn on *Crunch* only where load size matters more than quality.
- Sprite atlases for UI and 2D, with power-of-two friendly sizes.
- Delete unused textures: they don't ship unless referenced, but `Resources/` ones always do.

Bulk fix in the Editor:
```csharp
#if UNITY_EDITOR
using UnityEditor;
public static class TextureLimits
{
    [MenuItem("Tools/Limit Android Textures")]
    public static void Apply()
    {
        foreach (var guid in AssetDatabase.FindAssets("t:Texture2D", new[] { "Assets/Art" }))
        {
            var path = AssetDatabase.GUIDToAssetPath(guid);
            if (AssetImporter.GetAtPath(path) is not TextureImporter ti) continue;
            var s = ti.GetPlatformTextureSettings("Android");
            int limit = path.Contains("/UI/") ? 512 : 1024;
            if (s.overridden && s.maxTextureSize <= limit) continue;
            s.overridden = true; s.maxTextureSize = limit; s.format = TextureImporterFormat.ASTC_6x6;
            ti.SetPlatformTextureSettings(s);
            ti.SaveAndReimport();
        }
    }
}
#endif
```

**Audio**: Vorbis for music and long clips (quality 50–70%), ADPCM for short frequent sounds, *Force To Mono* for anything not stereo by design, 22 kHz for voice. Music: *Streaming* load type. Short SFX: *Decompress On Load* is fine because they're tiny.

**Meshes**: untick Read/Write unless code reads vertices; Mesh Compression Low/Medium; strip unused animation from FBX imports (*Import Animation* off on props); LODs don't save build size but do save memory.

**Code** (`Scripts`, `Included DLLs`): IL2CPP with *Managed Stripping Level* Low/Medium (test after, see `unity-build-pipeline`), remove unused packages from the manifest, and avoid big libraries for one function.

**Shaders**: shader variants can add tens of MB. Strip unused URP features (Renderer and URP asset settings), and look at *Graphics → Shader Stripping*. A shader variant collection plus logging shows what compiles.

**Fonts**: TextMesh Pro font assets with full Unicode atlases are large; generate atlases with only the characters you use (for Malay/English, ASCII + a few symbols; Chinese needs dynamic fonts or a curated set).

## 5. Rebuild, compare, prove

Build again, run `build_size.py log --previous`, and check the store file size. Keep a table in the repo (`docs/build-size.md`) of version, AAB/IPA/WebGL size and the biggest category, so growth is noticed when it happens, not at submission.

## Platform notes

- **Android**: AAB, not APK, for Play. Split by texture compression is automatic in AAB. Turn on *Minify* (R8) for Java code. Use Play Asset Delivery for optional levels.
- **iOS**: App Thinning sends each device only its assets; check sizes in Xcode's App Thinning Size Report, not the archive size.
- **WebGL**: Brotli compression; *Code Optimization: Disk Size* (Unity 6) or *Size* where offered; strip engine modules you don't use (Package Manager → Built-in: disable Physics 2D, Video, etc.); load big content with Addressables after the first screen. glTF models with embedded PNG/JPG keep their image size; for glTFast imports shrink images before import (`gltf-transform resize`) or extract textures so Unity's compression applies.
- **Steam / desktop**: size rarely matters, but put content that changes often in separate files from content that doesn't, so patches stay small.

## Gotchas

- `Resources/` is the classic leak: everything in it ships. Prefer direct references or Addressables.
- An asset referenced by any scene in the build list, or by a ScriptableObject a scene references, ships, even if gameplay never shows it.
- Development builds include extra code and debug symbols; compare release with release.
- The Build Report only lists assets from the last build in that log; batch builds with `-logFile` give one clean report per file.

Related: `unity-build-pipeline`, `gltf-transform` (shrink models before import), `blender-game-qa` (`asset_stats.py` texture and triangle budgets before export), `performance-optimization`.
