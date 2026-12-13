---
name: forgeax-engine
description: "Build 3D or 2D browser games with ForgeAX Engine, an agent-first TypeScript WebGPU engine: ECS, procedural modeling, materials, animation, physics, VFX, CLI-driven live inspection. Use when the project depends on @forgeax packages or the user picks ForgeAX."
---

# ForgeAX Engine

Vendored from https://github.com/ForgeAX/forgeax-engine (Apache-2.0): the 28 engine skills only, not the engine source. Root: `../../libraries/com.github.forgeax.forgeax-engine/`.

## Start a project

Needs Node.js and pnpm. Run inside `projects/`. This installs from the development channel, so pin the version you get.

```powershell
npm install -g @forgeax/engine@next
forgeax project new my-game --template game-3d
cd my-game
forgeax dev start
```

A generated project carries its own README and skills; prefer them, since they match the installed version.

## Route to one topic

Open `<root>/skills/forgeax-engine-<topic>/SKILL.md`, only the one needed:

- Start and drive: `cli`, `app`, `authoring`, `debug`, `performance`
- Content: `modeling`, `material`, `shader`, `assets`, `vfx`, `water`, `audio`, `ui`
- Gameplay: `ecs`, `state`, `physics`, `navigation`, `math`
- Targets and internals: `render-pipeline`, `rhi`, `rhi-debug`, `debug-draw`, `wechat`, `xr`, `cloud-authoring`, `evolve`, `3a`

Links from those files into engine source do not resolve locally; follow them upstream.
