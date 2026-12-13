#!/usr/bin/env python3
"""Reference 60 FPS simulator and automated verification suite for the 7 health bar tricks.

Run directly (`python3 scripts/verify_health_bar.py`) to verify every timing,
easing, color, pulse, sliver, and edge-case requirement at fixed dt = 1/60 s.
"""

from dataclasses import dataclass
import math
from typing import Tuple

DT = 1.0 / 60.0
TAU = 2.0 * math.pi

RGB = Tuple[float, float, float]

COLOR_FRAME: RGB = (22, 14, 26)
COLOR_EMPTY: RGB = (58, 28, 40)
COLOR_RED: RGB = (228, 52, 60)
COLOR_GREEN: RGB = (84, 196, 84)
COLOR_YELLOW: RGB = (242, 184, 52)
COLOR_TRAIL: RGB = (255, 236, 186)
COLOR_HEAL: RGB = (250, 250, 246)
COLOR_WHITE: RGB = (255, 255, 255)
COLOR_PULSE_FRAME: RGB = (255, 64, 72)
COLOR_PULSE_FILL: RGB = (255, 150, 150)


def clamp(x: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, x))


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def lerp_rgb(a: RGB, b: RGB, t: float) -> RGB:
    return (lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t))


def smoothstep(u: float) -> float:
    u = clamp(u, 0.0, 1.0)
    return u * u * (3.0 - 2.0 * u)


@dataclass
class HealthBarConfig:
    max_hp: float = 100.0
    drain_time: float = 0.0
    trail_hold: float = 0.0
    trail_time: float = 0.0
    shake_time: float = 0.0
    shake_px: float = 0.0
    flash_time: float = 0.0
    heal_delay: float = 0.0
    heal_time: float = 0.0
    use_health_color: bool = False
    low_hp_at: float = 0.0
    pulse_hz: float = 2.5
    sliver_hp: float = 0.0
    sliver_width: float = 0.0


class HealthBar:
    def __init__(self, cfg: HealthBarConfig, start_hp: float = 100.0) -> None:
        self.cfg = cfg
        self.hp = start_hp
        f = self.bar_fraction(self.hp)
        self.fill = f
        self.trail = f
        self.heal_to = f
        self._from = f
        self._trail_from = f
        self.since_hit = 999.0
        self.since_heal = 999.0
        self._low_time = -1.0
        self.shake = (0.0, 0.0)
        self.pulse = 0.0

    def bar_fraction(self, value: float) -> float:
        h = clamp(value, 0.0, self.cfg.max_hp)
        if self.cfg.sliver_width <= 0.0 or self.cfg.sliver_hp <= 0.0:
            return h / self.cfg.max_hp
        if h < self.cfg.sliver_hp:
            return (h / self.cfg.sliver_hp) * self.cfg.sliver_width
        return self.cfg.sliver_width + (
            (h - self.cfg.sliver_hp)
            / (self.cfg.max_hp - self.cfg.sliver_hp)
            * (1.0 - self.cfg.sliver_width)
        )

    def damage(self, amount: float) -> None:
        self.hp = max(self.hp - amount, 0.0)
        self._trail_from = self.trail if self.cfg.trail_time > 0.0 else self.fill
        self._from = self.fill
        self.heal_to = min(self.heal_to, self.bar_fraction(self.hp))
        self.since_hit = 0.0

    def heal(self, amount: float) -> None:
        self.hp = min(self.hp + amount, self.cfg.max_hp)
        self._from = self.fill
        self.heal_to = self.bar_fraction(self.hp)
        self.since_heal = 0.0

    def advance(self, dt: float = DT) -> None:
        self.since_hit += dt
        self.since_heal += dt
        target = self.bar_fraction(self.hp)

        if self.since_heal < self.since_hit and self.cfg.heal_time > 0.0:
            h = smoothstep((self.since_heal - self.cfg.heal_delay) / self.cfg.heal_time)
            self.fill = lerp(self._from, target, h)
        elif target < self.fill and self.cfg.drain_time > 0.0 and self.cfg.trail_time <= 0.0:
            u = min(self.since_hit / self.cfg.drain_time, 1.0)
            self.fill = lerp(self._from, target, 1.0 - (1.0 - u) ** 1.4)
        else:
            self.fill = target

        if self.cfg.trail_time > 0.0:
            c = smoothstep((self.since_hit - self.cfg.trail_hold) / self.cfg.trail_time)
            self.trail = max(lerp(self._trail_from, self.fill, c), self.fill)
        else:
            self.trail = self.fill

        self.heal_to = max(self.heal_to, self.fill)

        self.shake = (0.0, 0.0)
        if self.cfg.shake_time > 0.0 and self.since_hit < self.cfg.shake_time:
            d = (1.0 - self.since_hit / self.cfg.shake_time) ** 1.5
            t = self.since_hit * TAU
            self.shake = (
                self.cfg.shake_px * d * math.cos(t * 12.0),
                (self.cfg.shake_px / 3.0) * d * math.sin(t * 9.0),
            )

        if self.cfg.low_hp_at > 0.0 and self.fill < self.cfg.low_hp_at and self.hp > 0.0:
            self._low_time = 0.0 if self._low_time < 0.0 else self._low_time + dt
            self.pulse = smoothstep(self._low_time / 0.15) * (
                0.5 - 0.5 * math.cos(self._low_time * TAU * self.cfg.pulse_hz)
            )
        else:
            self._low_time = -1.0
            self.pulse = 0.0

    @property
    def is_flashing(self) -> bool:
        return self.cfg.flash_time > 0.0 and self.since_hit < self.cfg.flash_time

    def fill_color(self) -> RGB:
        if self.is_flashing:
            return COLOR_WHITE
        base = COLOR_RED
        if self.cfg.use_health_color:
            p = self.fill * 100.0
            if p >= 50.0:
                base = COLOR_GREEN
            elif p >= 25.0:
                base = lerp_rgb(COLOR_GREEN, COLOR_YELLOW, smoothstep((50.0 - p) / 6.0))
            else:
                base = lerp_rgb(COLOR_YELLOW, COLOR_RED, smoothstep((25.0 - p) / 6.0))
        return lerp_rgb(base, COLOR_PULSE_FILL, 0.35 * self.pulse)


