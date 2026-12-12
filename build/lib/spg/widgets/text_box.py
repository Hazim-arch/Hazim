from __future__ import annotations

from collections.abc import Callable
from typing import Any

import pygame as py

from spg.logger import dev
from spg.widgets.label import Label
from spg.widgettypes import ColorSpec, PosSpec, SizeSpec, W, resolve_color


class TextBox(Label):
    widget_type: W = W.TEXT_BOX

    def __init__(
        self,
        uid: str,
        text: str = "",
        align: str = "center",
        size: SizeSpec = (200, 40),
        pos: PosSpec = (0, 0),
        *,
        on_submit: Callable[[str], Any] | None = None,
        placeholder: str = "",
        font: py.font.Font | None = None,
        text_color: ColorSpec | None = None,
        max_length: int = 64,
        **kwargs: Any,
    ) -> None:
        self.uid: str = uid
        self.placeholder: str = placeholder
        self.on_submit: Callable[[str], Any] | None = on_submit
        self.max_length: int = max_length
        self.active: bool = False
        self.DISABLE: bool = False
        self.input_highlight: bool = True
        self.new_color: tuple[int, int, int] = (0, 0, 0)
        super().__init__(
            uid,
            text=text,
            size=size,
            pos=pos,
            font=font,
            text_color=text_color,
            align=align,
            **kwargs,
        )

    # --- events ----------------------------------------------------------
    def handle_event(self, event: py.event.Event) -> None:
        if event.type == py.MOUSEBUTTONDOWN and event.button == 1:
            inside: bool = self.rect.collidepoint(event.pos)
            if inside and not self.active:
                self.active = True
                dev.debug("TextBox uid=%r focused", self.uid)
                if self.input_highlight and self.bg_color is not None:
                    c = resolve_color(self.bg_color)
                    self.new_color = (
                        min(255, c.r + 20),
                        min(255, c.g + 20),
                        min(255, c.b + 20),
                    )
                    self.animator.change_color("_bg_color", self.new_color, duration=0.2)

            elif not inside and self.active:
                self.active = False
                dev.debug("TextBox uid=%r unfocused", self.uid)
                if self.input_highlight and self.bg_color is not None:
                    c = resolve_color(self.bg_color)
                    self.new_color = (
                        max(0, c.r - 20),
                        max(0, c.g - 20),
                        max(0, c.b - 20),
                    )
                    self.animator.change_color("_bg_color", self.new_color, duration=0.2)

        if not self.active:
            return

        if not self.DISABLE:
            if event.type == py.KEYDOWN:
                mods: int = py.key.get_mods()
                if event.key == py.K_v and (mods & py.KMOD_CTRL):
                    try:
                        pasted_raw: bytes | None = py.scrap.get(py.SCRAP_TEXT)
                        if pasted_raw:
                            pasted_text: str = pasted_raw.decode(
                                "utf-8", errors="ignore"
                            ).rstrip("\x00")
                            self.text = (self.text + pasted_text)[: self.max_length]
                            self.bake()
                    except Exception as e:
                        dev.warning("Paste failed: %s", e)
                elif event.key == py.K_BACKSPACE:
                    self.text = self.text[:-1]
                    self.bake()
                elif event.key == py.K_RETURN:
                    self.active = False
                    if self.on_submit is not None:
                        self.on_submit(self.text)
                elif event.key == py.K_ESCAPE:
                    self.active = False
                elif event.unicode and len(self.text) < self.max_length:
                    if ord(event.unicode) >= 32:
                        self.text = self.text + event.unicode
                        self.bake()

    def get_input(self) -> str:
        return self.text

    def disable_input(self, enable: bool = True) -> None:
        self.DISABLE = enable

    def disable_input_highlight(self, enable: bool = False) -> None:
        self.input_highlight = enable
