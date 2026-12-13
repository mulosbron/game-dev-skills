#!/usr/bin/env python3
"""
Reference Python implementation of 2D Boids Flocking Birds & Schools of Fish.
Matches the SpriteCook Godot 4.6 equations (Reynolds steering, pendulum goal,
per-agent lag & wobble, soft walls, oval threat flee, and facing/pitch hysteresis).
"""

from __future__ import annotations

import argparse
import copy
import json
import math
import random
from dataclasses import dataclass, asdict
from typing import Dict, List, Optional, Tuple

TAU = 2.0 * math.pi


def fposmod(a: float, b: float) -> float:
    return a % b


def clamp(v: float, lo: float, hi: float) -> float:
    return lo if v < lo else (hi if v > hi else v)


def cap(x: float, y: float, m: float) -> Tuple[float, float]:
    l = math.hypot(x, y)
    if l > m:
        k = m / l
        return x * k, y * k
    return x, y


@dataclass
class BoidsConfig:
    name: str
    count: int
    radius: float
    sep_radius: float
    w_sep: float
    w_ali: float
    w_coh: float
    w_goal: float
    w_walls: float
    w_flee: float
    vmin: float
    vmax: float
    acc: float
    slack: float
    a: float
    period: float
    b: float
    c: float
    cx: float
    cy: float
    lag_l: float
    wander: float
    margin: float
    flee_radius: float = 40.0
    wall_x_min: Optional[float] = None
    wall_x_max: Optional[float] = None
    wall_y_min: Optional[float] = None
    wall_y_max: Optional[float] = None
    flip_vx: float = 6.0
    hold_ticks: int = 12

    def scaled(self, scale: float) -> "BoidsConfig":
        cfg = copy.deepcopy(self)
        for field_name in (
            "radius",
            "sep_radius",
            "vmin",
            "vmax",
            "acc",
            "slack",
            "a",
            "b",
            "c",
            "wander",
            "margin",
            "flee_radius",
            "flip_vx",
        ):
            setattr(cfg, field_name, getattr(cfg, field_name) * scale)
        return cfg


def swallows_preset() -> BoidsConfig:
    return BoidsConfig(
        name="swallows",
        count=24,
        radius=30.0,
        sep_radius=12.0,
        w_sep=1.5,
        w_ali=0.9,
        w_coh=0.4,
        w_goal=2.4,
        w_walls=2.6,
        w_flee=0.0,
        vmin=25.0,
        vmax=200.0,
        acc=500.0,
        slack=22.0,
        a=160.0,
        period=6.0,
        b=28.0,
        c=20.0,
        cx=255.0,
        cy=106.0,
        lag_l=1.34,
        wander=4.0,
        margin=6.0,
        wall_y_max=165.0,
    )


def fish_preset() -> BoidsConfig:
    return BoidsConfig(
        name="fish",
        count=20,
        radius=34.0,
        sep_radius=12.0,
        w_sep=1.8,
        w_ali=2.5,
        w_coh=0.7,
        w_goal=1.3,
        w_walls=3.0,
        w_flee=3.5,
        flee_radius=40.0,
        vmin=25.0,
        vmax=56.0,
        acc=200.0,
        slack=16.0,
        a=95.0,
        period=12.0,
        b=9.0,
        c=0.0,
        cx=285.0,
        cy=206.0,
        lag_l=1.5,
        wander=1.5,
        margin=9.0,
        wall_x_min=172.0,
        wall_x_max=398.0,
        wall_y_min=184.0,
        wall_y_max=230.0,
    )


