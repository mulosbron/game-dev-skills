#!/usr/bin/env python3
"""
UniRig Environment Doctor, Pipeline Planner & Runner (tools/unirig_tool.py).

Project-agnostic CLI & library wrapper for VAST-AI-Research/UniRig (SIGGRAPH '25):
- `doctor`: Inspects Python, PyTorch/CUDA, GPU VRAM (>= 8 GB), sparse/graph extensions
  (`spconv`, `torch_scatter`, `torch_cluster`, `flash_attn`), `numpy`, `git`, `bash`,
  and local UniRig repository availability without modifying active environments.
- `plan`: Validates mesh format (.obj/.fbx/.glb/.vrm) and builds the 3-stage pipeline
  commands (`generate_skeleton.sh` -> `generate_skin.sh` -> `merge.sh`).
- `run`: Executes selected stage(s) via `bash` inside the UniRig repo, or returns a
  structured dry-run / missing-repo diagnostic.
"""

from __future__ import annotations

import argparse
import importlib.metadata
import importlib.util
import json
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

WORKSPACE_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_REPO_CANDIDATES = [
    WORKSPACE_ROOT / "libraries" / "com.github.vast-ai-research.unirig",
    WORKSPACE_ROOT / "libraries" / "UniRig",
]
SUPPORTED_EXTENSIONS = {".obj", ".fbx", ".glb", ".vrm"}
MIN_VRAM_GB = 8.0


def _probe_module(mod_name: str, dist_name: str | None = None) -> dict[str, Any]:
    """Check whether a Python package is importable and report its version."""
    spec = importlib.util.find_spec(mod_name)
    if spec is None:
        return {"installed": False, "version": None}
    version = None
    for pkg in (dist_name or mod_name, mod_name.replace("_", "-")):
        try:
            version = importlib.metadata.version(pkg)
            break
        except importlib.metadata.PackageNotFoundError:
            continue
    return {"installed": True, "version": version}