def step(bar: HealthBar, frames: int) -> None:
    for _ in range(frames):
        bar.advance(DT)


def run_all_tests() -> None:
    plain = HealthBar(HealthBarConfig())
    plain.damage(30)
    plain.advance()
    assert math.isclose(plain.fill, 0.70, abs_tol=1e-6)
    assert math.isclose(plain.trail, 0.70, abs_tol=1e-6)
    assert not plain.is_flashing
    assert plain.shake == (0.0, 0.0)
    assert plain.pulse == 0.0

    drain = HealthBar(HealthBarConfig(drain_time=0.5))
    drain.damage(30)
    step(drain, 15)
    assert abs(drain.fill - 0.814) < 0.01
    step(drain, 15)
    assert math.isclose(drain.fill, 0.70, abs_tol=1e-6)

    trail = HealthBar(HealthBarConfig(drain_time=0.5, trail_hold=0.2, trail_time=0.25))
    trail.damage(30)
    trail.advance()
    assert math.isclose(trail.fill, 0.70, abs_tol=1e-6)
    assert math.isclose(trail.trail, 1.0, abs_tol=1e-6)
    step(trail, 11)
    assert math.isclose(trail.trail, 1.0, abs_tol=1e-6)
    step(trail, 15)
    assert math.isclose(trail.trail, 0.70, abs_tol=1e-6)

    hit = HealthBar(HealthBarConfig(shake_time=0.3, shake_px=28.0, flash_time=0.07))
    hit.damage(30)
    flash_frames = 0
    max_shake_x = 0.0
    for f in range(1, 25):
        hit.advance()
        if hit.is_flashing:
            flash_frames += 1
        max_shake_x = max(max_shake_x, abs(hit.shake[0]))
        if f >= 18:
            assert hit.shake == (0.0, 0.0)
    assert flash_frames == 4
    assert 15.0 < max_shake_x < 20.0

    heal = HealthBar(HealthBarConfig(heal_delay=0.15, heal_time=0.5), start_hp=10.0)
    heal.heal(60)
    assert math.isclose(heal.heal_to, 0.70, abs_tol=1e-6)
    step(heal, 9)
    assert math.isclose(heal.fill, 0.10, abs_tol=1e-6)
    step(heal, 30)
    assert math.isclose(heal.fill, 0.70, abs_tol=1e-6)

    heal_hit = HealthBar(HealthBarConfig(heal_delay=0.15, heal_time=0.5), start_hp=10.0)
    heal_hit.heal(60)
    step(heal_hit, 5)
    heal_hit.damage(30)
    assert math.isclose(heal_hit.heal_to, 0.40, abs_tol=1e-6)

    col = HealthBar(HealthBarConfig(use_health_color=True), start_hp=70.0)
    assert col.fill_color() == COLOR_GREEN
    col.damage(30)
    col.advance()
    assert col.fill_color() == COLOR_YELLOW
    col.damage(30)
    col.advance()
    assert col.fill_color() == COLOR_RED

    warn = HealthBar(HealthBarConfig(low_hp_at=0.25, pulse_hz=2.5), start_hp=70.0)
    warn.advance()
    assert warn.pulse == 0.0
    warn.damage(30)
    warn.advance()
    assert warn.pulse == 0.0
    warn.damage(30)
    samples = []
    for _ in range(72):
        warn.advance()
        samples.append(warn.pulse)
    peaks = [
        i for i in range(1, len(samples) - 1)
        if samples[i] > samples[i - 1] and samples[i] > samples[i + 1] and samples[i] > 0.9
    ]
    assert len(peaks) >= 2 and (peaks[1] - peaks[0]) == 24
    warn.damage(10)
    warn.advance()
    assert warn.pulse == 0.0

    sliver = HealthBar(HealthBarConfig(low_hp_at=0.25, pulse_hz=2.5, sliver_hp=40.0, sliver_width=0.10))
    assert math.isclose(sliver.bar_fraction(100), 1.00, abs_tol=1e-6)
    assert math.isclose(sliver.bar_fraction(70), 0.55, abs_tol=1e-6)
    assert math.isclose(sliver.bar_fraction(40), 0.10, abs_tol=1e-6)
    assert math.isclose(sliver.bar_fraction(10), 0.025, abs_tol=1e-6)
    sliver.damage(30)
    sliver.damage(30)
    step(sliver, 13)
    assert math.isclose(sliver.fill, 0.10, abs_tol=1e-6)
    assert sliver.pulse > 0.5

    print("ALL 9 HEALTH BAR CHECKPOINTS PASSED AT 60 FPS.")


if __name__ == "__main__":
    run_all_tests()