class BoidsFacing:
    """Hysteresis facing (+1 right / -1 left) and 3-angle pitch (-15, 0, +15 deg)."""

    def __init__(self, vx_init: List[float], flip_vx: float = 6.0, hold_ticks: int = 12):
        self.flip_vx = flip_vx
        self.min_hold = hold_ticks
        self.facing = [1 if v >= 0.0 else -1 for v in vx_init]
        self.hold = [0] * len(vx_init)
        self.pitch = [0] * len(vx_init)

    def update(self, vx: List[float], vy: List[float]) -> List[int]:
        flipped_indices: List[int] = []
        for i in range(len(self.facing)):
            if self.hold[i] > 0:
                self.hold[i] -= 1
            if self.hold[i] == 0 and vx[i] * self.facing[i] < -self.flip_vx:
                self.facing[i] = -self.facing[i]
                self.hold[i] = self.min_hold
                flipped_indices.append(i)

            theta = math.degrees(math.atan2(vy[i], max(abs(vx[i]), 1e-6)))
            cur = self.pitch[i]
            if cur == 0:
                if theta > 11.5:
                    self.pitch[i] = 15
                elif theta < -11.5:
                    self.pitch[i] = -15
            elif cur == 15:
                if theta < -11.5:
                    self.pitch[i] = -15
                elif theta < 3.5:
                    self.pitch[i] = 0
            else:
                if theta > 11.5:
                    self.pitch[i] = 15
                elif theta > -3.5:
                    self.pitch[i] = 0
        return flipped_indices

    def limit_reversal(self, i: int, vx: float, vy: float) -> Tuple[float, float]:
        # A blocked visual turn redirects the excess sideways speed without slowing down.
        max_reverse = self.flip_vx * (20.0 / 6.0)
        if self.hold[i] <= 1 or vx * self.facing[i] >= -max_reverse:
            return vx, vy
        vertical = math.sqrt(max(0.0, vx * vx + vy * vy - max_reverse * max_reverse))
        return -self.facing[i] * max_reverse, math.copysign(vertical, vy)


