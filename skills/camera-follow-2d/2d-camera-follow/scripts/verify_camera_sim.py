#!/usr/bin/env python3
"""Automated verification suite for all 8 SpriteCook 2D camera follow benchmarks."""

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "assets" / "custom"))
from camera_follow_2d import CameraMode, FollowCamera2D

DT = 1.0 / 60.0


def assert_close(actual: float, expected: float, tol: float, label: str) -> None:
    if abs(actual - expected) > tol:
        raise AssertionError(f"{label}: expected {expected} (+-{tol}), got {actual:.4f}")


def test_locked() -> None:
    cam = FollowCamera2D(mode=CameraMode.LOCKED)
    cam.reset((0.0, 0.0))
    pos = cam.tick(DT, (100.0, 0.0))
    assert_close(pos[0], 100.0, 1e-6, "Locked jump")


def test_smooth() -> None:
    cam = FollowCamera2D(mode=CameraMode.SMOOTH, smooth_rate=2.6)
    cam.reset((0.0, 0.0))
    ticks_to_1px = None
    for i in range(1, 200):
        pos = cam.tick(DT, (100.0, 0.0))
        if abs(100.0 - pos[0]) <= 1.0 and ticks_to_1px is None:
            ticks_to_1px = i
    assert ticks_to_1px is not None and 104 <= ticks_to_1px <= 108, f"Smooth ticks={ticks_to_1px}"

    # Rate 0 must snap, not freeze
    cam_snap = FollowCamera2D(mode=CameraMode.SMOOTH, smooth_rate=0.0)
    cam_snap.reset((0.0, 0.0))
    pos = cam_snap.tick(DT, (100.0, 0.0))
    assert_close(pos[0], 100.0, 1e-6, "Smooth rate=0 snap")


def test_dead_zone() -> None:
    cam = FollowCamera2D(mode=CameraMode.DEAD_ZONE, dead_zone_x=22.0, dead_zone_y=18.0)
    cam.reset((0.0, 0.0))
    pos = cam.tick(DT, (20.0, 0.0))
    assert_close(pos[0], 0.0, 1e-6, "Dead zone inside")
    pos = cam.tick(DT, (40.0, 0.0))
    assert_close(pos[0], 18.0, 1e-6, "Dead zone right push")
    pos = cam.tick(DT, (40.0, 40.0))
    assert_close(pos[1], 22.0, 1e-6, "Dead zone down push")

    cam0 = FollowCamera2D(mode=CameraMode.DEAD_ZONE, dead_zone_x=0.0, dead_zone_y=0.0)
    cam0.reset((0.0, 0.0))
    assert_close(cam0.tick(DT, (50.0, -30.0))[0], 50.0, 1e-6, "Dead zone 0 -> locked")


def test_room_by_room() -> None:
    cam = FollowCamera2D(mode=CameraMode.ROOM_BY_ROOM, room_width=128.0, room_height=128.0, slide_time=0.55)
    cam.reset((64.0, 64.0))
    # Inside room: no movement
    pos = cam.tick(DT, (100.0, 80.0))
    assert_close(pos[0], 64.0, 1e-6, "Room inside X")
    # Enter next room: slides 128 px in 33 ticks (0.55 s)
    for _ in range(33):
        pos = cam.tick(DT, (140.0, 80.0))
    assert_close(pos[0], 192.0, 1e-4, "Room slide after 33 ticks")

    # Slide time 0 cuts immediately
    cam0 = FollowCamera2D(mode=CameraMode.ROOM_BY_ROOM, slide_time=0.0)
    cam0.reset((64.0, 64.0))
    pos = cam0.tick(DT, (140.0, 80.0))
    assert_close(pos[0], 192.0, 1e-6, "Room slide_time=0 cut")


