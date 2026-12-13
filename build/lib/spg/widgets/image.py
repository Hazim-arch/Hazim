from __future__ import annotations
from collections.abc import Callable
import io
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

import pygame as py
from pygame import gfxdraw

from spg.core.renderable import Renderable
from spg.widgettypes import W, resolve_pos, resolve_color
from spg.logger import dev
from spg.context import ctx


def _parse_svg_color(raw: str | None, theme_color: py.Color | None) -> py.Color | None:
    if not raw or raw.strip().lower() == "none":
        return None
    val = raw.strip()
    if val == "currentColor":
        return theme_color if theme_color is not None else py.Color(255, 255, 255)
    if val.startswith("#"):
        hex_str = val.lstrip("#")
        if len(hex_str) == 3:
            hex_str = "".join(c * 2 for c in hex_str)
        return py.Color(f"#{hex_str}")
    try:
        return py.Color(val)
    except ValueError:
        return theme_color


def parse_svg(source: str | Path) -> dict[str, Any]:
    path = Path(source) if not str(source).lstrip().startswith("<") else None
    xml_text = path.read_text(encoding="utf-8") if (path and path.exists()) else str(source)
    root = ET.fromstring(xml_text)

    vb_raw = root.attrib.get("viewBox")
    if vb_raw:
        parts = [float(x) for x in re.split(r"[\s,]+", vb_raw.strip()) if x]
        vb = (parts[0], parts[1], parts[2], parts[3])
    else:
        w = float(re.sub(r"[^\d.]", "", root.attrib.get("width", "24")) or 24)
        h = float(re.sub(r"[^\d.]", "", root.attrib.get("height", "24")) or 24)
        vb = (0.0, 0.0, w, h)

    shapes = []
    for elem in root.iter():
        tag = elem.tag.split("}")[-1]
        if tag in ("line", "rect", "circle", "ellipse", "polygon", "polyline"):
            shapes.append({"type": tag, "attrib": dict(elem.attrib)})

    return {"viewBox": vb, "shapes": shapes}


