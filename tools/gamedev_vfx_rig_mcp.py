#!/usr/bin/env python3
"""
Unified GameDev VFX & Auto-Rigging FastMCP Server (tools/gamedev_vfx_rig_mcp.py).

Exposes 8 MCP tools and 3 MCP skill resources over stdio transport for:
- UniRig (3D auto-rigging environment check & 3-stage pipeline planner)
- Effekseer (2D/3D VFX runtime doctor, .efkefc/.efk binary inspector, engine scaffolder)
- Pixel Composer (procedural nearest-neighbor pixel VFX recipes, renderer, .pxc inspector)

IMPORTANT: Never print to stdout in this module because stdio MCP uses stdout for JSON-RPC.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parent
WORKSPACE_ROOT = TOOLS_DIR.parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from mcp.server.fastmcp import FastMCP  # noqa: E402

import effekseer_tool  # noqa: E402
import pixel_composer_tool  # noqa: E402
import unirig_tool  # noqa: E402

mcp = FastMCP("gamedev-vfx-rig")


def _read_skill_markdown(skill_name: str) -> str:
    """Read a skill markdown file safely for MCP resource responses."""
    skill_path = WORKSPACE_ROOT / "skills" / skill_name / "SKILL.md"
    if not skill_path.exists():
        return f"# Missing Skill\nCould not locate `{skill_path}`."
    return skill_path.read_text(encoding="utf-8")


# ----------------------------------------------------------------------------
# UniRig Tools (2)
# ----------------------------------------------------------------------------


@mcp.tool()
def unirig_doctor(repo_path: str = "") -> str:
    """Inspect local Python, PyTorch/CUDA, GPU VRAM (>=8GB), spconv/torch_scatter/torch_cluster, bash, and UniRig repo readiness."""
    return json.dumps(unirig_tool.run_doctor(repo_path=repo_path), indent=2)


@mcp.tool()
def unirig_plan_pipeline(input_mesh: str, out_dir: str, seed: int = 42, repo_path: str = "") -> str:
    """Validate an input mesh (.obj/.fbx/.glb/.vrm) and generate the 3-stage UniRig skeleton -> skin -> merge plan."""
    return json.dumps(
        unirig_tool.build_pipeline_plan(
            input_mesh=input_mesh,
            out_dir=out_dir,
            seed=seed,
            repo_path=repo_path,
        ),
        indent=2,
    )


# ----------------------------------------------------------------------------
# Effekseer Tools (3)
# ----------------------------------------------------------------------------


@mcp.tool()
def effekseer_doctor() -> str:
    """Check Effekseer Editor, CMake, Git availability and return official doc links + MIT/CC0 license summary."""
    return json.dumps(effekseer_tool.run_doctor(), indent=2)


@mcp.tool()
def effekseer_inspect(file_path: str) -> str:
    """Parse an .efkefc (EFKE chunk container) or legacy .efk (SKFE) binary file header and return metadata."""
    return json.dumps(effekseer_tool.inspect_effect_file(file_path=file_path), indent=2)


@mcp.tool()
def effekseer_scaffold(target: str, out_dir: str, effect_name: str = "Effect01.efkefc") -> str:
    """Generate starter Effekseer runtime integration code for cpp-dx11, cpp-llgi-vk, cpp-gl, godot, unity, or webgpu."""
    return json.dumps(
        effekseer_tool.generate_scaffold(target=target, out_dir=out_dir, effect_name=effect_name),
        indent=2,
    )


# ----------------------------------------------------------------------------
# Pixel Composer Tools (3)
# ----------------------------------------------------------------------------


@mcp.tool()
def pixel_composer_list_recipes(category: str = "all") -> str:
    """List Pixel Composer Gallery-inspired procedural pixel VFX recipes (all, cosmic, fire, electric, terrain)."""
    return json.dumps(pixel_composer_tool.list_recipes(category=category), indent=2)


@mcp.tool()
def pixel_composer_render_vfx(
    effect: str,
    out_dir: str,
    frames: int = 12,
    size: int = 64,
    palette: str = "",
    seed: int = 42,
    export_gif: bool = True,
) -> str:
    """Render a crisp nearest-neighbor procedural pixel VFX horizontal _stripN.png (+ optional GIF & meta JSON)."""
    return json.dumps(
        pixel_composer_tool.render_vfx(
            effect=effect,
            out_dir=out_dir,
            frames=frames,
            size=size,
            palette=palette,
            seed=seed,
            export_gif=export_gif,
        ),
        indent=2,
    )


@mcp.tool()
def pixel_composer_inspect_pxc(file_path: str) -> str:
    """Inspect a Pixel Composer (.pxc) node project file (plain or gzip/zlib JSON) for canvas size, frames, and nodes."""
    return json.dumps(pixel_composer_tool.inspect_pxc_file(file_path=file_path), indent=2)


@mcp.tool()
def pixel_composer_dissect_pxc(file_path: str) -> str:
    """Dissect a .pxc project's noise stack, color-ramp mapping, and animation curves into a WebGL/pixel shader replication brief."""
    return json.dumps(pixel_composer_tool.dissect_pxc_file(file_path=file_path), indent=2)


# ----------------------------------------------------------------------------
# Skill Documentation Resources (3)
# ----------------------------------------------------------------------------


@mcp.resource("gamedev://skills/unirig")
def resource_skill_unirig() -> str:
    """Read the UniRig 3D auto-rigging skill guide."""
    return _read_skill_markdown("unirig")


@mcp.resource("gamedev://skills/effekseer")
def resource_skill_effekseer() -> str:
    """Read the Effekseer multi-platform 2D/3D particle VFX skill guide."""
    return _read_skill_markdown("effekseer")


@mcp.resource("gamedev://skills/pixel-composer")
def resource_skill_pixel_composer() -> str:
    """Read the Pixel Composer procedural node-based pixel VFX skill guide."""
    return _read_skill_markdown("pixel-composer")


if __name__ == "__main__":
    mcp.run(transport="stdio")
