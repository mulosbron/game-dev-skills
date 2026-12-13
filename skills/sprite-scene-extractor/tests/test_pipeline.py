"""End-to-end verification tests for the SpriteCook skillset pipeline."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

ROOT_DIR = Path(__file__).resolve().parent.parent
CLI = ROOT_DIR / "tools" / "spritecook_cli.py"
PROMPT_TOOL = ROOT_DIR / "tools" / "prompt_builder.py"


def _make_synthetic_scene_and_plate(tmp: Path) -> tuple[Path, Path]:
    """Synthesize a 480x270 pixel-art scene and clean plate matching article scenarios."""
    w, h = 480, 270
    plate = np.zeros((h, w, 3), dtype=np.uint8)
    # Sky/cottage wall band
    plate[:110, :] = (180, 165, 145)
    # Dirt street band
    plate[110:190, :] = (155, 128, 96)
    # Grass band
    plate[190:, :] = (74, 122, 62)

    scene = plate.copy()
    # Add 1px roof edge jitter (mimicking AI edit redraw noise)
    scene[109:110, 10:470] = (140, 125, 110)

    # Prop 1: Lantern at (100, 120) size 16x22 with 2px arm on top and warm glow halo around it
    scene[118:120, 102:114] = (110, 75, 45)  # top wooden arm artifact
    # Warm glow on dirt street (brighter version of dirt)
    scene[120:142, 96:120] = np.clip(plate[120:142, 96:120] * 1.35, 0, 255).astype(np.uint8)
    scene[120:140, 100:116] = (40, 40, 48)  # dark iron lantern body
    scene[124:136, 104:112] = (245, 200, 70)  # lantern flame

    # Prop 2: Treasure chest at (260, 195) size 24x18 on green grass
    scene[195:213, 260:284] = (145, 90, 42)
    scene[202:205, 260:284] = (210, 180, 60)

    # Prop 3: Dark leafy bush at (350, 196) size 24x20 on green grass (foliage safety test)
    scene[196:216, 350:374] = (34, 72, 30)
    scene[200:210, 356:368] = (48, 96, 40)

    scene_path = tmp / "scene.png"
    plate_path = tmp / "plate.png"
    Image.fromarray(scene, mode="RGB").save(scene_path)
    Image.fromarray(plate, mode="RGB").save(plate_path)
    return scene_path, plate_path


def _make_synthetic_sheet(tmp: Path) -> Path:
    """Create a 2x2 hen sprite sheet with 20px-tall sprites on a flat cream background."""
    sheet = np.full((128, 128, 3), (240, 236, 224), dtype=np.uint8)
    for r in range(2):
        for c in range(2):
            y0 = r * 64 + 22
            x0 = c * 64 + 22
            sheet[y0 : y0 + 20, x0 : x0 + 20] = (250, 250, 250)  # white body
            # Red comb on left side for cell 3, right side for cells 0,1,2 (to test flipping)
            if (r * 2 + c) == 3:
                sheet[y0 : y0 + 4, x0 : x0 + 4] = (220, 40, 40)
            else:
                sheet[y0 : y0 + 4, x0 + 16 : x0 + 20] = (220, 40, 40)
    sheet_path = tmp / "chickens_2x2.png"
    Image.fromarray(sheet, mode="RGB").save(sheet_path)
    return sheet_path


def _run_cli(*args: str) -> dict:
    proc = subprocess.run(
        [sys.executable, str(CLI), *args],
        capture_output=True,
        text=True,
        check=True,
    )
    return json.loads(proc.stdout)


def run_all_tests() -> None:
    with tempfile.TemporaryDirectory() as tmp_str:
        tmp = Path(tmp_str)
        scene_path, plate_path = _make_synthetic_scene_and_plate(tmp)

        # 1. Step 3: diff & candidate box discovery
        diff_res = _run_cli(
            "diff",
            "--scene",
            str(scene_path),
            "--plate",
            str(plate_path),
            "--out-dir",
            str(tmp / "diff"),
        )
        assert diff_res["candidate_count"] == 3, f"Expected 3 props, got {diff_res}"
        assert Path(diff_res["heatmap"]).exists()
        assert Path(diff_res["overlay"]).exists()

        # Customize boxes.json with cleanup rules (foliage safe on bush!)
        boxes_path = Path(diff_res["boxes_json"])
        cfg = json.loads(boxes_path.read_text(encoding="utf-8"))
        cfg["props"][0]["name"] = "lantern"
        cfg["props"][0]["cleanup"].update({"trim_top": 2, "remove_glow": True, "border_depth": 4})
        cfg["props"][1]["name"] = "chest"
        cfg["props"][1]["cleanup"].update({"drop_colors": [[74, 122, 62]], "border_only": True})
        cfg["props"][2]["name"] = "bush"
        cfg["props"][2]["cleanup"].update({"remove_shadow": False, "remove_glow": False})
        boxes_path.write_text(json.dumps(cfg, indent=2), encoding="utf-8")

        # 2. Step 4: extract
        ext_res = _run_cli(
            "extract",
            "--scene",
            str(scene_path),
            "--plate",
            str(plate_path),
            "--boxes",
            str(boxes_path),
            "--out-dir",
            str(tmp / "extracted"),
        )
        assert len(ext_res["sprites"]) == 3
        bush_raw = next(s for s in ext_res["sprites"] if s["name"] == "bush")
        assert bush_raw["opaque_pixels"] > 350

        # 3. Step 5: clean + inspection sheet
        clean_res = _run_cli(
            "clean",
            "--manifest",
            str(tmp / "extracted" / "scene_manifest.json"),
            "--plate",
            str(plate_path),
            "--rules",
            str(boxes_path),
            "--out-dir",
            str(tmp / "cleaned"),
        )
        assert Path(clean_res["inspection_sheet"]).exists()
        lantern_clean = next(s for s in clean_res["sprites"] if s["name"] == "lantern")
        bush_clean = next(s for s in clean_res["sprites"] if s["name"] == "bush")
        assert lantern_clean["cleanup_stats"]["dropped_glow_px"] > 0
        assert bush_clean["opaque_pixels"] == bush_raw["opaque_pixels"], "Bush foliage must not lose pixels"

        # 4. Verification: compose back onto clean plate
        comp_res = _run_cli(
            "compose",
            "--plate",
            str(plate_path),
            "--manifest",
            str(tmp / "cleaned" / "scene_manifest.json"),
            "--out",
            str(tmp / "composite.png"),
            "--scene",
            str(scene_path),
        )
        assert comp_res["sprites_placed"] == 3
        assert Path(comp_res["composite_path"]).exists()

        # 5. Step 6: slice animated sprite sheet + flip cells + scale check
        sheet_path = _make_synthetic_sheet(tmp)
        slice_res = _run_cli(
            "slice-sheet",
            "--sheet",
            str(sheet_path),
            "--out-dir",
            str(tmp / "chickens"),
            "--rows",
            "2",
            "--cols",
            "2",
            "--target-height",
            "20",
            "--flip-cells",
            "0,1,2",
        )
        assert len(slice_res["frames"]) == 4
        assert slice_res["scale_warning"] is None
        assert Path(slice_res["strip"]).exists()
        assert Path(slice_res["preview_gif"]).exists()
        # Verify frame 0 was flipped so red comb is now on the left (x=0..3)
        f0 = np.asarray(Image.open(tmp / "chickens" / "frame_00.png"))
        assert int(f0[0, 0, 0]) == 220 and int(f0[0, 19, 0]) == 250

        # 6. Prompt builder smoke test
        for stage in ("scene", "remove", "sheet"):
            p = subprocess.run(
                [sys.executable, str(PROMPT_TOOL), stage],
                capture_output=True,
                text=True,
                check=True,
            )
            assert len(p.stdout.strip()) > 80

    print("ALL PIPELINE TESTS PASSED.")


def test_sprite_scene_extractor_pipeline() -> None:
    run_all_tests()


if __name__ == "__main__":
    run_all_tests()
