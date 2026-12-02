#!/usr/bin/env python3
"""Pure-Python fixed-tick 2D platformer jump feel engine (Celeste 8px / 60tps baseline).

Implements all 9 jump feel tricks with an AABB tile/box world so it can be:
1. Ported directly to any custom or tile-based 2D engine.
2. Used by jump_arc_simulator.py and verify_jump_feel.py for deterministic tick testing.
"""

from __future__ import annotations

from dataclasses import dataclass, field


BIG = 9999


@dataclass
class Rect:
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

    def overlaps(self, other: "Rect", touching_is_hit: bool = False) -> bool:
        if touching_is_hit:
            return (
                self.left <= other.right
                and self.right >= other.left
                and self.top <= other.bottom
                and self.bottom >= other.top
            )
        return (
            self.left < other.right
            and self.right > other.left
            and self.top < other.bottom
            and self.bottom > other.top
        )


@dataclass
class JumpFeelConfig:
    tile_size: float = 8.0
    tps: int = 60
    body_w: float = 8.0
    body_h: float = 11.0
    # Baseline
    jump_speed: float = 105.0
    gravity: float = 900.0
    max_fall: float = 160.0
    run_speed: float = 90.0
    # 9 tricks (with off values documented)
    var_jump_time: float = 0.2      # off: 0.0
    fall_factor: float = 2.0        # off: 1.0
    apex_speed: float = 40.0        # off: 0.0
    coyote_time: float = 0.1        # off: 0.0
    jump_buffer: float = 0.1        # off: 0.0
    corner_px: int = 4              # off: 0
    ledge_px: int = 4               # off: 0
    wall_reach_px: float = 3.0      # off: 0.0 (touching only)
    wall_kick: float = 130.0
    wall_kick_time: float = 0.16    # off: 0.0
    squash_enabled: bool = True     # off: False
    land_squash_ref_speed: float = 240.0
    squash_ease_rate: float = 1.75
    touching_is_hit: bool = False

    @classmethod
    def all_off(cls) -> "JumpFeelConfig":
        return cls(
            var_jump_time=0.0,
            fall_factor=1.0,
            apex_speed=0.0,
            coyote_time=0.0,
            jump_buffer=0.0,
            corner_px=0,
            ledge_px=0,
            wall_reach_px=0.0,
            wall_kick_time=0.0,
            squash_enabled=False,
        )


@dataclass
class TickInput:
    move_x: float = 0.0
    jump_pressed: bool = False
    jump_held: bool = False


@dataclass
class TickTelemetry:
    tick: int
    x: float
    y: float
    vx: float
    vy: float
    on_ground: bool
    hit_ceiling: bool
    jumped: bool
    wall_jumped: bool
    apex_active: bool
    corner_shifted: float
    ledge_lifted: float
    sprite_scale: tuple[float, float]
    dust_bursts: int


