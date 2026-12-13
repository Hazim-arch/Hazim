from __future__ import annotations

import pygame as py

from spg.core.renderable import Renderable
from spg.widgettypes import PosSpec, W, resolve_pos
from spg.context import ctx


class _Box(Renderable):
    DEFAULT_SPACING: int = 10

    def __init__(
        self,
        uid: str,
        pos: PosSpec = (0, 0),
        spacing: int | None = None,
    ) -> None:
        self.uid: str = uid
        self._spacing: int = spacing if spacing is not None else self.DEFAULT_SPACING
        x, y = resolve_pos(pos)
        super().__init__(uid, py.Rect(x, y, 0, 0))
        self.children: list[Renderable] = []

    def add(self, child: Renderable) -> None:
        if child not in self.children:
            self.children.append(child)
            self.reposition()

    def remove(self, child: Renderable) -> None:
        if child in self.children:
            self.children.remove(child)
            self.reposition()

    def reposition(self) -> None:
        pass

    @property
    def spacing(self) -> int:
        return self._spacing

    @spacing.setter
    def spacing(self, v: int) -> None:
        self._spacing = int(v)
        self.reposition()

    def handle_event(self, event: py.event.Event) -> None:
        for c in self.children:
            c.handle_event(event)

    def update(self, dt: float) -> None:
        super().update(dt)
        for c in self.children:
            c.update(dt)

    def draw(self, screen=None) -> None:
        if screen is None:
            screen = ctx.window
        for c in self.children:
            c.draw(screen)

    def draw_overlay(self, screen: py.Surface) -> None:
        super().draw_overlay(screen)
        for c in self.children:
            c.draw_overlay(screen)

    @property
    def pos(self) -> tuple[int, int]:
        return (self.rect.x, self.rect.y)

    @pos.setter
    def pos(self, v: PosSpec) -> None:
        x, y = resolve_pos(v)
        self.rect.x, self.rect.y = x, y
        self._dirty = True
        self.reposition()


class HBox(_Box):
    widget_type: W = W.HBOX

    def reposition(self) -> None:
        x: int = self.rect.x
        y: int = self.rect.y
        max_height: int = 0
        total_width: int = 0

        for c in self.children:
            c.rect.x = x
            c.rect.y = y
            x += c.rect.width + self.spacing
            total_width += c.rect.width + self.spacing
            if c.rect.height > max_height:
                max_height = c.rect.height

        # Update container size dynamically
        self.rect.width = max(0, total_width - self.spacing)
        self.rect.height = max_height


class VBox(_Box):
    widget_type: W = W.VBOX

    def reposition(self) -> None:
        x: int = self.rect.x
        y: int = self.rect.y
        max_width: int = 0
        total_height: int = 0

        for c in self.children:
            c.rect.x = x
            c.rect.y = y
            y += c.rect.height + self.spacing
            total_height += c.rect.height + self.spacing
            if c.rect.width > max_width:
                max_width = c.rect.width

        # Update container size dynamically so it's not 0x0
        self.rect.width = max_width
        self.rect.height = max(0, total_height - self.spacing)
