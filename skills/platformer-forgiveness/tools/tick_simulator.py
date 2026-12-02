#!/usr/bin/env python3
"""Deterministic headless 2D physics simulator verifying all canonical jump-forgiveness tests.

Tests all 6 SpriteCook boundary expectations at 60 ticks/s plus 4 critical pitfall invariants:
1. Coyote tick 6 jumps; tick 7 does not.
2. Jump buffer 6 ticks before landing fires on landing; 7 ticks before does not.
3. Anti-double-jump: pressing jump 3 ticks after jumping does not fire a second jump.
4. Ledge corner correction: 3 px clip lifts onto ledge; 4 px and 5 px clips do not.
5. Ceiling corner correction: 3 px overlap slides past and keeps rising; 5 px bonks.
6. All settings at 0: disables all three tricks while normal grounded jump still works.
7. Spawn-in-air: character spawned in midair cannot coyote-jump.
8. Ceiling moving into block: moving horizontally toward the ceiling block bonks instead of sliding backward.
9. Grounded corner safety: walking on ground into a 3 px step does NOT auto-lift into stairs.
10. Reset helper: calling reset_jump_forgiveness() clears buffered press on pause/respawn.
"""

from __future__ import annotations

import pathlib
import sys
from typing import Callable, List, Tuple

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts" / "custom_engine"))

from jump_forgiveness_reference import (  # noqa: E402
    JumpForgivenessConfig,
    PlayerBody,
    Rect,
    RectWorld,
)


def test_coyote_boundary() -> None:
    def run_case(press_on_air_tick: int) -> bool:
        world = RectWorld([Rect(0, 200, 100, 32)])
        p = PlayerBody(x=70, y=168)  # feet at 200 (grounded)
        # Step right until off the ledge
        while p.is_on_ground(world):
            p.step(world, move_axis=1.0, jump_pressed=False)
        # First airborne tick will make air_ticks == 1
        for tick in range(1, press_on_air_tick + 1):
            p.step(world, move_axis=1.0, jump_pressed=(tick == press_on_air_tick))
        return p.jumped_this_tick

    assert run_case(6) is True, "Expected coyote jump to succeed on air_ticks == 6"
    assert run_case(7) is False, "Expected coyote jump to fail on air_ticks == 7"


def test_jump_buffer_boundary() -> None:
    def run_case(ticks_before_landing: int) -> bool:
        world = RectWorld([Rect(0, 300, 200, 32)])
        # First measure exact tick index of the landing tick
        probe = PlayerBody(x=80, y=150)
        landing_tick = 0
        for tick in range(1, 120):
            if probe.is_on_ground(world):
                landing_tick = tick
                break
            probe.step(world)
        assert landing_tick > ticks_before_landing, "Drop height too short for test"

        press_tick = landing_tick - ticks_before_landing
        p = PlayerBody(x=80, y=150)
        fired_on_landing = False
        for tick in range(1, landing_tick + 1):
            p.step(world, jump_pressed=(tick == press_tick))
            if tick == landing_tick:
                fired_on_landing = p.jumped_this_tick
        return fired_on_landing

    assert run_case(6) is True, "Expected buffered jump 6 ticks before landing to fire on landing"
    assert run_case(7) is False, "Expected buffered jump 7 ticks before landing NOT to fire"


def test_no_coyote_double_jump() -> None:
    world = RectWorld([Rect(0, 200, 200, 32)])
    p = PlayerBody(x=80, y=168)
    p.step(world, jump_pressed=True)
    assert p.jumped_this_tick is True

    for tick in range(1, 5):
        p.step(world, jump_pressed=(tick == 3))
        assert p.jumped_this_tick is False, "Coyote window allowed a double jump in midair"


def test_ledge_corner_correction() -> None:
    def run_case(clip_px: float) -> Tuple[bool, float]:
        # Ledge top at y = 200, x = 100..200
        world = RectWorld([Rect(100, 200, 100, 64)])
        # Player moving right in midair, feet are clip_px below ledge top (y + h = 200 + clip_px)
        p = PlayerBody(x=100 - 28 - 1.0, y=200 - 32 + clip_px, vy=0.0)
        p.step(world, move_axis=1.0)
        lifted = p.last_corner_correction[1] < 0.0
        return lifted, p.box.bottom

    lifted_3, bottom_3 = run_case(3.0)
    assert lifted_3 is True and bottom_3 <= 200.0, f"3 px ledge clip should lift (got lifted={lifted_3}, bottom={bottom_3})"

    lifted_4, _ = run_case(4.0)
    assert lifted_4 is False, "Exact 4 px ledge clip should NOT be corrected (strictly less than corner_px)"

    lifted_5, _ = run_case(5.0)
    assert lifted_5 is False, "5 px ledge clip should NOT lift"


