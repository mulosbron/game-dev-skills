---
name: rigby2d
description: "Open-source 2D skeletal animation editor, CLI (bin/rigby.js), and built-in MCP server (src/mcp/server.js) located at libraries/com.github.jaisurya-dev-art.rigby2d (Node >=20). Supports AutoRig from layered PSD/SVG/Aseprite, weighted meshes, IK/physics/path constraints, 2.5D turn and warp deformers, pose/face libraries, viseme lip-sync, sprite sheet / .skel / .json export, and 9 free runtimes (Godot 4.3+, Unity, Defold, Cocos Creator, Phaser, PixiJS, Ren'Py, JavaScript, Rust). Use when rigging, animating, validating, converting, or exporting 2D skeletal characters."
---

# Rigby2D (`rigby2d`)

Open-source 2D skeletal animation workstation, CLI, and MCP server (MIT OR Apache-2.0, `jaisurya-dev-art/rigby2d`), located at `libraries/com.github.jaisurya-dev-art.rigby2d`.

Requires **Node.js ≥ 20**. Core CLI and MCP tools run directly from the repo; run `npm install` inside `libraries/com.github.jaisurya-dev-art.rigby2d` only if you need PSD import (`ag-psd`) or Python scripting (`pyodide`).

---

## CLI Usage (`bin/rigby.js`)

```powershell
# Show available CLI subcommands
node libraries/com.github.jaisurya-dev-art.rigby2d/bin/rigby.js --help
```

Common operations (see `libraries/com.github.jaisurya-dev-art.rigby2d/docs/cli.md` for full flags):
- Inspect `.rigby`, `.json`, or `.skel` projects, bones, slots, skins, constraints, and animations.
- Validate missing images, empty timelines, and round-trip `.json` / `.skel` compatibility.
- Lint animations for frame jumps, broken loops, invalid attachment keys, and IK overrides.
- Convert between `.rigby`, skeleton JSON (`3.8` / `4.2` / `4.3`), and binary `.skel` (`4.3`).
- Export rendered animations to sprite sheets (`PNG + JSON hash`), PNG frame sequences, or Defold models/atlases.

---

## Built-In MCP Server (`src/mcp/server.js`)

Start directly with `node` (never via `npm run`, which pollutes stdout):

```powershell
# Verify MCP server entrypoint
node libraries/com.github.jaisurya-dev-art.rigby2d/src/mcp/server.js --help
```

Client configuration (`mcpServers` JSON):

```json
{
  "mcpServers": {
    "rigby2d": {
      "command": "node",
      "args": [
        "D:\\agentskills\\game-dev-skills\\libraries\\com.github.jaisurya-dev-art.rigby2d\\src\\mcp\\server.js",
        "--root",
        "D:\\agentskills\\game-dev-skills\\projects"
      ]
    }
  }
}
```

### Core MCP Tools
- **Inspect & Validate:** `inspect_project`, `describe_rig`, `describe_animation`, `sample_pose`, `validate_project`, `world_to_local`, `lint_animations`.
- **Convert & Export:** `convert_project`, `export_sprite_sheet`, `export_defold_model`.
- **Authoring & Film:** AutoRig (PSD/SVG/Aseprite), bones/meshes/IK/physics constraints, 2.5D turn & warp deformers, pose libraries, face controls, audio & viseme lip-sync, and Python scripting (`run_script`).

---

## Bundled Game Engine Runtimes (`runtimes/`)

All 9 runtimes live inside `libraries/com.github.jaisurya-dev-art.rigby2d/runtimes/` and play the same animation frame-for-frame as the editor:

| Engine | Path |
|---|---|
| **Godot 4.3+** | `runtimes/godot/addons/rigby2d/` |
| **Unity 2021.3+ / 6** | `runtimes/unity/com.rigby2d.unity/` |
| **Defold 1.14+** | `runtimes/defold/` |
| **Cocos Creator 3.8** | `runtimes/cocos/` |
| **Phaser 3.60+ / 4** | `runtimes/phaser/` |
| **PixiJS 8 (WebGPU)** | `runtimes/pixi/` |
| **Ren'Py 8.3+** | `runtimes/renpy/` |
| **JavaScript / Rust** | `docs/runtimes.md` · `runtimes/README.md` |

---

## Reference Docs

- CLI guide: `libraries/com.github.jaisurya-dev-art.rigby2d/docs/cli.md`
- MCP guide & tool reference: `libraries/com.github.jaisurya-dev-art.rigby2d/docs/mcp.md` · `docs/mcp-tools.md`
- AutoRig, meshes, constraints & 2.5D deformers: `docs/autorig.md` · `docs/meshes.md` · `docs/constraints.md`
- Runtimes & export: `docs/runtimes.md` · `docs/export.md`
