# Unity & Custom Engines Porting Guide

All eight shaders port line-by-line to HLSL, GLSL, WGSL, or Metal.

## Core Porting Rules

1. **Full-Screen Quad**: Render a full-screen quad/image over the entire screen including UI (Unity: Screen Space - Overlay Canvas with high `sortingOrder`, e.g., `1000`, or a final URP Full-Screen Render Pass).
2. **Pixel Position (`FRAGCOORD.xy` -> `SV_POSITION`)**:
   - In Unity HLSL, use `i.pos.xy` (`SV_POSITION`).
   - **Y-Flip Warning**: On OpenGL / some graphics APIs, `SV_POSITION.y` starts at the bottom-left instead of top-left. Use `_ProjectionParams.x` or a `_FlipY` toggle so **Diagonal Wipe** sweeps top-left -> bottom-right and **Shutters** close downward.
3. **Screen Copy for Pixelate**:
   - Built-in Render Pipeline: use `GrabPass { "_TransitionScreenTex" }` with point/nearest filtering (`tex2D` with `PointClamp` or snapped UV).
   - URP: sample `_CameraOpaqueTexture` or blit from the active color buffer using `ScriptableRenderFeature` with point sampling.
4. **Pause & 60 Hz Deterministic Stepping**:
   - Set `Time.timeScale = 0f` on `ChangeScene(sceneName)`.
   - Drive the 84-tick state machine in `Update()` using an unscaled 1/60s accumulator (`Time.unscaledDeltaTime`), or keep `fixedUnscaledDeltaTime` at `1f / 60f`, so ticks advance reliably while `Time.timeScale == 0f`.
   - Swap scenes synchronously or via `SceneManager.LoadScene(sceneName)` on tick 34 while `progress == 1.0`.
   - Restore `Time.timeScale = 1f` on tick 84.
