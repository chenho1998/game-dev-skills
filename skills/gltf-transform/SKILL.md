---
name: gltf-transform
description: Optimise .glb/.gltf game assets with glTF Transform 4.5 (CLI and script API) so web games load fast and draw cheaply. Use after exporting from Blender and before shipping any model.
---

# glTF Transform for game assets

Blender is for making art; glTF Transform is for fast, repeatable batch fixes to the exported files: compression, texture resizing, merging, pruning.

## Default command

```bash
npx gltf-transform inspect model.glb            # see sizes, draw calls, textures first
npx gltf-transform optimize model.glb out.glb --texture-compress webp --texture-size 1024
```
`optimize` defaults (v4.5): meshopt geometry compression, flatten + join meshes (fewer draw calls), GPU instancing for meshes used ≥5 times, palette textures for flat-colour materials, prune unused data, resample animations, simplify (tiny error 0.0001), weld, max textures 2048, texture compress "auto".

## Game-specific cautions

- **`--join` and `--flatten` merge and rename nodes.** If code looks up nodes by name (spawn points, doors, collider meshes, bones, animation targets), run with `--join false --flatten false`, or keep those nodes in a separate file.
- Meshopt/Draco need a decoder in the loader. drei `useGLTF` includes both; plain `GLTFLoader` needs `setMeshoptDecoder` / `setDRACOLoader`.
- Meshopt also compresses animation and morph targets → better than Draco for animated characters. Draco only compresses static geometry, slightly smaller for static meshes.
- **WebP/AVIF** shrink downloads; **KTX2** (`uastc`/`etc1s`) shrinks GPU memory (VRAM) and upload time — better for big worlds and mobile. Use UASTC for normal maps, ETC1S for colour maps.
- Low-poly flat-colour art: `palette` merges materials into one palette texture → huge draw-call savings.
- Keep `--simplify` error tiny for hero assets; raise `--simplify-ratio` only for far LODs.

## Useful single commands

| Command | Use |
|---|---|
| `validate` | catch broken exports before debugging in code |
| `prune`, `dedup` | strip unused / duplicated data |
| `instance` | turn repeated meshes into GPU instances |
| `join`, `flatten` | fewer draw calls for static scenery |
| `simplify --ratio 0.25` | make LOD levels |
| `resize --width 1024 --height 1024` | cap texture size |
| `webp`, `avif`, `uastc`, `etc1s` | texture compression |
| `meshopt --level medium`, `draco`, `quantize` | geometry compression |
| `resample` | drop redundant animation keyframes |
| `center`, `unlit`, `tangents`, `unwrap`, `merge`, `partition` | misc fixes |

## Script it for the whole asset folder

```ts
import { NodeIO } from '@gltf-transform/core'
import { ALL_EXTENSIONS } from '@gltf-transform/extensions'
import { prune, dedup, resample, meshopt, textureCompress } from '@gltf-transform/functions'
import { MeshoptEncoder } from 'meshoptimizer'
import sharp from 'sharp'

const io = new NodeIO().registerExtensions(ALL_EXTENSIONS)
  .registerDependencies({ 'meshopt.encoder': MeshoptEncoder })
const doc = await io.read('raw/hero.glb')
await doc.transform(resample(), prune(), dedup(),
  textureCompress({ encoder: sharp, targetFormat: 'webp', resize: [1024, 1024] }),
  meshopt({ encoder: MeshoptEncoder }))
await io.write('public/models/hero.glb', doc)
```
Run it as an npm script (`npm run assets`) so every asset goes through the same pipeline. Write custom transforms as plain functions `(document) => { ... }`, e.g. force `setDoubleSided(false)` on every material.

Browser playground: gltf.report (same engine, drag and drop).
