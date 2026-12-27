---
name: ai-3d-asset-generation
description: Turn a concept image or text into a game-ready 3D model with Hunyuan3D-2 (open weights, self-hosted) or a hosted generator, then clean, rig and shrink it. Covers which model to run on which GPU, the licence traps (Hunyuan's community licence excludes the EU, UK and South Korea), and the cleanup checklist before an AI mesh goes into a game. Use when generating props or characters with AI instead of modeling them by hand.
---

# AI-generated 3D assets for games

AI generators give you a textured mesh in minutes. It is a **draft**: dense, messy topology, baked lighting, no rig, unknown scale. Budget cleanup time for every asset.

## Pipeline

1. **Concept image** (front view, plain background, even light, the whole object in frame). Multiview (front/side/back) gives much better backs.
2. **Shape** → bare mesh (Hunyuan3D-DiT).
3. **Texture** → paint the mesh (Hunyuan3D-Paint), or texture your own hand-made mesh with it.
4. **Cleanup in Blender** (`blender-for-games`): scale, origin, decimate/retopo, UVs, materials.
5. **Rig** characters with UniRig or SkinTokens (`character-rigging-retargeting`), then check with `rig_check.py`.
6. **Shrink** with glTF Transform (`gltf-transform`) or import to Unity as FBX.
7. **Log the licence** and AI use (`create-game-assets`).

## Hunyuan3D-2 (Tencent, open weights)

Two stages, usable separately: Hunyuan3D-DiT makes the shape, Hunyuan3D-Paint paints a texture onto any mesh. About **6 GB VRAM for shape only, 16 GB for shape plus texture**.

| Need | Model |
|---|---|
| Fast drafts, small GPU | `Hunyuan3D-2mini` (0.6B), `-turbo` subfolder |
| Better backs from front/side/back images | `Hunyuan3D-2mv` (multiview) |
| Best quality of the 2.0 line | `Hunyuan3D-2` (1.1B shape, 1.3B paint) |
| PBR materials (metal/roughness maps) | Hunyuan3D-2.1 (separate repo, newer paint model) |

`turbo` = fewer steps (fastest), `fast` = guidance-distilled (about half time). Add `--low_vram_mode` and `--enable_flashvdm` in the Gradio app when memory is tight.

```python
from hy3dgen.shapegen import Hunyuan3DDiTFlowMatchingPipeline
from hy3dgen.texgen import Hunyuan3DPaintPipeline
shape = Hunyuan3DDiTFlowMatchingPipeline.from_pretrained('tencent/Hunyuan3D-2')
mesh = shape(image='concept.png')[0]                 # a trimesh object
mesh = Hunyuan3DPaintPipeline.from_pretrained('tencent/Hunyuan3D-2')(mesh, image='concept.png')
mesh.export('prop_raw.glb')
```
Other ways in: `gradio_app.py` (local web UI), `api_server.py` (POST an image, get a GLB back; keep it on localhost), a Blender add-on that talks to that server, ComfyUI wrappers, and Tencent's hosted site.

No suitable GPU? Use a hosted generator (Tripo, Meshy, Hyper3D Rodin, Hunyuan's site) through Blender MCP or MCP for Unity's `asset_gen` group. These cost money per model; never start paid generations without the user saying so.

## Licence traps (read before shipping)

- **Hunyuan3D 2.0 community licence does not apply in the EU, UK or South Korea**, and says the model *and its output* must not be used or displayed outside the licensed territory. A game sold on Steam or itch.io worldwide shows its assets to players there. Treat Hunyuan-made assets as unsafe for a worldwide release unless a lawyer or Tencent says otherwise; fine for prototypes and placeholders.
- It also needs a separate licence from Tencent if your products had over 1 million monthly active users on the release date, has an acceptable-use policy, and grants no right to Tencent's marks.
- Hosted generators each have their own terms (who owns output, commercial use, free-tier limits). Read them per service and log them.
- Steam asks developers to disclose AI-generated content. Keep a list of which assets came from which generator.

## Cleanup checklist (every AI mesh)

- [ ] **Scale and origin:** set real size (1 unit = 1 m), origin where it rests, apply transforms.
- [ ] **Triangle budget:** raw output is often 100k+ triangles. Decimate to the budget (prop 1–5k, hero character 10–30k for web) or retopologise; keep a high-poly copy to bake normals from.
- [ ] **Fix the mesh:** merge by distance, remove loose bits and inner faces, recalculate normals, check for holes (the back and underside of single-image results).
- [ ] **UVs and textures:** generated UVs are fragmented. Rebake to a clean UV layout if the texture swims or seams show; resize to 1k/2k.
- [ ] **Baked lighting:** generated colour often contains shadows and highlights. Paint them out or regenerate with the delight step (`Hunyuan3D-Delight`) so the game's lights work.
- [ ] **Separate parts** that must move (doors, wheels, weapon) before rigging; a single fused mesh can't animate.
- [ ] **Style match:** put it next to existing assets under game lighting. AI assets drift in style; one odd prop breaks the look (`game-art-style`).
- [ ] **Collision:** simple boxes/capsules, never the raw mesh.
- [ ] Faces and hands of humans still look off from generators and from code; if a character's face matters, plan hand work or a stylised design.
