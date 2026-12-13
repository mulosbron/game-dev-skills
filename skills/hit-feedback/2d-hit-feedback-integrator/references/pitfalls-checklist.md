# Hit Feedback Pitfalls Checklist

Check every item before marking an integration complete:

1. **Global `time_scale = 0` freeze**
   - *Problem*: Stops flash, spark, screen shake, and freeze-end timers too, making the freeze feel like dropped frames/lag.
   - *Fix*: Freeze only the attacker and target; keep the hit manager and visual effects running.

2. **Color tint / `modulate` for hit flash**
   - *Problem*: Tint multiplies RGB channels, so dark pixels stay dark instead of turning pure white.
   - *Fix*: Use a fragment shader that mixes `c.rgb` toward `vec3(1.0)` by `flash` while keeping `c.a`.

3. **Fractional-pixel camera shake or overwriting camera offset**
   - *Problem*: Sub-pixel offsets (like `1.4 px`) cause pixel art shimmer; writing `camera.offset = shake` wipes out any camera look-ahead or offset the game already uses.
   - *Fix*: Round `x` and `y` to whole pixels, add the shake delta relative to the previous frame's shake delta, and restore exact `0` delta when finished.

4. **Teleporting knockback or ignoring walls**
   - *Problem*: Moving 12 px in one tick looks like a glitch; moving without collision pushes enemies inside walls; active enemy AI movement fights the push.
   - *Fix*: Spread knockback over 8 ticks with cubic ease-out, move with collision (`move_and_collide` / swept cast), and pause/override enemy steering during those 8 ticks.

5. **Scaling sprites for squash and stretch in pixel art**
   - *Problem*: Non-uniform scale transforms break the pixel grid and create uneven texel widths.
   - *Fix*: Do not scale pixel-art sprites for hit reactions. If squash and stretch is wanted, author it as animation frames.

6. **Deleting dead targets during the freeze**
   - *Problem*: Removing the enemy on contact leaves nothing to flash or freeze, and later ticks crash on freed references.
   - *Fix*: Delay target deletion until after the freeze ends (`age == stop + 1`), and guard every tick with instance validity checks (`is_instance_valid` / null check).

7. **Overlapping hits ending a second freeze early**
   - *Problem*: If a fighter is hit twice inside one freeze, the first hit's timer unfreezes the fighter while the second hit's freeze is still active.
   - *Fix*: Maintain a per-fighter freeze counter (increment on freeze, decrement on unfreeze, restore normal updates only when count reaches `0`).

8. **Using the same hit stop on every attack weight**
   - *Problem*: `5` ticks on every hit of a fast 3-hit combo adds up to 0.25 s of standing still and makes light combos feel sluggish.
   - *Fix*: Use shorter hit stop (`2-3` ticks) on fast/light attacks, `5` ticks on standard hits, `7-8` ticks on heavy attacks, and `9` ticks on killing blows.
