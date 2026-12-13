---
name: gamedev-vfx-rig-mcp
description: Unified Python FastMCP stdio server (tools/gamedev_vfx_rig_mcp.py) exposing UniRig 3D auto-rigging checks/planning, Effekseer VFX inspection/scaffolding, and Pixel Composer procedural pixel VFX rendering + skill documentation resources.
---

# GameDev VFX & Auto-Rig MCP Server

Local **FastMCP** (`stdio`) server bundling **UniRig** (3D auto-rigging), **Effekseer** (2D/3D particle runtime & `.efkefc`/`.efk` inspection), and **Pixel Composer** (procedural nearest-neighbor pixel VFX rendering) into a single MCP endpoint.

## Exposed MCP Tools (9)

| Tool Name | Purpose |
|---|---|
| `unirig_doctor` | Checks Python, PyTorch/CUDA, `nvidia-smi` VRAM (>= 8 GB), `spconv`, `torch_scatter`, `torch_cluster`, `flash_attn`, `bash`, and local UniRig repo status |
| `unirig_plan_pipeline` | Validates `.obj/.fbx/.glb/.vrm` input and outputs exact 3-stage UniRig commands (`generate_skeleton.sh` → `generate_skin.sh` → `merge.sh`) |
| `effekseer_doctor` | Checks local Effekseer/CMake/Git tooling, official doc links, and MIT/CC0 licensing summary |
| `effekseer_inspect` | Parses `.efkefc` (`EFKE` chunks) and `.efk` (`SKFE`) binary headers, version, and file size |
| `effekseer_scaffold` | Generates runtime integration starter code for `cpp-dx11`, `cpp-llgi-vk`, `cpp-gl`, `godot`, `unity`, or `webgpu` |
| `pixel_composer_list_recipes` | Lists all 8 Pixel Composer Gallery-inspired procedural VFX recipes (filterable by category) |
| `pixel_composer_render_vfx` | Renders nearest-neighbor palette-quantized `_stripN.png` (+ optional `.gif` & `_meta.json`) |
| `pixel_composer_inspect_pxc` | Inspects `.pxc` project files (plain JSON or compressed JSON) for canvas size, frames, and nodes |
| `pixel_composer_dissect_pxc` | Dissects `.pxc` noise stacking, color-ramp mapping, and animation curves into a `shader_replication_brief` for non-plastic WebGL/GLSL shaders |

## Exposed MCP Resources (3)

- `gamedev://skills/unirig` → `skills/unirig/SKILL.md`
- `gamedev://skills/effekseer` → `skills/effekseer/SKILL.md`
- `gamedev://skills/pixel-composer` → `skills/pixel-composer/SKILL.md`

## Running & Client Configuration

Run standalone over `stdio`:

```powershell
python tools/gamedev_vfx_rig_mcp.py
```

Add to your MCP client (`mcp_config.json`, `.mcp.json`, or Claude Desktop / Cursor config):

```json
{
  "mcpServers": {
    "gamedev-vfx-rig": {
      "command": "python",
      "args": ["<path-to-game-dev-skills>/tools/gamedev_vfx_rig_mcp.py"]
    }
  }
}
```
