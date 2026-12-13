# Prompt: grass you can walk through

Paste into your coding agent, inside your game project.

In my top-down game tall grass is painted into the floor, so characters walk over it and nothing
moves. Make it react: hide the legs behind the nearer tufts, bend the neighbours, and let them
spring back.

Use the `interactive-tall-grass` skill (`../SKILL.md`) for the sorting setup, bend and spring
values, the art it needs and the engine scripts under `../scripts/`.

First tell me how my scene sorts sprites today and what art is missing.

Done means: sorting is correct from every walking direction, grass at rest matches the original
pixels, and many characters can share one patch.
