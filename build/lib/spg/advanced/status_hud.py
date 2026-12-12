"""StatusHUD — small FPS + widget-count overlay in the corner."""
from __future__ import annotations

from spg.context import ctx
from spg.widgets.label import Label
from spg.widgets.layout import HBox
from spg.widgettypes import W


class StatusHUD(HBox):
    widget_type = W.STATUS_HUD

    def __init__(self, uid: str = "status_hud", pos=(10, 10), spacing: int = 8):
        super().__init__(uid, pos=pos, spacing=spacing)

        self.fps = Label(f"{uid}_fps", "FPS: --",
                         size=(110, 24), pos=(0, 0),
                         color=(20, 20, 20), text_color=(230, 230, 230))
        self.count = Label(f"{uid}_count", "Widgets: --",
                           size=(140, 24), pos=(0, 0),
                           color=(20, 20, 20), text_color=(230, 230, 230))
        self.add(self.fps)
        self.add(self.count)

    def update(self, dt: float) -> None:
        super().update(dt)
        app = ctx._app   # avoid RuntimeError if no app yet
        if app is None:
            return
        self.fps.text = f"FPS: {app.clock.get_fps():.0f}"
        self.count.text = f"Widgets: {len(app.widgets)}"
        self.fps.bake()
        self.count.bake()