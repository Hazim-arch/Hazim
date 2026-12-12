from __future__ import annotations
import pygame as py

from spg.logger import log, dev
from spg.widgettypes import W


class Window:
    widget_type = W.WINDOW

    DEFAULT_TITLE = "SPG"
    DEFAULT_SIZE = (800, 600)
    DEFAULT_BG = (40, 40, 40)

    _DESKTOP_PRESETS = {
        "fullscreen":  lambda dw, dh: (dw, dh),
        "maximized":   lambda dw, dh: (dw, dh),
        "half":        lambda dw, dh: (dw // 2, dh),
        "half left":   lambda dw, dh: (dw // 2, dh),
        "half right":  lambda dw, dh: (dw // 2, dh),
        "half top":    lambda dw, dh: (dw, dh // 2),
        "half bottom": lambda dw, dh: (dw, dh // 2),
    }

    def __init__(self, uid: str = "window", title: str | None = None,
                 size=None, bg=None):
        self.uid = uid
        py.init()
        py.display.set_caption(title or self.DEFAULT_TITLE)

        w, h = self._resolve_size(size)
        self._screen = py.display.set_mode((w, h), py.RESIZABLE)
        self._clock = py.time.Clock()
        self._bg = bg or self.DEFAULT_BG
        self.running = True
        self._screen.fill(self._bg)

        log.info("window %r opened  %dx%d", title or self.DEFAULT_TITLE, w, h)
        dev.debug("Window uid=%r resolved size=%dx%d", uid, w, h)

    def _resolve_size(self, size):
        if size is None:
            return self.DEFAULT_SIZE
        if isinstance(size, (tuple, list)) and len(size) == 2:
            return int(size[0]), int(size[1])
        if isinstance(size, str):
            key = size.lower().strip()
            if key in self._DESKTOP_PRESETS:
                sizes = py.display.get_desktop_sizes()
                dw, dh = sizes[0] if sizes else self.DEFAULT_SIZE
                return self._DESKTOP_PRESETS[key](dw, dh)
            dev.warn("unknown window size %r; using %s", size, self.DEFAULT_SIZE)
        return self.DEFAULT_SIZE

    # --- access ----------------------------------------------------------

    @property
    def size(self) -> tuple[int, int]:
        return self._screen.get_size()

    @property
    def width(self) -> int:  return self._screen.get_width()

    @property
    def height(self) -> int: return self._screen.get_height()

    @property
    def screen(self) -> py.Surface: return self._screen

    @property
    def clock(self) -> py.time.Clock: return self._clock

    @property
    def title(self) -> str:
        return py.display.get_caption()[0]

    @title.setter
    def title(self, value) -> None:
        py.display.set_caption(str(value))

    @property
    def bg(self):
        return self._bg

    @bg.setter
    def bg(self, color) -> None:
        self._bg = tuple(color)

    # --- lifecycle -------------------------------------------------------

    def fill(self, color=None) -> None:
        self._screen.fill(color or self._bg)

    def flip(self) -> None:
        py.display.flip()

    def close(self) -> None:
        py.quit()