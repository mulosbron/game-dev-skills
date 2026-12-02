# Unity: pixel-perfect settings

1. **Every sprite import**: Filter Mode = **Point (no filter)**, Compression =
   **None**, Generate Mip Maps = **off**, and the same **Pixels Per Unit** on all.
2. **Pixel Perfect Camera** component on the camera: set to your base resolution
   and the same Pixels Per Unit.
3. **Anti-aliasing off** - in Quality settings or the URP asset.

Pick one base resolution that fits your target screens well (see `scripts/integer_scale.py`):
384x216 fills 1080p at 5x and 4K at 10x; 320x180 fills 1080p/1440p/4K exactly.

UI: draw the HUD at the same resolution as the game; a 2x HUD over a 1x game is two
pixel sizes on one screen.

Keep black bars on odd screen sizes; do not stretch to fill them.
