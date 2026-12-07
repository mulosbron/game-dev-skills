---
name: pixelorama
description: "Open-source pixel art and animation studio built with Godot Engine. Supports layers, cel animations, palette management, timeline scrubbing, tile creation, and batch spritesheet exporting."
---

# Pixelorama Skill

Pixelorama is an open-source 2D pixel editor and animation workstation located at `libraries\com.github.orama-interactive.pixelorama`.

## Usage & Integration

- **Run in Godot Engine:**
  Open `libraries\com.github.orama-interactive.pixelorama\project.godot` with Godot Engine 4.x or launch headlessly:
  ```powershell
  godot --path "libraries\com.github.orama-interactive.pixelorama"
  ```
- **Features for Game Pipelines:**
  - Layer-based non-destructive editing
  - Animation timeline with cel manipulation
  - Custom palette importation (.gpl, .pal, .png)
  - Seamless horizontal spritesheet exports (`_stripN.png`) for GameMaker compatibility

## Animation Best Practice: Color-Coded Rough Blocking

Before drawing final line art, textures, or shading on a multi-frame animation, run a two-pass workflow on separate layers:

1. **Rough Block Pass (Silhouette & Timing):** Assign one distinct flat color to each moving body part (e.g., head, torso, left/right limbs or wings, feet/tail). Use onion-skinning on the timeline to lock frame count, arcs, weight, and readability with zero detail distraction.
2. **Detail & Shading Pass:** Once the rough loop plays cleanly at target FPS, lower the rough layer's opacity and paint clean silhouettes, shading, and highlights on upper layers before exporting `_stripN.png`.