def test_ceiling_corner_correction() -> None:
    def run_case(overlap_px: float) -> Tuple[bool, float]:
        # Ceiling block bottom at y = 100, left edge at x = 100 (x = 100..200)
        world = RectWorld([Rect(100, 68, 100, 32)])
        # Player rising straight up (vx = 0), right edge overlaps ceiling left edge by overlap_px
        p = PlayerBody(x=100 - 28 + overlap_px, y=102.0, vy=-480.0)
        p.step(world, move_axis=0.0)
        shifted = p.last_corner_correction[0] != 0.0
        return shifted, p.vy

    shifted_3, vy_3 = run_case(3.0)
    assert shifted_3 is True and vy_3 < 0.0, f"3 px ceiling clip should slide and keep rising (vy={vy_3})"

    shifted_5, vy_5 = run_case(5.0)
    assert shifted_5 is False and vy_5 == 0.0, f"5 px ceiling clip should bonk (vy={vy_5})"


def test_zero_settings_disables_all() -> None:
    cfg = JumpForgivenessConfig(coyote_time=0.0, jump_buffer=0.0, corner_px=0)
    world = RectWorld([Rect(0, 200, 100, 32)])

    # Normal grounded jump still works
    p = PlayerBody(x=40, y=168, config=cfg)
    p.step(world, jump_pressed=True)
    assert p.jumped_this_tick is True, "Normal grounded jump must still work with all settings at 0"

    # 1 tick after leaving ledge must NOT jump
    p2 = PlayerBody(x=70, y=168, config=cfg)
    while p2.is_on_ground(world):
        p2.step(world, move_axis=1.0)
    p2.step(world, move_axis=1.0, jump_pressed=True)
    assert p2.jumped_this_tick is False, "Coyote time must be off when coyote_time == 0"

    # Ledge clip 3 px must NOT lift
    w_ledge = RectWorld([Rect(100, 200, 100, 64)])
    p3 = PlayerBody(x=100 - 28 - 1.0, y=200 - 32 + 3.0, config=cfg)
    p3.step(w_ledge, move_axis=1.0)
    assert p3.last_corner_correction == (0.0, 0.0), "Corner correction must be off when corner_px == 0"


def test_spawn_in_air_cannot_jump() -> None:
    world = RectWorld([Rect(0, 400, 200, 32)])
    p = PlayerBody(x=80, y=100)  # spawned in midair
    p.step(world, jump_pressed=True)
    assert p.jumped_this_tick is False, "Character spawned in midair must not be able to coyote-jump"


def test_ceiling_moving_into_block_bonks() -> None:
    # Ceiling block at x = 100..200, y = 68..100. Player right edge overlaps by 3 px.
    # Moving RIGHT (+1) into the block should bonk instead of sliding left.
    world = RectWorld([Rect(100, 68, 100, 32)])
    p = PlayerBody(x=100 - 28 + 3.0, y=102.0, vy=-480.0)
    p.step(world, move_axis=1.0)
    assert p.last_corner_correction == (0.0, 0.0), "Moving INTO ceiling block should not slide backward"
    assert p.vy == 0.0, "Moving INTO ceiling block should bonk"


def test_grounded_corner_correction_disabled() -> None:
    # Floor at y = 200, small 3 px bump at x = 100..150 (y = 197..200)
    world = RectWorld([Rect(0, 200, 200, 32), Rect(100, 197, 50, 3)])
    p = PlayerBody(x=100 - 28 - 1.0, y=168.0)  # grounded on main floor
    p.step(world, move_axis=1.0)
    assert p.last_corner_correction == (0.0, 0.0), "Corner correction must NOT run while grounded"


def test_reset_clears_buffered_press() -> None:
    world = RectWorld([Rect(0, 300, 200, 32)])
    p = PlayerBody(x=80, y=260)  # falling just above ground
    p.step(world, jump_pressed=True)  # buffers a jump
    p.reset_jump_forgiveness()  # simulate respawn / pause close
    for _ in range(10):
        p.step(world, jump_pressed=False)
        assert p.jumped_this_tick is False, "Buffered press leaked after reset_jump_forgiveness()"


def main() -> int:
    tests: List[Tuple[str, Callable[[], None]]] = [
        ("1. Coyote boundary (tick 6 pass / tick 7 fail)", test_coyote_boundary),
        ("2. Jump buffer boundary (6 ticks pass / 7 ticks fail)", test_jump_buffer_boundary),
        ("3. Anti-double-jump (3 ticks after jump)", test_no_coyote_double_jump),
        ("4. Ledge corner correction (3 px pass / 4 & 5 px fail)", test_ledge_corner_correction),
        ("5. Ceiling corner correction (3 px pass / 5 px bonk)", test_ceiling_corner_correction),
        ("6. Zero settings fallback", test_zero_settings_disables_all),
        ("7. Spawn-in-air cannot coyote-jump", test_spawn_in_air_cannot_jump),
        ("8. Moving into ceiling block bonks", test_ceiling_moving_into_block_bonks),
        ("9. Grounded bump does not turn into stairs", test_grounded_corner_correction_disabled),
        ("10. Reset clears buffered press on pause/respawn", test_reset_clears_buffered_press),
    ]

    passed = 0
    failed = 0
    for name, fn in tests:
        try:
            fn()
            print(f"[PASS] {name}")
            passed += 1
        except AssertionError as exc:
            print(f"[FAIL] {name}: {exc}")
            failed += 1

    print(f"\nSummary: {passed}/{len(tests)} tests passed.")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
