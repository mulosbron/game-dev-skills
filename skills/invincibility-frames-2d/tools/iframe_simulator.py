#!/usr/bin/env python3
"""CLI tick simulator and timeline exporter for 2D Invincibility Frames.

Examples:
    python3 tools/iframe_simulator.py --look blink --ticks 40
    python3 tools/iframe_simulator.py --look all --ticks 90 --format json --output schedule.json
    python3 tools/iframe_simulator.py --look flash_red --ticks 95 --format csv
"""

from __future__ import annotations

import argparse
import csv
from dataclasses import asdict
import io
import json
from pathlib import Path
import sys
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "generic"))

from iframes_spec import ALL_ACTIVE_LOOKS, IFramesController, Look, SHADER_OFF  # noqa: E402


def simulate_look(
    look: Look,
    total_ticks: int,
    duration_ticks: int = 90,
    hit_stop_ticks: int = 4,
    width: int = 32,
    height: int = 32,
) -> List[Dict[str, Any]]:
    ctrl = IFramesController(
        look=look,
        duration_ticks=duration_ticks,
        hit_stop_ticks=hit_stop_ticks,
        sprite_width=width,
        sprite_height=height,
    )
    rows: List[Dict[str, Any]] = []
    for tick in range(total_ticks):
        if tick == 0:
            ctrl.hit()
        else:
            ctrl.tick()
        st = ctrl.sprite
        rows.append(
            {
                "tick": tick,
                "k": ctrl.k,
                "invincible": ctrl.is_invincible,
                "paused": ctrl.paused,
                "visible": st.visible,
                "alpha": round(st.alpha, 4),
                "offset_x": round(st.offset_x, 3),
                "offset_y": round(st.offset_y, 3),
                "scale_x": round(st.scale_x, 4),
                "scale_y": round(st.scale_y, 4),
                "shader_mode": st.shader_mode,
                "shader_color": list(st.shader_color),
                "shader_ring": st.shader_ring,
                "front_extras": len(st.extras_front),
                "back_extras": len(st.extras_back),
            }
        )
    return rows


def render_ascii(look: Look, rows: List[Dict[str, Any]]) -> str:
    chars: List[str] = []
    for r in rows:
        if not r["invincible"]:
            chars.append(".")
        elif look == Look.BLINK:
            chars.append("#" if r["visible"] else "_")
        elif look in (Look.SEE_THROUGH, Look.FADE):
            a = r["alpha"]
            chars.append("#" if a > 0.75 else ("+" if a > 0.5 else "-"))
        elif look in (Look.FLASH_RED, Look.FLASH_WHITE, Look.DARK, Look.RAINBOW):
            chars.append("*" if r["shader_mode"] != SHADER_OFF else "-")
        elif look == Look.JITTER:
            ox = r["offset_x"]
            chars.append("<" if ox < 0 else (">" if ox > 0 else "|"))
        elif look == Look.SQUASH:
            sx = r["scale_x"]
            chars.append("W" if sx > 1.0 else ("T" if sx < 1.0 else "|"))
        elif look in (Look.OUTLINE, Look.ECHO):
            chars.append(str(r["shader_ring"]))
        elif look == Look.BUBBLE:
            chars.append("O" if r["front_extras"] > 0 else "_")
        elif look == Look.SPARKLES:
            chars.append(str(r["front_extras"]))
        else:
            chars.append(".")
    return f"{look.value:12s} | {''.join(chars)}"


def main() -> int:
    parser = argparse.ArgumentParser(description="Simulate 2D i-frame ticks and export schedules.")
    parser.add_argument(
        "--look",
        default="all",
        help="Look name (e.g. blink, flash_red, echo) or 'all'.",
    )
    parser.add_argument("--ticks", type=int, default=40, help="Number of ticks to simulate (default: 40).")
    parser.add_argument("--duration", type=int, default=90, help="Invincibility window in ticks (default: 90).")
    parser.add_argument("--hit-stop", type=int, default=4, help="Hit-stop freeze ticks (default: 4).")
    parser.add_argument("--width", type=int, default=32, help="Sprite width in texels (default: 32).")
    parser.add_argument("--height", type=int, default=32, help="Sprite height in texels (default: 32).")
    parser.add_argument("--format", choices=("ascii", "json", "csv"), default="ascii")
    parser.add_argument("--output", type=str, default="", help="Optional output file path.")
    args = parser.parse_args()

    looks = list(ALL_ACTIVE_LOOKS) if args.look.lower() == "all" else [Look(args.look.lower())]
    results = {
        lk.value: simulate_look(lk, args.ticks, args.duration, args.hit_stop, args.width, args.height)
        for lk in looks
    }

    if args.format == "ascii":
        header = f"Ticks 0..{args.ticks - 1} (duration={args.duration}, hit_stop={args.hit_stop})\n"
        lines = [header] + [render_ascii(lk, results[lk.value]) for lk in looks]
        text = "\n".join(lines) + "\n"
    elif args.format == "json":
        text = json.dumps(results, indent=2) + "\n"
    else:
        buf = io.StringIO()
        fieldnames = ["look"] + list(results[looks[0].value][0].keys())
        writer = csv.DictWriter(buf, fieldnames=fieldnames)
        writer.writeheader()
        for lk in looks:
            for row in results[lk.value]:
                writer.writerow({"look": lk.value, **row})
        text = buf.getvalue()

    if args.output:
        out_path = Path(args.output)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(text, encoding="utf-8")
        print(f"Wrote {args.format} simulation to {out_path}")
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
