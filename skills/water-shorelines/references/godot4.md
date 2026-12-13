# Godot 4 — bake at load + water shader

Tested on Godot 4.6. Two pieces: a static bake helper (`ShoreDistance`) and a
`canvas_item` shader for the Sprite2D that draws the water.

## Scene setup

1. Render your land layer (TileMapLayer) once into a SubViewport with a
   transparent background to get the land Image (see "Getting the land mask"
   in SKILL.md). Skip this if you already have the land as an Image.
2. Bake at load: `$Water.texture = ShoreDistance.bake(land_image)`.
3. The water is a Sprite2D with the baked map as texture, **under** the
   TileMapLayer, same position/transform as it.
4. Texture filter on the Sprite2D: **Nearest**. This is the pitfall people
   hit most: with linear filtering at screen resolution the bands become thin
   smooth curves that ignore the art's pixel grid.
5. Add a debug toggle that shows the raw map texture itself.

## The two files

| File | What it does |
|---|---|
| [`../scripts/godot4/shore_distance.gd`](../scripts/godot4/shore_distance.gd) | `ShoreDistance.bake(land_image)` returns the distance map as a greyscale texture |
| [`../scripts/godot4/water_shoreline.gdshader`](../scripts/godot4/water_shoreline.gdshader) | Turns that map into depth bands, rolling wave lines and breathing foam |

The transform is an exact Euclidean distance (Felzenszwalb and Huttenlocher), checked against the
NumPy reference in `tools/water_shorelines.py`. Bake cost grows with the map area, so bake at level
load, not every frame. Pass `wobble_px = 0` for straight test bands.

## Changing coasts and chunked worlds

- Coast edits (digging, building): the stored map can only change within
  MAX_DIST of the edit. Re-run the bake on a window around the edit with
  2 x MAX_DIST of margin, and copy back the part within MAX_DIST of it.
- Chunked worlds: bake each chunk with MAX_DIST of its neighbors' land around
  it, and take the wobble from **world** position
  (`noise.get_noise_2d(world_x, world_y)`), or the bands break at chunk
  borders.

## In-engine checks

- Debug view of the raw map (toggle the Sprite2D's shader off / show texture).
- Water 4, 12, 25, 27 px from land is shoal, shallow, mid, deep (with wobble
  and foam off — set the noise amplitude to 0 for the test bake).
- Wave pixels only 4-20 px from land, moving toward the coast, period 2.5 s.
- Effect off → old flat water back.
