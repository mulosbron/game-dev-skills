# Add screen transitions to my game

When my player walks through a door or into a new area, I want the screen to cover, the room to change while it's black, and the new room to appear, with the player held still the whole time like the game is loading. I'd like a transition that fits pixel art, and the option to switch between a few styles.

Before you write code, look at my project: the engine, how scenes change today, how the game is scaled up, and how player input runs. Route my existing scene changes through this, and ask me before changing how scenes load. If I haven't said which style I want, start with the Bayer dither and tell me where to switch it.

## How it works

- Ticks at 60 a second; the request's tick is tick 0, the transition steps from tick 1 even if the request came before its update that frame. Cover 33 ticks (`progress = k / 33`), 9 black while the scene loads, uncover 33, 9 more. The player first moves on tick 85.
- Pause the game for all 84 ticks (player on the default process mode), swap the scene only under full black, ignore a second request.
- The cover is a full-screen quad over everything, hidden at progress 0. Use game pixels: `g = floor(screen_pixel / pixel_size)`. With Godot's viewport stretch `pixel_size` is 1; with `canvas_items` it's the window scale (not from `get_viewport().size`).
- Each style is only a function from `(progress, game pixel)` to black, clear or a screen color. The timing script is shared. Keep the style a setting so I can swap it.
- A plain fade blends every pixel toward black, so the screen shows colors the art never had (751 of them over a 33 tick fade-out of a 25 color room). Stepped fade cuts that to 72. Dither, pixelate, iris, wipe, diamonds and shutters only ever show the art's own colors and black.

## Numbers that matter

- Cover 33 ticks (0.55 s), black 9 (0.15 s), uncover 33, then 9 more before the player moves: 84 ticks paused.
- Fade: `alpha = progress`. Stepped fade: `alpha = floor(progress * 4) / 4`.
- Dither: 2 x 2 game pixel blocks, black when `progress > (BAYER8[by % 8][bx % 8] + 0.5) / 64`.
- Pixelate: `k = floor(progress * 6)`; blocks of `2^k` game pixels for `k` 0 to 4, each copying its middle pixel; black for `k` 5 and 6.
- Iris: centered on the player (old room, then new room); black outside radius `(1 - progress) * distance to the farthest corner`.
- Wipe: 6 pixel stairs, `w = (step.x + step.y + 6) / (width + height)`; black when `w < progress`, or when `w > 1 - progress` while uncovering.
- Diamonds: 12 pixel tiles, black when `|f.x| + |f.y| < progress * 2 - delay`, delay 0 at the top left tile to 1 at the bottom right.
- Shutters: bands of 8 rows, black when `y mod 8 < progress * 8`.

## Check that it works

- The player can't move from the change request until 84 ticks later; the new scene appears only while the screen is all black.
- A second change request during a transition does nothing.
- For dither, pixelate, iris, wipe, diamonds and shutters, every pixel on every frame is the game's own color or pure black.
- With progress 0 the screen looks exactly as without the transition, and switching the transition off brings the old instant room change back.
