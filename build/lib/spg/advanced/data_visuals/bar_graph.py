from __future__ import annotations
from typing import Union

import pygame as py

from spg.core.renderable import Renderable
from spg.widgettypes import W, resolve_pos, resolve_size, resolve_color, SizeSpec, PosSpec, ColorSpec
from spg.context import ctx

class BarGraph(Renderable):
    widget_type = W.BAR_GRAPH

    def __init__(self, uid: str, size: SizeSpec = "half", pos: PosSpec = "center", color: ColorSpec = (30, 30, 30, 220),
                 padding: int = 12, font_size: int = 14, max_val: float = 100.0, grid_color: ColorSpec = (60, 60, 60),
                 text_color: ColorSpec = (200, 200, 200)):
        
        self.uid = uid

        w, h = resolve_size(size)
        x, y = resolve_pos(pos, (w, h))
        super().__init__(uid, py.Rect(x, y, w, h))

        self.bg_color = resolve_color(color)
        self.grid_color = resolve_color(grid_color)
        self.text_color = resolve_color(text_color)
        self.padding = padding
        self.font = py.font.SysFont(None, font_size)
        self.max_val = float(max_val)
        self.bars: dict[str, dict] = {}

    # --- data ------------------------------------------------------------

    def add(self, label, color, value, placement: str = "bottom") -> None:
        self.bars[str(label)] = {
            "value": float(value),
            "color": tuple(color),
            "placement": placement,
        }

    def set_data(self, data: dict) -> None:
        self.bars = {}
        for k, v in data.items():
            if isinstance(v, dict):
                self.add(k, v.get("color", (100, 200, 255)),
                         v.get("value", 0.0),
                         v.get("placement", "bottom"))
            else:
                self.add(k, (100, 200, 255), v, "bottom")

    # --- size / position -------------------------------------------------

    def set_size(self, size: SizeSpec) -> None:
        self._size_spec = size
        w, h = resolve_size(size)
        self.rect.width, self.rect.height = w, h
        self._reflow_pos()

    def set_pos(self, pos: PosSpec) -> None:
        self._pos_spec = pos
        self._reflow_pos()

    def _reflow_pos(self) -> None:
        if isinstance(self._pos_spec, str):
            x, y = resolve_pos(self._pos_spec, self.size)
            self.rect.x, self.rect.y = x, y

    def resize(self, size):
        if isinstance(self._size_spec, str):
            w, h = resolve_size(self._size_spec)
        else:
            w, h = size
        self.rect.width, self.rect.height = max(1, int(w)), max(1, int(h))
        self._reflow_pos()

    # --- lifecycle -------------------------------------------------------

    def draw(self, screen=None) -> None:
        if screen is None:
            screen = ctx.window
        # Draw background with transparency support (RGBA)
        if len(self.bg_color) == 4 and self.bg_color[3] < 255:
            bg_surf = py.Surface((self.rect.width, self.rect.height), py.SRCALPHA)
            py.draw.rect(bg_surf, self.bg_color, bg_surf.get_rect(), border_radius=8)
            screen.blit(bg_surf, self.rect.topleft)
        else:
            py.draw.rect(screen, self.bg_color[:3], self.rect, border_radius=8)

        if not self.bars:
            return

        scale_max = self.max_val if self.max_val > 0 else 100.0
        n = len(self.bars)

        p = self.padding
        label_h = 20
        y_axis_w = 40  # Space allocated on the left for Y-axis labels

        avail_w = self.rect.width - p * 2 - y_axis_w - (p * (n - 1))
        bar_w = max(6, avail_w // max(1, n))
        avail_h = max(1, self.rect.height - p * 2 - label_h)

        # --- Draw Y-Axis Gridlines & Ticks (0, 25%, 50%, 75%, 100%) ---
        steps = 4
        for step in range(steps + 1):
            ratio = step / steps
            val_at_step = scale_max * ratio
            
            # Y position from bottom to top
            line_y = self.rect.bottom - p - label_h - int(avail_h * ratio)
            
            # Draw horizontal gridline
            start_x = self.rect.x + p + y_axis_w
            end_x = self.rect.right - p
            py.draw.line(screen, self.grid_color, (start_x, line_y), (end_x, line_y), 1)

            # Render Y-axis label
            lbl_txt = self.font.render(f"{int(val_at_step)}", True, self.text_color)
            lbl_rect = lbl_txt.get_rect(right=self.rect.x + p + y_axis_w - 6, centery=line_y)
            screen.blit(lbl_txt, lbl_rect)

        # --- Draw Bars & X-Axis Labels ---
        for i, (label, data) in enumerate(self.bars.items()):
            value = data["value"]
            color = data["color"]
            
            clamped_val = max(0.0, min(value, scale_max))
            bar_h = int((clamped_val / scale_max) * avail_h)
            
            bx = self.rect.x + p + y_axis_w + i * (bar_w + p)
            by = self.rect.bottom - p - label_h - bar_h

            # Draw bar with RGBA transparency support if needed
            if len(color) == 4 and color[3] < 255:
                bar_surf = py.Surface((bar_w, bar_h), py.SRCALPHA)
                py.draw.rect(bar_surf, color, bar_surf.get_rect(), border_radius=4)
                screen.blit(bar_surf, (bx, by))
            else:
                py.draw.rect(screen, color[:3], py.Rect(bx, by, bar_w, bar_h), border_radius=4)

            # X-axis category label
            txt = self.font.render(str(label), True, self.text_color)
            txt_rect = txt.get_rect(
                center=(bx + bar_w // 2, self.rect.bottom - 10)
            )
            screen.blit(txt, txt_rect)