class Image(Renderable):
    widget_type = W.IMAGE

    def __init__(self, uid, path: str | Path, size=None, pos=(0, 0), *,
                 smooth: bool = True, callback: Callable | None = None,
                 color: Any | None = None):
        self.uid = uid
        self.path = path
        self.callback = callback if callable(callback) else None
        self.smooth = smooth
        self._color = resolve_color(color) if color is not None else py.Color(255, 255, 255)
        
        self._raw_svg = None
        self._original = None
        self.shapes = []
        self.viewBox = (0, 0, 24, 24)

        path_str = str(path).strip()

        # 1. Determine if input is SVG (raw string or file) or standard raster image
        if path_str.startswith("<svg") or "<svg" in path_str:
            self._raw_svg = path_str
        elif Path(path).suffix.lower() == ".svg":
            try:
                self._raw_svg = Path(path).read_text(encoding="utf-8")
            except Exception as e:
                dev.warn("Image uid=%r could not read SVG file %r: %s", uid, path, e)
                self._raw_svg = path_str
        else:
            try:
                self._original = py.image.load(path_str).convert_alpha()
            except (py.error, FileNotFoundError) as e:
                dev.warn("Image uid=%r could not load %r: %s", uid, path, e)
                self._load_fallback(size)

        # 2. Parse SVG shapes if present
        if self._raw_svg:
            try:
                parsed = parse_svg(self._raw_svg)
                self.shapes = parsed["shapes"]
                self.viewBox = parsed["viewBox"]
            except Exception as e:
                dev.warn("Image uid=%r failed to parse SVG XML: %s", uid, e)

        # 3. Establish dimensions
        if self._original is not None:
            w, h = size if size else self._original.get_size()
        else:
            w, h = size if size else (24, 24)

        x, y = resolve_pos(pos, (w, h))
        super().__init__(uid, py.Rect(x, y, w, h))
        self._rescale()

    def _load_fallback(self, size):
        w, h = size if size else (40, 40)
        self._original = py.Surface((w, h), py.SRCALPHA)
        py.draw.rect(self._original, (180, 60, 60), (0, 0, w, h))
        py.draw.line(self._original, (255, 255, 255), (0, 0), (w, h), 2)
        py.draw.line(self._original, (255, 255, 255), (w, 0), (0, h), 2)

    @property
    def color(self) -> py.Color:
        return self._color

    @color.setter
    def color(self, value: Any) -> None:
        self._color = resolve_color(value)
        if self._raw_svg:
            self._rescale()

    text_color = color  # Compatible with Settings bindings

    def _rescale(self):
        w, h = max(1, int(self.rect.width)), max(1, int(self.rect.height))

        if self._raw_svg:
            # Render SVG shapes directly using Pygame
            surf = py.Surface((w, h), py.SRCALPHA)
            min_x, min_y, vb_w, vb_h = self.viewBox
            sx = w / vb_w if vb_w else 1.0
            sy = h / vb_h if vb_h else 1.0
            s_avg = (sx + sy) * 0.5

            def tx(val): return (val - min_x) * sx
            def ty(val): return (val - min_y) * sy

            for item in self.shapes:
                tag = item["type"]
                attr = item["attrib"]
                fill_col = _parse_svg_color(attr.get("fill"), self._color)
                if "fill" not in attr and "stroke" not in attr:
                    fill_col = self._color
                stroke_col = _parse_svg_color(attr.get("stroke"), self._color)
                stroke_w = max(1, round(float(attr.get("stroke-width", 1)) * s_avg))

                if tag == "line":
                    p1 = (tx(float(attr.get("x1", 0))), ty(float(attr.get("y1", 0))))
                    p2 = (tx(float(attr.get("x2", 0))), ty(float(attr.get("y2", 0))))
                    if stroke_col:
                        if stroke_w == 1:
                            py.draw.aaline(surf, stroke_col, p1, p2)
                        else:
                            py.draw.line(surf, stroke_col, p1, p2, stroke_w)
                elif tag == "rect":
                    rx, ry = tx(float(attr.get("x", 0))), ty(float(attr.get("y", 0)))
                    rw, rh = float(attr.get("width", 0)) * sx, float(attr.get("height", 0)) * sy
                    r_obj = py.Rect(round(rx), round(ry), round(rw), round(rh))
                    if fill_col:
                        py.draw.rect(surf, fill_col, r_obj)
                    if stroke_col:
                        py.draw.rect(surf, stroke_col, r_obj, stroke_w)
                elif tag == "circle":
                    cx, cy = round(tx(float(attr.get("cx", 0)))), round(ty(float(attr.get("cy", 0))))
                    r = round(float(attr.get("r", 0)) * s_avg)
                    if r > 0:
                        if fill_col:
                            gfxdraw.aacircle(surf, cx, cy, r, fill_col)
                            gfxdraw.filled_circle(surf, cx, cy, r, fill_col)
                        if stroke_col:
                            py.draw.circle(surf, stroke_col, (cx, cy), r, stroke_w)
                elif tag in ("polygon", "polyline"):
                    raw_pts = re.split(r"\s+", attr.get("points", "").strip())
                    pts = []
                    for pair in raw_pts:
                        if "," in pair:
                            px, py_val = pair.split(",", 1)
                            pts.append((tx(float(px)), ty(float(py_val))))
                    if len(pts) >= 2:
                        closed = tag == "polygon"
                        if closed and fill_col and len(pts) >= 3:
                            int_pts = [(round(x), round(y)) for x, y in pts]
                            gfxdraw.aapolygon(surf, int_pts, fill_col)
                            gfxdraw.filled_polygon(surf, int_pts, fill_col)
                        if stroke_col:
                            py.draw.lines(surf, stroke_col, closed, pts, stroke_w)
            self.surface = surf
        else:
            fn = py.transform.smoothscale if self.smooth else py.transform.scale
            if self._original is not None:
                self.surface = fn(self._original, (w, h))

    def resize(self, size):
        self.rect.size = size
        self._rescale()

    def handle_event(self, event: py.event.Event) -> None:
        if not self.enabled:
            return
        if (event.type == py.MOUSEBUTTONDOWN
                and event.button == 1
                and self.rect.collidepoint(event.pos)
                and self.callback is not None):
            dev.debug("Image uid=%r clicked", self.uid)
            self.callback()

    def draw(self, screen=None) -> None:
        if screen is None:
            screen = ctx.window
        if self.surface is None:
            return
        final_surf = self.apply_rounded_corners(self.surface)
        screen.blit(final_surf, self.rect.topleft)