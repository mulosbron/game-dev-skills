#!/usr/bin/env python3
"""
Effekseer Inspector, Doctor, Tutorial Recipes & Runtime Scaffolder (tools/effekseer_tool.py).

Project-agnostic CLI & library helper for Effekseer (MIT-licensed 2D/3D particle VFX):
- `doctor`: Checks local Effekseer editor/CLI binaries, CMake, and Git, and returns
  official documentation links + MIT/CC0 licensing summary.
- `inspect`: Binary parser for `.efkefc` (`EFKE` + chunk table) and legacy `.efk` (`SKFE`).
- `scaffold`: Emits starter integration snippets for `cpp-dx11`, `cpp-llgi-vk`, `cpp-gl`,
  `godot`, `unity`, and `webgpu` with best-practice flags (`deltaSeconds * 60.0f`, `ZNear != ZFar`).
- `recipes`: Lists official tutorial workflows and custom material recipes.
"""

from __future__ import annotations

import argparse
import json
import shutil
import struct
from pathlib import Path
from typing import Any

OFFICIAL_LINKS = {
    "tool_manual": "https://effekseer.github.io/Help_Tool/en/index.html",
    "tutorial_basic": "https://effekseer.github.io/Help_Tool/en/ToolTutorial/01.html",
    "tutorial_material": "https://effekseer.github.io/Help_Tool/en/ToolTutorial/material_01.html",
    "unity_docs": "https://effekseer.github.io/Help_Unity/en/index.html",
    "dxlib_docs": "https://effekseer.github.io/Help_DxLib/index_en.html",
    "github_repo": "https://github.com/effekseer/Effekseer",
}

LICENSE_SUMMARY = {
    "software_and_runtime": "MIT License — Free for personal and commercial use, no credit/quota limits, no mandatory game credits (retain MIT copyright notice).",
    "official_sample_effects": "Mostly CC0 — Free without legal attribution requirement (crediting Effekseer and sample authors is appreciated).",
    "third_party_packs": "External marketplace packs (e.g. itch.io) carry their own licenses; check pack terms before shipping.",
}

EFFEKSEER_RECIPES = [
    {
        "id": "basic_emitter_burst",
        "title": "Basic Particle Burst & F-Curve Color",
        "format": ".efkefc",
        "tutorial_url": OFFICIAL_LINKS["tutorial_basic"],
        "key_nodes": ["Basic Settings (Spawn Count, Life)", "Position / Velocity PVA", "Scale & Rotation F-Curve", "Sprite Render (Additive)"],
        "notes": "Author culling sphere bounds in Editor so DrawParameter::ZNear != ZFar enables automatic frustum culling.",
    },
    {
        "id": "custom_distortion_material",
        "title": "Node-Based Custom Material & Refraction Shockwave",
        "format": ".efkefc",
        "tutorial_url": OFFICIAL_LINKS["tutorial_material"],
        "key_nodes": ["UV Scroll / Noise Sample", "Fresnel / Alpha Erosion", "CustomData1/2 Dynamic Inputs", "Background Distortion Output"],
        "notes": "Effekseer 1.7+ stores both normal and distortion images in EfkEfcProperty::GetNormalImages() with a shared linear flag.",
    },
    {
        "id": "gpu_particles_llgi",
        "title": "High-Count GPU Particles (DX12 / Vulkan / Metal)",
        "format": ".efkefc",
        "tutorial_url": OFFICIAL_LINKS["tool_manual"],
        "key_nodes": ["GPU Particle Emitter", "Curl Noise / Attractor", "Trail Ribbon"],
        "notes": "Call efkManager->Compute() inside a compute pass before BeginRendering() and allocate LLGI SingleFrameMemoryPool.",
    },
]

WINDOWS_TOOL_CANDIDATES = [
    Path("C:/Program Files/Effekseer/Tool/Effekseer.exe"),
    Path("C:/Program Files (x86)/Effekseer/Tool/Effekseer.exe"),
]


def run_doctor() -> dict[str, Any]:
    """Check local Effekseer editor, CMake, and Git availability."""
    effekseer_exe = shutil.which("Effekseer") or shutil.which("Effekseer.exe")
    if not effekseer_exe:
        for cand in WINDOWS_TOOL_CANDIDATES:
            if cand.exists():
                effekseer_exe = str(cand)
                break

    cmake_exe = shutil.which("cmake")
    git_exe = shutil.which("git")

    return {
        "tool": "effekseer_doctor",
        "recommended_release": "1.7x / 1.80.8 (avoid master 1.8 WIP for production)",
        "binaries": {
            "effekseer_editor": effekseer_exe,
            "cmake": cmake_exe,
            "git": git_exe,
        },
        "supported_runtimes": [
            "C++ (DX9, DX11, DX12, Vulkan, OpenGL, Metal, WebGPU)",
            "Unity",
            "Unreal Engine (EffekseerForUE)",
            "Godot (EffekseerForGodot3)",
            "RPG Maker MZ",
            "WebGL",
            "Cocos2d-x",
            "DX Library",
        ],
        "licensing": LICENSE_SUMMARY,
        "official_links": OFFICIAL_LINKS,
    }


