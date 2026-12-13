from __future__ import annotations
import io
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

import pygame as py
from pygame import gfxdraw

try:
    import cairosvg
except ImportError:
    cairosvg = None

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
    """
    Parses an SVG file path or raw XML string into a structured dictionary
    usable by both SVGImage (process=True) and the PRISM Whiteboard.
    """
    path = Path(source) if not str(source).lstrip().startswith("<") else None
    xml_text = path.read_text(encoding="utf-8") if (path and path.exists()) else str(source)
    root = ET.fromstring(xml_text)

    # Extract viewBox (min_x, min_y, width, height)
    vb_raw = root.attrib.get("viewBox")
    if vb_raw:
        parts = [float(x) for x in re.split(r"[\s,]+", vb_raw.strip()) if x]
        vb = (parts[0], parts[1], parts[2], parts[3])
    else:
        w = float(re.sub(r"[^\d.]", "", root.attrib.get("width", "24")) or 24)
        h = float(re.sub(r"[^\d.]", "", root.attrib.get("height", "24")) or 24)
        vb = (0.0, 0.0, w, h)

    shapes: list[dict[str, Any]] = []
    for elem in root.iter():
        tag = elem.tag.split("}")[-1]
        if tag in ("line", "rect", "circle", "ellipse", "polygon", "polyline"):
            shapes.append({
                "type": tag,
                "attrib": dict(elem.attrib),
            })

    return {"viewBox": vb, "shapes": shapes, "xml": xml_text}


class SVGImage(Renderable):
    widget_type = W.IMAGE

    def __init__(
        self,
        uid: str,
        source: str | Path,
        size: tuple[int, int] = (24, 24),
        pos: tuple[int, int] = (0, 0),
        *,
        process: bool = True,
        color: Any | None = None,
    ) -> None:
        self.uid = uid
        self.source = source
        self.process = process
        self._color = resolve_color(color) if color is not None else py.Color(255, 255, 255)
        self.surface: py.Surface | None = None

        try:
            self.parsed = parse_svg(source)
            self.shapes = self.parsed["shapes"]
        except Exception as e:
            dev.warn("SVGImage uid=%r failed to parse %r: %s", uid, source, e)
            self.parsed = {"viewBox": (0.0, 0.0, 24.0, 24.0), "shapes": [], "xml": ""}
            self.shapes = []

        x, y = resolve_pos(pos, size)
        super().__init__(uid, py.Rect(x, y, size[0], size[1]))
        self.bake()

    # --- Theme & Geometry Properties (compatible with Settings.bind) -------

    @property
    def color(self) -> py.Color:
        return self._color

    @color.setter
    def color(self, value: Any) -> None:
        self._color = resolve_color(value)
        self.bake()

    text_color = color  # Alias for Settings bindings

    def resize(self, size: tuple[int, int]) -> None:
        self.rect.size = size
        self.bake()

    # --- Rendering Backends ------------------------------------------------

    def bake(self) -> None:
        w, h = max(1, int(self.rect.width)), max(1, int(self.rect.height))
        if self.process:
            self.surface = self._render_pygame(w, h)
        else:
            self.surface = self._render_cairosvg(w, h)

    def _render_pygame(self, w: int, h: int) -> py.Surface:
        """Native Pygame vector renderer using parsed XML primitives."""
        surf = py.Surface((w, h), py.SRCALPHA)
        min_x, min_y, vb_w, vb_h = self.parsed["viewBox"]
        sx = w / vb_w if vb_w else 1.0
        sy = h / vb_h if vb_h else 1.0
        s_avg = (sx + sy) * 0.5

        def tx(val: float) -> float:
            return (val - min_x) * sx

        def ty(val: float) -> float:
            return (val - min_y) * sy

        for item in self.shapes:
            tag = item["type"]
            attr = item["attrib"]

            fill_col = _parse_svg_color(attr.get("fill"), self._color)
            # SVG spec defaults fill to black if neither fill nor stroke is specified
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
                rx = tx(float(attr.get("x", 0)))
                ry = ty(float(attr.get("y", 0)))
                rw = float(attr.get("width", 0)) * sx
                rh = float(attr.get("height", 0)) * sy
                r_obj = py.Rect(round(rx), round(ry), round(rw), round(rh))
                if fill_col:
                    py.draw.rect(surf, fill_col, r_obj)
                if stroke_col:
                    py.draw.rect(surf, stroke_col, r_obj, stroke_w)

            elif tag == "circle":
                cx = round(tx(float(attr.get("cx", 0))))
                cy = round(ty(float(attr.get("cy", 0))))
                r = round(float(attr.get("r", 0)) * s_avg)
                if r > 0:
                    if fill_col:
                        gfxdraw.aacircle(surf, cx, cy, r, fill_col)
                        gfxdraw.filled_circle(surf, cx, cy, r, fill_col)
                    if stroke_col:
                        if stroke_w == 1:
                            gfxdraw.aacircle(surf, cx, cy, r, stroke_col)
                        else:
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
                        if stroke_w == 1:
                            py.draw.aalines(surf, stroke_col, closed, pts)
                        else:
                            py.draw.lines(surf, stroke_col, closed, pts, stroke_w)

        return surf

    def _render_cairosvg(self, w: int, h: int):
        """Converts SVG to PNG in memory via cairosvg (supports complex <path> tags)."""
        if cairosvg is None:
            dev.warn("cairosvg not installed; falling back to process=True for %r", self.uid)
            return self._render_pygame(w, h)

        xml_text = self.parsed["xml"]
        if not xml_text:
            return py.Surface((w, h), py.SRCALPHA)

        hex_c = f"#{self._color.r:02x}{self._color.g:02x}{self._color.b:02x}"
        xml_text = xml_text.replace("currentColor", hex_c)

        png_bytes = cairosvg.svg2png(
            bytestring=xml_text.encode("utf-8"),
            output_width=w,
            output_height=h,
        )
        if png_bytes is not None:
            return py.image.load(io.BytesIO(png_bytes)).convert_alpha()

    def draw(self, screen=None) -> None:
        if screen is None:
            screen = ctx.window
        if self.surface is not None:
            screen.blit(self.surface, self.rect.topleft)