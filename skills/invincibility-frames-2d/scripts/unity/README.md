# Unity i-Frames Drop-In Component

Tested in **Unity 6000.3.18f1** (Built-in Render Pipeline, 19 Play Mode tests at 60 Hz).

## Setup
1. Copy `IFrames.cs`, `IFramesExtras.cs`, and `IFrames.shader` into your Unity project (e.g. `Assets/Scripts/IFrames/`).
2. Place your player's `SpriteRenderer` on a **child GameObject** of the player (so `Jitter` and `Squash` move only the visual transform, leaving the collider stationary).
3. Attach `IFrames` to that child GameObject and assign `IFrames.shader` to the `shader` field (or ensure `IFrames/Sprite` is included in Always Included Shaders).
4. Set **Fixed Timestep** to `1/60` (`0.0166667`) in `Project Settings > Time`.
5. For `Outline` and `Echo` looks, set your sprite asset's **Mesh Type** to **Full Rect** in the Texture Import Settings.
6. Hook into your damage handler:
   ```csharp
   if (iframes.Hit())
       health -= damage;
   ```

## Caveats
- Not tested in URP, Linear color space, or with an Animator directly keying `SpriteRenderer.color`.
- During hit stop (`Time.timeScale = 0`), ticks advance in `Update()` using `Time.unscaledDeltaTime`.