class PlatformerJumpEngine:
    def __init__(
        self,
        config: JumpFeelConfig,
        solids: list[Rect],
        x: float = 0.0,
        y: float = 0.0,
    ) -> None:
        self.cfg = config
        self.solids = solids
        self.x = x
        self.y = y
        self.vx = 0.0
        self.vy = 0.0

        self.air_ticks = BIG
        self.press_ticks = BIG
        self.hold_ticks = 0
        self.kick_ticks = 0
        self.kick_dir = 0.0

        self.sprite_scale_x = 1.0
        self.sprite_scale_y = 1.0
        self.tick_count = 0
        self._dust_this_tick = 0
        self._jumped_this_tick = False
        self._wall_jumped_this_tick = False

    def body_rect(self, dx: float = 0.0, dy: float = 0.0) -> Rect:
        return Rect(self.x + dx, self.y + dy, self.cfg.body_w, self.cfg.body_h)

    def test_move(self, dx: float, dy: float, from_dx: float = 0.0, from_dy: float = 0.0) -> bool:
        """Return True if moving the body by (dx, dy) from (x + from_dx, y + from_dy) hits a solid."""
        probe = self.body_rect(from_dx + dx, from_dy + dy)
        return any(probe.overlaps(s, touching_is_hit=self.cfg.touching_is_hit) for s in self.solids)

    def on_ground(self) -> bool:
        eps = 0.05 if not self.cfg.touching_is_hit else 0.0
        return self.test_move(0.0, eps)

    def clear_jump_buffer(self) -> None:
        """Call on death, respawn, or menu close so stale presses never fire."""
        self.press_ticks = BIG

    def _ease_back(self, dt: float) -> None:
        step = self.cfg.squash_ease_rate * dt
        self.sprite_scale_x = self._move_toward(self.sprite_scale_x, 1.0, step)
        self.sprite_scale_y = self._move_toward(self.sprite_scale_y, 1.0, step)

    @staticmethod
    def _move_toward(val: float, target: float, delta: float) -> float:
        if abs(target - val) <= delta:
            return target
        return val + delta if target > val else val - delta

    @staticmethod
    def _lerp(a: float, b: float, t: float) -> float:
        return a + (b - a) * t

    def _wall_side(self, was_on_ground: bool) -> int:
        if was_on_ground:
            return 0
        reach = max(self.cfg.wall_reach_px, 0.5 * (self.cfg.tile_size / 8.0))
        for side in (1, -1):
            if self.test_move(side * reach, 0.0):
                return side
        return 0

    def _jump(self, direction: float) -> None:
        self.vy = -self.cfg.jump_speed
        self.air_ticks = BIG
        self.press_ticks = BIG
        self.hold_ticks = round(self.cfg.var_jump_time * self.cfg.tps)
        self._jumped_this_tick = True
        if direction != 0.0:
            self.kick_dir = direction
            self.kick_ticks = round(self.cfg.wall_kick_time * self.cfg.tps)
            self._wall_jumped_this_tick = True
        if self.cfg.squash_enabled:
            self.sprite_scale_x = 0.6
            self.sprite_scale_y = 1.4
        self._dust_this_tick += 1

    def _correct_corners(self, dt: float, was_on_ground: bool) -> tuple[float, float]:
        corner_shifted = 0.0
        ledge_lifted = 0.0
        if was_on_ground:
            return corner_shifted, ledge_lifted

        # Ledge correction: sideways move in air blocked -> try lifting 1..ledge_px
        if self.cfg.ledge_px > 0 and self.vx != 0.0:
            dx = self.vx * dt
            if self.test_move(dx, 0.0):
                for lift in range(1, self.cfg.ledge_px + 1):
                    if not self.test_move(0.0, -lift) and not self.test_move(dx, 0.0, from_dy=-lift):
                        self.y -= lift
                        ledge_lifted = float(lift)
                        break

        # Ceiling corner correction: upward move in air blocked -> shift sideways 1..corner_px
        if self.cfg.corner_px > 0 and self.vy < 0.0:
            dy = self.vy * dt
            if self.test_move(0.0, dy):
                if self.vx > 0.0:
                    dirs = (1,)
                elif self.vx < 0.0:
                    dirs = (-1,)
                else:
                    dirs = (1, -1)
                for shift in range(1, self.cfg.corner_px + 1):
                    done = False
                    for d in dirs:
                        if not self.test_move(d * shift, 0.0) and not self.test_move(0.0, dy, from_dx=d * shift):
                            self.x += d * shift
                            corner_shifted = float(d * shift)
                            done = True
                            break
                    if done:
                        break

        return corner_shifted, ledge_lifted

    def _move_and_collide(self, dt: float) -> bool:
        """Axis-separated AABB resolution. Returns True if ceiling was hit."""
        hit_ceiling = False

        # Horizontal sweep
        target_x = self.x + self.vx * dt
        rect_x = Rect(target_x, self.y, self.cfg.body_w, self.cfg.body_h)
        for s in self.solids:
            if rect_x.overlaps(s, touching_is_hit=False):
                if self.vx > 0.0:
                    target_x = min(target_x, s.left - self.cfg.body_w)
                elif self.vx < 0.0:
                    target_x = max(target_x, s.right)
                self.vx = 0.0
                rect_x = Rect(target_x, self.y, self.cfg.body_w, self.cfg.body_h)
        self.x = target_x

        # Vertical sweep
        target_y = self.y + self.vy * dt
        rect_y = Rect(self.x, target_y, self.cfg.body_w, self.cfg.body_h)
        for s in self.solids:
            if rect_y.overlaps(s, touching_is_hit=False):
                if self.vy > 0.0:
                    target_y = min(target_y, s.top - self.cfg.body_h)
                    self.vy = 0.0
                elif self.vy < 0.0:
                    target_y = max(target_y, s.bottom)
                    self.vy = 0.0
                    hit_ceiling = True
                rect_y = Rect(self.x, target_y, self.cfg.body_w, self.cfg.body_h)
        self.y = target_y
        return hit_ceiling

    def step(self, inp: TickInput) -> TickTelemetry:
        dt = 1.0 / self.cfg.tps
        self._dust_this_tick = 0
        self._jumped_this_tick = False
        self._wall_jumped_this_tick = False
        apex_active = False

        self._ease_back(dt)
        was_on_ground = self.on_ground()

        self.air_ticks = 0 if was_on_ground else self.air_ticks + 1
        self.press_ticks = 0 if inp.jump_pressed else self.press_ticks + 1

        can_jump = self.air_ticks <= round(self.cfg.coyote_time * self.cfg.tps)
        wants_jump = self.press_ticks <= round(self.cfg.jump_buffer * self.cfg.tps)
        wall = self._wall_side(was_on_ground)

        if wants_jump and can_jump:
            self._jump(0.0)
        elif wants_jump and wall != 0:
            self._jump(float(-wall))
        elif not was_on_ground:
            g = self.cfg.gravity
            cap = self.cfg.max_fall
            if self.vy > 0.0:
                g *= self.cfg.fall_factor
                cap *= self.cfg.fall_factor
            if self.cfg.apex_speed > 0.0 and abs(self.vy) < self.cfg.apex_speed and inp.jump_held:
                g *= 0.5
                apex_active = True
            self.vy = min(self.vy + g * dt, cap)

        if self.hold_ticks > 0:
            if inp.jump_held:
                self.hold_ticks -= 1
                self.vy = min(self.vy, -self.cfg.jump_speed)
            else:
                self.hold_ticks = 0

        if self.kick_ticks > 0:
            self.kick_ticks -= 1
            self.vx = self.kick_dir * self.cfg.wall_kick
        else:
            self.vx = inp.move_x * self.cfg.run_speed

        corner_shifted, ledge_lifted = self._correct_corners(dt, was_on_ground)
        fall_speed = self.vy
        hit_ceiling = self._move_and_collide(dt)
        if hit_ceiling:
            self.hold_ticks = 0

        now_on_ground = self.on_ground()
        if now_on_ground and not was_on_ground and fall_speed > 0.0:
            if self.cfg.squash_enabled:
                k = min(fall_speed / self.cfg.land_squash_ref_speed, 1.0)
                self.sprite_scale_x = self._lerp(1.0, 1.6, k)
                self.sprite_scale_y = self._lerp(1.0, 0.4, k)
            if fall_speed >= self.cfg.max_fall / 2.0:
                self._dust_this_tick += 1

        self.tick_count += 1
        return TickTelemetry(
            tick=self.tick_count,
            x=self.x,
            y=self.y,
            vx=self.vx,
            vy=self.vy,
            on_ground=now_on_ground,
            hit_ceiling=hit_ceiling,
            jumped=self._jumped_this_tick,
            wall_jumped=self._wall_jumped_this_tick,
            apex_active=apex_active,
            corner_shifted=corner_shifted,
            ledge_lifted=ledge_lifted,
            sprite_scale=(round(self.sprite_scale_x, 4), round(self.sprite_scale_y, 4)),
            dust_bursts=self._dust_this_tick,
        )
