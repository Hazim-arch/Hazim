from __future__ import annotations
from enum import Enum, auto

from numbers import Real
from spg.context import ctx
from typing import Union
import pygame as py

SizeSpec = Union[tuple[int, int], list[int], str]
PosSpec = Union[tuple[int, int], list[int], str]
ColorSpec = Union[tuple[int, int, int], tuple[int, int, int, int], str, py.Color]

class W(Enum):
    APP = auto(); WINDOW = auto(); EVENT = auto(); YAML = auto()
    LABEL = auto(); BUTTON = auto(); IMAGE = auto(); TEXT_BOX = auto()
    BAR = auto(); LAYOUT = auto(); HBOX = auto(); VBOX = auto()
    CANVAS = auto(); SIDEBAR = auto(); SEARCH_BAR = auto(); STATUS_HUD = auto()
    BAR_GRAPH = auto(); VIDEO = auto(); SURFACE = auto(); TABS = auto()


# Anchors: name -> (xf, yf) fraction of leftover space.
_ANCHORS = {
    "center":       (0.5, 0.5),
    "top":          (0.5, 0.0),
    "bottom":       (0.5, 1.0),
    "left":         (0.0, 0.5),
    "right":        (1.0, 0.5),
    "top left":     (0.0, 0.0),
    "top right":    (1.0, 0.0),
    "bottom left":  (0.0, 1.0),
    "bottom right": (1.0, 1.0),
}

def _coerce_pair(value, name: str) -> tuple[int, int]:
    if not isinstance(value, (tuple, list)) or len(value) != 2:
        raise TypeError(f"{name} must be a 2-tuple/list, got {value!r}")
    a, b = value
    if not isinstance(a, Real) or not isinstance(b, Real):
        raise TypeError(f"{name} must contain numbers, got {value!r}")
    a, b = float(a), float(b)
    return int(a), int(b)

def resolve_pos(pos, widget_size=(0, 0), screen: "py.Surface | None" = None, container=None) -> tuple[int, int]:
    if isinstance(pos, (tuple, list)):
        return _coerce_pair(pos, "pos")
    if not isinstance(pos, str):
        raise TypeError(f"pos must be str or tuple, got {type(pos).__name__}")

    key = pos.lower().strip()
    if key not in _ANCHORS:
        raise ValueError(
            f"unknown anchor {pos!r}. valid: {', '.join(_ANCHORS)}"
        )
    if container is None:
        if screen is not None:
            container = screen.get_size()
        elif ctx.has_app:
            container = ctx.size
        else:
            raise RuntimeError("resolve_pos requires container, screen, or active App")
    cw, ch = container
    ww, wh = widget_size
    leftover_x, leftover_y = cw - ww, ch - wh
    fx, fy = _ANCHORS[key]
    return int(leftover_x * fx), int(leftover_y * fy)

_SIZE_PRESETS = {
    "full":    (1.0, 1.0),
    "half":    (0.5, 0.5),
    "quarter": (0.25, 0.25),
}


def resolve_size(size, screen: "py.Surface | None" = None, container=None) -> tuple[int, int]:
    if isinstance(size, (tuple, list)):
        return _coerce_pair(size, "size")
    if not isinstance(size, str):
        raise TypeError(f"size must be str or tuple, got {type(size).__name__}")

    key = size.lower().strip()
    if key not in _SIZE_PRESETS:
        raise ValueError(
            f"unknown size preset {size!r}. valid: {', '.join(_SIZE_PRESETS)}"
        )
    if container is None:
        if screen is not None:
            container = screen.get_size()
        elif ctx.has_app:
            container = ctx.size
        else:
            raise RuntimeError("resolve_size requires container, screen, or active App")
    cw, ch = container
    fx, fy = _SIZE_PRESETS[key]
    return int(cw * fx), int(ch * fy)

def resolve_color(color, fallback: ColorSpec | None = None) -> py.Color:
    if isinstance(color, py.Color):
        return color

    if isinstance(color, str):
        # Normalize spaces/underscores/casing (e.g., "Dark Blue" or "dark_blue" -> "darkblue")
        normalized = color.strip().lower().replace(" ", "").replace("_", "")
    try:
        return py.Color(color)
    except (ValueError, TypeError) as exc:
        if fallback is not None:
            return py.Color(fallback)
        raise ValueError(f"Invalid color specification: {color!r}") from exc
    
def validate_uid(uid, taken: set) -> None:
    """Raise if uid is empty or already registered."""
    if not uid or not isinstance(uid, (str, int)):
        raise TypeError(f"uid must be a non-empty str or int, got {uid!r}")
    if uid in taken:
        raise ValueError(f"duplicate uid {uid!r}")