# Prompt: scene transitions that keep the pixel look

Paste into your coding agent, inside your game project.

Scene changes in my game cut or fade in a way that does not match the art. Add transitions that
cover the old scene, swap while the screen is fully covered, then reveal the new one.

Use the `pixel-art-screen-transitions` skill (`../SKILL.md`) for the available effects, timing and
the engine scripts under `../scripts/`.

Ask me which events need which effect and where scene loading happens.

Done means: the swap is never visible, input is ignored while covered, effects stay on the game
pixel grid, and no new colours appear for the palette-safe effects.
