---
name: blender-skills
description: "Master router for the 94-skill Blender Technical Art pack (arjun988/blender-skills v1.3.0, MIT) executed via Blender MCP. Covers blender-director orchestration, 9 modeling disciplines, 8 production workflows (sculpt/retopo/UV/materials/textures/hair/cloth/lookdev), 9 technical skills (geometry nodes, lighting, camera, rendering, compositing, animation, rigging, VFX, physics), 12 pipeline/export skills (LOD, collision proxy, Unity/Unreal/Godot export, QA), 23 art styles, 8 horror packs, 10 worlds/moods, 13 gameplay genre art-direction packs, and console eras. Use whenever designing, modeling, shading, lighting, rigging, optimizing, or exporting 3D game assets in Blender."
---

# Blender Skills (`blender-skills` — 94 Specialized Sub-Skills)

Master router for **`arjun988/blender-skills`** (`v1.3.0`, MIT). Every sub-skill lives under `subskills/<name>/SKILL.md` (with shared reference-image matching guides in `subskills/references/`).

Pair with:
- **`mcp-for-blender`** (`skills/mcp-for-blender/SKILL.md`) for live Blender MCP execution
- **`blender-kiln`** (`skills/blender-kiln/SKILL.md`) for headless Blender 5.2 batch cleanup & 6-view QA sheets
- **`glb-forge`** & **`asset-harmonizer`** for Web/Godot GLB optimization and mixed-source unification

---

## How to Route (Read Only the Needed Sub-Skills)

Never load all 94 sub-skills at once. Start with:
1. **`subskills/blender-director/SKILL.md`** to plan the pipeline and select the exact 2–5 specialist sub-skills for the task.
2. **If the user attached a reference image/concept art:** read `subskills/references/reference-image-match.md` and `subskills/references/reference-analysis-template.md` before building in Blender.
3. **Full decision trees & subtype coverage map:** [`SKILLS_GUIDE.md`](SKILLS_GUIDE.md).
4. **Blender MCP setup:** [`docs/BLENDER_MCP_SETUP.md`](docs/BLENDER_MCP_SETUP.md).

---

## Complete 94 Sub-Skill Index (`subskills/<name>/SKILL.md`)

| Category | Sub-Skills |
|---|---|
| **Orchestration (1)** | `blender-director` |
| **Modeling (9)** | `blender-modeler`, `hard-surface`, `prop-artist`, `vehicle-artist`, `environment-artist`, `vegetation-artist`, `character-artist`, `creature-artist`, `character-archetypes` |
| **Production (8)** | `sculpting`, `retopology`, `uv-workflow`, `materials`, `texture-workflow`, `hair-groom`, `cloth-sim`, `lookdev` |
| **Technical (9)** | `geometry-nodes`, `lighting`, `camera-cinematography`, `rendering`, `compositing`, `animation`, `rigging`, `vfx-fx`, `physics-sim` |
| **Pipeline & Export (12)** | `procedural-modeling`, `scene-assembly`, `set-dressing`, `asset-optimization`, `lod-pipeline`, `collision-proxy`, `export-pipeline`, `unity-export`, `unreal-export`, `godot-export`, `qa-review`, `archviz` |
| **Core Art Styles (8)** | `horror-style`, `psx-horror-style`, `lowpoly-style`, `anime-style`, `voxel-style`, `isometric-style`, `stylized-style`, `realistic-style` |
| **Extended Styles (15)** | `cartoon-style`, `comic-book-style`, `manga-style`, `pixel-art-style`, `hand-painted-style`, `painterly-style`, `stop-motion-craft-style`, `chibi-style`, `noir-style`, `minimalist-style`, `vector-style`, `retro-8bit-style`, `retro-16bit-style`, `hd-2d-style`, `frutiger-aero-style` |
| **Horror Packs (8)** | `cosmic-eldritch-horror`, `body-horror-style`, `analog-found-footage-horror`, `liminal-space-style`, `folk-horror-style`, `mascot-puppet-horror`, `dream-weirdcore-style`, `indie-horror-aesthetics` |
| **Worlds & Moods (10)** | `fantasy-worlds`, `sci-fi-punk-worlds`, `historical-worlds`, `apocalypse-worlds`, `biome-worlds`, `cozy-wholesome-mood`, `dark-gritty-mood`, `dream-surreal-mood`, `neon-retrofuturism`, `brutalist-mood` |
| **Genre Direction (13)** | `genre-action-combat`, `genre-shooter`, `genre-rpg`, `genre-survival`, `genre-stealth`, `genre-puzzle-platformer`, `genre-metroidvania-roguelike`, `genre-soulslike`, `genre-strategy-sim`, `genre-racing-sports`, `genre-narrative-vn`, `genre-card-party-idle`, `genre-open-world-sandbox` |
| **Visual Eras (1)** | `visual-console-eras` |

---

## Example Multi-Skill Chains

- **Game-Ready Hard-Surface Weapon (Unreal/Godot):** `blender-director` → `hard-surface` → `uv-workflow` → `materials` → `asset-optimization` → `lod-pipeline` → `godot-export` / `unreal-export`
- **Modular Horror Corridor Kit:** `blender-director` → `horror-style` → `environment-artist` → `lighting` → `collision-proxy` → `export-pipeline`
- **Sculpted Creature to Animated Rig:** `blender-director` → `creature-artist` → `retopology` → `uv-workflow` → `texture-workflow` → `rigging` → `animation` → `qa-review`
