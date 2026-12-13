# Engine Porting Guide

## Godot 4 (Tested on Godot 4.6)

- **Script**: Attach `see_through.gd` to each occluder `Sprite2D`. Point `target` at the player `Node2D` (feet origin) and `target_sprite` at the player's `Sprite2D` or `AnimatedSprite2D`.
- **Opaque Pixel Test**: `is_pixel_opaque(to_local(point))`.
- **Pixel Drop**: `discard;` inside `fragment()` in `see_through.gdshader`.
- **Clip Mask**: Set `clip_children = CLIP_CHILDREN_AND_DRAW` when active, `CLIP_CHILDREN_DISABLED` when `amount == 0`. Add one duplicated `_ghost` child per occluder and swap its shader between `flat_color.gdshader` and `outline.gdshader`.

## Unity (Built-in / URP 2D)

- **Fade**: Modify `SpriteRenderer.color` alpha.
- **Opaque Pixel Test**: Read the sprite's texture alpha once at startup (or offline via `tools/alpha_bitmask_generator.py`) into a boolean/bit array; avoid per-frame `Texture2D.GetPixel` calls on GPU textures.
- **Pixel Drop**: Use `clip(condition);` in HLSL fragment shader. Pass `_TargetPos`, `_Amount`, `_ClearRadius`, `_Soft`, `_Keep`, and `_ArtScale` via `MaterialPropertyBlock` so each tree keeps its own state without breaking batching unnecessarily or mutating shared materials.
- **Clip Mask (Silhouette / Outline)**: Add a `SpriteMask` component to the occluder using the occluder's sprite. Set the player copy's `SpriteRenderer.maskInteraction = SpriteMaskInteraction.VisibleInsideMask`. Disable the `SpriteMask` and copy renderer when `amount == 0`.

## Custom Engines (OpenGL / Vulkan / WebGL / Love2D / MonoGame)

- **Fade**: Multiply sprite vertex/tint alpha by `lerp(1.0, fade_to, amount)`.
- **Opaque Pixel Test**: Pre-bake texture alpha into a 1-bit-per-pixel bitmask (`tools/alpha_bitmask_generator.py`) and test `(mask[byte_idx] >> bit_idx) & 1`.
- **Pixel Drop**: `discard;` in GLSL (`scripts/glsl/see_through_dither.frag`) or `clip(-1.0);` in HLSL.
- **Clip Mask**: Render the occluder while writing `1` to the stencil buffer, then render the player copy with `flat_color.frag` or `outline_1px.frag` using stencil test `EQUAL 1`.
