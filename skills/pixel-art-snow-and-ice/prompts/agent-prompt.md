# Add snow and ice to my game

I want winter in my 2D pixel art game without a second set of winter art. Make snow settle on the art I already have, in clear stages, on the ground and on top of every prop, with cooler light. If there is water, let it freeze from the shore in. Add snowfall that lands.

Before you write code, look at my project: engine and language, pixel resolution and camera, how the ground is drawn (one image, a tilemap, layers), which props are separate sprites, how water and shadows are drawn, and any weather, season or time system. Hook into that system. Ask me what should trigger winter if nothing does yet. Do the ground and caps first; ask before adding ice or snowfall if I didn't mention them.

## How it works

- Bake once at load: each pixel gets the stage at which snow lands on it and its snow tone. Per frame a shader compares the baked stage with the current one. Nothing blends in.
- Ground: clusters grow from random seeds, open ground first, sheltered ground last. A mask (from my trees, paths and water) says where snow comes last, where paths are and where it never goes.
- Props: caps on the top rows of every surface. A surface starts where the sprite starts, or where a lit leaf clump starts below a darker gap.
- Ice: a layer over the water, built from a still copy of the water, closing in by distance to the shore.
- Stages switch on in one frame; ground and foliage are two groups on uneven timings.

## Numbers that matter

Tested on a 320 x 180 scene, 3/4 top-down. Keep sizes in pixels; scale seed counts with ground area (55 per 57,600 px).

- Brightness: 30 R + 59 G + 11 B (0 to 25,500). Snow tones, dark to light: `#546088`, `#8090ba`, `#b8c6e4`, `#e2e9f7`, `#f8faff`. Tone = `floor(clamp((b - lo) / (hi - lo) * 5, 0, 4.999))`, `lo` and `hi` = 5th and 97th percentile of the ground (10th and 95th of each sprite).
- Ground stages: 1 = clusters from 55 seeds (radius 0.7 to 2.6 px, width stretch 0.55 to 1.0, height 0.85 to 1.25). 2 = those grown 1.8x, plus 90 new seeds (0.8 to 2.8 px), plus 25 under the trees (0.6 to 1.8 px). 3 = first seeds grown 2.6x, the 90 grown 1.9x, 70 under the trees (1.0 to 3.2 px), and all ground with `shelter < 0.45` and `path < 0.55`. 4 = everything else except "never" and the trodden line. Measured shares: 1.8%, 7.2%, 48.7%, 39.1%.
- Shelter (0 to 1): tree shadow or canopy footprint x 0.7 plus how dark the ground is (0 at its 45th percentile brightness, 1 at 40 below), blurred about 2 px. Seed weight: `(1 - shelter)^2 + 0.03` on ground with `path < 0.3`; seeds under the trees: `shelter >= 0.5`.
- Roughness: smooth noise (~0.4 radius) on the distance. Loose pixels in a ring 0.9 radius wide, chance 0.32 (0.38 in stage 1) fading to 0 outward. Holes: 22% (15% in stage 3) of pixels darker than their 3x3 neighbours wait a stage. Lone specks: 0.4% of open ground in stage 1, 1.2% in stage 2.
- Caps: depth 4.5 rows (big trees), 3.5 (thin trees), 3 (bushes, rocks), 2 (grass). A clump starts where brightness rises more than 28 (of 255) over 2 rows. Only pixels above 10% of the sprite's brightness range; the top outline stays. Rank by `0.35 depth + 0.25 darkness + 0.40 noise`: first 22% stage 1, to 58% stage 2, rest stage 3.
- Winter light `k` from 0 to 1: `c = (c * (1 - 0.35 * k) + grey * 0.35 * k) * (1 - 0.12 * k, 1 - 0.05 * k, 1 + 0.10 * k)`. Sprites use `0.8 * k`. Shadow multiply from `(0.56, 0.62, 0.74)` to `(0.66, 0.74, 0.92)`.
- Ice: tones `#426280`, `#6890ac`, `#92bace`, `#bedce9`, `#eaf6fb`, one step lighter than the water. `front = freeze * (max_shore_distance + 3)`. Light rim next to open water; 2 glare lines every 46 px; 5 cracks over the last 20% of the freeze; snow on ice in 3 stages, shore first.
- Snowfall: 150 flakes at 24 px/s, 105 at 34, 40 of 2 px at 48 (speed x 0.85..1.15, sway 1.5..4 px). Starts above screen, lands on individual row (18 px to bottom), rests 0.55 s, 1/3 vanish on landing.

Source: https://www.spritecook.ai/blog/2d-pixel-art-snow-and-ice
