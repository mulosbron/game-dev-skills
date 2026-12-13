#!/usr/bin/env python3
"""Automated verification test suite for all 9 Celeste jump feel tricks.

Runs every numerical and edge-case assertion from the SpriteCook guide at 8px / 60tps scale.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "generic"))

from platformer_jump_engine import JumpFeelConfig, PlatformerJumpEngine, Rect, TickInput  # noqa: E402


def run_jump(cfg: JumpFeelConfig, hold_ticks: int) -> dict[str, float | int]:
    floor = [Rect(-100.0, 0.0, 400.0, 16.0)]
    start_y = -cfg.body_h
    eng = PlatformerJumpEngine(cfg, floor, x=0.0, y=start_y)
    eng.step(TickInput())

    peak = 0.0
    rise_ticks = 0
    fall_ticks = 0
    apex_ticks = 0
    airborne = False
    for t in range(1, 120):
        tel = eng.step(TickInput(jump_pressed=(t == 1), jump_held=(1 <= t <= hold_ticks)))
        peak = max(peak, start_y - tel.y)
        if tel.vy < 0.0:
            rise_ticks += 1
        if tel.apex_active:
            apex_ticks += 1
        if not tel.on_ground:
            airborne = True
            if tel.vy > 0.0:
                fall_ticks += 1
        elif airborne:
            fall_ticks += 1
            break
    return {"peak": peak, "rise": rise_ticks, "fall": fall_ticks, "apex": apex_ticks}


def test_plain_jump_and_no_double_jump() -> None:
    cfg = JumpFeelConfig.all_off()
    tap = run_jump(cfg, 1)
    hold = run_jump(cfg, 40)
    assert round(tap["peak"]) == 7, f"Expected ~7px tap, got {tap['peak']}"
    assert round(hold["peak"]) == 7, f"Expected ~7px hold when off, got {hold['peak']}"

    # Verify second press in air never jumps
    floor = [Rect(-100.0, 0.0, 400.0, 16.0)]
    eng = PlatformerJumpEngine(cfg, floor, x=0.0, y=-cfg.body_h)
    eng.step(TickInput())
    t1 = eng.step(TickInput(jump_pressed=True, jump_held=True))
    t2 = eng.step(TickInput(jump_pressed=True, jump_held=True))
    assert t1.jumped and not t2.jumped, "Plain jump must not allow double jump in air"


def test_variable_jump_and_fast_fall_and_apex() -> None:
    no_apex_ff1 = run_jump(JumpFeelConfig(fall_factor=1.0, apex_speed=0.0), 40)
    no_apex_ff2 = run_jump(JumpFeelConfig(fall_factor=2.0, apex_speed=0.0), 40)
    all_on = run_jump(JumpFeelConfig(), 40)

    assert round(no_apex_ff2["peak"]) == 26, f"Expected 26px without apex hang, got {no_apex_ff2['peak']}"
    assert round(all_on["peak"]) == 27, f"Expected 27px with apex hang, got {all_on['peak']}"
    assert no_apex_ff2["fall"] == 11, f"Expected 11 fall ticks at fall_factor=2, got {no_apex_ff2['fall']}"
    assert no_apex_ff1["fall"] == 15, f"Expected 15 fall ticks at fall_factor=1, got {no_apex_ff1['fall']}"
    assert all_on["apex"] >= 7, f"Expected ~8 apex ticks, got {all_on['apex']}"


def test_coyote_time() -> None:
    # Ledge ends at x = 8; body width = 8 -> walking right leaves ledge quickly
    def try_coyote(delay_ticks: int) -> bool:
        cfg = JumpFeelConfig()
        solids = [Rect(-40.0, 0.0, 48.0, 16.0)]  # right edge at x = 8.0
        eng = PlatformerJumpEngine(cfg, solids, x=7.9, y=-cfg.body_h)
        eng.step(TickInput())  # on ground
        # Step right off ledge so next ticks are airborne
        eng.x = 12.0  # clear of ledge side so wall jump doesn't interfere
        for tick in range(1, delay_ticks + 1):
            tel = eng.step(TickInput(jump_pressed=(tick == delay_ticks), jump_held=(tick == delay_ticks)))
            if tel.jumped:
                return True
        return False

    assert try_coyote(6), "Coyote jump at 6 ticks after leaving ground must succeed"
    assert not try_coyote(7), "Coyote jump at 7 ticks after leaving ground must fail"


def test_jump_buffer() -> None:
    def try_buffer(ticks_before_landing: int) -> bool:
        cfg = JumpFeelConfig()
        solids = [Rect(-100.0, 0.0, 400.0, 16.0)]
        # Drop from exact height so we know landing tick deterministically
        eng = PlatformerJumpEngine(cfg, solids, x=0.0, y=-40.0)
        # First find which tick lands
        probe = PlatformerJumpEngine(cfg, solids, x=0.0, y=-40.0)
        land_tick = None
        for t in range(1, 60):
            tel = probe.step(TickInput())
            if tel.on_ground:
                land_tick = t + 1  # first tick that starts on the ground
                break
        assert land_tick is not None

        press_tick = land_tick - ticks_before_landing
        for t in range(1, land_tick + 2):
            tel = eng.step(TickInput(jump_pressed=(t == press_tick), jump_held=(t == press_tick)))
            if t == land_tick:
                return tel.jumped
        return False

    assert try_buffer(6), "Jump buffer 6 ticks before landing must fire on landing"
    assert not try_buffer(7), "Jump buffer 7 ticks before landing must not fire"


def test_corner_correction() -> None:
    def test_overlap(overlap_px: float) -> bool:
        cfg = JumpFeelConfig()
        # Ceiling block from x = -40 to x = 0, bottom at y = -12
        # Player (w=8, h=11) at y = -11 -> top at y = -11 (1px below ceiling)
        # Left edge at -overlap_px means player overlaps ceiling on the left by overlap_px
        solids = [Rect(-40.0, -28.0, 40.0, 16.0)]
        eng = PlatformerJumpEngine(cfg, solids, x=-overlap_px, y=-11.0)
        eng.vy = -cfg.jump_speed
        eng.hold_ticks = 10
        tel = eng.step(TickInput(jump_held=True))
        return not tel.hit_ceiling and tel.corner_shifted > 0.0

    assert test_overlap(3.5), "3.5 px ceiling overlap must slide past"
    assert not test_overlap(4.5), "4.5 px ceiling overlap must bonk"


def test_ledge_correction() -> None:
    def test_below(below_px: float) -> bool:
        cfg = JumpFeelConfig()
        # Ledge top at y = 0, left edge at x = 8.5
        # Player (w=8, h=11) moving right; feet at y + 11 = below_px -> y = below_px - 11
        solids = [Rect(8.5, 0.0, 40.0, 16.0)]
        eng = PlatformerJumpEngine(cfg, solids, x=0.0, y=below_px - cfg.body_h)
        tel = eng.step(TickInput(move_x=1.0))
        return tel.ledge_lifted > 0.0

    assert test_below(3.5), "Feet 3.5 px below ledge top must lift onto ledge"
    assert not test_below(4.5), "Feet 4.5 px below ledge top must not lift"


def test_wall_jump_reach_and_kick() -> None:
    def try_wall(dist_px: float) -> tuple[bool, int]:
        cfg = JumpFeelConfig()
        # Wall on right at x = 8 + dist_px
        solids = [Rect(8.0 + dist_px, -50.0, 8.0, 100.0)]
        eng = PlatformerJumpEngine(cfg, solids, x=0.0, y=-20.0)
        tel = eng.step(TickInput(move_x=1.0, jump_pressed=True, jump_held=True))
        if not tel.wall_jumped:
            return False, 0
        kick_hold = 1 if abs(tel.vx + cfg.wall_kick) < 1e-4 else 0
        for _ in range(15):
            t_next = eng.step(TickInput(move_x=1.0, jump_held=False))
            if abs(t_next.vx + cfg.wall_kick) < 1e-4:
                kick_hold += 1
        return True, kick_hold

    jumped_near, kick_ticks = try_wall(2.5)
    jumped_far, _ = try_wall(3.5)
    assert jumped_near, "Wall 2.5 px away must allow wall jump"
    assert kick_ticks == 10, f"Wall kick must hold -130 px/s for 10 ticks, got {kick_ticks}"
    assert not jumped_far, "Wall 3.5 px away must not allow wall jump"


def test_squash_stretch_and_dust() -> None:
    cfg = JumpFeelConfig()
    solids = [Rect(-100.0, 0.0, 400.0, 16.0)]
    eng = PlatformerJumpEngine(cfg, solids, x=0.0, y=-cfg.body_h)
    eng.step(TickInput())

    # Jump tick scale
    t_jump = eng.step(TickInput(jump_pressed=True, jump_held=False))
    assert t_jump.sprite_scale == (0.6, 1.4), f"Expected (0.6, 1.4) on jump, got {t_jump.sprite_scale}"
    assert t_jump.dust_bursts == 1, "Jump tick must emit dust"

    # Landing at exact 160 px/s
    eng2 = PlatformerJumpEngine(cfg, solids, x=0.0, y=-cfg.body_h - 1.0)
    eng2.vy = 160.0
    cfg_no_grav = JumpFeelConfig(gravity=0.0)
    eng2.cfg = cfg_no_grav
    t_land = eng2.step(TickInput())
    assert t_land.sprite_scale == (1.4, 0.6), f"Expected (1.4, 0.6) landing at 160 px/s, got {t_land.sprite_scale}"
    assert t_land.dust_bursts == 1, "Landing at 160 px/s must emit dust"

    # Ease back to (1, 1) 14 ticks later
    ticks_to_normal = 0
    for i in range(1, 30):
        t_ease = eng2.step(TickInput())
        if t_ease.sprite_scale == (1.0, 1.0):
            ticks_to_normal = i
            break
    assert ticks_to_normal == 14, f"Expected 14 ticks to ease back to (1, 1), got {ticks_to_normal}"


def main() -> None:
    tests = [
        ("Plain jump & no double jump", test_plain_jump_and_no_double_jump),
        ("Variable jump, fast fall & apex hang", test_variable_jump_and_fast_fall_and_apex),
        ("Coyote time (6 vs 7 ticks)", test_coyote_time),
        ("Jump buffer (6 vs 7 ticks)", test_jump_buffer),
        ("Corner correction (3.5 vs 4.5 px)", test_corner_correction),
        ("Ledge correction (3.5 vs 4.5 px)", test_ledge_correction),
        ("Wall jump reach & 10-tick kick", test_wall_jump_reach_and_kick),
        ("Squash, stretch (14-tick ease) & dust", test_squash_stretch_and_dust),
    ]
    for name, fn in tests:
        fn()
        print(f"[PASS] {name}")
    print(f"\nAll {len(tests)} verification suites passed.")


if __name__ == "__main__":
    main()