def inspect_effect_file(file_path: str) -> dict[str, Any]:
    """Parse `.efkefc` (EFKE container chunks) or `.efk` (SKFE binary) headers."""
    p = Path(file_path)
    if not p.exists():
        return {"tool": "effekseer_inspect", "ok": False, "error": f"File not found: {p}"}

    data = p.read_bytes()
    size_bytes = len(data)
    if size_bytes < 8:
        return {"tool": "effekseer_inspect", "ok": False, "error": "File is too small (< 8 bytes) to be a valid Effekseer file."}

    magic = data[:4]
    version = struct.unpack_from("<I", data, 4)[0]
    warnings: list[str] = []

    if magic == b"EFKE":
        chunks: list[dict[str, Any]] = []
        offset = 8
        while offset + 8 <= size_bytes:
            tag_raw = data[offset : offset + 4]
            chunk_size = struct.unpack_from("<I", data, offset + 4)[0]
            try:
                tag = tag_raw.decode("ascii")
            except UnicodeDecodeError:
                tag = tag_raw.hex()
            if not tag.isprintable():
                break
            chunks.append({"tag": tag, "offset": offset, "size_bytes": chunk_size})
            next_offset = offset + 8 + chunk_size
            if next_offset <= offset or next_offset > size_bytes:
                warnings.append(f"Chunk '{tag}' at offset {offset} has out-of-bounds size {chunk_size}.")
                break
            offset = next_offset
        return {
            "tool": "effekseer_inspect",
            "ok": True,
            "file": str(p),
            "format": "efkefc",
            "magic": "EFKE",
            "container_version": version,
            "file_size_bytes": size_bytes,
            "chunks": chunks,
            "warnings": warnings,
        }

    if magic == b"SKFE":
        return {
            "tool": "effekseer_inspect",
            "ok": True,
            "file": str(p),
            "format": "efk (legacy runtime)",
            "magic": "SKFE",
            "runtime_version": version,
            "file_size_bytes": size_bytes,
            "chunks": [],
            "warnings": ["Legacy .efk runtime binary; prefer .efkefc (1.6+) when editing or inspecting properties."],
        }

    return {
        "tool": "effekseer_inspect",
        "ok": False,
        "file": str(p),
        "magic_hex": magic.hex(),
        "file_size_bytes": size_bytes,
        "error": "Unrecognized file magic; expected 'EFKE' (.efkefc) or 'SKFE' (.efk).",
    }


