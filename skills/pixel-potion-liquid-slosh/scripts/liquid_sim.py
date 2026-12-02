#!/usr/bin/env python3
"""Reference implementation + acceptance tests for pixel-art potion liquid slosh.

Dependency-free port of the published Godot 4.6 algorithm. Run:
    python3 liquid_sim.py
Prints PASS/FAIL for every acceptance test in reference/testing.md.
"""
import math

TAU = math.tau
TILT_HZ, TILT_DAMP = 1.55, 0.11
BOB_HZ, BOB_DAMP = 3.1, 0.10
LEAN_ACCEL = 2600.0          # px/s^2 -> 45 deg lean; scale with sprite size
MAX_TILT = 0.85              # rad, soft limit
FLAT_LEAN_PX, FLAT_BOB_PX = 0.55, 0.5
SUBSTEPS, SEARCH_STEPS, BOB_PUSH = 4, 24, 0.2
DT = 1.0 / 60.0


class PotionLiquid:
    """The springs. Identical math to scripts/potion_liquid.gd."""

    def __init__(self):
        self.enabled = True
        self.tilt = self.tilt_speed = self.bob = self.bob_speed = 0.0
        self.vx = self.vy = 0.0
        self.started = False

    def update(self, x, y, dt=DT):
        if not self.started:
            self.lx, self.ly = x, y
            self.started = True
            return
        vx, vy = (x - self.lx) / dt, (y - self.ly) / dt
        ax, ay = (vx - self.vx) / dt, (vy - self.vy) / dt
        self.lx, self.ly, self.vx, self.vy = x, y, vx, vy
        if not self.enabled:
            self.tilt = self.tilt_speed = self.bob = self.bob_speed = 0.0
            return
        kt, ct = (TAU * TILT_HZ) ** 2, 2.0 * TILT_DAMP * TAU * TILT_HZ
        kb, cb = (TAU * BOB_HZ) ** 2, 2.0 * BOB_DAMP * TAU * BOB_HZ
        h = dt / SUBSTEPS
        for _ in range(SUBSTEPS):
            self.tilt_speed += (kt * (ax / LEAN_ACCEL - self.tilt) - ct * self.tilt_speed) * h
            self.tilt += self.tilt_speed * h
            self.bob_speed += (-kb * self.bob - cb * self.bob_speed - ay * BOB_PUSH) * h
            self.bob += self.bob_speed * h

    def kick(self, tilt_add, bob_add):
        if self.enabled:
            self.tilt_speed += tilt_add
            self.bob_speed += bob_add

    # --- fill line -----------------------------------------------------
    def slope(self, half_w):
        k = math.tan(MAX_TILT * math.tanh(self.tilt / MAX_TILT))
        return 0.0 if abs(k) * half_w < FLAT_LEAN_PX else k

    def bounce(self):
        return self.bob if abs(self.bob) >= FLAT_BOB_PX else 0.0

    def lean_deg(self):
        return abs(math.degrees(math.atan(
            math.tan(MAX_TILT * math.tanh(self.tilt / MAX_TILT)))))


def flask_mask(w=27, h=46, neck_w=9):
    """Simple bottle mask: round body + narrower neck, eroded 1 px."""
    raw = [[False] * w for _ in range(h)]
    for y in range(h):
        for x in range(w):
            if y < h * 0.30:                       # neck
                raw[y][x] = abs(x - w / 2) < neck_w / 2
            else:                                  # body
                yy = (y - h * 0.30) / (h * 0.70)
                r = (w / 2 - 1.5) * math.sin(min(yy, 1.0) * math.pi * 0.5 + 0.35)
                raw[y][x] = abs(x - w / 2) < r
    m = [[False] * w for _ in range(h)]
    for y in range(1, h - 1):
        for x in range(1, w - 1):
            m[y][x] = raw[y][x] and raw[y-1][x] and raw[y+1][x] and raw[y][x-1] and raw[y][x+1]
    return m


def liquid_count(mask, potion, amount, half_w):
    """Binary-searched fill: how many mask pixels end up liquid this tick."""
    px = [(x + 0.5, y + 0.5) for y in range(len(mask)) for x in range(len(mask[0])) if mask[y][x]]
    mid_x = sum(p[0] for p in px) / len(px)
    k, b = potion.slope(half_w), potion.bounce()
    shape = [k * (p[0] - mid_x) + b * math.cos(math.pi * (p[0] - mid_x) / (half_w + 0.5)) for p in px]
    lo, hi = -2.0 * len(mask), 3.0 * len(mask)

    def count(y0):
        return sum(1 for i in range(len(px)) if px[i][1] > y0 + shape[i])

    for _ in range(SEARCH_STEPS):
        y0 = 0.5 * (lo + hi)
        if count(y0) > amount:
            lo = y0
        else:
            hi = y0
    if count(lo) - amount < amount - count(hi):
        hi = lo
    return count(hi)


