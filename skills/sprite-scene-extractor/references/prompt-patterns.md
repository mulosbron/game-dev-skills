# Prompt patterns for cutting sprites out of a generated scene

[`../tools/prompt_builder.py`](../tools/prompt_builder.py) prints all three prompts; change the
arguments to fit the game. They work with any image model that can also edit an image.

```bash
python tools/prompt_builder.py scene
python tools/prompt_builder.py remove
python tools/prompt_builder.py sheet
```

## 1. Scene

- Ask for a gameplay screenshot, not an illustration, so objects come out at sprite scale.
- State the camera angle, the tile size and the hero height; they fix the pixel scale.
- Place things by screen area (top, middle, bottom) and keep a walkable lane clear.
- Ask for no people, interface or text, which are hard to remove later.

## 2. Clean plate

- One edit that names every object to erase and the surfaces that should fill the holes.
- Also name what must not move; models otherwise redraw the whole picture.
- Compare the result with the scene pixel by pixel before extracting anything.

## 3. Animation sheet

- Give the grid size, one facing direction and a pose per cell.
- Repeat the design details and point at the scene for pixel size and palette.
- Ask for wide margins and no shadows or grid lines so the cells slice cleanly.
