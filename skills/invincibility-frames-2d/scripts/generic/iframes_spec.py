"""Engine-agnostic Python reference implementation of 2D Invincibility Frames.

Implements the exact fixed-tick state machine, optional hit stop, state save/restore,
and all 13 visual feedback look rules from the SpriteCook specification.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
import math
from typing import Any, Dict, List, Optional, Tuple


class Look(str, Enum):
    NONE = "none"
    BLINK = "blink"
    SEE_THROUGH = "see_through"
    FADE = "fade"
    FLASH_RED = "flash_red"
    FLASH_WHITE = "flash_white"
    DARK = "dark"
    RAINBOW = "rainbow"
    JITTER = "jitter"
    SQUASH = "squash"
    OUTLINE = "outline"
    ECHO = "echo"
    BUBBLE = "bubble"
    SPARKLES = "sparkles"


ALL_ACTIVE_LOOKS: Tuple[Look, ...] = tuple(l for l in Look if l != Look.NONE)

SHADER_OFF = 0
SHADER_TINT = 1
SHADER_FILL = 2
SHADER_RING = 3

OUTLINE_BRIGHTNESS_THRESHOLD = 60.0
TINT_AMOUNT = 0.6

JITTER_SEQ: Tuple[int, ...] = (-1, 1, 0, 1, -1, 0)
RAINBOW_COLORS: Tuple[Tuple[int, int, int], ...] = (
    (255, 70, 70),
    (255, 170, 50),
    (250, 230, 60),
    (90, 220, 90),
    (70, 170, 255),
    (190, 110, 255),
)


def round_half_away_from_zero(val: float) -> int:
    """Match Godot roundi() and C# MidpointRounding.AwayFromZero."""
    return int(math.floor(val + 0.5)) if val >= 0 else int(math.ceil(val - 0.5))


def smoothstep(edge0: float, edge1: float, x: float) -> float:
    t = max(0.0, min(1.0, (x - edge0) / (edge1 - edge0)))
    return t * t * (3.0 - 2.0 * t)


def is_outline_rgb(r: int, g: int, b: int, threshold: float = OUTLINE_BRIGHTNESS_THRESHOLD) -> bool:
    return (0.3 * r + 0.59 * g + 0.11 * b) <= threshold + 0.01


@dataclass
class SpriteState:
    visible: bool = True
    alpha: float = 1.0
    offset_x: float = 0.0
    offset_y: float = 0.0
    scale_x: float = 1.0
    scale_y: float = 1.0
    shader_mode: int = SHADER_OFF
    shader_color: Tuple[int, int, int, int] = (255, 255, 255, 255)
    shader_ring: int = 1
    extras_front: List[Dict[str, Any]] = field(default_factory=list)
    extras_back: List[Dict[str, Any]] = field(default_factory=list)

    def copy(self) -> "SpriteState":
        return SpriteState(
            visible=self.visible,
            alpha=self.alpha,
            offset_x=self.offset_x,
            offset_y=self.offset_y,
            scale_x=self.scale_x,
            scale_y=self.scale_y,
            shader_mode=self.shader_mode,
            shader_color=self.shader_color,
            shader_ring=self.shader_ring,
            extras_front=list(self.extras_front),
            extras_back=list(self.extras_back),
        )


