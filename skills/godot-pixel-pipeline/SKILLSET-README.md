# Godot 4.x Pixel Texture Skillset

**AI Agent Skills**, **CLI tools**, **Godot EditorScripts**, **GDScript components**, **shaders** and **project templates** packaged together for 2D, 3D, 2.5D FPS and 2.5D Top-Down pixel-art games on Godot 4.3+ (with notes for 4.0-4.2).

## Package Layout

```text
godot4-pixel-skillset/
├── README.md
├── skills/                             # 5 modular skills following the Agent Skills standard
│   ├── godot-pixel-setup/              # Three Golden Rules, project & import settings, troubleshooting
│   ├── godot-pixel-2d-topdown/         # 2D Camera2D, TileMapLayer, Y-Sort & HD-2D
│   ├── godot-pixel-3d-fps/             # Low-poly 3D, glTF flow, Sprite3D FPS, SubViewport
│   ├── godot-pixel-shaders/            # PSX spatial, 2D posterize+dither, palette swap
│   └── godot-pixel-pipeline/           # Pillow batch, Aseprite CLI, Blender glTF export
├── tools/
│   ├── python/
│   │   ├── godot_pixel_pipeline.py     # Nearest resize + alpha cleanup + palette quantize
│   │   ├── patch_godot_imports.py      # Bulk Lossless/Mipmap/Detect3D patch for *.import files
│   │   ├── init_godot_pixel_project.py # Folder structure + .gdignore + project.godot template generator
│   │   ├── ppu_texel_calc.py           # PPU, pixel_size, texel density, pivot and stretch_shrink calculator
│   │   └── validate_pixel_project.py   # Audits a Godot project against a 17-item checklist
│   ├── shell/
│   │   └── aseprite_export.sh          # Single-file or folder-based Aseprite CLI sprite sheet export
│   └── godot_editor/
│       ├── set_nearest_materials.gd    # Permanently sets all .tres/.material BaseMaterial3Ds to Nearest
│       └── apply_retro_3d_preset.gd    # Applies a retro preset (Nearest, Per-vertex, matte surface) to all 3D materials
├── godot_scripts/
│   ├── pixel_camera_2d.gd              # Integer zoom + floor() snapping Camera2D
│   ├── weapon_sprite.gd                # Integer-scaled HUD weapon Sprite2D
│   ├── auto_nearest.gd                 # Node that sets all 3D materials to Nearest at runtime
│   └── atlas_texture_helper.gd         # AtlasTexture region slicing helper
├── shaders/
│   ├── psx_retro.gdshader              # Vertex snap + affine texture mapping + posterize (3D spatial)
│   ├── posterize_dither.gdshader       # 4x4 Bayer ordered dither + posterize (2D canvas_item)
│   └── palette_swap.gdshader           # Luma-based recoloring with an Nx1 palette PNG (2D canvas_item)
└── configs/
    ├── project_2d.godot.ini            # project.godot settings for 2D pixel art
    ├── project_3d_retro.godot.ini      # project.godot settings for 3D / 2.5D retro
    └── import_defaults.md              # Team import standards document
```

## Quick Start

### 1. Scaffold a new Godot pixel-art project
```bash
python3 tools/python/init_godot_pixel_project.py ./my_game --mode 2d --ppu 32 --base-res 640x360
```

### 2. Batch-process raw assets (requires Pillow: `pip install pillow`)
```bash
python3 tools/python/godot_pixel_pipeline.py --src raw_assets --dst assets/sprites --scale 4 --colors 32
# With a fixed palette:
python3 tools/python/godot_pixel_pipeline.py --src raw_assets --dst assets/sprites --palette palette.png --scale 3
```

### 3. Bulk-patch `.import` files (Lossless, Mipmaps Off, Detect 3D Off, Fix Alpha Border On)
```bash
python3 tools/python/patch_godot_imports.py ./my_game/assets --dry-run
python3 tools/python/patch_godot_imports.py ./my_game/assets
```

### 4. Calculate PPU, texel density, pivot and SubViewport shrink
```bash
python3 tools/python/ppu_texel_calc.py --ppu 32 --sprite 64x64 --mesh-m 3.0 --tex-px 96 --window 1920x1080
```

### 5. Audit an existing project
```bash
python3 tools/python/validate_pixel_project.py ./my_game
```

### 6. Generate a sprite sheet with the Aseprite CLI
```bash
bash tools/shell/aseprite_export.sh assets/raw/character.aseprite assets/sprites --split-tags
```
