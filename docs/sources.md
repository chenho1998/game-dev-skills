# Sources and versions

Origin: an X post by @Gal1an0 (13 Dec 2026) listing "8 free repos" for making a 3D game with an AI agent. Read 15 Dec 2026.

| Tool | Repo | Version checked | Read |
|---|---|---|---|
| Codex CLI | openai/codex | main | README, docs index |
| Blender | blender/blender | Blender 4.4+ exporter docs | KhronosGroup/glTF-Blender-IO `scene_gltf2.rst` |
| Blender MCP | ahujasid/blender-mcp (`mcp-for-blender`) | main | README |
| React Three Fiber | pmndrs/react-three-fiber | 9.8.2 | readme, pitfalls, scaling-performance, hooks |
| Rapier | dimforge/rapier, pmndrs/react-three-rapier | rapier3d-compat 0.21.0, @react-three/rapier 2.2.0 | READMEs, character controller guide + JS snippets, type definitions |
| postprocessing | pmndrs/postprocessing, pmndrs/react-postprocessing | 6.39.6, 3.2.2 | READMEs, effect list from package |
| three-mesh-bvh | gkjohnson/three-mesh-bvh | 0.10.1 | README |
| glTF Transform | donmccurdy/glTF-Transform | 4.5.1 | README, `optimize --help`, type definitions |

API names in the skills were checked against the installed packages' type definitions where possible.

## Left out on purpose

- Install paths per OS, badges, sponsor lists, demo links
- Path tracing, SDF generation, sculpting and CSG features of three-mesh-bvh (not needed for typical games)
- Rare glTF material extensions (sheen, anisotropy, clearcoat, transmission details)
- Paid AI-model services inside Blender MCP beyond a mention
- The post's income and "one evening" claims (unverified; a reply said the video looks like the commercial game Where Winds Meet)
