#!/usr/bin/env python3
"""Prompt builder tool for Steps 1 (scene), 2 (clean plate), and 6 (animated sprite sheet)."""

from __future__ import annotations

import argparse
import sys


def build_scene_prompt(
    *,
    mood: str = "quiet",
    setting: str = "a small market square",
    path_desc: str = "A wide cobbled lane crosses the picture horizontally, left clear for walking.",
    top_desc: str = "two narrow houses and a bakery, each with a street-level door and a shuttered window.",
    props_desc: str = "a stone well, a handcart, two barrels, a flower box and a sleeping cat.",
    bottom_desc: str = "a strip of meadow behind a waist-high stone wall.",
    tile_size: int = 16,
    player_height: int = 32,
    lighting: str = "Soft morning light from the upper left.",
) -> str:
    """Build the Step 1 prompt: a gameplay-looking scene to cut sprites from."""
    return " ".join([
        f"Gameplay screenshot from a {mood} 2D pixel art role-playing game showing {setting},",
        "seen from a high three-quarter angle. It must look like the running game, not concept art.",
        path_desc,
        f"Upper part: {top_desc}",
        f"On and beside the lane: {props_desc}",
        f"Lower part: {bottom_desc}",
        f"Ground on a {tile_size} px tile grid; houses and objects are distinct sprites standing on it,",
        f"sized for a hero about {player_height} px tall.",
        "Flat colour areas, little grain, a dark edge around objects.",
        lighting,
        "Leave out people, interface and lettering.",
    ])


def build_remove_prompt(
    *,
    fill_surfaces: list[str],
    remove_items: list[str],
    keep_static: list[str],
) -> str:
    """Build the Step 2 prompt: one edit that lifts the props off the background."""
    return (
        f"Erase only these: {', '.join(remove_items)}. Paint the gaps with the surface that would be "
        f"underneath ({', '.join(fill_surfaces)}). Everything else, including {', '.join(keep_static)}, "
        "stays pixel for pixel where it is, at the same size and in the same style."
    )


def build_sheet_prompt(
    *,
    count_word: str = "Four",
    subject: str = "tabby cat",
    rows: int = 2,
    cols: int = 2,
    facing: str = "left",
    row_poses: list[str] | None = None,
    design_details: str = "Orange coat with darker stripes, white paws, green eyes, one-pixel dark edge.",
    target_height: int = 18,
    palette_mood: str = "soft earthy colours",
    reference_scene: str = "market square scene",
) -> str:
    """Build the Step 6 prompt: an animation sheet that matches the scene."""
    poses = row_poses or [
        "Top row: cat sitting, cat washing a paw.",
        "Bottom row: cat mid-leap, cat walking with tail up.",
    ]
    return " ".join([
        f"Sprite sheet: {count_word} poses of one {subject} laid out {rows}x{cols}, each facing {facing},",
        "identical design and proportions.",
        *poses,
        design_details,
        f"About {target_height} px tall with the same pixel size and {palette_mood} as the {reference_scene}.",
        "Each pose centred in its own cell with wide margins on a plain background,",
        "without shadows, floor, lettering or cell borders.",
    ])


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Generate SpriteCook workflow prompts.")
    sub = parser.add_subparsers(dest="stage", required=True)

    p_scene = sub.add_parser("scene", help="Step 1: Generate game screenshot scene prompt")
    p_scene.add_argument("--mood", default="quiet")
    p_scene.add_argument("--setting", default="a small market square")
    p_scene.add_argument("--tile-size", type=int, default=16)
    p_scene.add_argument("--player-height", type=int, default=32)
    p_scene.add_argument("--lighting", default="Soft morning light from the upper left.")

    p_rem = sub.add_parser("remove", help="Step 2: Generate clean-plate prop removal prompt")
    p_rem.add_argument(
        "--surfaces",
        nargs="+",
        default=["cobbles", "plaster wall", "meadow grass"],
    )
    p_rem.add_argument(
        "--remove",
        nargs="+",
        default=["the handcart", "both barrels", "the flower box", "the sleeping cat"],
    )
    p_rem.add_argument(
        "--keep",
        nargs="+",
        default=["the houses", "doors", "shutters", "the stone wall", "the lane"],
    )

    p_sheet = sub.add_parser("sheet", help="Step 6: Generate animated sprite sheet prompt")
    p_sheet.add_argument("--count-word", default="Four")
    p_sheet.add_argument("--subject", default="tabby cat")
    p_sheet.add_argument("--rows", type=int, default=2)
    p_sheet.add_argument("--cols", type=int, default=2)
    p_sheet.add_argument("--facing", default="left")
    p_sheet.add_argument("--target-height", type=int, default=18)
    p_sheet.add_argument("--palette-mood", default="soft earthy colours")
    p_sheet.add_argument("--reference-scene", default="market square scene")

    args = parser.parse_args(argv)
    if args.stage == "scene":
        print(
            build_scene_prompt(
                mood=args.mood,
                setting=args.setting,
                tile_size=args.tile_size,
                player_height=args.player_height,
                lighting=args.lighting,
            )
        )
    elif args.stage == "remove":
        print(
            build_remove_prompt(
                fill_surfaces=args.surfaces,
                remove_items=args.remove,
                keep_static=args.keep,
            )
        )
    elif args.stage == "sheet":
        print(
            build_sheet_prompt(
                count_word=args.count_word,
                subject=args.subject,
                rows=args.rows,
                cols=args.cols,
                facing=args.facing,
                target_height=args.target_height,
                palette_mood=args.palette_mood,
                reference_scene=args.reference_scene,
            )
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