def _probe_nvidia_smi() -> dict[str, Any]:
    """Query GPU name and VRAM via nvidia-smi without importing torch."""
    exe = shutil.which("nvidia-smi")
    if not exe:
        return {"available": False, "gpus": [], "meets_8gb_vram": False}
    try:
        proc = subprocess.run(
            [exe, "--query-gpu=name,memory.total", "--format=csv,noheader,nounits"],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        if proc.returncode != 0:
            return {"available": False, "gpus": [], "meets_8gb_vram": False, "error": proc.stderr.strip()}
        gpus = []
        meets = False
        for line in proc.stdout.strip().splitlines():
            parts = [p.strip() for p in line.split(",")]
            if len(parts) >= 2:
                try:
                    vram_mb = float(parts[1])
                except ValueError:
                    vram_mb = 0.0
                vram_gb = round(vram_mb / 1024.0, 2)
                if vram_gb >= MIN_VRAM_GB:
                    meets = True
                gpus.append({"name": parts[0], "vram_mb": vram_mb, "vram_gb": vram_gb})
        return {"available": bool(gpus), "gpus": gpus, "meets_8gb_vram": meets}
    except Exception as exc:
        return {"available": False, "gpus": [], "meets_8gb_vram": False, "error": str(exc)}


def _resolve_repo_path(repo_path: str = "") -> Path | None:
    """Resolve an explicit UniRig repository path or locate a local clone."""
    if repo_path:
        p = Path(repo_path).expanduser().resolve()
        return p if p.exists() else None
    for candidate in DEFAULT_REPO_CANDIDATES:
        if candidate.exists() and (candidate / "launch" / "inference").exists():
            return candidate
    return None


def run_doctor(repo_path: str = "") -> dict[str, Any]:
    """Inspect local Python, PyTorch, CUDA, UniRig extensions, and repo readiness."""
    py_ver = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
    py_is_311 = sys.version_info[:2] == (3, 11)

    torch_info: dict[str, Any] = _probe_module("torch")
    if torch_info["installed"]:
        try:
            import torch  # type: ignore

            torch_info["cuda_available"] = bool(torch.cuda.is_available())
            torch_info["cuda_version"] = getattr(torch.version, "cuda", None)
            torch_info["device_count"] = int(torch.cuda.device_count()) if torch_info["cuda_available"] else 0
        except Exception as exc:
            torch_info["cuda_available"] = False
            torch_info["error"] = str(exc)

    numpy_info = _probe_module("numpy")
    spconv_info = _probe_module("spconv")
    scatter_info = _probe_module("torch_scatter")
    cluster_info = _probe_module("torch_cluster")
    flash_info = _probe_module("flash_attn")
    gpu_info = _probe_nvidia_smi()

    resolved_repo = _resolve_repo_path(repo_path)
    bash_path = shutil.which("bash")
    git_path = shutil.which("git")

    warnings: list[str] = []
    if not py_is_311:
        warnings.append(f"Current Python is {py_ver}; UniRig recommends a dedicated Python 3.11 environment.")
    if not torch_info["installed"] or not torch_info.get("cuda_available"):
        warnings.append("PyTorch with CUDA is not active in the current interpreter.")
    if not gpu_info.get("meets_8gb_vram"):
        warnings.append("CUDA GPU with >= 8 GB VRAM was not detected via nvidia-smi.")
    for name, info in (
        ("spconv", spconv_info),
        ("torch_scatter", scatter_info),
        ("torch_cluster", cluster_info),
    ):
        if not info["installed"]:
            warnings.append(f"Missing required UniRig extension: {name}")
    if resolved_repo is None:
        warnings.append(
            "Local UniRig repository not found. Clone https://github.com/VAST-AI-Research/UniRig "
            f"to '{DEFAULT_REPO_CANDIDATES[0]}' or pass --repo."
        )
    if not bash_path:
        warnings.append("`bash` was not found on PATH (required on Windows via Git Bash or WSL2 for launch/inference/*.sh).")

    ready = (
        resolved_repo is not None
        and bool(bash_path)
        and torch_info["installed"]
        and bool(torch_info.get("cuda_available"))
        and spconv_info["installed"]
        and scatter_info["installed"]
        and cluster_info["installed"]
    )

    return {
        "tool": "unirig_doctor",
        "ready": ready,
        "python": {"version": py_ver, "recommended_3_11": py_is_311, "executable": sys.executable},
        "gpu_nvidia_smi": gpu_info,
        "packages": {
            "torch": torch_info,
            "numpy": numpy_info,
            "spconv": spconv_info,
            "torch_scatter": scatter_info,
            "torch_cluster": cluster_info,
            "flash_attn": flash_info,
        },
        "cli_binaries": {"git": git_path, "bash": bash_path},
        "repo": {
            "requested": repo_path or None,
            "resolved": str(resolved_repo) if resolved_repo else None,
            "upstream_url": "https://github.com/VAST-AI-Research/UniRig",
            "huggingface_url": "https://huggingface.co/VAST-AI/UniRig",
        },
        "warnings": warnings,
        "recommended_setup": [
            "git clone https://github.com/VAST-AI-Research/UniRig libraries/com.github.vast-ai-research.unirig",
            "conda create -n UniRig python=3.11 -y && conda activate UniRig",
            "python -m pip install torch torchvision && python -m pip install -r requirements.txt",
            "python -m pip install spconv-cu121",
            "python -m pip install torch_scatter torch_cluster -f https://data.pyg.org/whl/torch-2.3.1+cu121.html --no-cache-dir",
            "python -m pip install numpy==1.26.4",
        ],
    }


def _to_posix(path_str: str | Path) -> str:
    """Convert path separators to forward slashes for bash scripts."""
    return str(path_str).replace("\\", "/")


def build_pipeline_plan(
    input_mesh: str,
    out_dir: str,
    seed: int = 42,
    repo_path: str = "",
) -> dict[str, Any]:
    """Validate input mesh format and construct the 3-stage UniRig pipeline plan."""
    in_path = Path(input_mesh)
    ext = in_path.suffix.lower()
    if ext not in SUPPORTED_EXTENSIONS:
        return {
            "tool": "unirig_plan",
            "ok": False,
            "error": f"Unsupported mesh extension '{ext}'. Supported formats: {sorted(SUPPORTED_EXTENSIONS)}",
        }

    out_path = Path(out_dir)
    stem = in_path.stem
    skeleton_fbx = out_path / f"{stem}_skeleton.fbx"
    skin_fbx = out_path / f"{stem}_skin.fbx"
    rigged_glb = out_path / f"{stem}_rigged.glb"

    resolved_repo = _resolve_repo_path(repo_path)
    repo_display = str(resolved_repo) if resolved_repo else "<UniRig_repo>"

    stages = [
        {
            "stage": "skeleton",
            "script": "launch/inference/generate_skeleton.sh",
            "input": str(in_path),
            "output": str(skeleton_fbx),
            "command": (
                f'bash launch/inference/generate_skeleton.sh '
                f'--input "{_to_posix(in_path)}" --output "{_to_posix(skeleton_fbx)}" --seed {seed}'
            ),
            "notes": "Autoregressive Skeleton Tree Tokenization; adjust --seed or inspect skeleton before skinning.",
        },
        {
            "stage": "skin",
            "script": "launch/inference/generate_skin.sh",
            "input": str(skeleton_fbx),
            "output": str(skin_fbx),
            "command": (
                f'bash launch/inference/generate_skin.sh '
                f'--input "{_to_posix(skeleton_fbx)}" --output "{_to_posix(skin_fbx)}"'
            ),
            "notes": "Bone-Point Cross Attention per-vertex skinning weight prediction.",
        },
        {
            "stage": "merge",
            "script": "launch/inference/merge.sh",
            "source": str(skin_fbx),
            "target": str(in_path),
            "output": str(rigged_glb),
            "command": (
                f'bash launch/inference/merge.sh '
                f'--source "{_to_posix(skin_fbx)}" --target "{_to_posix(in_path)}" --output "{_to_posix(rigged_glb)}"'
            ),
            "notes": "IMPORTANT: Always pass *_skin.fbx (not *_skeleton.fbx) as --source so skin weights are preserved.",
        },
    ]

    return {
        "tool": "unirig_plan",
        "ok": True,
        "input_mesh": str(in_path),
        "input_exists": in_path.exists(),
        "format": ext,
        "seed": seed,
        "repo_resolved": str(resolved_repo) if resolved_repo else None,
        "working_directory": repo_display,
        "outputs": {
            "skeleton_fbx": str(skeleton_fbx),
            "skin_fbx": str(skin_fbx),
            "rigged_glb": str(rigged_glb),
        },
        "stages": stages,
    }


def run_pipeline(
    stage: str,
    input_mesh: str,
    out_dir: str,
    seed: int = 42,
    repo_path: str = "",
    dry_run: bool = False,
) -> dict[str, Any]:
    """Execute one or all UniRig stages via bash, or report dry-run / missing repo."""
    plan = build_pipeline_plan(input_mesh=input_mesh, out_dir=out_dir, seed=seed, repo_path=repo_path)
    if not plan.get("ok"):
        return plan

    selected = plan["stages"] if stage == "all" else [s for s in plan["stages"] if s["stage"] == stage]
    if not selected:
        return {"tool": "unirig_run", "ok": False, "error": f"Unknown stage '{stage}'."}

    if dry_run:
        return {"tool": "unirig_run", "ok": True, "dry_run": True, "plan": plan, "selected_stages": selected}

    resolved_repo = _resolve_repo_path(repo_path)
    if resolved_repo is None:
        return {
            "tool": "unirig_run",
            "ok": False,
            "error": "UniRig repository not found locally. Clone VAST-AI-Research/UniRig first or pass --repo.",
            "plan": plan,
        }

    bash_exe = shutil.which("bash")
    if not bash_exe:
        return {
            "tool": "unirig_run",
            "ok": False,
            "error": "`bash` executable not found on PATH. Install Git Bash or WSL2 to run launch/inference/*.sh.",
            "plan": plan,
        }

    Path(out_dir).mkdir(parents=True, exist_ok=True)
    executed = []
    for item in selected:
        script_path = resolved_repo / item["script"]
        if not script_path.exists():
            return {
                "tool": "unirig_run",
                "ok": False,
                "error": f"Missing UniRig script: {script_path}",
                "executed": executed,
            }
        proc = subprocess.run(
            [bash_exe, "-lc", item["command"]],
            cwd=str(resolved_repo),
            capture_output=True,
            text=True,
            check=False,
        )
        executed.append(
            {
                "stage": item["stage"],
                "returncode": proc.returncode,
                "stdout_tail": proc.stdout[-1500:],
                "stderr_tail": proc.stderr[-1500:],
            }
        )
        if proc.returncode != 0:
            return {"tool": "unirig_run", "ok": False, "failed_stage": item["stage"], "executed": executed}

    return {"tool": "unirig_run", "ok": True, "executed": executed, "outputs": plan["outputs"]}


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="UniRig 3D Auto-Rigging Doctor, Planner & Runner")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_doc = sub.add_parser("doctor", help="Inspect Python, PyTorch, CUDA, GPU VRAM & UniRig dependencies")
    p_doc.add_argument("--repo", default="", help="Optional path to local UniRig clone")
    p_doc.add_argument("--json", action="store_true", help="Emit JSON output")

    p_plan = sub.add_parser("plan", help="Validate mesh and generate 3-stage UniRig pipeline commands")
    p_plan.add_argument("--input", required=True, help="Input 3D mesh (.obj, .fbx, .glb, .vrm)")
    p_plan.add_argument("--out-dir", required=True, help="Directory for skeleton, skin, and rigged outputs")
    p_plan.add_argument("--seed", type=int, default=42, help="Skeleton sampling seed (default: 42)")
    p_plan.add_argument("--repo", default="", help="Optional path to local UniRig clone")
    p_plan.add_argument("--json", action="store_true", help="Emit JSON output")

    p_run = sub.add_parser("run", help="Run UniRig inference stage(s) inside a local UniRig clone")
    p_run.add_argument("--stage", choices=["skeleton", "skin", "merge", "all"], default="all")
    p_run.add_argument("--input", required=True, help="Input 3D mesh (.obj, .fbx, .glb, .vrm)")
    p_run.add_argument("--out-dir", required=True, help="Directory for outputs")
    p_run.add_argument("--seed", type=int, default=42)
    p_run.add_argument("--repo", default="")
    p_run.add_argument("--dry-run", action="store_true", help="Return planned commands without executing")
    p_run.add_argument("--json", action="store_true", help="Emit JSON output")
    return parser


def main() -> int:
    args = _build_parser().parse_args()
    if args.cmd == "doctor":
        res = run_doctor(repo_path=args.repo)
    elif args.cmd == "plan":
        res = build_pipeline_plan(input_mesh=args.input, out_dir=args.out_dir, seed=args.seed, repo_path=args.repo)
    else:
        res = run_pipeline(
            stage=args.stage,
            input_mesh=args.input,
            out_dir=args.out_dir,
            seed=args.seed,
            repo_path=args.repo,
            dry_run=args.dry_run,
        )

    if getattr(args, "json", False):
        print(json.dumps(res, indent=2))
    else:
        print(json.dumps(res, indent=2))
    return 0 if res.get("ok", True) else 1


if __name__ == "__main__":
    raise SystemExit(main())
