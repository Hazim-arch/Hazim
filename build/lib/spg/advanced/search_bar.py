from __future__ import annotations
from typing import Optional, Callable

import pygame as py

from spg.core.renderable import Renderable
from spg.widgets.label import Label
from spg.widgets.text_box import TextBox
from spg.widgettypes import W, resolve_pos, resolve_size, resolve_color, PosSpec, SizeSpec, ColorSpec
from spg.context import ctx

class SearchBar(Renderable):
    widget_type = W.SEARCH_BAR

    def __init__(self, uid, pos=(0, 0), size=(300, 40),
                 placeholder: str = "Search...",
                 color=(40, 40, 45),
                 text_color=(250, 255, 255),
                 font=None,
                 on_search: Optional[Callable[[str], None]] = None):
        self.uid = uid
        w, h = size
        x, y = resolve_pos(pos, (w, h))
        super().__init__(uid, py.Rect(x, y, w, h))

        self.on_search = on_search if callable(on_search) else None
        self.results: list[Renderable] = []
        self.show_results = False
        self._spacing = 4

        self.bg = Label(f"{uid}_bg", "", size=(w, h), pos=(x, y), color=color)
        self.input = TextBox(
            f"{uid}_input", text="",
            pos=(x + 5, y + 5),
            size=(w - 10, h - 10),
            font=font,
            text_color=text_color,
            placeholder=placeholder,
            on_submit=self._submit,
        )

    # --- results ---------------------------------------------------------

    def add_result(self, widget):
        self.results.append(widget)
        self._reflow()
        from spg.context import ctx
        if ctx._app is not None:
            ctx._app.register(widget)
        return widget
    
    def clear_results(self) -> None:
        self.results.clear()

    def set_results_visible(self, visible: bool) -> None:
        self.show_results = bool(visible)

    def _reflow(self) -> None:
        y = self.rect.bottom + self._spacing
        for r in self.results:
            r.rect.x = self.rect.x
            r.rect.y = y
            y += r.rect.height + self._spacing

    def _submit(self, text: str) -> None:
        if self.on_search is not None:
            self.on_search(text)

    # --- App walk hook ---------------------------------------------------

    @property
    def children(self):
        return [self.bg, self.input, *self.results]

    # --- lifecycle -------------------------------------------------------

    def handle_event(self, event) -> None:
        super().handle_event(event)
        self.input.handle_event(event)
        if self.show_results:
            for r in self.results:
                r.handle_event(event)

    def update(self, dt: float) -> None:
        super().update(dt)
        self.input.update(dt)
        if self.show_results:
            for r in self.results:
                r.update(dt)

    def draw(self, screen=None) -> None:
        if screen is None:
            screen = ctx.window
        super().draw(screen)
        self.bg.draw(screen)
        self.input.draw(screen)
        if self.show_results:
            for r in self.results:
                r.draw(screen)

    def draw_overlay(self, screen: py.Surface) -> None:
        super().draw_overlay(screen)
        self.input.draw_overlay(screen)
        for r in self.results:
            r.draw_overlay(screen)

    def resize(self, size):
        self.rect.width, self.rect.height = size
        self.bg.rect = self.bg.rect.copy()
        self.bg.rect.width, self.bg.rect.height = size
        self.bg.bake()
        self.input.rect.x = self.rect.x + 5
        self.input.rect.y = self.rect.y + 5
        self.input.rect.width = self.rect.width - 10
        self.input.rect.height = self.rect.height - 10
        self.input.bake()
        self._reflow()