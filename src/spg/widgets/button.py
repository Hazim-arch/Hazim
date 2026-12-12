from __future__ import annotations

from collections.abc import Callable
from typing import Any

import pygame as py

from spg.logger import dev
from spg.widgets.label import Label
from spg.widgettypes import ColorSpec, PosSpec, SizeSpec, W


class Button(Label):
    widget_type: W = W.BUTTON

    def __init__(
        self,
        uid: str,
        text: str = "",
        function: Callable[[], Any] | None = None,
        size: SizeSpec = (120, 40),
        pos: PosSpec = (0, 0),
        **kwargs: Any,
    ) -> None:
        self.uid: str = uid
        super().__init__(uid, text=text, size=size, pos=pos, **kwargs)

        self.callback: Callable[[], Any] | None = function
        if function is not None and not callable(function):
            dev.warning(
                "Button uid=%r given non-callable callback %r", uid, function
            )
            self.callback = None

        # Initialize highlighting attributes so they exist before .highlight() is called
        self.highlighting: bool = False
        self.highlighting_color: ColorSpec | None = None
        self._default_bg_color: ColorSpec | None = self.bg_color

    def handle_event(self, event: py.event.Event) -> None:
        if not self.enabled:
            return

        if event.type == py.MOUSEBUTTONDOWN and event.button == 1:
            if self.rect.collidepoint(event.pos):
                if self.highlighting and self.highlighting_color is not None:
                    self._default_bg_color = self.bg_color
                    self.bg_color = self.highlighting_color

                if self.callback is not None:
                    dev.debug("Button uid=%r fired", self.uid)
                    self.callback()

        elif event.type == py.MOUSEBUTTONUP and event.button == 1:
            if self.highlighting:
                self.bg_color = self._default_bg_color

    def on_click(self, fn: Callable[[], Any]) -> Button:
        """Chainable alternative to the function arg."""
        self.callback = fn
        return self

    def highlight(self, color: ColorSpec) -> Button:
        """Enables click-highlighting and returns self for method chaining."""
        self.highlighting_color = color
        self.highlighting = True
        return self