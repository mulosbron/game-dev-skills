# Godot 4.x Texture Import Defaults

Apply via multi-select in FileSystem -> Import dock -> **Reimport**, or run `tools/python/patch_godot_imports.py`.

| Import Option | 2D Sprite | 3D Albedo | Reason |
|---|---|---|---|
| `Compress > Mode` | `Lossless` (`0`) | `Lossless` (`0`) | Prevents VRAM block/color corruption |
| `Mipmaps > Generate` | `Off` (`false`) | `Off` (`false`) | Prevents distant pixel blur (enable only for severe shimmer with `Nearest With Mipmaps`) |
| `Detect 3D` | Any | `Off` (`0`) | Prevents automatic switch to VRAM + mipmaps |
| `Process > Fix Alpha Border` | `On` (`true`) | `On` (`true`) | Removes dark border halo on transparent edges |
