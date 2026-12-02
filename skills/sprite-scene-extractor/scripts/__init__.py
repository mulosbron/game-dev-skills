"""Reusable sprite extraction, cleanup, slicing, and compositing scripts."""

from .diff_analyzer import analyze_diff, propose_boxes
from .prop_extractor import cut_prop, extract_props_batch, load_rgb_float
from .scene_compositor import composite_scene
from .sheet_processor import slice_sprite_sheet
from .sprite_cleaner import clean_sprite, clean_manifest_batch

__all__ = [
    "analyze_diff",
    "propose_boxes",
    "cut_prop",
    "extract_props_batch",
    "load_rgb_float",
    "clean_sprite",
    "clean_manifest_batch",
    "slice_sprite_sheet",
    "composite_scene",
]
