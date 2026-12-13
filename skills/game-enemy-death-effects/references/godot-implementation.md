# Godot 4 Implementation Guide

The working code ships with the skill:

| File | Role |
|---|---|
| [`../scripts/godot/enemy_death.gd`](../scripts/godot/enemy_death.gd) | All six styles on one tick clock, with dust, smoke and embers |
| [`../assets/enemy_death.gdshader`](../assets/enemy_death.gdshader) | Flash, ghost tint, floor clip, dissolve and opacity on the sprite |

## Scene setup

1. An enemy root `Node2D` placed on the floor line, so its origin is the feet.
2. A child `Sprite2D` (centred) standing on that origin, with a `ShaderMaterial` using the shader and
   **Nearest** filtering. The script duplicates the material, so enemies never share values.
3. Attach `enemy_death.gd` to the root and assign `sprite`. Set `sprite_height` to the visible height.

## Calling a death

```gdscript
# Turn off hitboxes and AI first, and let your hit stop finish.
death.style = death.Style.DISSOLVE
death.hit_point = contact_in_texture_pixels
death.direction = signf(global_position.x - attacker.global_position.x)
death.finished.connect(death.queue_free)
death.start()
```

For `ANIMATION`, set `hframes`/`vframes` on the sprite and `death_frames = Vector2i(first, last)`.

## Testing

`apply(t)` poses every style for any time `t` without running the game, so a headless script can
check the timing table in [`timing-and-math.md`](timing-and-math.md) tick by tick. Call `start()`
once before it.
