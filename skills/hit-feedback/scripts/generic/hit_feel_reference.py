#!/usr/bin/env python3
"""
hit_feel_reference.py: Engine-agnostic fixed-tick reference implementation of
2D hit feedback (hit stop, hit flash, knockback, screen shake, particles,
impact spark, slash trail, damage numbers, and killing-blow slow-mo).

Zero external dependencies. Mirrors the exact SpriteCook 60 Hz baseline spec.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple


SPARK_RAYS_DEFAULT = (5, 9, 7, 3)


def round_half_away(value: float) -> int:
    """Matches Godot roundf / C round (half away from zero)."""
    return int(math.floor(value + 0.5)) if value >= 0.0 else int(math.ceil(value - 0.5))


def cubic_ease_out(t: float) -> float:
    return 1.0 - (1.0 - t) ** 3


@dataclass
class HitFeelConfig:
    stop_ticks: int = 5
    stop_ticks_kill: int = 9
    flash_ticks: int = 2
    knock_px: float = 12.0
    knock_ticks: int = 8
    shake_px: float = 3.0
    shake_ticks: int = 10
    drops: int = 10
    drops_kill: int = 28
    spark_ticks: int = 4
    trail_ticks: int = 6
    trail_degrees: float = 100.0
    number_ticks: int = 46
    kill_slow: float = 0.3
    kill_slow_ticks: int = 12
    spark_rays: Tuple[int, ...] = SPARK_RAYS_DEFAULT


@dataclass
class Fighter:
    name: str
    x: float = 0.0
    y: float = 0.0
    hp: int = 100
    flash: float = 0.0
    alive: bool = True
    wall_max_x: Optional[float] = None
    updates_run: int = 0
    updates_skipped: int = 0

    def move_with_collision(self, dx: float, dy: float) -> Tuple[float, float]:
        new_x = self.x + dx
        new_y = self.y + dy
        if self.wall_max_x is not None and new_x > self.wall_max_x:
            new_x = self.wall_max_x
        actual_dx = new_x - self.x
        actual_dy = new_y - self.y
        self.x = new_x
        self.y = new_y
        return actual_dx, actual_dy


@dataclass
class DamageNumber:
    damage: int
    x: float
    y: float
    rise_px: int = 0
    visible: bool = True
    color: str = "white"
    alive: bool = True


@dataclass
class ParticleBurst:
    tick: int
    at: Tuple[float, float]
    count: int
    spread_deg: float
    direction: Tuple[float, float]


@dataclass
class ActiveHit:
    age: int
    stop: int
    attacker: Fighter
    target: Fighter
    at: Tuple[float, float]
    direction: Tuple[float, float]
    damage: int
    kill: bool
    number: Optional[DamageNumber] = None


class HitFeelEngine:
    """Fixed-tick hit feedback engine with per-fighter freeze counters and additive shake."""

    def __init__(self, config: Optional[HitFeelConfig] = None, seed: int = 42) -> None:
        self.cfg = config or HitFeelConfig()
        self.rng = random.Random(seed)
        self.hits: List[ActiveHit] = []
        self.freeze_counts: Dict[str, int] = {}
        self.shake_age: int = -1
        self.base_camera_offset: Tuple[int, int] = (0, 0)
        self._last_shake_delta: Tuple[int, int] = (0, 0)
        self.camera_offset: Tuple[int, int] = (0, 0)
        self.time_scale: float = 1.0
        self.particle_bursts: List[ParticleBurst] = []
        self.tick_index: int = 0

    def is_frozen(self, fighter: Fighter) -> bool:
        return self.freeze_counts.get(fighter.name, 0) > 0

    def _freeze(self, fighter: Fighter) -> None:
        self.freeze_counts[fighter.name] = self.freeze_counts.get(fighter.name, 0) + 1

    def _unfreeze(self, fighter: Fighter) -> None:
        cur = self.freeze_counts.get(fighter.name, 0)
        if cur <= 1:
            self.freeze_counts.pop(fighter.name, None)
        else:
            self.freeze_counts[fighter.name] = cur - 1

    def hit(
        self,
        attacker: Fighter,
        target: Fighter,
        at: Tuple[float, float],
        direction: Tuple[float, float],
        damage: int,
        kill: bool = False,
        stop_override: Optional[int] = None,
    ) -> ActiveHit:
        dx, dy = direction
        mag = math.hypot(dx, dy) or 1.0
        ndir = (dx / mag, dy / mag)
        stop_len = (
            stop_override
            if stop_override is not None
            else (self.cfg.stop_ticks_kill if kill else self.cfg.stop_ticks)
        )

        target.hp = max(0, target.hp - damage)

        h = ActiveHit(
            age=0,
            stop=stop_len,
            attacker=attacker,
            target=target,
            at=at,
            direction=ndir,
            damage=damage,
            kill=kill,
        )
        self.hits.append(h)

        if h.stop > 0:
            self._freeze(attacker)
            self._freeze(target)

        if self.cfg.flash_ticks > 0:
            target.flash = 1.0

        if self.cfg.shake_px > 0.0 and self.cfg.shake_ticks > 0:
            self.shake_age = 0
            self._apply_shake()

        if self.cfg.number_ticks > 0:
            h.number = DamageNumber(
                damage=damage,
                x=at[0],
                y=at[1] - 24.0,
                color="yellow" if kill else "white",
            )
            self._place_number(h)

        return h

    def step(self, fighters: List[Fighter]) -> Dict[str, object]:
        """Advance one fixed physics tick (manager first, then fighters)."""
        self.tick_index += 1
        bursts_this_tick: List[ParticleBurst] = []
        knock_dx_total = 0.0

        for h in self.hits:
            h.age += 1

            if h.age == self.cfg.flash_ticks:
                h.target.flash = 0.0

            if h.age == h.stop + 1:
                if h.stop > 0:
                    self._unfreeze(h.attacker)
                    self._unfreeze(h.target)
                burst = self._burst_particles(h)
                if burst is not None:
                    bursts_this_tick.append(burst)
                    self.particle_bursts.append(burst)
                if h.kill and self.cfg.kill_slow < 1.0 and self.cfg.kill_slow_ticks > 0:
                    self.time_scale = self.cfg.kill_slow

            k = h.age - h.stop
            if 1 <= k <= self.cfg.knock_ticks and self.cfg.knock_px > 0.0 and h.target.alive:
                frac = cubic_ease_out(k / self.cfg.knock_ticks) - cubic_ease_out(
                    (k - 1) / self.cfg.knock_ticks
                )
                step_x = h.direction[0] * self.cfg.knock_px * frac
                step_y = h.direction[1] * self.cfg.knock_px * frac
                adx, _ = h.target.move_with_collision(step_x, step_y)
                knock_dx_total += adx

            if h.kill and self.cfg.kill_slow_ticks > 0 and h.age == h.stop + 1 + self.cfg.kill_slow_ticks:
                self.time_scale = 1.0

            if h.number is not None:
                if h.age >= self.cfg.number_ticks:
                    h.number.alive = False
                    h.number = None
                else:
                    self._place_number(h)

        tail = max(
            self.cfg.knock_ticks,
            self.cfg.trail_ticks,
            self.cfg.number_ticks,
            self.cfg.kill_slow_ticks,
        )
        self.hits = [h for h in self.hits if h.age < h.stop + 1 + tail]

        if self.shake_age >= 0:
            self.shake_age += 1
            self._apply_shake()

        # Update fighters after manager (mirroring process_physics_priority = -100)
        for f in fighters:
            if self.is_frozen(f):
                f.updates_skipped += 1
            else:
                f.updates_run += 1

        return self.snapshot(knock_dx=knock_dx_total, bursts=bursts_this_tick)

    def _apply_shake(self) -> None:
        bx, by = self.base_camera_offset
        if self.shake_age >= self.cfg.shake_ticks:
            self._last_shake_delta = (0, 0)
            self.camera_offset = (bx, by)
            self.shake_age = -1
            return
        amp = self.cfg.shake_px * ((1.0 - self.shake_age / self.cfg.shake_ticks) ** 2)
        sign = 1 if self.shake_age % 2 == 0 else -1
        dx = round_half_away(amp) * sign
        dy = round_half_away(amp * self.rng.uniform(-0.6, 0.6))
        self._last_shake_delta = (dx, dy)
        self.camera_offset = (bx + dx, by + dy)

    def _burst_particles(self, h: ActiveHit) -> Optional[ParticleBurst]:
        count = self.cfg.drops_kill if h.kill else self.cfg.drops
        if count <= 0:
            return None
        vx = -h.direction[0]
        vy = -h.direction[1] - 0.27
        mag = math.hypot(vx, vy) or 1.0
        return ParticleBurst(
            tick=self.tick_index,
            at=h.at,
            count=count,
            spread_deg=180.0 if h.kill else 70.0,
            direction=(vx / mag, vy / mag),
        )

    def _place_number(self, h: ActiveHit) -> None:
        if h.number is None:
            return
        k = h.age
        hop = min(k / 10.0, 1.0)
        rise = (
            8.0 * (1.0 - (1.0 - hop) ** 2)
            + (2.0 * math.sin(math.pi * hop) if hop < 1.0 else 0.0)
            + k * 0.08
        )
        h.number.rise_px = round_half_away(rise)
        h.number.y = h.at[1] - 24.0 - h.number.rise_px
        h.number.visible = (k < self.cfg.number_ticks - 6) or (k % 2 == 0)

    def snapshot(
        self,
        knock_dx: float = 0.0,
        bursts: Optional[List[ParticleBurst]] = None,
    ) -> Dict[str, object]:
        active = self.hits[0] if self.hits else None
        spark_ray = 0
        trail_fade: Optional[float] = None
        if active is not None:
            if self.cfg.spark_ticks > 0 and active.age < self.cfg.spark_ticks:
                idx = min(
                    active.age * len(self.cfg.spark_rays) // self.cfg.spark_ticks,
                    len(self.cfg.spark_rays) - 1,
                )
                spark_ray = self.cfg.spark_rays[idx]
            if self.cfg.trail_ticks > 0:
                fade = max(active.age - active.stop, 0) / max(self.cfg.trail_ticks, 1)
                if fade < 1.0:
                    trail_fade = round(fade, 3)

        num = active.number if active is not None else None
        return {
            "tick": self.tick_index,
            "age": active.age if active is not None else None,
            "frozen": bool(self.freeze_counts),
            "flash": active.target.flash if active is not None else 0.0,
            "knock_dx": round(knock_dx, 4),
            "camera_offset": self.camera_offset,
            "particles_spawned": sum(b.count for b in (bursts or [])),
            "spark_ray_px": spark_ray,
            "trail_fade": trail_fade,
            "number_alive": num is not None,
            "number_rise_px": num.rise_px if num is not None else None,
            "number_visible": num.visible if num is not None else None,
            "time_scale": self.time_scale,
        }