class BoidsFlock:
    """Two-pass Reynolds boids solver with optional spatial hash grid for 100+ agents."""

    def __init__(self, cfg: BoidsConfig, seed: int = 1, use_grid_threshold: int = 100):
        self.cfg = copy.deepcopy(cfg)
        self.n = cfg.count
        self.use_grid_threshold = use_grid_threshold
        rng = random.Random(seed)

        self.top = [cfg.vmax * (0.8 + 0.4 * rng.random()) for _ in range(self.n)]
        self.space = [0.7 + 0.6 * rng.random() for _ in range(self.n)]
        self.lag = [min(rng.random() ** 1.6, 0.8) * cfg.lag_l for _ in range(self.n)]
        self.wob_k = [rng.randint(2, 4) for _ in range(self.n)]
        self.wob_px = [rng.random() * TAU for _ in range(self.n)]
        self.wob_py = [rng.random() * TAU for _ in range(self.n)]
        self.scared = [False] * self.n

        self.px = [0.0] * self.n
        self.py = [0.0] * self.n
        self.vx = [0.0] * self.n
        self.vy = [0.0] * self.n
        self.fx = [0.0] * self.n
        self.fy = [0.0] * self.n

        init_spd = max(cfg.vmin, cfg.vmax * 0.5)
        for i in range(self.n):
            gx, gy, _, _ = self.goal(i, 0.0)
            self.px[i] = gx + (rng.random() - 0.5) * 16.0
            self.py[i] = gy + (rng.random() - 0.5) * 16.0
            ang = rng.random() * TAU
            self.vx[i] = math.cos(ang) * init_spd
            self.vy[i] = math.sin(ang) * init_spd
        self.facing = BoidsFacing(self.vx, cfg.flip_vx, cfg.hold_ticks)

    def goal(self, i: int, t: float) -> Tuple[float, float, float, float]:
        cfg = self.cfg
        w = TAU / cfg.period
        u = w * fposmod(t - self.lag[i], cfg.period)
        c = math.cos(u)
        s = math.sin(u)
        wob = TAU * self.wob_k[i] * fposmod(t, 12.0) / 12.0
        gx = cfg.cx + cfg.a * c + cfg.wander * math.sin(wob + self.wob_px[i])
        gy = cfg.cy + cfg.b * s - cfg.c * c * c + cfg.wander * math.sin(wob + self.wob_py[i])
        gvx = -cfg.a * s * w
        gvy = (cfg.b * c + 2.0 * cfg.c * c * s) * w
        return gx, gy, gvx, gvy

    def _steer(self, i: int, dx: float, dy: float, speed: float) -> Tuple[float, float]:
        l = max(math.hypot(dx, dy), 1e-9)
        return cap(dx / l * speed - self.vx[i], dy / l * speed - self.vy[i], self.cfg.acc)

    def warmup(self, seconds: float = 18.0, dt: float = 1.0 / 60.0) -> float:
        ticks = int(round(seconds / dt))
        t = 0.0
        for _ in range(ticks):
            self.step(t, dt)
            t += dt
        return t

    def step(self, t: float, dt: float, threat: Optional[Tuple[float, float]] = None) -> None:
        cfg = self.cfg
        r = cfg.radius
        r2 = r * r
        n = self.n
        use_grid = n >= self.use_grid_threshold
        grid: Dict[Tuple[int, int], List[int]] = {}
        if use_grid:
            for i in range(n):
                cell = (int(math.floor(self.px[i] / r)), int(math.floor(self.py[i] / r)))
                grid.setdefault(cell, []).append(i)

        # Pass 1: compute all forces
        for i in range(n):
            cnt = 0
            avx = avy = mx = my = sx = sy = 0.0
            close = False
            self.scared[i] = False
            rs = cfg.sep_radius * self.space[i]
            rs2 = rs * rs
            pxi, pyi = self.px[i], self.py[i]

            if use_grid:
                ci = int(math.floor(pxi / r))
                cj = int(math.floor(pyi / r))
                candidates = []
                for ox in (-1, 0, 1):
                    for oy in (-1, 0, 1):
                        candidates.extend(grid.get((ci + ox, cj + oy), ()))
            else:
                candidates = range(n)

            for j in candidates:
                if j == i:
                    continue
                dx = pxi - self.px[j]
                dy = pyi - self.py[j]
                d2 = dx * dx + dy * dy
                if d2 < r2:
                    cnt += 1
                    avx += self.vx[j]
                    avy += self.vy[j]
                    mx += self.px[j]
                    my += self.py[j]
                if 1e-12 < d2 < rs2:
                    close = True
                    sx += dx / d2
                    sy += dy / d2

            fx = fy = 0.0
            if close and cfg.w_sep > 0.0:
                ox, oy = self._steer(i, sx, sy, cfg.vmax)
                fx += cfg.w_sep * ox
                fy += cfg.w_sep * oy
            if cnt > 0:
                if cfg.w_ali > 0.0:
                    ox, oy = self._steer(i, avx, avy, cfg.vmax)
                    fx += cfg.w_ali * ox
                    fy += cfg.w_ali * oy
                if cfg.w_coh > 0.0:
                    ox, oy = self._steer(i, mx / cnt - pxi, my / cnt - pyi, cfg.vmax)
                    fx += cfg.w_coh * ox
                    fy += cfg.w_coh * oy

            # Pendulum goal + slack pull
            gx, gy, gvx, gvy = self.goal(i, t)
            gdx = gx - pxi
            gdy = gy - pyi
            gd = math.hypot(gdx, gdy)
            pull = max(gd - cfg.slack, 0.0) * 1.5 / max(gd, 1e-9)
            wx, wy = cap(gvx + gdx * pull, gvy + gdy * pull, cfg.vmax)
            ox, oy = cap(wx - self.vx[i], wy - self.vy[i], cfg.acc)
            fx += cfg.w_goal * ox
            fy += cfg.w_goal * oy

            # Soft walls
            m = cfg.margin
            if cfg.wall_x_min is not None:
                fx += cfg.w_walls * cfg.acc * clamp(((cfg.wall_x_min + m) - pxi) / m, 0.0, 3.0)
            if cfg.wall_x_max is not None:
                fx -= cfg.w_walls * cfg.acc * clamp((pxi - (cfg.wall_x_max - m)) / m, 0.0, 3.0)
            if cfg.wall_y_min is not None:
                fy += cfg.w_walls * cfg.acc * clamp(((cfg.wall_y_min + m) - pyi) / m, 0.0, 3.0)
            if cfg.wall_y_max is not None:
                fy -= cfg.w_walls * cfg.acc * clamp((pyi - (cfg.wall_y_max - m)) / m, 0.0, 3.0)

            # Oval threat flee
            if threat is not None and cfg.w_flee > 0.0:
                tdx = pxi - threat[0]
                tdy = pyi - threat[1]
                oval_d = math.hypot(tdx, 0.75 * tdy)
                if oval_d < cfg.flee_radius:
                    self.scared[i] = True
                    tl = max(math.hypot(tdx, tdy), 1e-9)
                    ox, oy = self._steer(i, tdx / tl, tdy / tl + 0.6, cfg.vmax * 1.5)
                    fx += cfg.w_flee * ox
                    fy += cfg.w_flee * oy

            self.fx[i], self.fy[i] = cap(fx, fy, 2.0 * cfg.acc)

        # Pass 2: integrate all agents
        for i in range(n):
            vx_i = self.vx[i] + self.fx[i] * dt
            vy_i = self.vy[i] + self.fy[i] * dt
            spd = math.hypot(vx_i, vy_i)
            max_spd = self.top[i] * (1.4 if self.scared[i] else 1.0)
            clamped = clamp(spd, cfg.vmin, max_spd)
            if spd > 1e-9:
                scale = clamped / spd
                vx_i *= scale
                vy_i *= scale
            vx_i, vy_i = self.facing.limit_reversal(i, vx_i, vy_i)
            self.vx[i] = vx_i
            self.vy[i] = vy_i
            self.px[i] += vx_i * dt
            self.py[i] += vy_i * dt
        self.facing.update(self.vx, self.vy)
        if cfg.w_sep > 0.0:
            self._resolve_contacts(cfg.sep_radius * 0.1)

    def _resolve_contacts(self, spacing: float) -> None:
        if spacing <= 0.0:
            return
        for _ in range(3):
            old_x = self.px[:]
            sweep = sorted(range(self.n), key=old_x.__getitem__)
            corrected = False
            for slot, i in enumerate(sweep):
                for index in range(slot + 1, self.n):
                    j = sweep[index]
                    if old_x[j] - old_x[i] >= spacing:
                        break
                    dx = self.px[j] - self.px[i]
                    dy = self.py[j] - self.py[i]
                    distance = math.hypot(dx, dy)
                    if distance >= spacing:
                        continue
                    nx, ny = (dx / distance, dy / distance) if distance > 1e-9 else (1.0, 0.0)
                    shift = (spacing - distance) * 0.5
                    self.px[i] -= nx * shift
                    self.py[i] -= ny * shift
                    self.px[j] += nx * shift
                    self.py[j] += ny * shift
                    corrected = True
            if not corrected:
                break


