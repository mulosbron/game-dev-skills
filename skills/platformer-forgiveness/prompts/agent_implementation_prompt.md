# Prompt: forgiving jumps

Paste into your coding agent, inside your game project.

My platformer drops jumps that players feel they made: pressing just after leaving a ledge,
pressing just before landing, or clipping a ceiling corner. Fix all three.

Use the `platformer-forgiveness` skill (`../SKILL.md`) for the timing windows, the order of the
checks inside one physics tick, and the engine scripts under `../scripts/`.

Before editing, tell me which engine you found, the physics tick rate, and where jump input is read.

Done means: each of the three cases has a test or a tick log showing it works, a jump still fires
only once per press, and nothing changes when the windows are set to zero.
