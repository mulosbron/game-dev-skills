# Godot 4.x Pixel Texture Guide (Full Edition)

**Pixel-art texture pipeline for 2D • 3D • 2.5D FPS • 2.5D Top-Down games — complete reference document**

| | |
|---|---|
| **Target version** | Godot 4.3+ (differences for 4.0–4.2 are noted) |
| **Format** | Reference document: settings tables + complete code examples |
| **Level** | Fast fundamentals, detailed advanced boxes (PSX shader, SubViewport render) |

> A condensed edition lives in [`godot-pixel-texture-guide.md`](godot-pixel-texture-guide.md). This full edition keeps every table and code sample.

**Table of Contents**

0. [Quick Decision Table](#0-quick-decision-table)
1. [Shared Foundation: Three Golden Rules](#1-shared-foundation-three-golden-rules)
2. [2D Games](#2-2d-games)
3. [3D Games (Low-Poly + Pixel Texture)](#3-3d-games-low-poly--pixel-texture)
4. [2.5D FPS (Doom/Wolfenstein Style)](#4-25d-fps-doomwolfenstein-style)
5. [2.5D Top-Down](#5-25d-top-down)
6. [Shader Reference](#6-shader-reference)
7. [Automation and Batch Processing](#7-automation-and-batch-processing)
8. [External Tool Export Settings (Aseprite / Blender)](#8-external-tool-export-settings)
9. [Troubleshooting](#9-troubleshooting)
10. [Quick Checklist](#10-quick-checklist)

---

## 0. Quick Decision Table

For each game type, the layer that produces the "pixel look" is different. Find your project's row before reading the guide:

| Game type | Scene root | Where does the pixel look come from? | 3 critical settings |
|---|---|---|---|
| **2D** | `Node2D` | Canvas filter + stretch settings | Default Filter = `Nearest`, Stretch Mode = `canvas_items`, Scale Mode = `integer` |
| **3D (low-poly)** | `Node3D` | Material filter + texel density | Material Texture Filter = `Nearest`, Mipmaps = `Off`, Shading = `Per-vertex` |
| **2.5D FPS** | `Node3D` + `CanvasLayer` | Sprite3D billboards + low-resolution render | Billboard = `Enabled`, Alpha Cut = `Discard`, SubViewport `stretch_shrink` |
| **2.5D Top-Down** | `Node2D` (Y-sort) or `Node3D` (HD-2D) | Y-sort ordering or Sprite3D billboards | `y_sort_enabled`, Sprite3D Billboard = `Fixed Y`, pivot = foot point |

---

## 1. Shared Foundation: Three Golden Rules

All four game types are built on the same three foundations. If these break, the look breaks no matter what else you do; once they are set up correctly, everything else is detail.

### 1.1 Rule 1 — The palette is the same everywhere

- Produce every texture from **a single palette** (16–64 colors). Take a ready-made palette from Lospec or lock it in Aseprite.
- Use **exactly the same color values**, not "roughly" similar colors. If two shades of blue appear across different sprites, ground and character blend into each other.
- Export PNG so there is no color shift between tools; do not use JPG (lossy compression damages pixels).
- If you need in-game color reduction as a post-process, use the posterize + dither shader in §6.2; but your goal should be locking the palette during asset production (§7.1).

### 1.2 Rule 2 — Pixel density (PPU) stays consistent

**PPU (Pixels Per Unit)**: how many texture pixels map to 1 unit in the world. Decide it once at the start of the project (common choices: **16, 32, 48**) and never mix them. If a 16 PPU character stands next to a 32 PPU crate in the same scene, one's pixels look chunkier than the other's — this is the most common mistake in retro projects.

| Context | PPU equivalent | Example (PPU = 32) |
|---|---|---|
| 2D | 1 texture pixel = 1 canvas unit; magnification comes from **Camera2D.zoom** | `zoom = Vector2(4, 4)` → 4× on screen |
| 3D | `pixel_size` = 1 / PPU (meters/pixel) | `pixel_size = 0.03125` |
| Sprite3D (2.5D) | 32 px texture → 1 meter tall | `pixel_size = 0.03125` |
| 3D wall tiling | meters/texel = mesh length / texture resolution | 3 m wall, 96 px texture → 1 texel = 3.125 cm |

### 1.3 Rule 3 — Filtering: Nearest, on every layer

If textures are sampled with "Linear" on any layer, pixels blur. In Godot 4 the filter can be set in four different places; **the hierarchy overrides from the bottom up** (a node setting overrides the project default):

| Layer | Where | When to use |
|---|---|---|
| 1. Project default | Project Settings → `rendering/textures/canvas_textures/default_texture_filter` = `Nearest` | Always, in every 2D project. Does not affect 3D. |
| 2. Node (CanvasItem) | `Texture Filter` = `Nearest` on each `Sprite2D`/`TileMapLayer`/`Control` | Only when a single node needs a different filter |
| 3. 3D material | `StandardMaterial3D` → Texture Filter = `Nearest` | Per material in all 3D and 2.5D |
| 4. Shader | `filter_nearest` hint on the uniform (§6) | When you use a custom shader (it bypasses the material filter) |

> **Note:** The "texture import Filter" flag from Godot 3 was **removed** in Godot 4. In Godot 4 the filter is not set at import time but on one of the layers above (usually the project default or the material). This is the Godot equivalent of the "Filter Mode = Point" habit from Unity.

### 1.4 General Project Settings (shared by all types)

In Project Settings (Project → Project Settings with **Advanced Settings** on), the table below sets up the foundation for all four game types. Rows specific to 2D/2.5D are repeated in the relevant section.

| Setting | Full path | Value | Purpose |
|---|---|---|---|
| Default Texture Filter | `rendering/textures/canvas_textures/default_texture_filter` | `Nearest` | Ends blur in all 2D drawing |
| Stretch Mode | `display/window/stretch/mode` | `canvas_items` (or `viewport`) | Keeps pixel proportions across window sizes |
| Stretch Aspect | `display/window/stretch/aspect` | `keep` | Prevents stretching distortion |
| Stretch Scale Mode | `display/window/stretch/scale_mode` | `integer` (4.2+) | Whole-number scaling → pixels grow evenly (absent in 4.0–4.1; open the window at a fixed resolution) |
| Snap 2D Transforms | `rendering/2d/snap/snap_2d_transforms_to_pixel` | `On` | Stops jitter during sub-pixel camera movement |
| MSAA 3D | `rendering/anti_aliasing/quality/msaa_3d` | `Disabled` | Edge smoothing in 3D ruins the pixel look |
| Screen Space AA | `rendering/anti_aliasing/quality/screen_space_aa` | `Disabled` | Same purpose (FXAA off) |

**Choosing a Stretch Mode** (reference):

| Mode | Behavior | For whom |
|---|---|---|
| `canvas_items` | The 2D canvas is drawn at window resolution and sprites are magnified with Nearest; UI text stays sharp | Most pixel-art games (recommended starting point) |
| `viewport` | The whole root viewport (2D **and** 3D) is drawn at base resolution and then scaled up | Full retro look: PS1-era rendering, low-resolution 3D + UI |

### 1.5 Texture Import Settings

In Godot 4, PNGs are processed as `CompressedTexture2D` on import. Settings live in the Import dock (the left panel when the file is selected); apply them in bulk with **multi-select** (select all textures in the FileSystem → enter the settings → **Reimport**).

| Import option | For 2D sprites | For 3D albedo | Why |
|---|---|---|---|
| `Compress > Mode` | `Lossless` | `Lossless` | `VRAM Compressed` corrupts palette colors and creates blocky blotches |
| `Mipmaps > Generate` | `Off` | `Off` (see note) | Mipmaps melt pixels at a distance |
| `Detect 3D` | Doesn't matter | `Off` | When on, using the texture in a 3D material makes Godot silently **switch the settings to VRAM + mipmaps** → pixels break |
| `Process > Fix Alpha Border` | `On` | `On` | Cleans color bleed (black halo) along transparent edges |

> **Mipmap note:** If shimmer on distant objects becomes severe, as an exception use `Mipmaps > Generate = On` + Texture Filter = `Nearest With Mipmaps` (enum 2) on the material. The palette look softens slightly, but the image stabilizes in distant scenes. Keep it off in close-camera games (top-down, FPS).

### 1.6 Folder Layout

```
res://
├─ assets/
│  ├─ raw/              # Aseprite/Blender originals — put a .gdignore file inside!
│  ├─ sprites/          # processed PNGs (shared by 2D + Sprite3D)
│  ├─ tilesets/
│  ├─ models/           # .glb files
│  ├─ materials/        # extracted .tres materials (§3.5)
│  └─ shaders/          # .gdshader files (§6)
├─ scenes/
├─ scripts/
└─ import_defaults.md   # (optional) write down the import settings you chose
```

> **Critical:** Put an empty `.gdignore` file in the `raw/` folder. Godot then ignores the folder completely, so your Aseprite source files, PSDs and high-resolution originals are never imported by accident.

### 1.7 Glossary: From the Previous Plan to Godot

Godot 4 equivalents of the Unity-centric terms in the pipeline plan:

| Term in the previous plan | Godot 4 equivalent |
|---|---|
| Filter Mode = Point | Texture Filter = `Nearest` (§1.3) |
| Generate Mip Maps = Off | Import: `Mipmaps > Generate = Off` (§1.5) |
| Compression = None | Import: `Compress > Mode = Lossless` (§1.5) |
| Sprite Renderer | `Sprite2D` / `AnimatedSprite2D` (2D), `Sprite3D` (2.5D) |
| Material > Albedo | `StandardMaterial3D` → Albedo → Texture |
| Texture Atlas | 2D tiles: TileSet Atlas Source; sprites: `AtlasTexture` resource (§7.4) |
| Import Preset | Import dock multi-select + Reimport (§7.3) |
| Python/Pillow batch | The ready-made script in §7.1 |

---

## 2. 2D Games

### 2.1 Project Settings (2D-specific cases)

In addition to the table in §1.4:

| Setting | Full path | Value | Note |
|---|---|---|---|
| Viewport Size | `display/window/size/viewport_width` / `viewport_height` | Base resolution, e.g. `640×360` | Your game's "real" resolution; sprites are drawn 1:1 at this scale |
| Stretch Scale Mode | `display/window/stretch/scale_mode` | `integer` | Together with `canvas_items`, scales pixels evenly |
| Default Texture Repeat | `rendering/textures/canvas_textures/default_texture_repeat` | `Disabled` | TileSet manages its own repeat; stops unwanted repetition on sprites |

**How it works:** Keep the base resolution low (e.g. 640×360). Whatever size the window opens at, the `integer` scale mode makes pixels grow by whole multiples so they look equally thick. **Never** enlarge sprites with `scale`; all of them must be drawn 1:1, and magnification must come from zoom/stretch.

### 2.2 Camera (Camera2D)

| Property | Value | Purpose |
|---|---|---|
| `zoom` | Integer vector, e.g. `Vector2(4, 4)` | In Godot 4, zoom > 1 **magnifies** (the opposite of 3.x). Use integers; fractional zoom makes pixels uneven |
| `position_smoothing_enabled` | `Off` (or `On` + snapping) | Smoothing can produce sub-pixel positions; no problem while `snap_2d_transforms_to_pixel` is on |
| `limit_left/right/top/bottom` | Map bounds | Pixel jitter increases if the camera overshoots the map |

```gdscript
# pixel_camera_2d.gd — simple pixel-perfect camera
class_name PixelCamera2D
extends Camera2D

@export var pixel_scale: int = 4  # PPU magnification factor

func _ready() -> void:
    zoom = Vector2(pixel_scale, pixel_scale)

func _physics_process(_delta: float) -> void:
    # Lock the camera position to the pixel grid (final nail in the jitter coffin)
    global_position = global_position.floor()
```

### 2.3 TileMapLayer (Godot 4.3+) / TileMap

**Version note:** As of Godot 4.3 the `TileMap` node has been replaced by the layer-based `TileMapLayer`. In 4.0–4.2 use the layers inside a single `TileMap` node; the TileSet resource and all the settings below are the same in both.

| Setting | Where | Value | Purpose |
|---|---|---|---|
| TileSet resource | TileMapLayer → `Tile Set` | Use a single atlas PNG | Keeping tiles in one texture improves both performance and color consistency |
| `Use Texture Padding` | TileSet editor → Atlas source | `On` (default) | Adds a 1 px transparent border to each tile to prevent **texture bleeding** |
| `Margins` / `Separation` | Atlas source | Set if there is spacing between tiles | Leave 1–2 px between tiles in the sprite sheet |
| `Texture Filter` | TileMapLayer node | `Nearest` (inherited from the project default) | Rescues a layer if the project setting is broken |
| `Y Sort Origin` | TileSet editor → select tile → Rendering | Pixel offset for tall tiles | Which vertical point of the tile is used for sorting (§5.2) |
| Physics Layer | TileSet → Physics Layers | Draw polygons on wall tiles | Collision stays with the tile data |

### 2.4 Animation (AnimatedSprite2D + SpriteFrames)

1. Add an `AnimatedSprite2D` node → `Sprite Frames` → **New SpriteFrames**.
2. Drag the frame PNGs (exported as a strip from Aseprite, §8.1) into the SpriteFrames editor; to make Godot split a horizontal/vertical strip from one file automatically, name files like `character_0.png, character_1.png ...` or provide each frame as a separate PNG.
3. Set the FPS per animation in the SpriteFrames editor (6–12 FPS is typical for retro).
4. The filter comes as `Nearest` from the project default; if one node misbehaves, set `Texture Filter = Nearest` on the `AnimatedSprite2D`.

```gdscript
# Start an animation by name
func _ready() -> void:
    $AnimatedSprite2D.play("walk")
```

> **Test:** Run the game and move the character across the map. Are pixels equally thick? Is there jitter near the camera limits? If there is, check that `snap_2d_transforms_to_pixel` and the camera `floor()` are active.

---

## 3. 3D Games (Low-Poly + Pixel Texture)

The retro 3D ("pixel CGI" / PS1-style) look has three components: low-resolution textures + Nearest filtering + simple shading. Keep models low-poly (300–1500 triangles per character is typical).

### 3.1 StandardMaterial3D Settings

On each mesh's material:

| Property | Inspector path | Value | Purpose |
|---|---|---|---|
| Texture Filter | `Material Properties → Texture Filter` | `Nearest` | Ends blur (the default is `Linear With Mipmaps` — don't forget to change it) |
| Albedo Texture | `Albedo → Texture` | Pixel PNG (with the §1.5 import settings) | Color map |
| Shading Mode | `Shading → Mode` | `Per-vertex` | Applies shading at vertices → retro gradient. `Per-pixel` gives a modern look |
| Metallic | `Metallic` | `0.0` | Reflections kill pixels |
| Roughness | `Roughness` | `1.0` | Turns off sharp specular highlights |
| Specular | `Specular` | `0.0` | Removes the last remaining sheen on the surface |
| Vertex Color | `Vertex Color → Use as Albedo` | `On` if needed | Multiplies Blender vertex color data with albedo (ideal for color variation) |
| Cull Mode | `Transparency → Cull Mode` | `Back` | Default; does not draw faces whose inside is not visible |
| Transparency | `Transparency → Mode` | `Disabled` (no transparency) / `Alpha Scissor` (with transparency) | Alpha blend multiplies sorting problems; for crisp pixel alpha use Scissor + Threshold `0.5` |

**Texture Filter value table** (enum shared by materials and Sprite3D):

| Enum | Name | When |
|---|---|---|
| 0 | `Nearest` | Default choice; close-up pixel sharpness |
| 2 | `Nearest With Mipmaps` | Prevents shimmer in long-distance scenes (mipmap generation must be on at import) |
| 3 | `Linear With Mipmaps` (default) | **Ruins the pixel look — never leave it on** |

### 3.2 Texel Density (Pixel Size in the World)

The physical size of texture pixels on a mesh must be consistent:

```
meters/texel = mesh surface length (m) / texture pixels mapped onto that surface
```

| Example | Calculation | Result |
|---|---|---|
| 3 m tall wall, 96 px texture, UV covers it fully | 3 / 96 | 1 texel = 3.125 cm |
| 10×10 m floor, 256 px tile texture, repeating every 1 m with `uv1_scale = 10` | 1 / 256 | 1 texel ≈ 0.39 cm |

In Blender, unwrap UVs with **Smart UV Project** and fix them by hand; keep the scale of rectangular UV islands equal to hold texel density on the same object. On surfaces that need tiling (floors, walls), set the repeat count with `UV1 → Scale` (uv1_scale) on the material; `repeat_enable` (default) stays on.

### 3.3 Lighting and Environment

| Setting | Path | Value | Purpose |
|---|---|---|---|
| Main light | `DirectionalLight3D` | Shadow: `On` or `Off` (usually off for retro) | Turn it off if soft shadows don't fit the retro look |
| Ambient | `WorldEnvironment → Environment → Ambient Light → Source` | `Color` + a fixed color | Flat fill light; darkened faces stay flat |
| Tonemap | `Environment → Tonemap → Mode` | `Linear` | Filmic tonemaps shift colors and break the palette |
| Glow | `Environment → Glow` | `Off` | Bloom on pixel colors is unwanted |
| SSS / AO | `Environment → ...` | `Off` | Soft depth effects that don't belong in retro |

### 3.4 glTF Import Flow (Blender → Godot)

Export the model as `.glb` (detailed Blender settings in §8.2). After import, materials arrive **embedded** inside the scene; extract them to change their filters permanently:

1. Select the `.glb` file in the FileSystem → Import dock → open **Advanced** → choose **Extract Materials** from the **Actions…** menu at the top and give `res://assets/materials/` as the target folder. Materials are extracted as `.tres` files and the scene references them.
2. From the same dialog, use **Extract Textures** to extract textures into `res://assets/sprites/` as well; apply the §1.5 import settings (Lossless, Mipmaps Off, Detect 3D Off).
3. All materials are now normal `.tres` files: enter the settings from the §3.1 table.
4. If there are many materials, set the filters in bulk with the EditorScript below.

**Bulk material filtering — EditorScript** (run once, the change is permanent):

```gdscript
# tools/set_nearest_materials.gd
@tool
extends EditorScript
## Run: in the editor, File > Run (Ctrl+Shift+X)
## Sets every BaseMaterial3D in the .tres/.material files under ROOT to Nearest.

const ROOT := "res://assets"

func _run() -> void:
    _scan(ROOT)
    print("Material filters updated.")

func _scan(path: String) -> void:
    var dir := DirAccess.open(path)
    if dir == null:
        push_warning("Folder not found: " + path)
        return
    dir.list_dir_begin()
    var fname := dir.get_next()
    while fname != "":
        var full := path.path_join(fname)
        if dir.current_is_dir() and not fname.begins_with("."):
            _scan(full)
        elif fname.ends_with(".tres") or fname.ends_with(".material"):
            var res := load(full)
            if res is BaseMaterial3D:
                res.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
                ResourceSaver.save(res, full)
                print("[ok] ", full)
        fname = dir.get_next()
```

**Alternative — runtime approach** (not permanent, needs no setup; handy for jam projects):

```gdscript
# auto_nearest.gd — add to the scene; sets every 3D material to Nearest
extends Node

func _ready() -> void:
    _apply(get_tree().current_scene)

func _apply(node: Node) -> void:
    if node is MeshInstance3D:
        var mi := node as MeshInstance3D
        for i in mi.get_surface_override_material_count():
            var m := mi.get_surface_override_material(i)
            if m is BaseMaterial3D:
                m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
        if mi.mesh:
            for i in mi.mesh.get_surface_count():
                var m2 := mi.mesh.surface_get_material(i)
                if m2 is BaseMaterial3D:
                    m2.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
    for c in node.get_children():
        _apply(c)
```

> **Advanced:** To give the scene a PSX feel (vertex jitter, affine texture warping, color banding), apply the spatial shader from §6.1 on top of these materials; that shader handles filtering and posterization internally.

> **Test:** Assign a 32×32 pixel texture to a cube and move the camera closer and farther. If pixels are square and sharp with no blurred edges, the filter is right. If the shading on the surface looks "stepped" (banded) while the model rotates, `Shading Mode = Per-vertex` is working.

---

## 4. 2.5D FPS (Doom/Wolfenstein Style)

Definition: the world is **3D** (real distances, height differences), characters/objects are **2D sprites**. If you want the whole image to be pixelated, apply the low-resolution render box in §4.6.

### 4.1 Scene Structure

```
Main (Node)
├─ Render (SubViewportContainer)     # §4.6 — without it, a plain Node3D works too
│  └─ World (Node3D)
│     ├─ Environment (WorldEnvironment)
│     ├─ Light (DirectionalLight3D)
│     ├─ Map (Node3D or GridMap)
│     ├─ Enemies (Node3D)            # each enemy: CharacterBody3D + Sprite3D
│     └─ Player (CharacterBody3D)
│        └─ Camera (Camera3D)
└─ HUD (CanvasLayer)
   └─ Weapon (Sprite2D)
```

### 4.2 Walls and Floor (3D Mesh + Tiling)

| Topic | Setting / implementation | Note |
|---|---|---|
| Quick map | `GridMap` + MeshLibrary | Ideal for Wolfenstein-style grid maps. Apply the §3.1 table to the materials of the meshes in the MeshLibrary |
| Wall texture | 64×64 or 128×128 pixel PNG | `Compress > Lossless`, `Mipmaps > Off` |
| Tiling | Material `UV1 → Scale` | If the wall mesh is a cube with 1-unit edges, UV scale is 1; increase the scale for wider walls. `repeat_enable` is on by default |
| Texel consistency | 1 tile mesh = 1 texture repeat | Wolfenstein feel: the texture repeats exactly once per cell |
| Floor/ceiling | Same logic | Flat plane + `uv1_scale` for the floor |

### 4.3 Enemy and Object Sprites (Sprite3D)

`Sprite3D` draws a 2D texture as a flat quad inside the world. For Doom style it has to face the camera:

| Property | Inspector path | Value (Doom style) | Purpose |
|---|---|---|---|
| Texture Filter | Sprite3D → Texture Filter | `Nearest` | Sharp pixels |
| Billboard | Sprite3D → Billboard | `Enabled` | The sprite turns to the camera every frame |
| Pixel Size | Sprite3D → Pixel Size | `1 / PPU` (`0.03125` for PPU=32) | 64 px sprite → 2 m tall |
| Alpha Cut | Sprite3D → Alpha Cut | `Discard` | Makes the transparent/solid split sharp → **writes to the depth buffer**, so sorting against other sprites and walls is correct |
| Shaded | Sprite3D → Shaded | `Off` (flat Doom look) / `On` (affected by ambient light) | Retro classic: off |
| Double Sided | Sprite3D → Double Sided | `On` | Unnecessary with billboards but harmless |
| Pivot | `Centered = Off` + `Offset` | Bottom-center pivot (below) | The character's feet stand at the node position |

**Alpha Cut mode table** (SpriteBase3D):

| Value | Name | Behavior | Use |
|---|---|---|---|
| 0 | `Disabled` | Full alpha blend; no depth write → **sorting errors** on overlapping sprites | Don't use it (in a pixel project) |
| 1 | `Discard` | Drops pixels below the threshold entirely; writes depth | **Recommended** (threshold: `Alpha Scissor Threshold = 0.5`) |
| 2 | `Opaque Prepass` | Opaque pass first, then blend | If semi-transparent edges are wanted |
| 3 | `Hash` | Fake semi-transparency via stochastic dithering | For dither-softened edges — fits a retro palette aesthetic |

**Bottom-center pivot setup** (64×64 sprite example):

| Property | Value | Result |
|---|---|---|
| `Centered` | `Off` | The texture's top-left corner lands on the node origin |
| `Offset` | `Vector2(-32, -64)` | (in pixels) the sprite's bottom-center point sits on the node origin |

### 4.4 Weapon Sprite (via the HUD)

A 2D weapon glued to the camera, as in Doom, is drawn most cleanly on a 2D layer:

1. A `CanvasLayer` node under `Main` (placed **after** the SubViewportContainer so it is drawn on top).
2. Put a `Sprite2D` inside it, texture = weapon PNG (imported with the §1.5 settings).
3. `Scale = Vector2(k, k)` — **k must be an integer**; with a fractional scale pixels grow unevenly.
4. Position it at the bottom-center of the window in code, or anchor it with a `Control` container.

```gdscript
# weapon_sprite.gd — places the weapon sprite at bottom-center at an integer scale
extends Sprite2D

@export var scale_factor: int = 4

func _ready() -> void:
    scale = Vector2(scale_factor, scale_factor)

func _process(_delta: float) -> void:
    var vp := get_viewport_rect().size
    var half := texture.get_size() * scale_factor / 2.0
    position = Vector2(vp.x / 2.0 - half.x, vp.y - texture.get_size().y * scale_factor)
```

> Because the weapon sprite has a **transparent background** and the 2D layer is drawn with alpha blending, `Alpha Cut` is not needed; there can be no sorting problem with enemy sprites either (it is always on top).

### 4.5 Camera and Environment

| Setting | Value | Note |
|---|---|---|
| `Camera3D.fov` | Try between 65 and 90 | Classic FPS games use ~90° horizontally; at 16:9 this corresponds to a low vertical FOV |
| MSAA / FXAA | `Disabled` | Pointless with pixelated rendering (ineffective anyway if you apply §4.6) |
| Environment | Retro settings from the §3.3 table | Tonemap `Linear`, glow off |

### 4.6 Advanced: Low-Resolution Render (SubViewport)

To truly render the FPS scene at 90s resolution, draw the 3D world in a small `SubViewport` and show it on screen magnified with Nearest. Godot 4 has a ready-made component for this; no code is needed:

1. Add a `SubViewportContainer` under `Main`:
   - `Anchor Preset = Full Rect` (cover the screen)
   - **`Stretch = On`**
   - **`Stretch Shrink = 6`** (renders at window ÷ 6 resolution)
   - **`Texture Filter = Nearest`** (so the magnification stays sharp, pixel by pixel)
2. Add a `SubViewport` under it; move the whole 3D scene (world + player + camera) under this viewport.
3. Make `HUD (CanvasLayer)` a sibling of the SubViewportContainer — the UI and weapon sprite stay at full resolution.
4. On the SubViewport: `MSAA 3D = Disabled`, `Screen Space AA = Disabled`.

**stretch_shrink calculation table** (vertical resolution):

| Window | Shrink | Render resolution | Feel |
|---|---|---|---|
| 1920×1080 | 6 | 320×180 | Heavy retro (PS1 / Doom MOD) |
| 1920×1080 | 3 | 640×360 | Balanced retro-modern |
| 1920×1080 | 2 | 960×540 | Light retro |

Notes:
- `Stretch Shrink` must be an integer; that way the ratio is preserved at every window size and no extra code is needed.
- The sprites' pixels in the world do not map 1:1 onto the low-resolution screen's pixels; this look is the classic retro FPS feel of "big pixels stamped onto the screen". If you want pixel perfection (every single pixel a perfect square), fix `stretch_shrink` to an exact divisor of your window size.
- Set the `vertex_snap_res` uniform (§6.1) equal to the SubViewport's vertical resolution (e.g. 180 or 240) — the PSX vertex jitter then lands on the real screen grid.

> **Test:** Walk up to the walls: is the wall texture sharp and square? When two enemies overlap, does the front one correctly cover the back one? If not, check `Alpha Cut = Discard`. If everything on screen looks "greasy/blurry", the SubViewportContainer `Texture Filter = Nearest` was forgotten.

---

## 5. 2.5D Top-Down

Definition: the camera looks from above (or tilted 45–60°); the sense of depth comes from characters being able to pass in front of/behind each other and objects. There are two routes:

| | Approach A — Full 2D (Y-sort) | Approach B — HD-2D (Octopath style) |
|---|---|---|
| Scene root | `Node2D` | `Node3D` |
| World | `TileMapLayer` | 3D planes + tiling pixel textures |
| Character | `Sprite2D` | `Sprite3D` (billboard `Fixed Y`) |
| Depth | Canvas sorting with `y_sort_enabled` | Real 3D depth + `Alpha Cut` |
| Lighting | 2D, flat | 3D lighting, day cycle possible |
| When | Classic Zelda/RPG Maker feel | 3D atmosphere + 2D characters (HD-2D) |

### 5.1 Approach A: Full 2D + Y-Sort

Node tree:

```
World (Node2D)                    y_sort_enabled = On
├─ Ground (TileMapLayer)          y_sort_enabled = Off   # ground is not sorted, bottom layer
├─ Walls/Objects (TileMapLayer)   y_sort_enabled = On    # with the tile Y Sort Origin setting
└─ Characters (Node2D)            y_sort_enabled = On
   ├─ Player (CharacterBody2D)    origin = foot point
   │  └─ Sprite2D                 Centered=Off, Offset=(-w/2, -h)
   └─ NPCs ...
```

| Setting | Path | Value | Purpose |
|---|---|---|---|
| Main Y-sort | `World` node → `Y Sort Enabled` | `On` | Children are sorted by Y |
| TileMapLayer Y-sort | `Walls` node → `Y Sort Enabled` | `On` | Tiles are sorted together with characters |
| Tile Y Sort Origin | TileSet editor → select tile → Rendering → `Y Sort Origin` | Near the tile's bottom edge on tall tiles | Defines the tile's "foot" point; on a tall tree tile put it at the base of the trunk |
| Character pivot | `Sprite2D` → `Centered = Off`, `Offset = (-w/2, -h)` | Bottom-center | The character's sorting reference becomes its feet |
| Camera | The pixel camera from §2.2 | Same | — |

Y-sort rule: sorting is done by the **Y value of each item's origin point**. That is why every character sprite's pivot must be at the feet and every tile's origin at its logical bottom.

### 5.2 Approach B: HD-2D (3D World + Sprite3D Characters)

Node tree:

```
World (Node3D)
├─ Environment (WorldEnvironment)
├─ Light (DirectionalLight3D)
├─ Ground (MeshInstance3D)         tiling pixel texture (§3.2)
├─ Objects (Node3D)                cubes, meshes — §3.1 materials
└─ Characters (Node3D)
   └─ Player (CharacterBody3D)
      └─ Sprite (Sprite3D)
```

Sprite3D settings (HD-2D):

| Property | Value | Purpose |
|---|---|---|
| Billboard | `Fixed Y` | The sprite turns to the camera only around the vertical axis; it does not lie flat under a tilted camera |
| Texture Filter | `Nearest` | — |
| Alpha Cut | `Discard` | Writes to the depth buffer → characters hide correctly behind objects |
| Shaded | `On` | Daylight/ambient also hits the character; `On` if a day cycle is required |
| Pixel Size | `1 / PPU` | PPU=32 → `0.03125`; 48 px character ≈ 1.5 m |
| Double Sided | `On` | — |
| `Centered = Off` + `Offset = (-w/2, -h)` | Bottom-center pivot | Sorting from the feet |
| Cast Shadow | `On` (optional) | With `Alpha Cut = Discard` it casts a sharp shadow in the sprite's shape |

Camera: `Camera3D`, perspective; tilt 50–60°, FOV 40–55 → HD-2D feel. Because characters use `Fixed Y` billboards, they stand correctly in the world even when the camera angle changes.

> **Test (both approaches):** Walk the character behind a tree/crate. Does the character's upper body disappear behind the object **gradually** (not suddenly)? If it vanishes suddenly, the pivot is not at the feet or the tile Y Sort Origin is wrong. In HD-2D, a sudden disappearance means `Alpha Cut` was left at `Disabled` instead of `Discard`.

---

## 6. Shader Reference

Two complete examples: (1) a PSX-style spatial shader for 3D materials, (2) posterize + dither for 2D. Both are saved with the `.gdshader` extension (`res://assets/shaders/`) and assigned to the material/shader slot.

### 6.1 PSX-Style Spatial Shader (vertex snap + affine texture + posterize)

What it does:
- **Vertex snapping:** locks vertices to a virtual low-resolution grid → the characteristic PS1 vertex jitter.
- **Affine texture mapping:** turns off perspective correction of the texture → textures "warp" on receding surfaces (the PS1's distorted texture look).
- **Posterize:** reduces the color count → palette feel.
- Lighting continues with the engine's lambert model; if you want per-vertex shading, you can also use the `Per-vertex` setting from §3.1 on the shader material.

```glsl
// psx_retro.gdshader
shader_type spatial;
render_mode diffuse_lambert, specular_disabled, shadows_disabled;

uniform sampler2D base_tex : source_color, filter_nearest, repeat_enable;
uniform float vertex_snap_res : hint_range(120.0, 1080.0) = 240.0; // virtual vertical resolution
uniform bool affine_mapping = true;
uniform float color_levels : hint_range(2.0, 256.0) = 32.0;

varying vec2 uv_affine;
varying float clip_w;

void vertex() {
    vec4 clip = PROJECTION_MATRIX * MODELVIEW_MATRIX * vec4(VERTEX, 1.0);
    if (clip.w > 0.0001) {
        // Vertex snapping: lock vertices to the virtual grid in NDC space
        vec3 ndc = clip.xyz / clip.w;
        float half_res = vertex_snap_res * 0.5;
        ndc.xy = floor(ndc.xy * half_res + 0.5) / half_res;
        clip.xyz = ndc * clip.w;
    }
    POSITION = clip;
    // Affine mapping prep: multiply the varyings by w and divide in the fragment;
    // this cancels out the GPU's perspective correction.
    uv_affine = UV * clip.w;
    clip_w = max(clip.w, 0.0001);
}

void fragment() {
    vec2 uv = affine_mapping ? uv_affine / clip_w : UV;
    vec3 col = texture(base_tex, uv).rgb * COLOR.rgb; // COLOR = vertex color (white if absent)
    col = floor(col * color_levels + 0.5) / color_levels; // posterize
    ALBEDO = col;
}
```

| Uniform | Meaning | Recommended |
|---|---|---|
| `vertex_snap_res` | Virtual vertical resolution; match it to the SubViewport height | 180 / 240 (together with §4.6) |
| `affine_mapping` | Toggle texture warping | `true` (for the feel), `false` on some flat surfaces |
| `color_levels` | Color steps per channel | 16–32 |

Notes:
- Because `POSITION` is written, the engine's own transform is skipped; that is why the clip calculation is done by hand and snapping is skipped when `clip.w` is near zero (prevents distortion for vertices behind the camera).
- Godot 4 shaders **do not have** 3.x's `render_mode vertex_lighting`; for per-vertex shading either use the material's `Shading Mode = Per-vertex` setting, or carry the normal to the fragment via a varying and apply a simple fixed-direction lambert: `col *= 0.4 + 0.6 * max(dot(normalize(v_normal), LIGHT_DIR), 0.0);`
- Bind the albedo texture to the uniform on the shader material; because the shader samples with the `filter_nearest` hint, the material filter no longer matters.

### 6.2 2D Posterize + Ordered Dither Shader (canvas_item)

What it does: applies color stepping + 4×4 Bayer dithering to an entire 2D layer (or a single sprite); gives a Game Boy / retro CRT palette feel.

```glsl
// posterize_dither.gdshader
shader_type canvas_item;

uniform float levels : hint_range(2.0, 64.0) = 8.0;          // steps per channel
uniform float dither_strength : hint_range(0.0, 1.0) = 1.0;  // 0 = plain posterize

// 4x4 Bayer matrix (in the 0..1 range, pre-divided)
const mat4 BAYER = mat4(
    vec4(0.000, 0.500, 0.125, 0.625),
    vec4(0.750, 0.250, 0.875, 0.375),
    vec4(0.188, 0.688, 0.062, 0.562),
    vec4(0.812, 0.312, 0.938, 0.438)
);

void fragment() {
    vec4 c = COLOR; // COLOR already contains texture * modulate
    ivec2 px = ivec2(FRAGCOORD.xy) % 4;
    float d = (BAYER[px.x][px.y] - 0.5) * dither_strength;
    c.rgb = floor((c.rgb + d / levels) * levels + 0.5) / levels;
    COLOR = c;
}
```

| Uniform | Meaning | Recommended |
|---|---|---|
| `levels` | Steps per channel (2 = Game Boy-style black-and-white feel, 8 = light retro) | 4–8 |
| `dither_strength` | Amount of dither | 1.0; 0.0 if only banding is wanted |

Usage: to apply it to the whole screen, put a full-screen `ColorRect`/`TextureRect` under a `CanvasLayer` and give it the shader (screen post-process). To apply it to a single sprite, choose `Sprite2D` → `Material` → `ShaderMaterial` instead of `CanvasItemMaterial`.

> Advanced idea — **palette swap:** give the shader an `N×1` palette PNG uniform (`source_color, filter_nearest`) and use pixel brightness as an index into the palette row to recolor sprites from a single palette (character costume recoloring, enemy variants). Logic: `ALBEDO = texture(palette_tex, vec2(luma, 0.5)).rgb`.

### 6.3 Which Shader Where?

| Goal | Shader | Where to assign |
|---|---|---|
| PS1-style 3D world | §6.1 | `ShaderMaterial` instead of `StandardMaterial3D` (mesh material) |
| 2.5D FPS walls + Sprite3D world | §6.1 | Wall meshes; can also be assigned as the Sprite3D material (`Material Override`) |
| Full-screen retro color | §6.2 | Full-screen `ColorRect` inside a `CanvasLayer` |
| Single-sprite effect | §6.2 | The sprite node's `Material` |

---

## 7. Automation and Batch Processing

### 7.1 Python + Pillow Batch Script (full version)

Takes everything in the `raw_assets/` folder; does nearest-neighbor resizing, alpha cleanup and palette quantization; writes PNGs into `processed/` with the same structure. On the Godot side, copy the `processed/` folder into `res://assets/sprites/` (or point `--dst` straight at that folder).

```python
#!/usr/bin/env python3
"""
godot_pixel_pipeline.py — batch processing for Godot pixel-art assets.

raw_assets/ -> processed/
  1. nearest-neighbor resize (--scale or --size)
  2. alpha cleanup (snaps semi-transparent pixels to 0/255)
  3. palette quantize (fixed palette PNG OR N-color median cut)

Usage:
  python godot_pixel_pipeline.py --scale 4
  python godot_pixel_pipeline.py --size 64 64 --colors 32
  python godot_pixel_pipeline.py --palette sweetie16.png --scale 3
Requirement: pip install pillow
"""
import argparse
from pathlib import Path

from PIL import Image

IMG_EXTS = {".png", ".bmp", ".jpg", ".jpeg", ".webp"}

def process_image(img: Image.Image, size=None, scale=None, colors=None,
                  palette=None, alpha_threshold: int = 128) -> Image.Image:
    img = img.convert("RGBA")

    # 1) Resizing — NEAREST ONLY. Bilinear/bicubic kills pixels.
    if scale and scale != 1:
        size = (img.width * scale, img.height * scale)
    if size and size != img.size:
        img = img.resize(size, Image.NEAREST)

    # 2) Alpha cleanup: below the threshold fully transparent, above it fully opaque.
    #    Matches Godot's alpha cut thresholds (50%).
    alpha = img.getchannel("A").point(lambda a: 255 if a >= alpha_threshold else 0)

    # 3) Quantize — dither OFF (unwanted in pixel art).
    #    Pillow's quantize does not accept RGBA directly (the MEDIANCUT and palette
    #    paths are RGB/L only); so alpha is split off, RGB is quantized,
    #    and alpha is reattached.
    if palette or colors:
        rgb = img.convert("RGB")
        if palette:
            pal = Image.open(palette).convert("P")  # small PNG holding the palette
            rgb = rgb.quantize(palette=pal, dither=Image.Dither.NONE)
        else:
            rgb = rgb.quantize(colors=colors, method=Image.Quantize.MEDIANCUT,
                               dither=Image.Dither.NONE)
        img = rgb.convert("RGBA")
        img.putalpha(alpha)
    else:
        img.putalpha(alpha)
    return img

def main() -> None:
    ap = argparse.ArgumentParser(description="Godot pixel-art batch pipeline")
    ap.add_argument("--size", nargs=2, type=int, metavar=("W", "H"),
                    help="target size (px), e.g. --size 64 64")
    ap.add_argument("--scale", type=int, help="integer upscale factor, e.g. --scale 4")
    ap.add_argument("--colors", type=int, help="number of colors (median cut)")
    ap.add_argument("--palette", type=str, help="fixed palette PNG file")
    ap.add_argument("--alpha", type=int, default=128, help="alpha threshold (0-255)")
    ap.add_argument("--src", type=str, default="raw_assets")
    ap.add_argument("--dst", type=str, default="processed")
    args = ap.parse_args()

    src, dst = Path(args.src), Path(args.dst)
    if not src.exists():
        raise SystemExit(f"Source folder not found: {src}")

    done = 0
    for path in sorted(src.rglob("*")):
        if path.suffix.lower() not in IMG_EXTS:
            continue
        rel = path.relative_to(src)
        out_path = (dst / rel).with_suffix(".png")
        out_path.parent.mkdir(parents=True, exist_ok=True)

        img = process_image(
            Image.open(path),
            size=tuple(args.size) if args.size else None,
            scale=args.scale,
            colors=args.colors,
            palette=args.palette,
            alpha_threshold=args.alpha,
        )
        img.save(out_path, "PNG")
        done += 1
        print(f"[ok] {rel} -> {out_path} ({img.width}x{img.height})")

    print(f"Processed {done} files in total.")

if __name__ == "__main__":
    main()
```

Notes:
- **Using a fixed palette:** when you pass `--palette sweetie16.png`, the colors of that PNG in P mode are used as the reference. Save your palette PNG with 16 colors in Aseprite (File → Save As → PNG, indexed).
- The script also accepts JPG inputs, but PNG sources are recommended for palette precision.
- If `--size` implies a fractional ratio (e.g. 100×100 → 64×64), the result contains broken pixels; in pixel art use only **whole-multiple** scaling (50→100→200).
- The RGB values of fully transparent pixels can take up palette slots during quantization; if you see problems, paint the transparent pixels' color with the neighboring opaque color (in Aseprite: "alpha z-order"/eraser + same-color fill).

### 7.2 Aseprite CLI (Sprite Sheet Export)

A repeatable single-command export instead of Export Sprite Sheet from the GUI:

```bash
# Single file: horizontal strip + frame data (JSON)
aseprite -b character.aseprite --sheet-type horizontal \
         --sheet character.png --data character.json

# Version that dumps tags into separate files (idle.png, walk.png ...)
aseprite -b character.aseprite --split-tags --sheet-type rows \
         --sheet character_sheet.png --data character_sheet.json
```

| Flag | Job |
|---|---|
| `-b` | Batch (without opening the UI) |
| `--sheet` | Output PNG |
| `--data` | Frame rectangle/tag data (JSON) |
| `--sheet-type` | `horizontal` / `vertical` / `rows` / `columns` / `packed` |
| `--split-tags` | Dumps every animation tag into a separate file |
| `--trim` | Trims empty borders (pivot warning: you have to recalculate the offset in Godot) |

### 7.3 Batch Work on the Godot Side

- **Multi-select reimport:** select several textures in the FileSystem → enter the settings in the Import dock → **Reimport**. The setting applies to every selected file. Set up the template once (§1.5), then apply it folder by folder.
- **`.import` files are plain text:** the parameters in the `x.png.import` file next to each texture (such as `compress/mode=0`, `mipmaps/generate=false`) can be bulk-edited with Python/sed; the editor then rescans the folder.
- **Material filters:** the EditorScript in §3.4 (permanent) or the runtime script (temporary).
- **Scene import (glTF):** settings are per file; the Import dock → Advanced → Extract Materials/Textures flow is in §3.4.

### 7.4 Atlas Strategy

| Situation | Recommendation |
|---|---|
| Tile map | Tiles in **a single atlas PNG** (TileSet Atlas Source); manage spacing with margins/separation |
| Character animations | Frames can be separate PNGs; Godot batches 2D drawing automatically, an atlas is not required |
| Many small decor sprites | Work with separate files first; move them into an atlas if draw-call congestion is measured |
| 3D textures | Separate textures are the rule; an atlas only for a performance bottleneck |

`AtlasTexture` for cutting sprites from a sheet packed by hand or by a tool:

```gdscript
var atlas := AtlasTexture.new()
atlas.atlas = load("res://assets/tilesets/main_sheet.png")
atlas.region = Rect2(64, 0, 32, 32)  # region inside the sheet (px)
$Sprite2D.texture = atlas
```

---

## 8. External Tool Export Settings

### 8.1 Aseprite

| Setting | Value | Note |
|---|---|---|
| Export format | PNG | No JPG |
| Index color | Sprite → Color Mode → Indexed | Lock the palette; no new colors can be added while drawing, which enforces discipline |
| Export Sprite Sheet | Layout: `Horizontal` or `Rows` | Prefer the §7.2 CLI for import into Godot SpriteFrames |
| Extrude | Off | Godot TileSet `Use Texture Padding` does this on the engine side |
| Resize | `Nearest Neighbor` selected | If you must upscale by hand, always use nearest |
| Repeatability | Put the CLI command in a script (§7.2) | Re-export with a single command when an asset is updated |

### 8.2 Blender → glTF

Export: **File → Export → glTF 2.0** (Binary `.glb` recommended).

| Section | Option | Value | Purpose |
|---|---|---|---|
| Format | glTF Binary | `.glb` | Single file, textures embedded or separate |
| Data → Mesh | UVs, Normals | ✅ on | A mesh without UVs cannot take a texture; normals for shading |
| Data → Mesh | Tangents | Only if you use normal maps | Usually off in pixel art |
| Data → Material | Material Export | `Export` | Materials arrive in Godot as StandardMaterial3D |
| Data → Material | Image Format | `PNG` (AUTO is usually enough) | JPG textures break the palette |
| Data → Vertex Colors | If present | ✅ | Used with `vertex_color_use_as_albedo` (§3.1) |
| Transform | +Y Up | ✅ (default) | Matches Godot's coordinate system |
| Animation | If needed | Limit the playback range | — |

UV recommendations (with a pixel-art target):
- Start with **Smart UV Project**, then pack the islands by hand; leave 1–2 px between islands (in 3D, "bleeding" causes edge leaks with mipmapped filters).
- **Keep texel density equal** across all meshes (the §3.2 formula); check UV island scale against Blender's UV grid.
- Paint **flat color blocks + outlines** instead of gradient/soft textures; combined with Per-vertex shading, the retro look falls into place on its own.
- Set up the model scale correctly in meters in Blender (character ~1.8 units); the `pixel_size` calculation in Godot depends on it (§1.2).

### 8.3 Palette File Management

- Keep the palette in the project as a single PNG (e.g. `palette.png`) or an Aseprite `.gpl`/act file.
- Draw all new assets from this palette; the §7.1 script with `--palette` automatically maps off-palette colors to the nearest palette color.
- To load a palette downloaded from an archive such as Lospec into Aseprite: Color panel → hamburger menu → Load Palette.

---

## 9. Troubleshooting

| # | Problem | Likely cause | Fix |
|---|---|---|---|
| 1 | Sprites are blurry | Project default filter is `Linear` | `rendering/textures/canvas_textures/default_texture_filter = Nearest` (§1.3) |
| 2 | One node is blurry, the others are sharp | Filter override at node level | Node → `Texture Filter = Nearest` |
| 3 | 3D model is blurry | Material filter default is `Linear With Mipmaps` | `StandardMaterial3D → Texture Filter = Nearest` (§3.1) |
| 4 | Texture colors shifted in game, blocky blotches | `VRAM Compressed` import | `Compress > Mode = Lossless` (§1.5) |
| 5 | Texture suddenly broke in 3D | `Detect 3D` switched the texture to VRAM+mipmaps automatically | Import: `Detect 3D = Off`, set it up again (§1.5) |
| 6 | Thin lines between tiles in the TileMap | Filtering + edge sampling (bleeding) | TileSet: `Use Texture Padding = On`; `Separation ≥ 1` in the atlas (§2.3) |
| 7 | Semi-transparent halo around sprite edges | Smoothing during alpha generation | §7.1 script `--alpha` threshold; matches shader/material thresholds (0.5) |
| 8 | Distant objects shimmer on screen | No mipmaps + Nearest | Exception: `Mipmaps > Generate = On` + filter `Nearest With Mipmaps` (§1.5 note) |
| 9 | Sprite3Ds in the wrong order, intersecting | `Alpha Cut = Disabled` (blend, no depth write) | `Alpha Cut = Discard` (§4.3) |
| 10 | Character suddenly disappears behind an object | Pivot origin not at the feet / tile Y Sort Origin wrong | `Centered=Off` + `Offset=(-w/2,-h)`; Y Sort Origin in the TileSet (§5) |
| 11 | Pixels jitter while the camera moves | Sub-pixel position + fractional zoom/stretch | `snap_2d_transforms_to_pixel = On`, integer zoom and `stretch_shrink` (§2.2, §4.6) |
| 12 | Pixels become uneven when the window is resized | Fractional scale | `scale_mode = integer` (4.2+); in 4.0–4.1 open the window at a fixed resolution |
| 13 | Model disappears/breaks with the PSX shader | Snapping vertices behind the camera with `clip.w ≤ 0` | Keep the `clip.w > 0.0001` guard in the shader (§6.1) |
| 14 | Shader colors are washed out/wrong | Missing `source_color` hint | Add `: source_color` to the uniform (§6) |
| 15 | Weapon sprite pixels are uneven | Fractional `scale` | Make the Sprite2D scale an integer vector (§4.4) |
| 16 | UI text is pixelated and unreadable | In `viewport` stretch mode, text is also rendered at low resolution | Switch to `canvas_items` mode or increase the Theme font size (§1.4) |
| 17 | Permanent changes to glTF materials are impossible | Materials are embedded in the scene | Import → Advanced → **Actions… → Extract Materials** (§3.4) |
| 18 | raw/ source files are imported into Godot | Folder not marked | Put an empty `.gdignore` inside `raw/` (§1.6) |

---

## 10. Quick Checklist

Before shipping/playtesting the project:

- [ ] There is a single palette file; all assets are drawn from it (§1.1, §8.3)
- [ ] The PPU value is decided and the same everywhere (§1.2)
- [ ] `default_texture_filter = Nearest` (§1.4)
- [ ] Stretch: `canvas_items` + `keep` + `integer` (§1.4)
- [ ] `snap_2d_transforms_to_pixel = On` (§1.4)
- [ ] MSAA / Screen Space AA off (§1.4)
- [ ] All texture imports: Lossless, Mipmaps Off, Detect 3D Off (for those used in 3D), Fix Alpha Border On (§1.5)
- [ ] `.gdignore` exists in the `raw/` folder (§1.6)
- [ ] 2D: camera zoom is an integer; sprites are not enlarged with `scale` (§2.2)
- [ ] TileSet: `Use Texture Padding` on; origin set on y-sorted tiles (§2.3, §5.1)
- [ ] 3D: material filter Nearest, metallic/roughness/specular neutralized, Shading Mode decided (§3.1)
- [ ] glTF: Extract Materials done, EditorScript run (§3.4)
- [ ] FPS: Sprite3D `Billboard=Enabled`, `Alpha Cut=Discard`; weapon sprite at integer scale (§4.3–4.4)
- [ ] If low resolution is wanted, SubViewportContainer: `Stretch`, `Stretch Shrink`, `Texture Filter=Nearest` (§4.6)
- [ ] Top-Down: y-sort chain (world → layer → character pivot) verified (§5)
- [ ] Batch script and Aseprite CLI commands live in version control at the project root (§7)
- [ ] If targeting a retro shader, `vertex_snap_res` matches the render resolution (§6.1)

---

## Sources

- Godot Docs — Using TileSets (`Use Texture Padding`, Y Sort Origin): https://docs.godotengine.org/en/stable/tutorials/2d/using_tilesets.html
- Godot Docs — SpriteBase3D (`AlphaCutMode`, `billboard`, `pixel_size`): https://docs.godotengine.org/en/stable/classes/class_spritebase3d.html
- Godot Docs — Importing 3D scenes (Extract Materials flow): https://docs.godotengine.org/en/4.0/getting_started/workflow/assets/importing_scenes.html
- Godot Docs — ProjectSettings (`scale_mode`, `default_texture_filter`): https://docs.godotengine.org/en/stable/classes/class_projectsettings.html
- Pixel-perfect project settings summary: https://imrecsige.dev/snippets/pixel-perfect-settings-in-godot-4