def compute_look_frame(
    look: Look,
    k: int,
    saved: SpriteState,
    width: int = 32,
    height: int = 32,
    duration_ticks: int = 90,
) -> SpriteState:
    """Compute the exact sprite state for tick k given saved pre-hit state."""
    state = saved.copy()
    state.extras_front = []
    state.extras_back = []

    if k < 0 or look == Look.NONE:
        return state

    flash = (k // 5) % 2 == 0

    if look == Look.BLINK:
        state.visible = saved.visible and ((k // 4) % 2 == 0)

    elif look == Look.SEE_THROUGH:
        state.alpha = saved.alpha * 0.45

    elif look == Look.FADE:
        pulse = 0.25 + 0.75 * (0.5 + 0.5 * math.cos(2.0 * math.pi * k / 15.0))
        state.alpha = saved.alpha * pulse

    elif look == Look.FLASH_RED:
        state.shader_mode = SHADER_TINT if flash else SHADER_OFF
        state.shader_color = (240, 46, 46, 255)

    elif look == Look.FLASH_WHITE:
        state.shader_mode = SHADER_FILL if flash else SHADER_OFF
        state.shader_color = (255, 255, 250, 255)

    elif look == Look.DARK:
        state.shader_mode = SHADER_FILL if flash else SHADER_OFF
        state.shader_color = (28, 22, 44, 255)

    elif look == Look.RAINBOW:
        r, g, b = RAINBOW_COLORS[(k // 3) % 6]
        state.shader_mode = SHADER_TINT
        state.shader_color = (r, g, b, 255)

    elif look == Look.JITTER:
        state.offset_x = saved.offset_x + JITTER_SEQ[(k // 2) % 6]

    elif look == Look.SQUASH:
        s = round_half_away_from_zero(2.0 * math.sin(2.0 * math.pi * k / 20.0))
        fx = float(width + s) / float(width)
        fy = float(height - s) / float(height)
        state.scale_x = saved.scale_x * fx
        state.scale_y = saved.scale_y * fy
        # Anchor feet at bottom edge (rect.end.y = height / 2 for centered sprite)
        rect_end_y = height / 2.0
        state.offset_y = saved.offset_y + (rect_end_y / fy - rect_end_y)

    elif look == Look.OUTLINE:
        state.shader_mode = SHADER_RING
        state.shader_ring = 1
        state.shader_color = (236, 52, 52, 255) if flash else (255, 210, 64, 255)

    elif look == Look.ECHO:
        age = k % 12
        alpha = int(round(255.0 * ((1.0 - age / 12.0) ** 0.7)))
        state.shader_mode = SHADER_RING
        state.shader_ring = 1 + age // 2
        state.shader_color = (255, 255, 240, alpha)

    elif look == Look.BUBBLE:
        big = max(width, height) // 2 + 3
        r = round_half_away_from_zero(big * (0.6 + 0.4 * smoothstep(0.0, 7.0, float(k))))
        if k < duration_ticks - 24 or (k // 4) % 2 == 0:
            state.extras_front.append(
                {
                    "type": "bubble",
                    "radius": r,
                    "center_x": width // 2,
                    "center_y": height + 1 - big,
                    "top_left_x": width // 2 - r - 1,
                    "top_left_y": height + 1 - big - r - 1,
                }
            )

    elif look == Look.SPARKLES:
        for j in range(4):
            angle = 2.0 * math.pi * k / 48.0 + j * math.pi / 2.0
            cx = math.floor(width / 2.0 + 25.0 * math.cos(angle))
            cy = math.floor(height / 2.0 + 9.0 * math.sin(angle))
            big = ((k // 6 + j) % 2) == 0
            size = 9 if big else 7
            half = size // 2
            star = {
                "type": "star",
                "big": big,
                "size": size,
                "x": cx - half,
                "y": cy - half,
                "angle_rad": angle,
            }
            if math.sin(angle) > 0:
                state.extras_front.append(star)
            else:
                state.extras_back.append(star)

    return state


class IFramesController:
    """Deterministic 60 Hz i-frame state machine."""

    def __init__(
        self,
        look: Look = Look.BLINK,
        duration_ticks: int = 90,
        hit_stop_ticks: int = 4,
        sprite_width: int = 32,
        sprite_height: int = 32,
        initial_state: Optional[SpriteState] = None,
    ) -> None:
        self.look = look
        self.duration_ticks = duration_ticks
        self.hit_stop_ticks = hit_stop_ticks
        self.sprite_width = sprite_width
        self.sprite_height = sprite_height
        self.sprite: SpriteState = initial_state.copy() if initial_state else SpriteState()
        self._saved: Optional[SpriteState] = None
        self.k: int = -1
        self.paused: bool = False

    @property
    def is_invincible(self) -> bool:
        return self.k >= 0

    def hit(self) -> bool:
        """Attempt to apply a hit. Returns True if damage should be applied."""
        if self.is_invincible:
            return False
        if self.look == Look.NONE or self.duration_ticks <= 0:
            return True
        self._saved = self.sprite.copy()
        self.k = 0
        if self.hit_stop_ticks > 0:
            self.paused = True
        self._show()
        return True

    def tick(self) -> None:
        """Advance one physics tick. Must be called BEFORE damage checks."""
        if self.k < 0:
            return
        self.k += 1
        if self.hit_stop_ticks > 0 and self.k == self.hit_stop_ticks:
            self.paused = False
        if self.k >= self.duration_ticks:
            self.k = -1
        self._show()

    def _show(self) -> None:
        assert self._saved is not None
        if self.k >= 0:
            self.sprite = compute_look_frame(
                self.look,
                self.k,
                self._saved,
                width=self.sprite_width,
                height=self.sprite_height,
                duration_ticks=self.duration_ticks,
            )
        else:
            self.sprite = self._saved.copy()
