---
name: sprite-prompt-architect
description: Craft structured pixel-art prompts for generating 2D RPG game scenes, single-edit clean-plate prop removals, and style-matched animated sprite sheets. Use when the user asks to write prompts for pixel art scenes, clean plate edits, prop removal edits, or 2x2 character/creature animation sheets.
---

> **Nested sub-skill of [`sprite-scene-extractor`](../SKILL.md).** Paths such as `tools/`, `scripts/`, `presets/`, `configs/`, `prompts/`, `templates/` or `tests/` that do not exist inside this folder resolve from the parent skill root (`../`).
# sprite-prompt-architect

Generate deterministic, production-tested prompts for the three image-generation stages of the clean-plate sprite separation pipeline.

## When to Use

- The user wants a prompt to generate a 2D pixel art game scene whose props will later be extracted.
- The user has a scene and needs a clean-plate prop removal edit prompt that preserves posts, brackets, and background geometry.
- The user needs a multi-pose animated sprite sheet prompt that matches an existing scene's pixel scale and color palette.

## Steps

1. Identify which prompt stage the user needs: `scene`, `remove` (clean plate), or `sheet` (animated poses).
2. Gather the minimum parameters:
   - For `scene`: setting/biome, camera angle (default 3/4 top-down SNES RPG), walkable path, static structures, list of removable props, tile size (default 16x16), player height (default 32px), target resolution (default 480x270).
   - For `remove`: exact list of props to remove, what fills in behind them, explicit keep-clauses for attached supports (posts, arms, brackets), and static elements to lock.
   - For `sheet`: subject description, grid size (default 2x2), facing direction (e.g., left), row-by-row pose list, target sprite height in pixels (e.g., 20px), palette mood, and reference scene name.
3. Run `tools/prompt_builder.py` with the gathered parameters or assemble the prompt following the exact structure in `skills/sprite-scene-extractor/references/prompt-patterns.md`.
4. Return a single ready-to-paste prompt with recommended model settings (e.g., 16:9, 480x270, pixel art on).

## Gotchas

- Always specify "in-game screenshot... not an illustration" for scenes so props render as flat, dark-outlined sprites rather than painterly blended art.
- Always include explicit keep-clauses in removal prompts (for example, "keep the wooden post and its arm") and close with "Change nothing else".
- Never suggest magenta chroma-key edits for complex scenes; always steer the user toward clean-plate removal.
- For sprite sheets, always include "no shadows, no ground, no text, no grid lines" and generous empty cell margins so slicing stays clean.
