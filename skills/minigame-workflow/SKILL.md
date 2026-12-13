---
name: minigame-workflow
description: Design and build a small original game from a playable core loop through style, milestone feedback, assets, animation, and handoff to QA. Use for short arcade games, single-scene prototypes, and compact browser or engine games.
---

# Minigame Workflow

Use the project's existing engine and conventions. For a new game, agree on the platform, intended player, one-session goal, and scope with the user where these affect the build. For a task on an existing game, inspect the relevant build and resume at the affected stage. Keep out-of-scope work in the backlog.

For a full build, keep `GAME_PIPELINE.md` at the game root. Reuse an existing equivalent checklist if the project has one. Record the target build and platform, the scope, and one row per stage with its state, evidence, and next action. Use **open**, **verified**, **blocked**, or **out of scope**. A shipped artifact, recording, or reproducible run can support verification. Plans and assumptions stay open until checked.

## Build order

| Stage | Deliverable and acceptance check |
| --- | --- |
| 1. Player promise | Write one sentence that says what the player does, why they want to do it again, and what makes the result distinct. Compare two small variations of the main mechanic. Use [fantasy-first-design](../fantasy-first-design/SKILL.md) or the [Sakurai-inspired design review](../sakurai-design-review/SKILL.md) when the idea needs a stronger focus. |
| 2. Playable loop | Build a playable scene before adding menus or polish. Verify that a player can discover the goal, attempt it, see a result, and retry. Aim for a first test within a minute and adjust for the genre. Record the inputs and outcome. |
| 3. Visual direction | Choose a palette, typography, scale, and HUD treatment suited to the mechanic. Check the playfield and HUD together at the target viewport. Use genre references for general conventions and create original game content. |
| 4. Player milestones | Map ordinary actions, milestones, and the final result to distinct feedback cues. Test that a milestone fires once and that its presentation preserves control or restores it reliably. Use [game-feel](../game-feel/SKILL.md) and [hit-feedback](../hit-feedback/SKILL.md) for timing. |
| 5. Audio | Assign cues to actions, errors, and results. Start with engine or browser synthesis when it fits. For requested ElevenLabs effects or Suno music, check provider access and authorization before generating. Use exported audio files during play, document their sources, and test mute, replay, and missing-file fallback. |
| 6. Assets and motion | Prototype readable shapes, particles, and transitions with [codeart2d](../codeart2d/SKILL.md) or [vfx-forge](../vfx-forge/SKILL.md). Add original or licensed art only where it improves the game. Check dimensions, alpha, pivots, and import paths in the actual build. |
| 7. Animation review | Record one interaction at normal speed and inspect its important poses. Use the [animation review in Minigame QA](../minigame-qa/SKILL.md#animation-review) to select principles that improve that interaction. |
| 8. Final iteration | Ask what an experienced practitioner would add, what primary evidence they would start with, what concrete technique they would use, and how an outside observer could verify the result. Turn the highest-value finding into one bounded revision with a reproducible acceptance check. |

Before handoff, run [Minigame QA](../minigame-qa/SKILL.md) on the current build. Send the user the playable entry point, controls, verification results, and unresolved issues.

The [upstream minigame-skills repository](https://github.com/threeaus/minigame-skills) documents the external workflow and its companion QA skill.
