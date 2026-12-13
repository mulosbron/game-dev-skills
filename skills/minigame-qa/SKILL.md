---
name: minigame-qa
description: Playtest and review an existing minigame against its intended loop, presentation, milestone behavior, audio, and release checks. Use when asked to verify a small game's build or to check completion of minigame-workflow.
---

# Minigame QA

Review the build on the target platform. Read `GAME_PIPELINE.md`, the project's equivalent checklist, or the current user brief for expected behavior. A build can be tested without a production checklist. Record which expectations came from the project and where a requirement is missing.

Use [playtest](../playtest/SKILL.md) for engine-specific testing. Start from a fresh session and capture the build revision, platform, start command, inputs, and observed result. Run a normal round, an early failure or interruption where applicable, and a restart or replay. When an environment or build is missing, report the affected checks as **blocked** and give the remaining reproduction steps.

| Check | Evidence to collect |
| --- | --- |
| Player promise and loop | From first launch, reach the first meaningful action, a result, and a retry. Record where the goal or next input first became clear. Verify the promised mechanic appears in normal play. |
| Visual direction | Capture the playfield and HUD at the target viewport and check controls, score, objective, and result legibility. Test input hints and resizing only where the platform supports them. |
| Milestones | Hit one milestone twice across separate rounds. Verify that each event fires once, progression advances correctly, and control and feedback return to their expected state. |
| Audio | Test a cue, mute or volume control if present, replay, and an unavailable clip when a fallback is expected. Check asset attribution and verify that production provider credentials are absent from shipping code and assets. |
| Visual assets | Look for missing assets, broken imports, wrong pivots, and edges that obscure gameplay. Compare the actual build with its documented visual intent. |
| Animation | Use the review below on a representative action. Attach a timestamp, frame range, or recording when timing is the issue. |
| Final revision | Re-run the acceptance check for the chosen revision and its adjacent gameplay path. Record both outcomes and leave untested claims open. |

## Animation review

Check the twelve principles where they help communicate the action. Mark a principle out of scope when the motion has no use for it, such as squash on a rigid HUD element.

- **Pose and shape** – staging, solid drawing or volume, appeal, and squash and stretch.
- **Motion and rhythm** – anticipation, timing, easing in and out, and arcs.
- **Continuity and emphasis** – follow-through and overlap, secondary action, exaggeration, and the choice of pose-to-pose or straight-ahead animation.

At playable speed, review whether a player can read the action before the outcome and can act again when expected. For 3D timing, see [Pro 3D Animator](../pro-3d-animator/SKILL.md).

## Report

Mark each applicable check **pass**, **fail**, or **blocked**. Include expected and observed behavior, a reproduction path, evidence, and a proposed fix for each failure. Prioritize broken progression and lost input ahead of presentation polish. Update the production checklist if present. Report a release blocker when a mandatory check fails or cannot be verified.
