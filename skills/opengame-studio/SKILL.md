---
name: opengame-studio
description: "Playable browser game production playbook from nexu-io/opengame: intent triage, game brief, core loop first, self-test hooks, game feel, genres, playable ads. Use for HTML5 2D, 3D or portrait games. Separate from the CUHK `opengame` skill."
---

# OpenGame Studio playbook

Entry point: `../../libraries/com.github.nexu-io.opengame/skills-v2/game/SKILL.md`, then only the needed file in its `references/`.

Vendored: the `game` skill only (Apache-2.0; parts ported under MIT, see its `PROVENANCE.md`). The workbench app, templates and asset library (about 390 MB) are not included; get them from https://github.com/nexu-io/opengame.

The playbook assumes that host's tools. Outside it:

- Map file, browser and verification steps to the tools you have.
- Its media generation and publishing steps need explicit authorization here.
- Template paths it mentions do not exist locally.
- Make original games. Do not copy another game's name, characters, art or music.

This package's Mode A/B/C gate in `AGENTS.md` still applies.
