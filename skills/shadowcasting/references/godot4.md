# Godot 4 — shadowcasting, light, fog of war and enemy sight

Tested on Godot 4.6. Three pieces: a static `Shadowcast` class, an
`ImageTexture` light/fog multiplied over the scene in a `canvas_item` shader,
and a one-line enemy sight check.

## Deciding what to cast on

- Art drawn on the tile grid (plain tileset, walls aligned to cells) → cast
  **per tile**: `w`/`h` are the TileMapLayer's cell counts.
- Dual-grid tiles, freehand wall sprites, or any art not on the tile grid →
  cast **per pixel** on the wall layer image. Per-tile visibility scaled up
  gives square light that cuts through the drawn walls.
- If the project already uses Godot 2D lights with `LightOccluder2D`
  polygons, STOP and ask the user before adding a second system.

## Building the walls grid

```gdscript
# From a wall layer Image (opaque pixel = wall):
var walls := Shadowcast.from_image(wall_image)

# From a TileMapLayer (a cell with any source is a wall):
var walls := PackedByteArray()
walls.resize(map_w * map_h)
for y in map_h:
	for x in map_w:
		walls[y * map_w + x] = 1 if wall_layer.get_cell_source_id(Vector2i(x, y)) != -1 else 0
```

`walls` means "blocks light", not "blocks movement": update it when a door
opens, then recast.

## shadowcast.gd

Ship [`../scripts/godot4/shadowcast.gd`](../scripts/godot4/shadowcast.gd). It gives you:

- `Shadowcast.field_of_view(walls, size, origin, radius)`: one byte per cell, 1 where visible.
- `Shadowcast.resolve_origin(walls, size, origin)`: moves a light stuck in a wall to open floor.
- `Shadowcast.walls_from_image(image)`: walls from a painted wall layer.

It is checked cell for cell against `tools/shadowcasting.py`. Per tile a call is cheap; per pixel,
recast only when the light moves to a new cell.

## Use 1 — torchlight

1. Cast when the light's cell changes: `seen = Shadowcast.field_of_view(walls, size, Shadowcast.resolve_origin(walls, size, origin_cell), light_radius)`.
2. Per pixel only: write `seen` into an `Image` and dilate the wall tops
   `WALL_DILATION` px (spread into wall cells touching a seen cell, plain
   Manhattan distance), or a wall facing the light gets a 1 px lit edge.
   Scale `WALL_DILATION = 5 * tile_size / 16`.
3. Build the light `ImageTexture`: per seen pixel
   `t = pow(clamp(1.0 - dist / radius, 0.0, 1.0), 0.8)`,
   `v = ceil(t * 6.0) / 6.0` (6 flat bands; clamp the ceil — `1.0 * 6` can
   come out as `6.000000000000001` and produce a 7th band), 0 elsewhere.
4. Multiply over the scene with a `canvas_item` shader:

```glsl
shader_type canvas_item;
uniform sampler2D light_tex;                  // the banded light, same size as the screen-space scene
uniform vec3 ambient = vec3(0.045, 0.05, 0.09);
uniform vec3 torch_color = vec3(1.0, 0.80, 0.55) * 1.15;
void fragment() {
	vec4 scene = texture(TEXTURE, UV);        // a full-screen ColorRect under the lights, or the map itself
	vec3 light = texture(light_tex, UV).rgb;
	COLOR = vec4(scene.rgb * (ambient + light * torch_color), scene.a);
}
```

If the project already has a lighting pass or its own ambient/torch colors,
use those — keep the user's colors and radius.

## Use 2 — fog of war

```gdscript
var explored := PackedByteArray()             # once, when the level loads
explored.resize(w * h)

# every time `seen` changes:
for i in explored.size():
	explored[i] = 1 if (explored[i] == 1 or seen[i] == 1) else 0
```

Draw each cell: `seen` → lit as above; `explored and not seen` →
`gray(scene_color) * vec3(0.30, 0.32, 0.40)` where
`gray = (r + g + b) / 3.0`; otherwise black. **Save `explored` with the
level and never clear it on a recast** — it only ever grows.

## Use 3 — enemy line of sight

```gdscript
var sight := Shadowcast.field_of_view(walls, size,
		Shadowcast.resolve_origin(walls, size, enemy_cell), sight_range)
var enemy_sees_player := sight[player_cell.y * size.x + player_cell.x] == 1
```

Cast **from the enemy**, not the player: this shadowcasting is not
symmetric (16% of per-tile pairs that see each other only see one way on
the guide's map). If stealth must play fair both ways, ask the user and use
symmetric shadowcasting (Albert Ford) instead.

## Settings to expose

`light_radius` (cells), `sight_range` (cells), falloff `power` 0.8, `bands`
6, `wall_dilation` 5 px per 16 px tile, fog tint `(0.30, 0.32, 0.40)`,
ambient, torch color. Tell the user where they live.

## Verify in-engine

Mirror `scripts/verify_shadowcast.py` (the numbers there all pass) with a
debug view that draws `seen` bright and everything else dark; add a toggle
that switches the feature off and restores the old plain radial light.
