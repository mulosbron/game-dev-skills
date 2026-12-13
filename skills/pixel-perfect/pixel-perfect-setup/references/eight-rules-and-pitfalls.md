# The Three Failure Modes, Eight Rules, and Pitfalls

## Why Pixel Art Looks Wrong

1. **Blurry (Texture Filter)**: Linear/bilinear filtering blends each pixel into its neighbors when scaled up. Nearest/Point filtering copies each game pixel as a hard square. Mipmaps and lossy compression smear pixels in the same way.
2. **Lumpy (Fractional Scaling)**: Scaling by a non-integer factor (such as 352 px stretched across 1920 px = 5.45x) produces columns 5 screen pixels wide next to columns 6 screen pixels wide. When the camera moves, the wider columns crawl across the art.
3. **Pasted Together (Mixels)**: Drawing one sprite at scale 2x (or UI at 2x over a 1x world) makes its pixels twice as large as surrounding pixels, breaking visual cohesion even when colors and style match.

## The Eight Rules

1. Texture filter Nearest everywhere. No mipmaps and no lossy compression on sprites.
2. One base resolution, scaled by whole numbers, black bars for the rest.
3. Snap the camera and every sprite position to whole game pixels when drawing.
4. One pixel size for everything. Nothing scaled by anything other than 1 (a `-1` flip is fine).
5. No runtime rotation of pixel art, except 90-degree steps or hand-drawn rotations.
6. Pixel fonts at their native size, antialiasing off.
7. Particles and effects on the same pixel grid as the sprites.
8. Before a new asset goes in, check its pixel size against a tile at 1x.

## Common Pitfalls

- **Per-node filter override**: Project default Nearest does not change nodes or materials explicitly set to Linear.
- **Inherited parent scale**: A sprite at local scale `(1, 1)` under a parent at `(1.5, 1.5)` renders at total scale `1.5`. Always check global scale.
- **Fractional camera zoom**: Zoom `1.5` has the exact same uneven-pixel effect as a `5.45x` window. Use whole-number zoom values only.
- **UI at a different scale**: Drawing a HUD at 2x over a 1x game creates two pixel sizes on one screen. Keep UI at the base resolution.
- **Stretching to remove black bars**: Filling odd aspect ratios by stretching breaks integer scaling. Keep black bars or reveal slightly more of the level in whole game pixels.
- **AI-generated pixel art**: Image generators rarely align to a strict pixel grid, so GCD-based `pixel_size()` returns `1` even when pixels look oversized. Flag these files for manual review or grid reconstruction instead of resizing blindly.