def _scaffold_templates(effect_name: str) -> dict[str, tuple[str, str]]:
    """Return filename and source code templates for supported Effekseer targets."""
    u16_literal = f'u"{effect_name}"'
    return {
        "cpp-dx11": (
            "effekseer_dx11_starter.cpp",
            f"""// Effekseer C++ DirectX 11 Starter ({effect_name})
#include <Effekseer.h>
#include <EffekseerRendererDX11.h>

struct EffekseerDX11Context {{
    Effekseer::ManagerRef manager;
    EffekseerRendererDX11::RendererRef renderer;
    Effekseer::EffectRef effect;
    Effekseer::Handle handle = -1;

    void Init(ID3D11Device* device, ID3D11DeviceContext* context, int maxSprites = 8000) {{
        manager = Effekseer::Manager::Create(maxSprites);
        renderer = EffekseerRendererDX11::Renderer::Create(device, context, maxSprites);
        renderer->SetRestorationOfStatesFlag(true); // Preserve engine DX11 state

        manager->SetSpriteRenderer(renderer->CreateSpriteRenderer());
        manager->SetRibbonRenderer(renderer->CreateRibbonRenderer());
        manager->SetRingRenderer(renderer->CreateRingRenderer());
        manager->SetTrackRenderer(renderer->CreateTrackRenderer());
        manager->SetModelRenderer(renderer->CreateModelRenderer());
        manager->SetTextureLoader(renderer->CreateTextureLoader());
        manager->SetModelLoader(renderer->CreateModelLoader());
        manager->SetMaterialLoader(renderer->CreateMaterialLoader());
        manager->SetCurveLoader(Effekseer::MakeRefPtr<Effekseer::CurveLoader>());

        // Match engine handedness (LH for standard DirectX)
        manager->SetCoordinateSystem(Effekseer::CoordinateSystem::LH);
        effect = Effekseer::Effect::Create(manager, {u16_literal});
    }}

    void UpdateAndDraw(float deltaSeconds, const Effekseer::Matrix44& view, const Effekseer::Matrix44& proj,
                       const Effekseer::Vector3D& camPos, const Effekseer::Vector3D& camFront) {{
        // Effekseer time unit is 1.0f == 1/60s
        manager->Update(deltaSeconds * 60.0f);

        renderer->SetCameraMatrix(view);
        renderer->SetProjectionMatrix(proj);

        Effekseer::Manager::DrawParameter drawParam;
        drawParam.CameraPosition = camPos;
        drawParam.CameraFrontDirection = camFront;
        drawParam.ZNear = 0.1f;   // Must differ from ZFar to enable sphere frustum culling
        drawParam.ZFar = 1000.0f;
        drawParam.IsSortingEffectsEnabled = true;

        renderer->BeginRendering();
        manager->Draw(drawParam);
        renderer->EndRendering();
    }}
}};
""",
        ),
        "cpp-llgi-vk": (
            "effekseer_vulkan_llgi_starter.cpp",
            f"""// Effekseer C++ Vulkan / LLGI Starter ({effect_name})
#include <Effekseer.h>
#include <EffekseerRendererVulkan.h>
#include <EffekseerRendererLLGI/Common.h>

struct EffekseerVulkanContext {{
    Effekseer::ManagerRef manager;
    EffekseerRenderer::RendererRef renderer;
    Effekseer::RefPtr<EffekseerRenderer::SingleFrameMemoryPool> memoryPool;
    Effekseer::RefPtr<EffekseerRenderer::CommandList> commandList;
    Effekseer::EffectRef effect;

    void Init(VkPhysicalDevice physDev, VkDevice device, VkQueue queue, VkCommandPool cmdPool, int swapCount) {{
        manager = Effekseer::Manager::Create(8000);
        renderer = EffekseerRendererVulkan::Renderer::Create(physDev, device, queue, cmdPool, swapCount, 8000);
        memoryPool = EffekseerRenderer::CreateSingleFrameMemoryPool(renderer->GetGraphicsDevice());
        commandList = EffekseerRenderer::CreateCommandList(renderer->GetGraphicsDevice(), memoryPool);

        manager->SetSpriteRenderer(renderer->CreateSpriteRenderer());
        manager->SetRibbonRenderer(renderer->CreateRibbonRenderer());
        manager->SetRingRenderer(renderer->CreateRingRenderer());
        manager->SetTrackRenderer(renderer->CreateTrackRenderer());
        manager->SetModelRenderer(renderer->CreateModelRenderer());
        manager->SetTextureLoader(renderer->CreateTextureLoader());
        manager->SetModelLoader(renderer->CreateModelLoader());
        manager->SetMaterialLoader(renderer->CreateMaterialLoader());
        manager->SetCurveLoader(Effekseer::MakeRefPtr<Effekseer::CurveLoader>());

        effect = Effekseer::Effect::Create(manager, {u16_literal});
    }}

    void RenderFrame(float deltaSeconds, VkCommandBuffer nativeCmdBuf, const Effekseer::Matrix44& view, const Effekseer::Matrix44& proj) {{
        manager->Update(deltaSeconds * 60.0f); // 1.0f == 1/60s
        memoryPool->NewFrame();
        EffekseerRendererVulkan::BeginCommandList(commandList, nativeCmdBuf);
        renderer->SetCommandList(commandList);
        renderer->SetCameraMatrix(view);
        renderer->SetProjectionMatrix(proj);

        Effekseer::Manager::DrawParameter drawParam;
        drawParam.ZNear = 0.1f;
        drawParam.ZFar = 1000.0f;

        renderer->BeginRendering();
        manager->Draw(drawParam);
        renderer->EndRendering();

        renderer->SetCommandList(nullptr);
        EffekseerRendererVulkan::EndCommandList(commandList);
    }}
}};
""",
        ),
        "cpp-gl": (
            "effekseer_gl_starter.cpp",
            f"""// Effekseer C++ OpenGL3 Starter ({effect_name})
#include <Effekseer.h>
#include <EffekseerRendererGL.h>

// Call renderer->SetRestorationOfStatesFlag(true) when sharing the GL context.
// Advance simulation with manager->Update(deltaSeconds * 60.0f).
// Populate DrawParameter::ZNear != ZFar so sphere frustum culling activates.
// Load with: Effekseer::Effect::Create(manager, {u16_literal});
""",
        ),
        "godot": (
            "effekseer_emitter_helper.gd",
            f"""# EffekseerForGodot3 / Godot Runtime Wrapper
extends Node3D

@export var effect_path: String = "res://effects/{effect_name}"
@export var auto_play: bool = false

@onready var _emitter := get_node_or_null("EffekseerEmitter")

func _ready() -> void:
\tif _emitter and auto_play:
\t\ttrigger_vfx()

func trigger_vfx(dynamic_inputs: Array[float] = []) -> void:
\tif not _emitter:
\t\tpush_warning("Attach an EffekseerEmitter child node from EffekseerForGodot.")
\t\treturn
\tfor i in range(min(dynamic_inputs.size(), 4)):
\t\t_emitter.set_dynamic_input(i, dynamic_inputs[i])
\t_emitter.play()
""",
        ),
        "unity": (
            "EffekseerVfxTrigger.cs",
            f"""// EffekseerForUnity Starter Helper ({effect_name})
using UnityEngine;
using Effekseer;

public class EffekseerVfxTrigger : MonoBehaviour
{{
    public EffekseerEffectAsset effectAsset;
    private EffekseerHandle _handle;

    public void PlayAtOrigin()
    {{
        if (effectAsset == null) return;
        _handle = EffekseerSystem.PlayEffect(effectAsset, transform.position);
        _handle.SetRotation(transform.rotation);
    }}

    public void StopImmediate()
    {{
        _handle.Stop();
    }}
}}
""",
        ),
        "webgpu": (
            "effekseer_webgpu_starter.ts",
            f"""// Effekseer WebGL / WebGPU Runtime Starter ({effect_name})
// Official runtime: https://github.com/effekseer/EffekseerForWebGL
declare const effekseer: any;

export async function initEffekseer(glOrContext: any, effectUrl = "/effects/{effect_name}") {{
  await effekseer.initRuntime("/wasm/effekseer.wasm");
  const ctx = effekseer.createContext();
  ctx.init(glOrContext);
  const effect = ctx.loadEffect(effectUrl, 1.0);
  return {{ ctx, effect }};
}}
""",
        ),
    }


