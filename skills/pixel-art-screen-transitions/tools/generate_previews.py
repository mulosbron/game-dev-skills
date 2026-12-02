#!/usr/bin/env python3
"""Generate animated GIFs and a comparison contact sheet PNG for all 8 pixel-art transitions.
Uses Pillow + NumPy. Works with custom --room-a / --room-b PNGs or built-in procedural pixel art rooms.
"""
from __future__ import annotations
import argparse
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

from transition_engine import STYLES, apply_transition


def make_sample_rooms(w: int = 160, h: int = 90) -> tuple[np.ndarray, np.ndarray]:
    """Create two distinct 25-color-style pixel art rooms (courtyard & dungeon)."""
    # Room A: Courtyard (greens, sky blue, stone path, doorway, hero)
    a = np.zeros((h, w, 3), dtype=np.uint8)
    a[:, :] = [56, 114, 72]          # grass
    a[:28, :] = [88, 152, 204]       # sky
    a[28:38, :] = [110, 102, 120]    # stone wall
    a[18:38, 70:90] = [24, 20, 32]   # dungeon doorway
    a[38:, 72:88] = [156, 134, 102]  # dirt path
    # Checkerboard grass texture
    for y in range(38, h, 6):
        for x in range(0, w, 6):
            if ((x + y) // 6) % 2 == 0 and not (72 <= x < 88):
                a[y:y+3, x:x+3] = [44, 94, 60]
    # Hero standing near doorway
    a[36:48, 76:84] = [224, 92, 76]
    a[32:36, 77:83] = [244, 198, 152]

    # Room B: Dungeon (dark indigo stone, torches, gold chest, hero at entrance)
    b = np.zeros((h, w, 3), dtype=np.uint8)
    b[:, :] = [32, 28, 46]           # dark floor
    b[:24, :] = [54, 48, 74]         # dungeon wall
    for y in range(24, h, 10):
        b[y:y+1, :] = [22, 18, 34]
    for x in range(0, w, 12):
        b[24:, x:x+1] = [22, 18, 34]
    # Torches
    b[10:18, 34:38] = [248, 182, 72]
    b[10:18, 122:126] = [248, 182, 72]
    # Treasure chest
    b[44:54, 72:88] = [184, 124, 48]
    b[48:50, 72:88] = [244, 212, 92]
    # Hero at bottom entrance
    b[68:80, 76:84] = [224, 92, 76]
    b[64:68, 77:83] = [244, 198, 152]
    return a, b


def render_contact_sheet(room_a: np.ndarray, out_path: Path, scale: int = 2) -> None:
    """Render all 8 styles at progress=0.5 side by side in a 2x4 grid."""
    h, w, _ = room_a.shape
    cw, ch = w * scale, h * scale
    pad = 12
    label_h = 20
    cols, rows = 4, 2
    sheet = Image.new("RGB", (cols * (cw + pad) + pad, rows * (ch + label_h + pad) + pad), (18, 18, 24))
    draw = ImageDraw.Draw(sheet)

    for idx, style in enumerate(STYLES):
        r, c = divmod(idx, cols)
        x0 = pad + c * (cw + pad)
        y0 = pad + r * (ch + label_h + pad)
        frame = apply_transition(room_a, style, 0.5, pixel_size=1.0, center=(0.5, 0.45))
        pil = Image.fromarray(frame).resize((cw, ch), Image.Resampling.NEAREST)
        sheet.paste(pil, (x0, y0 + label_h))
        draw.text((x0 + 2, y0 + 4), f"{idx+1}. {style}", fill=(235, 235, 245))

    sheet.save(out_path)


def render_gifs(room_a: np.ndarray, room_b: np.ndarray, out_dir: Path, scale: int = 2, step: int = 2) -> None:
    h, w, _ = room_a.shape
    size = (w * scale, h * scale)
    for idx, style in enumerate(STYLES, 1):
        frames = []
        # Cover (0..33)
        for t in range(0, 34, step):
            f = apply_transition(room_a, style, t / 33.0, pixel_size=1.0, reverse=False, center=(0.5, 0.44))
            frames.append(Image.fromarray(f).resize(size, Image.Resampling.NEAREST))
        # Hold black (9 ticks)
        black = Image.new("RGB", size, (0, 0, 0))
        for _ in range(max(1, 9 // step)):
            frames.append(black)
        # Uncover (33..0)
        for t in range(1, 34, step):
            f = apply_transition(room_b, style, 1.0 - t / 33.0, pixel_size=1.0, reverse=True, center=(0.5, 0.80))
            frames.append(Image.fromarray(f).resize(size, Image.Resampling.NEAREST))
        # Hold room B briefly
        room_b_img = Image.fromarray(room_b).resize(size, Image.Resampling.NEAREST)
        for _ in range(6):
            frames.append(room_b_img)

        gif_path = out_dir / f"{idx:02d}_{style}.gif"
        frames[0].save(
            gif_path,
            save_all=True,
            append_images=frames[1:],
            duration=int(1000 / 60 * step),
            loop=0,
        )


def main() -> int:
    parser = argparse.ArgumentParser(description="Render pixel-art transition previews (contact sheet + GIFs).")
    parser.add_argument("--out", type=Path, default=Path("previews"), help="Output directory")
    parser.add_argument("--room-a", type=Path, default=None, help="Optional PNG for starting room")
    parser.add_argument("--room-b", type=Path, default=None, help="Optional PNG for destination room")
    parser.add_argument("--scale", type=int, default=2, help="Nearest-neighbor display scale")
    parser.add_argument("--no-gifs", action="store_true", help="Only render the contact sheet PNG")
    args = parser.parse_args()

    args.out.mkdir(parents=True, exist_ok=True)
    if args.room_a and args.room_b:
        ra = np.array(Image.open(args.room_a).convert("RGB"))
        rb = np.array(Image.open(args.room_b).convert("RGB"))
    else:
        ra, rb = make_sample_rooms()

    sheet_path = args.out / "transitions_contact_sheet.png"
    render_contact_sheet(ra, sheet_path, scale=args.scale)
    print(f"Wrote contact sheet: {sheet_path}")

    if not args.no_gifs:
        render_gifs(ra, rb, args.out, scale=args.scale)
        print(f"Wrote 8 animated GIFs to: {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
