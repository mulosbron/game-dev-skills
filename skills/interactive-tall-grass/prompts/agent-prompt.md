# Add interactive tall grass to my game

My top-down game draws tall grass as part of the floor, so the player walks on top of it and nothing reacts. Make it grass he walks through: tufts in front of him hide his lower body, tufts next to him lean away and spring back, and tufts he steps on flatten for a moment and grow back.

Before you write code, look at my project: the engine, how the grass and ground are drawn today, how draw order works (y-sort or not), the player's sprite size and where his feet are in the frame, and the tick rate. Fit this into what is there. Keep my art and sizes. If the grass is one big texture today, ask me before splitting it into tufts.

## How it works

- Every tuft is its own small sprite with its origin at its base, sorted by y with the player and props. The ground under the patch is one flat dark green, so gaps between tufts read as depth.
- The player sorts as if his feet were 1 px higher, so a tuft whose base is level with his feet is in front of him.
- Tufts near him lean away on a damped spring. A lean is drawn by shifting each row of the tuft sideways by whole pixels, the tip most and the base not at all.
- Tufts just behind his feet flatten and darken, then grow back after he leaves.
- Wading cut: per column of his frame, hide him from 2 px below the top of the grass drawn in front of him.
- A tuft he starts pushing shakes briefly and throws a few leaf specks.

## Numbers that matter

For a player about 32 px tall and 16 x 18 px tufts; scale the px values with your sprite size. 60 ticks per second, one tick per fixed update. Round the feet to whole pixels; `dx = tuft.x - feet.x`, `dy = tuft.y - feet.y`.

- **Tufts**: 4 sprites, each also flipped, about 13 px apart in rows 8 px apart. Fill the lower 10 rows of each tuft solid (no holes). Two extra copies of each, one and two shades darker.
- **Edge tufts**: tufts on the edge of the patch with open ground right behind them (above them on screen) are never flattened. Mark them when you lay out the patch.
- **Spring**: 2.6 Hz, damping ratio 0.22, lean clamped to +-8 px.
- **Trample**: press goes 0 to 1 in 0.12 s and back in 0.7 s; drawn height = `round(h * (1 - 0.67 * smoothstep(press)))`, so 18 px becomes 6 px. Two shades darker above press 0.6, one above 0.3.
- **Rustle shake**: `1.3 * sin(age * 55 + phase * 6)` px, fading to 0 over 0.35 s, where `phase` is a random 0 to 1 per tuft and `age = now - tuft.touch`. Use a small particle burst for the specks.
- **Wading**: "in front" means `base y > feet.y - 1`. Pieces are 8-connected pieces of his own frame after the cut (before any grass is drawn); hide those under 12 pixels. The 13 row limit is on the cut line: no column's cut is higher than his `lowest opaque row + 1 - 13`.

## Check that it works

Count ticks from 1: his first tick in the new position is tick 1.

- **Spring**: one tuft at `dx = 7, dy = -3`. Lean peaks at 6.9 px on tick 11 and stays within 0.5 px of 4.67 from tick 35 on. Then move him far away: it swings to -2.3 px and stays within 0.5 px of 0 from tick 36 on.
- **Trample**: stand on a tuft (`dx = 0, dy = -3`): press is 1 on tick 8 and the tuft is 6 px tall. Move him away: drawn at 18 px again on tick 37, press 0 on tick 42.
- **Walk through the patch**: no column's cut line is more than 13 rows above his lowest row, and his frame never has a piece under 12 pixels left after the cut.
- **Walk up through grass he just trampled**: more of his legs show than walking down, with no straight cut across him.
- **Turn it off (one flag)**: nothing leans or flattens, and his frame is drawn whole.

## Art it needs

Tall grass tufts about half the player's height. Cheapest first:

1. Cut 4 tufts from grass art I already have, and make the two darker shades by moving each color one and two steps down its ramp.
2. If the SpriteCook MCP tools are available in this session, generate 16 x 18 px tall grass tufts with them (a pixel art model at an exact size), then recolor them to my ground's greens.

Source: https://www.spritecook.ai/blog/interactive-tall-grass-top-down-pixel-art
