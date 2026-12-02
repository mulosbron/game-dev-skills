#!/usr/bin/env python3
"""Scale 2D follow camera parameters from the 128x128 px baseline to any view size and Unity PPU."""

import argparse
import json
import math


def compute_params(view_w: float, view_h: float, ppu: float, fps: float) -> dict:
    sx = view_w / 128.0
    sy = view_h / 128.0
    dt = 1.0 / fps

    def exp_pct(rate: float) -> float:
        return (1.0 - math.exp(-rate * dt)) * 100.0

    def cm_damp(rate: float) -> float:
        return round(4.605 / rate, 4)

    ortho_min = (view_h / 2.0) / ppu
    ortho_max = (view_h * (240.0 / 128.0) / 2.0) / ppu

    return {
        "input": {
            "view_width_px": view_w,
            "view_height_px": view_h,
            "scale_x": round(sx, 4),
            "scale_y": round(sy, 4),
            "unity_ppu": ppu,
            "fps": fps,
        },
        "smooth": {
            "rate_per_sec": 2.6,
            "exp_step_pct_per_tick": round(exp_pct(2.6), 3),
            "godot_position_smoothing_speed": 2.6,
            "unity_cinemachine_damping": cm_damp(2.6),
        },
        "dead_zone": {
            "half_width_px": round(22.0 * sx, 2),
            "half_height_px": round(18.0 * sy, 2),
            "box_width_px": round(44.0 * sx, 2),
            "box_height_px": round(36.0 * sy, 2),
            "godot_drag_horizontal_margin": 0.34375,
            "godot_drag_vertical_margin": 0.28125,
            "unity_dead_zone_size": [0.34375, 0.28125],
        },
        "room_by_room": {
            "room_size_px": [round(view_w, 2), round(view_h, 2)],
            "room_size_unity_units": [round(view_w / ppu, 4), round(view_h / ppu, 4)],
            "slide_time_sec": 0.55,
            "slide_ticks": round(0.55 * fps),
        },
        "look_ahead": {
            "lead_distance_px": round(32.0 * sx, 2),
            "lead_distance_unity_units": round((32.0 * sx) / ppu, 4),
            "lead_rate_per_sec": 3.4,
            "unity_cinemachine_lookahead_time": 0.5333,
            "unity_cinemachine_lookahead_smoothing": 4.0,
        },
        "points_of_interest": {
            "pull": 0.6,
            "near_px": round(24.0 * sx, 2),
            "far_px": round(60.0 * sx, 2),
            "near_unity_units": round((24.0 * sx) / ppu, 4),
            "far_unity_units": round((60.0 * sx) / ppu, 4),
            "follow_rate_per_sec": 3.5,
            "unity_cinemachine_damping": cm_damp(3.5),
        },
        "aim_offset": {
            "aim_share": 0.45,
            "follow_rate_per_sec": 8.0,
            "unity_cinemachine_damping": cm_damp(8.0),
        },
        "two_targets": {
            "padding_px": round(104.0 * sx, 2),
            "min_view_px": round(view_w, 2),
            "max_view_px": round(240.0 * sx, 2),
            "move_rate_per_sec": 4.5,
            "zoom_rate_per_sec": 3.5,
            "unity_target_radius_units": round((52.0 * sx) / ppu, 4),
            "unity_group_framing_damping": cm_damp(4.0),
            "unity_ortho_size_range": [round(ortho_min, 4), round(ortho_max, 4)],
        },
    }


def format_markdown(data: dict) -> str:
    inp = data["input"]
    lines = [
        f"# Scaled 2D Camera Parameters ({inp['view_width_px']:.0f} x {inp['view_height_px']:.0f} px @ {inp['fps']:.0f} Hz, PPU={inp['unity_ppu']:.0f})",
        "",
        "| Mode | Parameter | Pixel / Engine Value | Unity Units / Cinemachine |",
        "| :--- | :--- | :--- | :--- |",
        f"| **Smooth** | Rate | `2.6 / s` ({data['smooth']['exp_step_pct_per_tick']}% / tick) | Damping `{data['smooth']['unity_cinemachine_damping']}` |",
        f"| **Dead Zone** | Half Box | `+-{data['dead_zone']['half_width_px']} x +- {data['dead_zone']['half_height_px']} px` | Size `(0.34375, 0.28125)` |",
        f"| **Room by Room** | Room / Slide | `{data['room_by_room']['room_size_px'][0]} x {data['room_by_room']['room_size_px'][1]} px`, `0.55 s` ({data['room_by_room']['slide_ticks']} ticks) | `{data['room_by_room']['room_size_unity_units']}` units |",
        f"| **Look-Ahead** | Lead / Rate | `{data['look_ahead']['lead_distance_px']} px`, `3.4 / s` | `{data['look_ahead']['lead_distance_unity_units']}` units (or CM Time `0.5333`, Smooth `4`) |",
        f"| **Points of Interest** | Pull / Near / Far | `0.6`, `{data['points_of_interest']['near_px']} px`, `{data['points_of_interest']['far_px']} px`, `3.5 / s` | Near `{data['points_of_interest']['near_unity_units']}`, Far `{data['points_of_interest']['far_unity_units']}`, Damping `{data['points_of_interest']['unity_cinemachine_damping']}` |",
        f"| **Aim Offset** | Share / Rate | `0.45`, `8.0 / s` | Damping `{data['aim_offset']['unity_cinemachine_damping']}` |",
        f"| **Two Targets** | Padding / View | `{data['two_targets']['padding_px']} px`, `{data['two_targets']['min_view_px']}..{data['two_targets']['max_view_px']} px` | Radius `{data['two_targets']['unity_target_radius_units']}`, Ortho `{data['two_targets']['unity_ortho_size_range']}`, Damping `{data['two_targets']['unity_group_framing_damping']}` |",
    ]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Scale 2D follow camera parameters from 128x128 baseline.")
    parser.add_argument("--view-width", type=float, default=128.0, help="Viewport width in pixels (default: 128)")
    parser.add_argument("--view-height", type=float, default=128.0, help="Viewport height in pixels (default: 128)")
    parser.add_argument("--ppu", type=float, default=16.0, help="Pixels per unit for Unity (default: 16)")
    parser.add_argument("--fps", type=float, default=60.0, help="Simulation ticks per second (default: 60)")
    parser.add_argument("--format", choices=["markdown", "json"], default="markdown", help="Output format")
    args = parser.parse_args()

    result = compute_params(args.view_width, args.view_height, args.ppu, args.fps)
    if args.format == "json":
        print(json.dumps(result, indent=2))
    else:
        print(format_markdown(result))


if __name__ == "__main__":
    main()
