# Prompt: invincibility frames

Paste into your coding agent, inside your game project.

After the player takes a hit, one enemy or spike can drain the whole health bar in a few frames.
Give the player a short mercy window with a clear visual signal.

Use the `invincibility-frames-2d` skill (`../SKILL.md`) for durations, blink styles and the
engine scripts under `../scripts/`.

Before editing, show me where damage is applied and which sources should ignore the window
(pits and instant-death hazards usually should).

Done means: a second hit inside the window does no damage, the sprite is solid again when the
window ends, and pausing the game pauses the window.