def sstep(u):
    return 6 * u**5 - 15 * u**4 + 10 * u**3


def drag_path(t, hold):
    keys = [(0.30, (0, 0)), (0.58, (-23, -17)), (0.94, (12, -20)),
            (1.10, (5, -19)), (1.95, (5, -19))]
    keys.append((4.0, (5, -19)) if hold else (2.20, (0, 0)))
    if t <= keys[0][0]:
        return (0.0, 0.0)
    for i in range(len(keys) - 1):
        (t0, p0), (t1, p1) = keys[i], keys[i + 1]
        if t <= t1:
            u = (t - t0) / (t1 - t0)
            e = (u * u) if (not hold and i == len(keys) - 2) else sstep(u)
            return (p0[0] + (p1[0] - p0[0]) * e, p0[1] + (p1[1] - p0[1]) * e)
    return keys[-1][1]


def run_drag(hold, mask, amount, half_w, seconds=6.0):
    p = PotionLiquid()
    ticks = int(seconds / DT)
    max_lean = max_bob = 0.0
    side_changes, last_side, last_nonflat = 0, 0, 0.0
    max_count_err = 0
    mark = 1.10 if hold else 2.20
    for i in range(ticks):
        t = i * DT
        p.update(*drag_path(t, hold))
        if p.started:
            err = abs(liquid_count(mask, p, amount, half_w) - amount)
            max_count_err = max(max_count_err, err if p.slope(half_w) != 0 else 0)
        max_lean = max(max_lean, p.lean_deg())
        k = p.slope(half_w)
        side = (k > 0) - (k < 0)
        if side:
            if last_side and side != last_side and t > mark:
                side_changes += 1
            last_side = side
            if t > mark:
                last_nonflat = t
        if not hold and t > 2.20:
            max_bob = max(max_bob, abs(p.bounce()))
    return max_lean, side_changes, last_nonflat, max_bob, max_count_err


def main():
    ok = True

    def check(name, cond, detail):
        nonlocal ok
        ok = ok and cond
        print("%s %-42s %s" % ("PASS" if cond else "FAIL", name, detail))

    mask = flask_mask()
    h, w = len(mask), len(mask[0])
    half_w = w / 2.0
    amount = round(0.60 * sum(sum(r) for r in mask))

    lean, changes, flat_t, bob, cerr = run_drag(True, mask, amount, half_w)
    check("held drag: lean >= 40 deg", lean >= 40, "max %.1f deg (expect ~44)" % lean)
    check("held drag: ~10 side changes", 8 <= changes <= 12, "%d (expect ~10)" % changes)
    check("held drag: flat ~3s after 1.10s", 2.4 <= flat_t - 1.10 <= 3.6,
          "%.2fs later (expect 2.95)" % (flat_t - 1.10))
    check("drag: count error <= 1 px while moving", cerr <= 1, "max %d px" % cerr)

    lean, _, flat_t, bob, _ = run_drag(False, mask, amount, half_w)
    check("setdown: bounce >= 1 px", bob >= 1.0, "max %.2f px (expect 1.44)" % bob)
    check("setdown: flat ~1.5s after landing", 1.0 <= flat_t - 2.20 <= 2.1,
          "%.2fs later (expect 1.50)" % (flat_t - 2.20))

    p = PotionLiquid()
    p.update(0, 0); p.update(0, 0)
    p.kick(2.0, 20.0)
    max_deg = last = 0.0
    for i in range(int(4 / DT)):
        p.update(0, 0)
        max_deg = max(max_deg, p.lean_deg())
        if p.slope(half_w) != 0:
            last = i * DT
    check("kick(2,20): lean ~10 deg", 8 <= max_deg <= 12, "max %.1f deg (expect 9.9)" % max_deg)
    check("kick(2,20): flat ~1.2s", 0.9 <= last <= 1.6, "%.2fs (expect 1.18)" % last)

    p = PotionLiquid()
    p.enabled = False
    counts = set()
    for i in range(120):
        p.update(*drag_path(i * DT, True))
        counts.add(liquid_count(mask, p, amount, half_w))
    check("enabled=false: fill frozen", len(counts) == 1 and p.tilt == 0.0,
          "one constant count (%d), tilt 0" % counts.pop())

    print("\nALL TESTS PASSED" if ok else "\nSOME TESTS FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
