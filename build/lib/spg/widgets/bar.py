from __future__ import annotations

from typing import Any, TypedDict

import pygame as py

from spg.logger import dev
from spg.widgets.label import Label
from spg.widgettypes import PosSpec, SizeSpec, W, resolve_size
from spg.context import ctx


class _BarEntry(TypedDict):
    widget: Any
    align: str
    padding: int


class Bar(Label):
    widget_type: W = W.BAR
    THICKNESS: int = 50

    def __init__(
        self,
        uid: str,
        first_item: Any | None = None,
        size: SizeSpec | str = (0, 50),
        pos: PosSpec = (0, 0),
        align: str = "left",
        **kwargs: Any,
    ) -> None:
        self.uid: str = uid
        self.items: list[_BarEntry] = []

        w, h = self._resolve_bar_size(size)
        super().__init__(uid, text="", size=(w, h), pos=pos, **kwargs)
        self.align: str = align

        if first_item is not None:
            self.add_item(first_item)

    def _resolve_bar_size(self, size: SizeSpec | str) -> tuple[int, int]:
        if isinstance(size, str):
            from spg.context import ctx

            try:
                cw, ch = ctx.size
            except RuntimeError:
                cw, ch = 800, 600
            key: str = size.lower().strip()
            if key == "top":
                return (cw, self.THICKNESS)
            if key == "bottom":
                return (cw, self.THICKNESS)
            if key == "left":
                return (self.THICKNESS, ch)
            if key == "right":
                return (self.THICKNESS, ch)
            dev.warn("unknown Bar size %r; using default", size)
            return (cw, self.THICKNESS)
        return resolve_size(size)

    # --- item management -------------------------------------------------

    def add_item(
        self, item: Any, align: str | None = None, padding: int = 0
    ) -> None:
        self.items.append(
            {
                "widget": item,
                "align": align or self.align,
                "padding": padding,
            }
        )
        self._reposition()

    def remove_item(self, item: Any) -> None:
        self.items = [e for e in self.items if e["widget"] is not item]
        self._reposition()

    # --- layout ----------------------------------------------------------

    def _reposition(self) -> None:
        horizontal: bool = self.rect.height <= self.rect.width
        if horizontal:
            left: int = self.rect.x
            right: int = self.rect.right
            centering: list[_BarEntry] = [
                e for e in self.items if e["align"] == "center"
            ]
            total: int = sum(e["widget"].rect.width for e in centering)
            center: int = self.rect.x + (self.rect.width - total) // 2
            for e in self.items:
                w: Any = e["widget"]
                w.rect.y = self.rect.y + e["padding"]
                if e["align"] == "left":
                    w.rect.x = left
                    left += w.rect.width
                elif e["align"] == "right":
                    w.rect.x = right - w.rect.width
                    right -= w.rect.width
                elif e["align"] == "center":
                    w.rect.x = center
                    center += w.rect.width
        else:
            top: int = self.rect.y
            bottom: int = self.rect.bottom
            for e in self.items:
                w = e["widget"]
                w.rect.x = self.rect.x + e["padding"]
                if e["align"] in ("top", "left"):
                    w.rect.y = top
                    top += w.rect.height
                elif e["align"] in ("bottom", "right"):
                    w.rect.y = bottom - w.rect.height
                    bottom -= w.rect.height
                elif e["align"] == "center":
                    w.rect.y = self.rect.y + (self.rect.height - w.rect.height) // 2

    # --- lifecycle -------------------------------------------------------

    def handle_event(self, event: py.event.Event) -> None:
        for e in self.items:
            e["widget"].handle_event(event)

    def update(self, dt: float) -> None:
        super().update(dt)
        for e in self.items:
            e["widget"].update(dt)

    def draw(self, screen=None) -> None:
        if screen is None:
            screen = ctx.window
        super().draw(screen)
        for e in self.items:
            e["widget"].draw(screen)

    def draw_overlay(self, screen: py.Surface) -> None:
        super().draw_overlay(screen)
        for e in self.items:
            e["widget"].draw_overlay(screen)

    def resize(self, size: SizeSpec) -> None:
        w, h = resolve_size(size)
        if self.rect.width > self.rect.height:
            self.rect.width = w
        else:
            self.rect.height = h
        self._reposition()
        self.bake()

    def children(self) -> list[Any]:
        return [e["widget"] for e in self.items]