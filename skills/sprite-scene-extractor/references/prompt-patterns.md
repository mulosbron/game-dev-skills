# SpriteCook Prompt Patterns Reference

Reusable prompt formulas distilled from the SpriteCook clean-plate sprite separation workflow.

## 1. Scene Generation Prompt Formula

Goal: Produce a crisp, grid-aligned game screenshot where props have clean dark outlines and stand cleanly on top of the ground.

### Required Ingredients

- **Framing**: "An in-game screenshot of a [genre/mood] top-down 2D pixel art RPG, the camera close in on [location] (3/4 top-down view like classic SNES RPGs), not an illustration."
- **Walkable layout**: Describe the main path/street running straight across the frame so it stays open and readable.
- **Static background architecture**: Buildings, doors, windows, fences, ground tiles.
- **Removable props list**: Explicitly list every prop you want to animate later (bushes, lantern post with hanging lantern, hanging sign on bracket, treasure chest, crates).
- **Grid and scale anchors**: "Ground made from a 16x16 pixel tileset, buildings and props as separate game sprites on that grid, the player character would be about 32 pixels tall."
- **Rendering rules**: "Clean readable sprites, flat colour blocks, minimal texture noise, dark outlines on props. Even afternoon sunlight. No characters, no UI, no text."
- **Resolution target**: 480x270 for 16:9 pixel-art models (matches native pixel grid).

### Canonical Example (Village Street)

> An in-game screenshot of a cozy top-down 2D pixel art RPG, the camera close in on one village street (3/4 top-down view like classic SNES RPGs), not an illustration. A dirt and cobblestone street runs straight across the frame from left to right through the lower middle, wide and empty so the player can walk along it. Along the top: the fronts of three small timber and stone cottages with wooden doors at street level and small windows; one is a little shop with a wooden sign hanging from an iron bracket on its wall. Along the street: three round leafy bushes, a wooden lantern post with a hanging iron lantern, a wooden treasure chest beside a door, a few crates. Two small white chickens pecking on the street. Below the street: short grass and a low wooden fence. Ground made from a 16x16 pixel tileset, buildings and props as separate game sprites on that grid, the player character would be about 32 pixels tall. Clean readable sprites, flat colour blocks, minimal texture noise, dark outlines on props. Even afternoon sunlight. No characters, no UI, no text.

## 2. Clean-Plate Prop Removal Prompt Formula

Goal: Remove every animatable prop in one edit while freezing every other pixel in place.

### Required Ingredients

- **Action + Fill**: "Remove these objects and fill where they were with what is behind them ([list background surfaces: grass, house wall, stone base, dirt street]):"
- **Explicit removal list with keep-clauses**: For every attached prop, state both what goes (including glow/chains) and what stays (post, arm, bracket bar).
- **Strict lock clause**: "Change nothing else: keep every other pixel, the [static elements] exactly where they are, same size, same pixel art style."

### Canonical Example

> Remove these objects and fill where they were with what is behind them (grass, house wall, stone base, dirt street): the three white chickens on the street, all the round green bushes, the iron lantern hanging from the wooden lantern post (keep the wooden post and its arm), the warm glow of that lantern, the hanging wooden anvil sign board and its two short chains (keep the black iron bracket bar on the wall), and the wooden treasure chest. Change nothing else: keep every other pixel, the houses, doors, windows, crates, fence, street and grass exactly where they are, same size, same pixel art style.

### Anti-Pattern to Avoid

Do not ask to "keep only the props on a flat magenta background". On detailed scenes, image edit models frequently turn the grass magenta and fail to isolate the props.

## 3. Multi-Pose Moving Sprite Sheet Prompt Formula

Goal: Generate animated character/creature poses matching the scene's pixel size and palette, using the scene as the only style reference.

### Required Ingredients

- **Grid spec**: "[Count] [subject] sprites for a top-down 3/4 view pixel art RPG, in a [R]x[C] grid, all facing [direction], same design and scale."
- **Row-by-row poses**: Explicitly enumerate Row 1 and Row 2 actions.
- **Visual design**: Silhouette, key accent colors, 1-pixel dark outline.
- **Scale & palette lock**: "Tiny low-resolution sprites about [H] pixels tall, in the same chunky pixel scale and [palette mood] palette as the reference [scene]."
- **Isolation constraints**: "One [subject] centered in each cell, generous empty space, no shadows, no ground, no text, no grid lines."

### Canonical Example (White Hens 2x2)

> Four small white hen sprites for a top-down 3/4 view pixel art RPG, in a 2x2 grid, all facing left, same hen design and scale. Row 1: hen standing, hen pecking the ground with its head down. Row 2: hen running with wings flapped up, hen walking mid-step. Plump round white body, small red comb and wattle, yellow-orange beak and legs, a few light grey feather lines on the wing and tail, clean dark brown 1 pixel outline. Tiny low-resolution sprites about 20 pixels tall, in the same chunky pixel scale and warm muted palette as the reference village scene. One hen centered in each cell, generous empty space, no shadows, no ground, no text, no grid lines.

## 4. Reference Credit Budget (Nano Banana Pro @ 16 credits/image)

- 4 scene candidates: 64 credits
- 2 clean-plate edit versions: 32 credits
- 2 animated sprite sheet versions: 32 credits
- Total typical street of props: 128 credits (excluding failed experiments like magenta-key edits).
