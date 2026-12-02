# Add a Better Follow Camera to My 2D Game

My 2D camera sits on the player, so the screen jerks with every step. Give me a follow camera with these modes to pick from: locked, smooth, dead zone, room by room, look-ahead, points of interest, aim offset, and two targets.

Before you write code, look at my project: the engine, my current camera, how the player moves (fixed physics step or not), my view size in pixels, rooms or one open map, mouse aiming, and anything else worth framing. Fit this into my existing camera, and keep my view size, zoom, and screen shake. Ask me which modes I want, and where, before building all eight.

## Rules

- Compute a goal position (and view size for two targets) every tick, then ease with `step = (goal - camera) * (1 - exp(-rate * dt))`. Locked, room by room, and look-ahead set position directly.
- Use built-in engine features where available and short scripts for the rest.
- Distances/shares at `0` return the locked camera; `rate = 0` snaps immediately instead of freezing.
- Run the camera after the player moves in the same step.
- Scale all 128 x 128 px @ 60 Hz baseline numbers to my actual view size.
- Add automated verification tests if the engine supports them.
