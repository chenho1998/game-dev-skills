---
name: create-game-assets
description: Make 2D game art that looks like one game - an art direction brief that describes a system (palette, shapes, outline, light, scale) instead of mood words, sprites and animation frames, tiles that repeat cleanly, UI art, backgrounds and parallax, prompting and cleaning AI-generated images, export settings per engine, and asset_tool.py to check sizes, padding, palettes, duplicates and a licence manifest, plus contact sheets for review. Use when producing or reviewing sprites, tiles, icons, UI or backgrounds, by hand or with AI.
---

# Create game assets (2D)

For 3D models see `ai-3d-asset-generation`, `blender-ai-modeling` and the Blender skills; for choosing a style see `game-art-style`. This skill is producing the 2D art and keeping it consistent and legal.

## 1. Write the art direction as a system

Mood words ("cosy, vibrant") give every artist and every AI prompt a different result. Write rules someone can check:

```markdown
# Art direction: Tapau Run UI and icons
- Palette: 12 colours (hex list), 2 accent colours used only for rewards and warnings
- Shapes: rounded rectangles, corner radius 20% of the short side; no sharp points except hazards
- Outline: 3 px dark (#1B1B2F) at 1x, outside only; none on backgrounds
- Light: from top-left; one highlight band, one shadow tone, no gradients
- Scale: icons on a 128 px grid with 8 px padding; characters 3 heads tall
- Text: never in the art; labels come from the UI
- Reference board: refs/board.png (6 images max, each with what to take from it)
```
Keep it in the repo next to the art (`art/DIRECTION.md`). Every new asset is checked against it.

## 2. Keep a family coherent

- Make a **hero asset** first (the player character or main button), get it right, and derive the rest from it: same palette, line weight, light direction, level of detail.
- Review new art next to existing art, never alone: `python asset_tool.py sheet art/ --out review.png` puts every image in a grid (on a checkerboard, dark or light background).
- Look at three distances: full size (detail), game size on a phone (readability), thumbnail (silhouette). If two pickups have the same silhouette at thumbnail size, they'll be confused in play.
- Drift signals: new colours not in the palette, thinner or thicker outlines, a different light direction, more detail than the hero, a different perspective.

## 3. Sprites and animation

- Pick a cell size and keep it per category (characters 64×64, items 32×32); keep the feet (or pivot) at the same pixel in every frame so animation doesn't wobble.
- Frame counts: idle 4–8, walk/run 6–8, attack 4–6 with a held impact frame, at 8–12 fps for pixel art, 24 for smooth vector or painted art.
- Animate the silhouette first (key poses), then the details.
- Pack frames into atlases (TexturePacker, Unity Sprite Atlas, `free-tex-packer`), with 2 px padding and *extrude* to stop edge bleeding.
- Pixel art: draw at 1×, scale in whole numbers (2×, 3×, 4×) with nearest-neighbour filtering, no anti-aliasing, alpha fully on or off. `asset_tool.py report --pixel-art` catches soft scaling.

## 4. Tiles and repeating textures

- Tiles must match across all edges they touch: test by placing a 3×3 grid of the same tile, then mixed with its neighbours.
- Autotiles (47-tile or 16-tile "blob" sets) for terrain edges; draw the 16 basic cases first.
- Hide repetition with variants (3–4 versions of the main ground tile, chosen with a seeded random: `procedural-gen`) and decals on top.
- Keep tiles power-of-two sized (16, 32, 64) and a consistent texel density with any 3D in the game.

## 5. UI art

- Build buttons and panels as **9-slice** images so they stretch without distorting corners.
- Icons on a grid with the same optical weight (a circle needs to be slightly bigger than a square to look the same size).
- Export at 2× (and 3× for iOS-heavy games) or as SVG for the web; never upscale small exports.
- No text in images: translation and accessibility need real text (`game-ui-ux`).

## 6. Backgrounds and parallax

- Split into 3–5 layers by distance; far layers lower contrast and closer to the sky colour (atmospheric perspective), near layers darker and sharper.
- Make layers wider than the screen and tileable horizontally for endless scrolling.
- Keep the play layer the highest contrast so the player and hazards read first.

## 7. AI-generated images

- Generate concepts and variations freely; ship only what you've cleaned and checked.
- Prompt with the brief's rules (palette, outline, light direction, view angle, plain background) and a reference image of the hero asset if the tool accepts one. Keep the prompt, tool, model version and seed in the manifest.
- Clean-up is normal: remove the background, fix hands and silhouettes, reduce to the palette, redraw outlines at the right width, align to the pixel grid for pixel art. AI images often have soft edges and too many colours; `asset_tool.py report` shows both.
- Check the tool's terms for commercial use and ownership of outputs, and don't prompt with living artists' names or copyrighted characters. Some jurisdictions don't give copyright to purely AI-made images, so the shipped art should carry real human edits if you need to own it.

## 8. Provenance: know where every file came from

Keep `assets.json` next to the art:
```json
{ "assets": [
  { "file": "sprites/rider.png", "source": "made", "author": "Chen Ho", "licence": "own" },
  { "file": "tiles/road.png", "source": "https://kenney.nl/assets", "author": "Kenney", "licence": "CC0" },
  { "file": "ui/icon_tip.png", "source": "ai", "tool": "tool name + version, terms checked 2026-12-28", "author": "Chen Ho", "licence": "own (edited)" }
] }
```
`python asset_tool.py manifest art/ assets.json` lists files with no entry, entries whose file is gone, missing source/licence/author, AI assets without the tool, and licences that aren't clearly fine for a commercial game (non-commercial, no-derivatives, personal use, unknown). Credit CC BY assets in the game's credits screen.

## Files here

`asset_tool.py` (needs Pillow): `report` (size, power-of-two, alpha, empty padding, colour count, duplicates; `--pixel-art`, `--max-size`, `--min-fill`), `sheet` (contact sheet), `manifest` (provenance check). Exit 1 when something is flagged.

Tested 28 Dec 2026 on a fixture folder: it flagged a 4096 px background over a 2048 limit, a coin using 2% of its canvas, an upscaled pixel sprite with soft semi-transparent edges, an exact duplicate, a file with no manifest entry, an AI image without its tool recorded, and a CC BY-NC asset. The contact sheet showed the crisp and blurry sprites side by side. Two thresholds were fixed during testing (normal character sprites were being flagged for padding; "CC BY-NC" written with spaces was missed).

## Export settings

- Web: PNG for sprites (run `oxipng` or `pngquant` for size), WebP or AVIF for big backgrounds, SVG for flat UI; KTX2 for 3D textures (`gltf-transform`).
- Unity: import sprites with the right Pixels Per Unit (same for the whole set), *Filter Mode Point* and *Compression None* or high-quality for pixel art, Sprite Atlas per screen or level, and `unity-build-size` limits.

Related: `game-art-style`, `ai-3d-asset-generation`, `game-ui-ux`, `procedural-gen` (tile variants), `unity-build-size`, `web-design-taste`.
