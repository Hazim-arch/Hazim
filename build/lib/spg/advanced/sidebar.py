from __future__ import annotations

import pygame as py

from spg.widgets.bar import Bar
from spg.widgettypes import W, SizeSpec, resolve_size
from spg.context import ctx


class Sidebar(Bar):
    widget_type = W.SIDEBAR
    THICKNESS = 20
    HANDLE_MIN = 20

    def __init__(self, uid, pos=(0, 0), size=(THICKNESS, 300),
                 color=(30, 30, 40),
                 handle_color=(100, 100, 120),
                 handle_round=6):
        super().__init__(uid, size=size, pos=pos, color=color)
        self.handle_color = tuple(handle_color)[:3]
        self.handle_round = handle_round
        self.content_height = size[1]
        self.scroll_ratio = 0.0
        self._dragging = False
        self._drag_offset = 0
        self.handle_rect = py.Rect(
            self.rect.x, self.rect.y,
            self.rect.width, max(self.HANDLE_MIN, int(size[1] * 0.2)),
        )
        self._recompute_handle()

    # --- public ----------------------------------------------------------

    def attach_content(self, content_height: int) -> None:
        """Tell the sidebar how tall its scrollable content is."""
        self.content_height = max(content_height, self.viewport_height)
        self._recompute_handle()

    @property
    def viewport_height(self) -> int:
        return self.rect.height

    @property
    def scroll_y(self) -> int:
        return int(self.scroll_ratio *
                   max(0, self.content_height - self.viewport_height))

    # --- internals -------------------------------------------------------

    def _recompute_handle(self) -> None:
        if self.content_height <= self.viewport_height:
            self.handle_rect.height = self.rect.height
            self.scroll_ratio = 0.0
        else:
            ratio = self.viewport_height / self.content_height
            self.handle_rect.height = max(
                self.HANDLE_MIN, int(self.rect.height * ratio)
            )
        self._sync_handle_y()

    def _sync_handle_y(self) -> None:
        track = self.rect.height - self.handle_rect.height
        if track <= 0:
            self.handle_rect.y = self.rect.y
            return
        self.handle_rect.y = self.rect.y + int(self.scroll_ratio * track)

    def _clamp_and_ratio(self) -> None:
        top = self.rect.y
        bottom = self.rect.bottom - self.handle_rect.height
        self.handle_rect.y = max(top, min(self.handle_rect.y, bottom))
        track = self.rect.height - self.handle_rect.height
        if track > 0:
            self.scroll_ratio = (self.handle_rect.y - self.rect.y) / track

    # --- lifecycle -------------------------------------------------------

    def handle_event(self, event) -> None:
        if event.type == py.MOUSEBUTTONDOWN and event.button == 1:
            if self.handle_rect.collidepoint(event.pos):
                self._dragging = True
                self._drag_offset = event.pos[1] - self.handle_rect.y
            elif self.rect.collidepoint(event.pos):
                self.handle_rect.centery = event.pos[1]
                self._clamp_and_ratio()
        elif event.type == py.MOUSEBUTTONUP and event.button == 1:
            self._dragging = False
        elif event.type == py.MOUSEMOTION and self._dragging:
            self.handle_rect.y = event.pos[1] - self._drag_offset
            self._clamp_and_ratio()
        elif event.type == py.MOUSEWHEEL:
            if self.rect.collidepoint(py.mouse.get_pos()):
                self.scroll_ratio -= event.y * 0.05
                self.scroll_ratio = max(0.0, min(1.0, self.scroll_ratio))
                self._sync_handle_y()

    def resize(self, size: SizeSpec) -> None:
        _w, h = resolve_size(size)
        self.rect.height = h
        self.rect.width = self.THICKNESS
        self._recompute_handle()
        self._reposition()
        self.bake()

    def draw(self, screen=None) -> None:
        if screen is None:
            screen = ctx.window
        super().draw(screen)
        py.draw.rect(screen, self.handle_color, self.handle_rect,
                     border_radius=self.handle_round)

    def draw_overlay(self, screen: py.Surface) -> None:
        super().draw_overlay(screen)