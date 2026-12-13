# Common Pitfalls and Verification Checklist

## 8 Common Pitfalls

1. **Bounding-box triggering**: Opens ~10 px early on canopies with empty corners. Always use depth + 3x4 opaque-pixel cover test for Fade, Dither, Dithered Fade, and Cutout.
2. **Whole-sprite dithering**: Causes eye strain and player flicker during movement. Restrict dither to a local window around the player.
3. **Tilemap layer occluders**: One tile layer shares one opacity/material, fading all trees at once. Promote walkable-behind objects to individual sprites (ask user before restructuring tilemaps).
4. **Overwriting existing shaders**: Sprites hold one material. Merge the Bayer `discard` block into existing wind/outline shaders instead of replacing them.
5. **Centered sprite origins**: The cover grid and window assume `target` is at the player's feet. Offset by `(0, +char_height / 2)` if origins are centered, or move origins to feet for proper Y-sorting.
6. **Scaled sprites breaking Bayer cell size**: `floor(world_position)` equals 1 art pixel only at 1x art scale. Divide world coordinates by sprite/art scale first.
7. **Leaky silhouette/outline copies**: Keep exactly one copy per occluder, swap only its shader when toggling Silhouette vs Outline, and turn off clipping + visibility when `amount == 0`.
8. **Sprite sheet frame bleeding in Outline mode**: Without a 1 px transparent border around each frame, 4-neighbor sampling reads into adjacent animation frames and drops outline pixels (~40 px lost per walk in tests).

## 13-Point Verification Checklist

- [ ] Feet level with or in front of occluder base: stays off. Feet 1 px behind base and covered: turns on.
- [ ] Inside occluder bounding box but over transparent pixels only: stays off.
- [ ] 3 of 12 cover points hidden: turns on. 2 of 12 hidden: stays off.
- [ ] Easing at 60 fps (`ease_time = 0.2`): `amount == 0.5` at frame 6, `1.0` at frame 12; returns to `0.0` 12 frames after leaving.
- [ ] `ease_time = 0`: snaps in 1 frame.
- [ ] Fade fully on: opacity is `0.4`.
- [ ] Dither fully on: 0 occluder pixels drawn `< 18 px` from center; all drawn `> 34 px`; 0 semi-transparent pixels; 0 new colors.
- [ ] Dithered Fade fully on (`keep = 0.375` or `0.4`): inside 18 px, exactly Bayer `< 6` (6 of 16) drawn; all drawn `> 34 px`; 0 new colors.
- [ ] Cutout fully on: 0 occluder pixels drawn `< 22 px`; all drawn `>= 22 px`.
- [ ] Two occluders, player behind one: only that occluder opens.
- [ ] Silhouette: clipped strictly to occluder pixels; mirrors player position, animation, frame, and horizontal flip; adds only 1 color.
- [ ] Outline: draws only 1 px edge pixels clipped to occluder; works when player is flipped; adds only 1 color.
- [ ] Disabled identity: `fade_to = 1.0`, `clear_radius = 0 & soft = 0` (even with `keep = 0.375`), or `hole_radius = 0` produces a frame identical to the plain scene.