def main() -> None:
    parser = argparse.ArgumentParser(description="Run 2D Boids reference simulation.")
    parser.add_argument("--preset", choices=["swallows", "fish"], default="swallows")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--warmup", type=float, default=18.0)
    parser.add_argument("--duration", type=float, default=2.0)
    parser.add_argument("--scale", type=float, default=1.0)
    parser.add_argument("--out-json", type=str, default=None, help="Optional path to dump final snapshot JSON")
    args = parser.parse_args()

    cfg = swallows_preset() if args.preset == "swallows" else fish_preset()
    if args.scale != 1.0:
        cfg = cfg.scaled(args.scale)

    flock = BoidsFlock(cfg, seed=args.seed)
    dt = 1.0 / 60.0
    t = flock.warmup(args.warmup, dt)
    ticks = int(round(args.duration / dt))
    for _ in range(ticks):
        flock.step(t, dt)
        t += dt

    summary = {
        "preset": cfg.name,
        "time": round(t, 4),
        "count": flock.n,
        "centroid": [round(sum(flock.px) / flock.n, 2), round(sum(flock.py) / flock.n, 2)],
        "mean_speed": round(sum(math.hypot(flock.vx[i], flock.vy[i]) for i in range(flock.n)) / flock.n, 2),
        "config": asdict(cfg),
    }
    if args.out_json:
        with open(args.out_json, "w", encoding="utf-8") as f:
            json.dump(summary, f, indent=2)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
