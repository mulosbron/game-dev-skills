# Engine Integration, Art Workflow, and Pitfalls

## Engine Integration Checklist

### Godot 4 (Forward+ and Compatibility)

1. Copy `assets/uv_lookup_godot.txt (save as uv_lookup.gdshader)` into the project (e.g., `res://shaders/uv_lookup.gdshader`).
2. Turn off HDR 2D in `Project Settings -> Rendering -> Viewport -> HDR 2D = false`.
3. Import the baked lookup sprite sheet and every fitted skin texture with:
   - Compress Mode: `Lossless`
   - Mipmaps -> Generate: `Off`
4. On the `Sprite2D` or `AnimatedSprite2D`:
   - Set `Texture -> Filter = Nearest`.
   - Assign a `ShaderMaterial` using `uv_lookup.gdshader`.
   - Set `skin` to the fitted frame-0 repaint and `line_color` to the `line_color_vec4` output from `uv_bake.py fit-skin`.
   - Keep existing `hframes`/`vframes`, `SpriteFrames` speed, and animation tracks unchanged.

### Unity (Built-in / URP 2D)

1. Copy `assets/uv_lookup_unity.txt (save as uv_lookup.shader)` into `Assets/Shaders/`.
2. Select the baked lookup sprite sheet in the Inspector and set:
   - `sRGB (Color Texture)` = **unchecked**
   - `Filter Mode` = `Point (no filter)`
   - `Compression` = `None`
   - `Generate Mip Maps` = **unchecked**
   - `Non-Power of 2` = `None`
3. Apply the same `Point` / `None` / no-mipmaps settings to each skin texture (keep `sRGB` on for the skin color texture).
4. Note the vertical coordinate flip already handled in `uv_lookup_unity.shader` (`int syUnity = int(_SkinTex_TexelSize.w) - 1 - syTopDown;`) because Unity's `Texture2D.Load()` uses bottom-left origin while PNGs use top-left origin.

### Phaser / WebGL / Pygame / No-Shader Engines

- **WebGL / Phaser**: Sample the lookup texture with `NEAREST` filtering and `texelFetch` (WebGL2) or `(coord + 0.5) / texSize` (WebGL1) using non-premultiplied linear textures.
- **CPU Fallback (zero shader cost)**: Run `python3 scripts/uv_bake.py apply <lookup_sheet> <fitted_skin> --frame-width W --frame-height H --out <reskinned_sheet>` offline for each character and ship standard sprite sheets. You lose runtime skin swapping, but keep the one-repaint art pipeline.

## Art Repaint Workflow

Each new character needs one repaint of frame 0 at the exact same pixel dimensions and pose:

1. **Manual repaint**: Repaint frame 0 in Aseprite/Photoshop while keeping the silhouette, pixel grid, and outline alignment intact.
2. **SpriteCook MCP (when available in session)**:
   - Upload frame 0.
   - Call `generate_game_art` with `edit_asset_id` set to the uploaded asset, `width` and `height` equal to the frame size, `smart_crop: false`, and a prompt like:
     > "Repaint this exact character as a <new character>. Keep the same pose, same size, same silhouette and the same pixel grid: head, arms, legs and anything held stay in exactly the same place. Only change colors and surface details."
   - Run `uv_bake.py fit-skin` and verify:
     - Dimensions match frame 0 exactly.
     - `extras_outside_margin` is `0` (all additions stay within 5 px of frame 0's outline).
     - Any `cutout_pixels` correspond only to parts intentionally removed (such as missing horns).
     - Regenerate or touch up if not.

## Common Pitfalls and Failure Modes

| Pitfall | Symptom | Fix |
| --- | --- | --- |
| Smoothed or compressed lookup texture | Scrambled, noisy, or melted skin pixels | Import lossless, `Nearest`/`Point` filtering, no mipmaps, no VRAM compression |
| sRGB or HDR 2D conversion on lookup | Skin pixels shifted to wrong body parts | Disable `sRGB` (Unity) or `HDR 2D` (Godot) so RGB channels stay exact integers |
| Wobbles in the original animation | Horns, weapons, or outlines jitter on every reskin | Fix rigid-part inconsistencies in the source animation before baking |
| Occluded frame 0 | Back leg or torso smears when revealed in later frames | Pick the most open frame (legs apart) as frame 0 |
| Extras > 5 px or swinging appendages | Long horns get clipped; tails/wings stay rigid | Keep extras within 5 px of frame 0; animate long tails/wings separately |
| Per-frame VFX baked into frames | Sword slashes, dust, or sparks stretch from nearby limbs | Separate transient VFX onto their own sprite/animation layer |
| Frozen per-frame shading | Dynamic rim lighting from later frames disappears | Expected trade-off of frame-0 texturing; apply dynamic lighting via shader or normal map if needed |
