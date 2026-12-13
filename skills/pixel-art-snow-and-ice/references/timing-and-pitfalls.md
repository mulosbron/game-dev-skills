# Timing Curves and Common Pitfalls

## Reference Timeline (Clip Timing)

- **Snowfall starts**: `t = 0.0` s (flakes start above screen; 0 on screen at frame 0, ~22 by 0.3 s).
- **Nothing settles** for the first `4.7` s so the viewer reads falling snow first.
- **Foliage / Props (3 stages)**: `4.7` s, `9.2` s, `11.6` s (weather progress thresholds: `0.25, 0.55, 0.85`).
- **Ground (4 stages)**: `5.6` s, `7.9` s, `10.6` s, `13.6` s (gaps widen: `2.3, 2.7, 3.0` s; thresholds: `0.12, 0.38, 0.62, 0.86`).
- **Winter light `k`**: ramps smoothly across `[4.3, 5.6, 7.9, 10.6, 13.6, 15.1]` s -> `[0.0, 0.12, 0.38, 0.62, 0.86, 1.0]`.
- **Pond freeze**: smoothstep from `6.5` s to `15.0` s (`duration = 8.5` s).
- **Ice snow drifts (3 stages)**: `11.6` s, `13.1` s, `14.4` s (thresholds: `0.70, 0.82, 0.93`).
- **Snowfall stop times**: Far `14.5` s, Mid `15.5` s, Near `16.2` s (each flake jittered `-1.5` to `+0.8` s).

In a live game, replace clip seconds with normalized winter/weather intensity `[0..1]` using the same uneven thresholds.

## Common Pitfalls

1. **Snow creeping in smoothly**: Alpha-blending a stage over half a second reads like a filter or paintbrush. Always switch each stage on in a single frame.
2. **Same-size round blobs**: Uniform disks look synthetic. Vary seed radius, width/height stretch, smooth edge noise, loose outer pixel rings, and interior dark-pixel holes.
3. **Foliage and ground on a shared beat**: If foliage always switches a fixed moment before ground, the eye hears a tik-tak rhythm. Keep them as two independent groups on uneven spacings.
4. **Snow on shaded undersides**: Putting snow on the darkest 10% of a tree looks like mold. Restrict caps to lit pixels near top surfaces and internal lit leaf clumps, keeping top outlines dark.
5. **Live water moving under ice**: Shore ripples and reflections moving beneath frozen ice break the illusion. Bake ice from a still snapshot of the water.
6. **Pond rocks turning into ice**: Any stone or post protruding from water must be a separate sprite with a cap, not part of the pond ice mask.
7. **Per-tile TileMap baking**: Baking snow per tile makes every tile copy snow identically and exposes the grid. Always bake TileMaps in world pixel coordinates with a world-position hash.
