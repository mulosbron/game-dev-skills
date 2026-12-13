#!/usr/bin/env python3
"""
Lightweight stdio JSON-RPC / MCP tool server exposing the pixel-art-pond-water scripts.

Supports:
  - initialize
  - tools/list
  - tools/call (bake_pond_maps, compute_dark_cut, render_pond_demo, audit_pond_water)

Zero external MCP SDK required (uses Python stdlib + local scripts/).
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
TOOLS_SPEC = json.loads((Path(__file__).resolve().parent / "tool_definitions.json").read_text(encoding="utf-8"))


def call_tool(name: str, args: Dict[str, Any]) -> Dict[str, Any]:
    if name == "bake_pond_maps":
        cmd = [sys.executable, str(SCRIPTS / "bake_pond_maps.py"), "--water-mask", args["water_mask"], "--out-dir", args["out_dir"]]
        if args.get("lily_mask"):
            cmd.extend(["--lily-mask", args["lily_mask"]])
    elif name == "compute_dark_cut":
        cmd = [sys.executable, str(SCRIPTS / "compute_dark_cut.py"), *args["inputs"], "--percentile", str(args.get("percentile", 15.0))]
    elif name == "render_pond_demo":
        cmd = [
            sys.executable,
            str(SCRIPTS / "generate_demo_scene.py"),
            "--out-dir",
            args["out_dir"],
            "--fps",
            str(args.get("fps", 12)),
            "--scale",
            str(args.get("scale", 2)),
        ]
    elif name == "audit_pond_water":
        cmd = [sys.executable, str(SCRIPTS / "audit_pond_frames.py")]
        if args.get("strict", True):
            cmd.append("--strict")
    else:
        return {"isError": True, "content": [{"type": "text", "text": f"Unknown tool: {name}"}]}

    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    output = proc.stdout.strip() or proc.stderr.strip()
    return {
        "isError": proc.returncode != 0,
        "content": [{"type": "text", "text": output}],
    }


def handle_request(req: Dict[str, Any]) -> Dict[str, Any] | None:
    method = req.get("method")
    req_id = req.get("id")
    params = req.get("params") or {}

    if method == "initialize":
        result = {
            "protocolVersion": "2024-11-05",
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "pixel-art-pond-water-tools", "version": "1.0.0"},
        }
    elif method == "notifications/initialized":
        return None
    elif method == "tools/list":
        result = {
            "tools": [
                {
                    "name": t["name"],
                    "description": t["description"],
                    "inputSchema": t["inputSchema"],
                }
                for t in TOOLS_SPEC["tools"]
            ]
        }
    elif method == "tools/call":
        result = call_tool(params.get("name", ""), params.get("arguments") or {})
    else:
        return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Method not found: {method}"}}

    return {"jsonrpc": "2.0", "id": req_id, "result": result}


def main() -> None:
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
            resp = handle_request(req)
            if resp is not None:
                sys.stdout.write(json.dumps(resp) + "\n")
                sys.stdout.flush()
        except Exception as exc:  # pragma: no cover
            err = {"jsonrpc": "2.0", "id": None, "error": {"code": -32603, "message": str(exc)}}
            sys.stdout.write(json.dumps(err) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
