from __future__ import annotations

from collections.abc import Callable
from typing import Any

import pygame

from spg.widgets import Label
from spg.widgettypes import ColorSpec, PosSpec, SizeSpec, resolve_color


class FileDrop(Label):
    def __init__(
        self,
        uid: str,
        text: str = "Drop file here",
        align: str = "center",
        size: SizeSpec = (240, 80),
        pos: PosSpec = (0, 0),
        color: ColorSpec = (25, 25, 20),
        text_color: ColorSpec = (240, 240, 200),
        on_file_hover: Callable[[bool], Any] | None = None,
        on_file_dropped: Callable[[str], Any] | None = None,
    ) -> None:
        super().__init__(
            uid=uid,
            text=text,
            align=align,
            size=size,
            pos=pos,
            color=color,
            text_color=text_color,
            text_size=18,
        )
        self.on_file_hover: Callable[[bool], Any] | None = on_file_hover
        self.on_file_dropped: Callable[[str], Any] | None = on_file_dropped
        self.dropped_file_path: str | None = None
        self._base_color: pygame.Color = resolve_color(color)
        self._hover_color: pygame.Color = pygame.Color(
            min(255, self._base_color.r + 10),
            min(255, self._base_color.g + 10),
            min(255, self._base_color.b + 5),
        )
        self._is_hovered: bool = False

        self.add_outer_border((200, 180, 0), 1, 8)
        self.rounded(8)

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.MOUSEMOTION:
            hovered: bool = self.rect.collidepoint(event.pos)
            self.bg_color = self._hover_color if hovered else self._base_color
            if hovered != self._is_hovered:
                self._is_hovered = hovered
                if self.on_file_hover is not None:
                    self.on_file_hover(hovered)

        elif event.type == pygame.DROPFILE:
            if self.rect.collidepoint(pygame.mouse.get_pos()):
                self.dropped_file_path = event.file
                filename: str = event.file.replace("\\", "/").split("/")[-1]
                self.text = f"Loaded: {filename}"
                self.bake()

                if self.on_file_dropped is not None:
                    self.on_file_dropped(event.file)

    def get(self) -> str | None:
        return self.dropped_file_path