def test_look_ahead() -> None:
    cam = FollowCamera2D(mode=CameraMode.LOOK_AHEAD, lead_distance=32.0, lead_rate=3.4)
    px = 0.0
    cam.reset((px, 0.0))
    for _ in range(60):  # 1 s walk at 60 px/s
        px += 1.0
        pos = cam.tick(DT, (px, 0.0))
    assert_close(pos[0] - px, 30.93, 0.15, "Look-ahead 1s walk")

    for _ in range(60):  # 1 s at rest
        pos = cam.tick(DT, (px, 0.0))
    assert_close(pos[0] - px, 1.03, 0.15, "Look-ahead 1s rest")

    # Running 3x faster gives same lead
    cam_run = FollowCamera2D(mode=CameraMode.LOOK_AHEAD, lead_distance=32.0, lead_rate=3.4)
    rx = 0.0
    cam_run.reset((rx, 0.0))
    for _ in range(60):
        rx += 3.0
        pos_r = cam_run.tick(DT, (rx, 0.0))
    assert_close(pos_r[0] - rx, 30.93, 0.15, "Look-ahead 3x run speed independence")

    # Lead 0 -> locked
    cam0 = FollowCamera2D(mode=CameraMode.LOOK_AHEAD, lead_distance=0.0)
    cam0.reset((0.0, 0.0))
    assert_close(cam0.tick(DT, (10.0, 0.0))[0], 10.0, 1e-6, "Look-ahead 0 -> locked")


def test_points_of_interest() -> None:
    for dist, expected in [(60.0, 0.0), (40.0, 14.0), (24.0, 14.4)]:
        cam = FollowCamera2D(mode=CameraMode.POINTS_OF_INTEREST, poi_pull=0.6, poi_near=24.0, poi_far=60.0, poi_rate=3.5)
        cam.reset((0.0, 0.0))
        for _ in range(300):
            pos = cam.tick(DT, (0.0, 0.0), pois=[(dist, 0.0)])
        assert_close(pos[0], expected, 0.1, f"POI settled at {dist}px")

    # Pull 0 -> locked
    cam0 = FollowCamera2D(mode=CameraMode.POINTS_OF_INTEREST, poi_pull=0.0)
    cam0.reset((0.0, 0.0))
    assert_close(cam0.tick(DT, (0.0, 0.0), pois=[(24.0, 0.0)])[0], 0.0, 1e-6, "POI pull=0 -> locked")


def test_aim_offset() -> None:
    cam = FollowCamera2D(mode=CameraMode.AIM_OFFSET, aim_share=0.45, aim_rate=8.0)
    cam.reset((0.0, 0.0))
    for _ in range(30):  # 0.5 s
        pos = cam.tick(DT, (0.0, 0.0), aim_point=(100.0, 0.0))
    assert_close(pos[0], 44.18, 0.15, "Aim offset 100px after 0.5s")

    cam2 = FollowCamera2D(mode=CameraMode.AIM_OFFSET, aim_share=0.45, aim_rate=8.0)
    cam2.reset((0.0, 0.0))
    for _ in range(200):
        pos2 = cam2.tick(DT, (0.0, 0.0), aim_point=(60.0, 0.0))
    assert_close(pos2[0], 27.0, 0.05, "Aim offset 60px settled")


def test_two_targets() -> None:
    cam = FollowCamera2D(mode=CameraMode.TWO_TARGETS)
    cam.reset((0.0, 0.0))
    for _ in range(300):
        pos = cam.tick(DT, (0.0, 0.0), second_target=(100.0, 0.0))
    assert_close(pos[0], 50.0, 0.05, "Two targets 100px midpoint")
    assert_close(cam.view_size, 204.0, 0.1, "Two targets 100px view")
    assert_close(cam.zoom, 128.0 / 204.0, 0.002, "Two targets 100px zoom")

    for _ in range(300):
        cam.tick(DT, (0.0, 0.0), second_target=(200.0, 0.0))
    assert_close(cam.view_size, 240.0, 0.1, "Two targets 200px clamped view")
    assert_close(cam.zoom, 128.0 / 240.0, 0.002, "Two targets 200px clamped zoom")


def main() -> None:
    tests = [
        test_locked,
        test_smooth,
        test_dead_zone,
        test_room_by_room,
        test_look_ahead,
        test_points_of_interest,
        test_aim_offset,
        test_two_targets,
    ]
    for fn in tests:
        fn()
        print(f"[PASS] {fn.__name__}")
    print(f"\nAll {len(tests)} camera mode benchmark suites passed.")


if __name__ == "__main__":
    main()
