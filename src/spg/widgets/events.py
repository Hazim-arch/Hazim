from __future__ import annotations
from collections.abc import Callable
from threading import Thread

import pygame as py

from spg.logger import dev


class Event:
    def __init__(self, uid: str = "event"):
        self.uid = uid

    @staticmethod
    def on_mouse_down(event: py.event.Event, callback: Callable) -> bool:
        if event.type == py.MOUSEBUTTONDOWN and event.button == 1:
            if callable(callback):
                callback()
            return True
        return False

    @staticmethod
    def on_click(event: py.event.Event, widget, callback: Callable) -> bool:
        if (event.type == py.MOUSEBUTTONDOWN
                and event.button == 1
                and widget.rect.collidepoint(event.pos)):
            if callable(callback):
                callback()
            return True
        return False

    @staticmethod
    def after(seconds: float, callback: Callable) -> None:
        """Call `callback` after `seconds` on a daemon thread. Fire-and-forget."""
        def _run():
            import time
            time.sleep(max(0.0, seconds))
            try:
                callback()
            except Exception as e:
                dev.error("Event.after callback failed: %s", e)
        Thread(target=_run, daemon=True).start()