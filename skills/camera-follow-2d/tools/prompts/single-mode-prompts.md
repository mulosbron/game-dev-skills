# Single-Mode Coding Agent Prompts

Paste any single block below into Claude Code, Cursor, Codex, or Gemini when you only need one camera behavior.

## 1. Smooth
Add frame-rate-independent smooth follow (`rate = 2.6 / s`, scaled to my view) to my existing 2D camera. Run it in the same physics/update step after the player moves, preserve screen shake, and verify a 100 px jump settles within 1 px in ~104-107 ticks at 60 Hz.

## 2. Dead Zone
Add a centered dead zone box (`44 x 36 px` per `128 x 128 px` view, i.e., margins `0.34375` H and `0.28125` V) to my 2D camera. Keep the camera still inside the box and hold the player on the box edge outside it. Margins at `0` must match a locked camera.

## 3. Room by Room
Make my 2D camera lock to the current room's centre (one viewport per room) and slide to the next room over `0.55 s` using `smoothstep(t)` when the player crosses a boundary. Snap on the first tick, and cut immediately if `slide_time == 0`.

## 4. Look-Ahead
Add direction-only look-ahead (`32 px` per `128 px` view, eased at `3.4 / s`) to my 2D camera. Ease the lead vector, not the camera position, so running faster keeps the same lead and stopping returns smoothly to the player.

## 5. Points of Interest (POI)
Add additive POI camera leaning (`pull = 0.6`, `near = 24 px`, `far = 60 px` per `128 px` view, eased at `3.5 / s`) for objects marked with a `camera_poi` group/component.

## 6. Aim Offset
Add cursor/stick aim offset (`share = 0.45`, eased at `8.0 / s`) to my 2D camera. Support disabling mouse input to feed a gamepad stick or lock-on target, and ask whether I want world-space or screen-space offset.

## 7. Two Targets
Add two-target framing to my 2D camera: ease to the midpoint at `4.5 / s`, compute view size `clamp(max(|dx|, |dy|) + 104, 128, 240)` scaled to my viewport, ease view size at `3.5 / s`, and ask me for the max drop-off distance and pixel-art zoom preference.
