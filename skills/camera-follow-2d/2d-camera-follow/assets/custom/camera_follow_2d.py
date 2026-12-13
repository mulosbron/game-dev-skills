"""Engine-agnostic 2D follow camera implementing all 8 SpriteCook modes."""

from dataclasses import dataclass, field
from enum import Enum
import math
from typing import Iterable, Optional, Tuple

Vec2 = Tuple[float, float]


class CameraMode(str, Enum):
    LOCKED = "locked"
    SMOOTH = "smooth"
    DEAD_ZONE = "dead_zone"
    ROOM_BY_ROOM = "room_by_room"
    LOOK_AHEAD = "look_ahead"
    POINTS_OF_INTEREST = "points_of_interest"
    AIM_OFFSET = "aim_offset"
    TWO_TARGETS = "two_targets"


def clamp(v: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, v))


def ease_alpha(rate: float, dt: float) -> float:
    if rate <= 0.0:
        return 1.0
    return 1.0 - math.exp(-rate * dt)


def smoothstep(t: float) -> float:
    u = clamp(t, 0.0, 1.0)
    return u * u * (3.0 - 2.0 * u)


def smoothstep_between(edge0: float, edge1: float, x: float) -> float:
    if edge0 == edge1:
        return 1.0 if x <= edge1 else 0.0
    t = clamp((x - edge0) / (edge1 - edge0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


@dataclass
class FollowCamera2D:
    mode: CameraMode = CameraMode.LOCKED
    view_width: float = 128.0
    view_height: float = 128.0

    # Smooth
    smooth_rate: float = 2.6

    # Dead zone (half-extents around camera center)
    dead_zone_x: float = 22.0
    dead_zone_y: float = 18.0

    # Room by room
    room_width: float = 128.0
    room_height: float = 128.0
    slide_time: float = 0.55

    # Look-ahead
    lead_distance: float = 32.0
    lead_rate: float = 3.4

    # Points of interest
    poi_pull: float = 0.6
    poi_near: float = 24.0
    poi_far: float = 60.0
    poi_rate: float = 3.5

    # Aim offset
    aim_share: float = 0.45
    aim_rate: float = 8.0

    # Two targets
    two_target_padding: float = 104.0
    min_view: float = 128.0
    max_view: float = 240.0
    two_target_move_rate: float = 4.5
    two_target_zoom_rate: float = 3.5
    two_target_max_distance: Optional[float] = None

    # Runtime state
    position: Vec2 = (0.0, 0.0)
    zoom: float = 1.0
    view_size: float = 128.0
    shake_offset: Vec2 = (0.0, 0.0)
    _initialized: bool = False
    _last_player: Vec2 = (0.0, 0.0)
    _lead: Vec2 = (0.0, 0.0)
    _room_from: Vec2 = (0.0, 0.0)
    _room_to: Vec2 = (0.0, 0.0)
    _room_t: float = 0.0

    def room_centre(self, p: Vec2) -> Vec2:
        rx = math.floor(p[0] / self.room_width) * self.room_width + self.room_width / 2.0
        ry = math.floor(p[1] / self.room_height) * self.room_height + self.room_height / 2.0
        return (rx, ry)

    def reset(self, player_pos: Vec2) -> None:
        self._initialized = True
        self._last_player = player_pos
        self._lead = (0.0, 0.0)
        self.view_size = self.min_view
        self.zoom = self.view_width / self.view_size
        if self.mode == CameraMode.ROOM_BY_ROOM:
            c = self.room_centre(player_pos)
            self._room_from = c
            self._room_to = c
            self._room_t = self.slide_time
            self.position = c
        else:
            self.position = player_pos

    def render_position(self) -> Vec2:
        return (self.position[0] + self.shake_offset[0], self.position[1] + self.shake_offset[1])

    def tick(
        self,
        dt: float,
        player_pos: Vec2,
        *,
        pois: Iterable[Vec2] = (),
        aim_point: Optional[Vec2] = None,
        second_target: Optional[Vec2] = None,
    ) -> Vec2:
        if not self._initialized:
            self.reset(player_pos)

        px, py = player_pos
        cx, cy = self.position

        if self.mode == CameraMode.LOCKED:
            cx, cy = px, py

        elif self.mode == CameraMode.SMOOTH:
            a = ease_alpha(self.smooth_rate, dt)
            cx += (px - cx) * a
            cy += (py - cy) * a

        elif self.mode == CameraMode.DEAD_ZONE:
            cx = clamp(cx, px - self.dead_zone_x, px + self.dead_zone_x)
            cy = clamp(cy, py - self.dead_zone_y, py + self.dead_zone_y)

        elif self.mode == CameraMode.ROOM_BY_ROOM:
            c = self.room_centre(player_pos)
            if c != self._room_to:
                self._room_from = (cx, cy)
                self._room_to = c
                self._room_t = 0.0
            self._room_t += dt
            u = 1.0 if self.slide_time <= 0.0 else min(self._room_t / self.slide_time, 1.0)
            s = smoothstep(u)
            cx = self._room_from[0] + (self._room_to[0] - self._room_from[0]) * s
            cy = self._room_from[1] + (self._room_to[1] - self._room_from[1]) * s

        elif self.mode == CameraMode.LOOK_AHEAD:
            mx = px - self._last_player[0]
            my = py - self._last_player[1]
            self._last_player = (px, py)
            mag = math.hypot(mx, my)
            if mag > 0.0 and self.lead_distance != 0.0:
                gx = (mx / mag) * self.lead_distance
                gy = (my / mag) * self.lead_distance
            else:
                gx, gy = 0.0, 0.0
            a = ease_alpha(self.lead_rate, dt)
            lx = self._lead[0] + (gx - self._lead[0]) * a
            ly = self._lead[1] + (gy - self._lead[1]) * a
            self._lead = (lx, ly)
            cx = px + lx
            cy = py + ly

        elif self.mode == CameraMode.POINTS_OF_INTEREST:
            gx, gy = px, py
            if self.poi_pull != 0.0:
                for ox, oy in pois:
                    dx, dy = ox - px, oy - py
                    dist = math.hypot(dx, dy)
                    w = smoothstep_between(self.poi_far, self.poi_near, dist)
                    gx += dx * w * self.poi_pull
                    gy += dy * w * self.poi_pull
            a = ease_alpha(self.poi_rate, dt)
            cx += (gx - cx) * a
            cy += (gy - cy) * a

        elif self.mode == CameraMode.AIM_OFFSET:
            ax, ay = aim_point if aim_point is not None else (px, py)
            gx = px + (ax - px) * self.aim_share
            gy = py + (ay - py) * self.aim_share
            a = ease_alpha(self.aim_rate, dt)
            cx += (gx - cx) * a
            cy += (gy - cy) * a

        elif self.mode == CameraMode.TWO_TARGETS:
            use_second = second_target is not None
            if use_second and self.two_target_max_distance is not None:
                dist = math.hypot(second_target[0] - px, second_target[1] - py)
                if dist > self.two_target_max_distance:
                    use_second = False

            qx, qy = second_target if use_second else (px, py)
            need = clamp(max(abs(qx - px), abs(qy - py)) + self.two_target_padding, self.min_view, self.max_view)
            self.view_size += (need - self.view_size) * ease_alpha(self.two_target_zoom_rate, dt)
            mid_x = (px + qx) / 2.0
            mid_y = (py + qy) / 2.0
            a_move = ease_alpha(self.two_target_move_rate, dt)
            cx += (mid_x - cx) * a_move
            cy += (mid_y - cy) * a_move
            self.zoom = self.view_width / self.view_size

        self.position = (cx, cy)
        return self.render_position()