def generate_scaffold(target: str, out_dir: str, effect_name: str = "Effect01.efkefc") -> dict[str, Any]:
    """Write starter Effekseer integration file for the requested engine/backend."""
    templates = _scaffold_templates(effect_name)
    if target not in templates:
        return {
            "tool": "effekseer_scaffold",
            "ok": False,
            "error": f"Unknown target '{target}'. Valid targets: {sorted(templates.keys())}",
        }

    filename, content = templates[target]
    dest_dir = Path(out_dir)
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest_file = dest_dir / filename
    dest_file.write_text(content, encoding="utf-8")

    return {
        "tool": "effekseer_scaffold",
        "ok": True,
        "target": target,
        "effect_name": effect_name,
        "output_file": str(dest_file),
        "bytes_written": len(content.encode("utf-8")),
    }


def list_recipes() -> dict[str, Any]:
    """Return structured Effekseer authoring & material tutorial recipes."""
    return {
        "tool": "effekseer_recipes",
        "ok": True,
        "count": len(EFFEKSEER_RECIPES),
        "official_links": OFFICIAL_LINKS,
        "recipes": EFFEKSEER_RECIPES,
    }


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Effekseer Doctor, Binary Inspector, Recipes & Scaffolder")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_doc = sub.add_parser("doctor", help="Check Effekseer tools, CMake, Git & licensing")
    p_doc.add_argument("--json", action="store_true")

    p_insp = sub.add_parser("inspect", help="Inspect .efkefc or .efk binary header & chunks")
    p_insp.add_argument("file", help="Path to .efkefc or .efk file")
    p_insp.add_argument("--json", action="store_true")

    p_scaf = sub.add_parser("scaffold", help="Generate engine/API starter integration file")
    p_scaf.add_argument("--target", required=True, choices=["cpp-dx11", "cpp-llgi-vk", "cpp-gl", "godot", "unity", "webgpu"])
    p_scaf.add_argument("--out-dir", required=True)
    p_scaf.add_argument("--effect-name", default="Effect01.efkefc")
    p_scaf.add_argument("--json", action="store_true")

    p_rec = sub.add_parser("recipes", help="List Effekseer authoring & material tutorial recipes")
    p_rec.add_argument("--json", action="store_true")
    return parser


def main() -> int:
    args = _build_parser().parse_args()
    if args.cmd == "doctor":
        res = run_doctor()
    elif args.cmd == "inspect":
        res = inspect_effect_file(args.file)
    elif args.cmd == "scaffold":
        res = generate_scaffold(target=args.target, out_dir=args.out_dir, effect_name=args.effect_name)
    else:
        res = list_recipes()

    print(json.dumps(res, indent=2))
    return 0 if res.get("ok", True) else 1


if __name__ == "__main__":
    raise SystemExit(main())
