"""Engine-agnostic 2D AABB platformer controller with coyote time, jump buffering, and corner correction.

Coordinate convention: Y-down (screen space, matching Godot, Pygame, Love2D, Phaser).
Port directly to any custom 2D tile/AABB engine by replacing `RectWorld.blocked`.
Source: SpriteCook (https://www.spritecook.ai/blog/coyote-time-jump-buffering-corner-correction)
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Tuple

BIG_TICKS = 1000
CORNER_MARGIN = 0.001  # Requires strict clearance (< corner_px overlap), matching Godot test_move safe_margin


@dataclass(frozen=True)
class Rect:
    """Axis-aligned bounding box in Y-down pixel coordinates."""

    x: float
    y: float
    w: float
    h: float

    @property
    def left(self) -> float:
        return self.x

    @property
    def right(self) -> float:
        return self.x + self.w

    @property
    def top(self) -> float:
        return self.y

    @property
    def bottom(self) -> float:
        return self.y + self.h

    def translated(self, dx: float, dy: float) -> "Rect":
        return Rect(self.x + dx, self.y + dy, self.w, self.h)

    def expanded(self, margin: float) -> "Rect":
        return Rect(self.x - margin, self.y - margin, self.w + 2.0 * margin, self.h + 2.0 * margin)

    def overlaps(self, other: "Rect") -> bool:
        return (
            self.left < other.right
            and self.right > other.left
            and self.top < other.bottom
            and self.bottom > other.top
        )


@dataclass
class RectWorld:
    """Simple solid-rectangle world for custom 2D tile engines."""

    solids: List[Rect] = field(default_factory=list)

    def overlaps_any(self, box: Rect) -> bool:
        return any(box.overlaps(solid) for solid in self.solids)

    def blocked(self, box: Rect, dx: float, dy: float, margin: float = 0.0) -> bool:
        """Return True if moving `box` by `(dx, dy)` would hit any solid."""
        if dx == 0.0 and dy == 0.0:
            return False
        moved = box.translated(dx, dy)
        if margin > 0.0:
            moved = moved.expanded(margin)
        return self.overlaps_any(moved)


@dataclass
class JumpForgivenessConfig:
    """Tweakable movement and forgiveness parameters. Setting any trick to 0 turns it off."""

    run_speed: float = 150.0     # px/s
    gravity: float = 1100.0      # px/s^2
    jump_speed: float = 480.0    # px/s
    max_fall: float = 560.0      # px/s
    ticks_per_second: int = 60   # fixed physics ticks/s
    coyote_time: float = 0.1     # s (0 = off)
    jump_buffer: float = 0.1     # s (0 = off)
    corner_px: int = 4           # whole pixels (0 = off)


@dataclass
class PlayerBody:
    """2D platformer body implementing coyote time, jump buffering, and corner correction."""

    x: float
    y: float
    w: float = 28.0
    h: float = 32.0
    vx: float = 0.0
    vy: float = 0.0
    config: JumpForgivenessConfig = field(default_factory=JumpForgivenessConfig)
    air_ticks: int = BIG_TICKS
    press_ticks: int = BIG_TICKS
    on_ground_flag: bool = False
    jumped_this_tick: bool = False
    last_corner_correction: Tuple[float, float] = (0.0, 0.0)

    @property
    def box(self) -> Rect:
        return Rect(self.x, self.y, self.w, self.h)

    def reset_jump_forgiveness(self) -> None:
        """Clear both windows on death, respawn, or pause/menu close."""
        self.air_ticks = BIG_TICKS
        self.press_ticks = BIG_TICKS

    def is_on_ground(self, world: RectWorld) -> bool:
        return world.blocked(self.box, 0.0, 0.5)

    def step(
        self,
        world: RectWorld,
        move_axis: float = 0.0,
        jump_pressed: bool = False,
    ) -> None:
        """Advance one fixed physics tick."""
        cfg = self.config
        dt = 1.0 / cfg.ticks_per_second
        self.jumped_this_tick = False
        self.last_corner_correction = (0.0, 0.0)

        grounded = self.is_on_ground(world)
        self.on_ground_flag = grounded

        self.air_ticks = 0 if grounded else self.air_ticks + 1
        self.press_ticks = 0 if jump_pressed else self.press_ticks + 1

        can_jump = self.air_ticks <= round(cfg.coyote_time * cfg.ticks_per_second)
        wants_jump = self.press_ticks <= round(cfg.jump_buffer * cfg.ticks_per_second)

        if can_jump and wants_jump:
            self.vy = -cfg.jump_speed
            self.air_ticks = BIG_TICKS
            self.press_ticks = BIG_TICKS
            self.jumped_this_tick = True
        elif not grounded:
            self.vy = min(self.vy + cfg.gravity * dt, cfg.max_fall)

        self.vx = move_axis * cfg.run_speed
        self._correct_corners(world, grounded, dt)
        self._move_and_collide(world, dt)
        self.on_ground_flag = self.is_on_ground(world)

    def _correct_corners(self, world: RectWorld, grounded: bool, dt: float) -> None:
        if grounded or self.config.corner_px <= 0:
            return

        # 1. Ledge corner (feet clip side of ledge while airborne): lift up
        side_x = self.vx * dt
        if side_x != 0.0 and world.blocked(self.box, side_x, 0.0):
            for px in range(1, self.config.corner_px + 1):
                lift_y = -float(px)
                if not world.blocked(self.box, 0.0, lift_y) and not world.blocked(
                    self.box.translated(0.0, lift_y), side_x, 0.0, margin=CORNER_MARGIN
                ):
                    self.y += lift_y
                    self.last_corner_correction = (0.0, lift_y)
                    break

        # 2. Ceiling corner (head clips while rising): slide sideways
        rise_y = self.vy * dt
        if rise_y < 0.0 and world.blocked(self.box, 0.0, rise_y):
            if self.vx > 0.0:
                ways = [1.0]
            elif self.vx < 0.0:
                ways = [-1.0]
            else:
                ways = [-1.0, 1.0]

            for px in range(1, self.config.corner_px + 1):
                for way in ways:
                    shift_x = way * float(px)
                    if not world.blocked(self.box, shift_x, 0.0) and not world.blocked(
                        self.box.translated(shift_x, 0.0), 0.0, rise_y, margin=CORNER_MARGIN
                    ):
                        self.x += shift_x
                        self.last_corner_correction = (shift_x, 0.0)
                        return

    def _move_and_collide(self, world: RectWorld, dt: float) -> None:
        # Resolve X axis
        dx = self.vx * dt
        if dx != 0.0:
            candidate = self.box.translated(dx, 0.0)
            hit_x = [s for s in world.solids if candidate.overlaps(s)]
            if hit_x:
                if dx > 0.0:
                    self.x = min(s.left for s in hit_x) - self.w
                else:
                    self.x = max(s.right for s in hit_x)
                self.vx = 0.0
            else:
                self.x += dx

        # Resolve Y axis
        dy = self.vy * dt
        if dy != 0.0:
            candidate = self.box.translated(0.0, dy)
            hit_y = [s for s in world.solids if candidate.overlaps(s)]
            if hit_y:
                if dy > 0.0:
                    self.y = min(s.top for s in hit_y) - self.h
                else:
                    self.y = max(s.bottom for s in hit_y)
                self.vy = 0.0
            else:
                self.y += dy
