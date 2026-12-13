# Sprite Scene Extractor Skillset

A complete **Skills + Tools + Scripts** bundle that takes a single AI-generated pixel-art game scene and extracts every prop (bush, lantern, sign, chest, etc.) as a transparent RGBA sprite **at its exact native size and exact scene coordinates**, cleans them up, and slices animation sheets.

Source methodology: [SpriteCook — How to get separate sprites out of one AI-generated scene](https://www.spritecook.ai/blog/separate-sprites-from-ai-generated-scene)

## Package Layout

```text
sprite-scene-extractor-skillset/
├── README.md
├── requirements.txt
├── skills/
│   ├── sprite-scene-extractor/        # End-to-end 6-step main Agent Skill (SKILL.md + references + template)
│   │   ├── SKILL.md
│   │   ├── references/
│   │   │   ├── prompt-patterns.md     # Step 1, 2 and 6 prompt templates + credit budget
│   │   │   └── cleanup-heuristics.md  # Arm/bar trimming, grass edge, shadow/glow and foliage preservation rules
│   │   └── assets/
│   │       └── boxes.template.json    # Example bounding boxes and per-prop cleanup configuration
│   ├── sprite-prompt-architect/       # Scene, clean-plate and 2x2 animation sheet prompt specialist
│   │   └── SKILL.md
│   └── sprite-cleanup-inspector/      # Sprite cleanup, scale check and visual QA specialist
│       └── SKILL.md
├── tools/
│   ├── spritecook_cli.py              # Unified CLI: diff, extract, clean, compose, slice-sheet
│   └── prompt_builder.py              # Parametric prompt generator for steps 1, 2 and 6
├── scripts/
│   ├── diff_analyzer.py               # Step 3: pixel-difference heatmap and candidate box detection
│   ├── prop_extractor.py              # Step 4: cut_prop algorithm + scene_manifest.json
│   ├── sprite_cleaner.py              # Step 5: edge trimming, color fringe/shadow/glow cleanup + QA sheet
│   ├── sheet_processor.py             # Step 6: MxN sheet slicer, horizontal flip, scale check, strip + GIF
│   └── scene_compositor.py            # Verification: paste cut sprites back onto the clean plate
└── tests/
    └── test_pipeline.py               # End-to-end verification tests on a synthetic 480x270 scene + 2x2 sheet
```

## Installation

```bash
pip install -r requirements.txt
```

## Quick Start (CLI)

```bash
# 1. Generate prompts (step 1: scene, step 2: prop removal, step 6: animated sprite sheet)
python3 tools/prompt_builder.py scene
python3 tools/prompt_builder.py remove
python3 tools/prompt_builder.py sheet

# 2. Step 3: produce the pixel difference between scene and clean plate, plus candidate boxes
python3 tools/spritecook_cli.py diff --scene scene.png --plate plate.png --out-dir out/diff

# 3. Step 4: cut every prop at its exact (x, y) coordinates using out/diff/boxes.json
python3 tools/spritecook_cli.py extract --scene scene.png --plate plate.png --boxes out/diff/boxes.json --out-dir out/sprites

# 4. Step 5: clean leftover arms/bars, grass edges and glow/shadow residue and produce inspection_sheet.png
python3 tools/spritecook_cli.py clean --manifest out/sprites/scene_manifest.json --plate plate.png --rules out/diff/boxes.json --out-dir out/cleaned

# 5. Verification: place the cleaned sprites back onto the clean plate and verify alignment
python3 tools/spritecook_cli.py compose --plate plate.png --manifest out/cleaned/scene_manifest.json --out out/verified.png --scene scene.png

# 6. Step 6: slice the 2x2 animated sprite sheet, unify facing directions and check scale
python3 tools/spritecook_cli.py slice-sheet --sheet chickens_2x2.png --rows 2 --cols 2 --target-height 20 --flip-cells 0,1,2 --out-dir out/chickens
```

## Running the Tests

```bash
python3 tests/test_pipeline.py
```
