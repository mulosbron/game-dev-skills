# Add hit feedback to my game so hits feel heavy

Attacks in my 2D game take health off the enemy and nothing else happens, so hits feel like nothing. Add eight small reactions to every hit: hit stop, hit flash, knockback, screen shake, particles, an impact spark, a slash trail and damage numbers, plus a bigger version for the killing blow.

Before you write code, look at my project: the engine and language, where a hit is detected (the tick the weapon connects), how enemies move and die, the camera, and whether the game runs in a fixed physics step. Fit this into the existing combat code as one place that every hit calls. Keep my damage, speeds and animations. If the game has no melee or projectile hit yet, ask me before inventing one.

## How it works

- One function, called on the tick of contact with: attacker, target, the target's sprite, the contact point, the hit direction, the damage, and whether this hit kills.
- Each effect is a counter in fixed ticks, counted from the hit or from the end of the freeze.
- Hit stop freezes only the two fighters. The flash, spark and shake keep running through the freeze. That is what makes it read as impact and not as lag.
- Knockback and particles start on the first tick after the freeze.
- Every number is a setting. Setting one to 0 turns that effect off.

## Numbers that matter

At 60 ticks a second, for art around 320 x 180 px with 50 to 70 px sprites. Scale the pixel sizes with my art.

- Hit stop: 5 ticks. 9 on a killing blow.
- Hit flash: the target's sprite is pure white for 2 frames, the frame of the hit and the next one. Keep its alpha.
- Knockback: 12 px along the hit direction over 8 ticks, cubic ease-out, `1 - (1 - t)^3`.
- Screen shake: 3 px, 10 ticks, amplitude `3 * (1 - k / 10)^2`, rounded to whole pixels, x alternating sides each tick, y a random part of the amplitude between -0.6 and 0.6. That comes out as 3, -2, 2, -1, 1, -1, then 0.
- Particles: 10 in one burst at the contact point, thrown back toward the attacker and a little up, in a fan of about 140 degrees, 90 to 200 px/s, slowing fast, 2 to 3 px, gone in about 0.26 s. Killing blow: 28 in every direction.
- Impact spark: a four-ray star on the contact point for 4 frames, rays 5, 9, 7, 3 px, diagonals half that.
- Slash trail: an arc over the last 100 degrees of the swing, ending on the contact point. Full during the freeze, then it shrinks from the back over 6 ticks.
- Damage number: up for 46 ticks. Rises 8 px in the first 10 ticks, `8 * (1 - (1 - h)^2)` with h = k / 10, plus a hop of `2 * sin(PI * h)`, then drifts 0.08 px a tick. Hidden on every other tick for its last 6. Yellow on a killing blow.
- Killing blow: after the freeze, time scale 0.3 for 12 ticks, then back to 1. Treat those two as starting values.

## Pitfalls to Avoid

- Do not freeze with global time scale 0.
- Do not use a color tint or `modulate` for the white flash.
- Round shake to whole pixels, add to existing camera offset rather than overwriting it, and return to exact 0 delta.
- Move knockback with collision so enemies stop at walls, and prevent enemy movement from fighting the push for those 8 ticks.
- Do not scale pixel-art sprites for squash and stretch.
- If the target is deleted on death, delete it after the freeze, and guard every later tick against a freed target.
- Keep a freeze counter per fighter if two hits can overlap inside one freeze.
- Ask which attacks are light/multi-hit vs. heavy so fast combos use fewer freeze ticks.

## Check that it works

Write an automated test that counts ticks if the engine allows it, otherwise a debug scene with a dummy enemy and a key that hits it. Expected at 60 ticks a second:

- After a hit, attacker and target each skip exactly 5 updates (9 on a killing blow).
- The target's flash value is 1 on the hit's frame and the next, 0 on the third.
- During the freeze the target does not move. 8 ticks after the freeze ends it has moved 12.0 px, and 3.96 px of that on the first tick. With a wall 6 px behind it, it moves 6 px.
- Camera offset x per frame from the hit: 3, -2, 2, -1, 1, -1, 0, and (0, 0) from tick 10 on.
- 10 particles spawn on the first tick after the freeze at the contact point (28 on a killing blow).
- The damage number exists for 46 frames, is 9 px higher after 10 frames, and is hidden on frames 41, 43 and 45.
- Killing blow: time scale is 0.3 for 12 ticks after the freeze and 1 after.
- With every setting at 0, a hit changes nothing but the health.

Then tell me which values you used and where I can tweak them.
