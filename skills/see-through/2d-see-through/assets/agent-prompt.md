# Ready-to-Paste Agent Prompt (2D See-Through)

Add a see-through effect to my 2D game for when the player walks behind trees, walls, or roofs. Keep the player visible using one of these looks: fade, Bayer 4x4 dither window, dithered fade (`keep = 0.375`), hard cutout, clipped silhouette, or clipped 1 px outline.

Before writing code, inspect my project: engine and language, depth sorting, sprite origins, whether occluders are individual sprites or tilemap tiles, existing shaders on occluders, pixel art render scale, and whether character sprite sheets have a 1 px clear border per frame. Fit into the existing system without changing draw order or art. Ask me which look I want if I have not specified one, and tell me before splitting any tilemap layer.

Use the reference parameters scaled to my character height (baseline 20 x 36 px: fade 0.4, dither clear 18 px / soft 16 px, dithered fade keep 0.375, cutout 22 px, ease 0.2 s linear, 3x4 cover grid with 0.25 threshold). Expose all settings, ensure fade=1.0 or radius=0 turns the look off cleanly, and add either an automated test or a debug key cycling all looks.
