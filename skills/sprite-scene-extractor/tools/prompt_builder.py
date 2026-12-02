#!/usr/bin/env python3
"""Prompt builder tool for Steps 1 (scene), 2 (clean plate), and 6 (animated sprite sheet)."""

from __future__ import annotations

import argparse
import sys


def build_scene_prompt(
    *,
    mood: str = "cozy",
    setting: str = "one village street",
    path_desc: str = "A dirt and cobblestone street runs straight across the frame from left to right through the lower middle, wide and empty so the player can walk along it.",
    top_desc: str = "the fronts of three small timber and stone cottages with wooden doors at street level and small windows; one is a little shop with a wooden sign hanging from an iron bracket on its wall.",
    props_desc: str = "three round leafy bushes, a wooden lantern post with a hanging iron lantern, a wooden treasure chest beside a door, a few crates. Two small white chickens pecking on the street.",
    bottom_desc: str = "short grass and a low wooden fence.",
    tile_size: int = 16,
    player_height: int = 32,
    lighting: str = "Even afternoon sunlight.",
) -> str:
    """Build a Step 1 pixel-art game screenshot prompt."""
    return (
        f"An in-game screenshot of a {mood} top-down 2D pixel art RPG, the camera close in on "
        f"{setting} (3/4 top-down view like classic SNES RPGs), not an illustration. "
        f"{path_desc} "
        f"Along the top: {top_desc} "
        f"Along the street: {props_desc} "
        f"Below the street: {bottom_desc} "
        f"Ground made from a {tile_size}x{tile_size} pixel tileset, buildings and props as separate "
        f"game sprites on that grid, the player character would be about {player_height} pixels tall. "
        f"Clean readable sprites, flat colour blocks, minimal texture noise, dark outlines on props. "
        f"{lighting} No characters, no UI, no text."
    )


def build_remove_prompt(
    *,
    fill_surfaces: list[str],
    remove_items: list[str],
    keep_static: list[str],
) -> str:
    """Build a Step 2 single-edit clean-plate prop removal prompt."""
    surfaces = ", ".join(fill_surfaces)
    removals = ", ".join(remove_items)
    static = ", ".join(keep_static)
    return (
        f"Remove these objects and fill where they were with what is behind them ({surfaces}): "
        f"{removals}. "
        f"Change nothing else: keep every other pixel, the {static} exactly where they are, "
        f"same size, same pixel art style."
    )


def build_sheet_prompt(
    *,
    count_word: str = "Four",
    subject: str = "small white hen",
    rows: int = 2,
    cols: int = 2,
    facing: str = "left",
    row_poses: list[str] | None = None,
    design_details: str = (
        "Plump round white body, small red comb and wattle, yellow-orange beak and legs, "
        "a few light grey feather lines on the wing and tail, clean dark brown 1 pixel outline."
    ),
    target_height: int = 20,
    palette_mood: str = "warm muted palette",
    reference_scene: str = "reference village scene",
) -> str:
    """Build a Step 6 style-matched animated sprite sheet prompt."""
    poses = row_poses or [
        "Row 1: hen standing, hen pecking the ground with its head down.",
        "Row 2: hen running with wings flapped up, hen walking mid-step.",
    ]
    pose_text = " ".join(poses)
    return (
        f"{count_word} {subject} sprites for a top-down 3/4 view pixel art RPG, in a {rows}x{cols} grid, "
        f"all facing {facing}, same design and scale. "
        f"{pose_text} "
        f"{design_details} "
        f"Tiny low-resolution sprites about {target_height} pixels tall, in the same chunky pixel scale "
        f"and {palette_mood} as the {reference_scene}. "
        f"One {subject} centered in each cell, generous empty space, no shadows, no ground, no text, no grid lines."
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Generate SpriteCook workflow prompts.")
    sub = parser.add_subparsers(dest="stage", required=True)

    p_scene = sub.add_parser("scene", help="Step 1: Generate game screenshot scene prompt")
    p_scene.add_argument("--mood", default="cozy")
    p_scene.add_argument("--setting", default="one village street")
    p_scene.add_argument("--tile-size", type=int, default=16)
    p_scene.add_argument("--player-height", type=int, default=32)
    p_scene.add_argument("--lighting", default="Even afternoon sunlight.")

    p_rem = sub.add_parser("remove", help="Step 2: Generate clean-plate prop removal prompt")
    p_rem.add_argument(
        "--surfaces",
        nargs="+",
        default=["grass", "house wall", "stone base", "dirt street"],
    )
    p_rem.add_argument(
        "--remove",
        nargs="+",
        default=[
            "the three white chickens on the street",
            "all the round green bushes",
            "the iron lantern hanging from the wooden lantern post (keep the wooden post and its arm)",
            "the warm glow of that lantern",
            "the hanging wooden anvil sign board and its two short chains (keep the black iron bracket bar on the wall)",
            "and the wooden treasure chest",
        ],
    )
    p_rem.add_argument(
        "--keep",
        nargs="+",
        default=["houses", "doors", "windows", "crates", "fence", "street and grass"],
    )

    p_sheet = sub.add_parser("sheet", help="Step 6: Generate animated sprite sheet prompt")
    p_sheet.add_argument("--count-word", default="Four")
    p_sheet.add_argument("--subject", default="small white hen")
    p_sheet.add_argument("--rows", type=int, default=2)
    p_sheet.add_argument("--cols", type=int, default=2)
    p_sheet.add_argument("--facing", default="left")
    p_sheet.add_argument("--target-height", type=int, default=20)
    p_sheet.add_argument("--palette-mood", default="warm muted palette")
    p_sheet.add_argument("--reference-scene", default="reference village scene")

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
