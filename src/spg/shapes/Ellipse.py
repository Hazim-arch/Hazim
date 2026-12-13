from spg.core.renderable import Renderable
from spg.context import ctx
import pygame as py


class Ellipse(Renderable):
    def __init__(self, uid, center, radius_x, radius_y,
                 color=(200, 200, 200), width=2, fill=False):
        cx, cy = int(center[0]), int(center[1])
        rx = max(1, int(radius_x))
        ry = max(1, int(radius_y))
        super().__init__(uid, py.Rect(cx - rx, cy - ry, 2 * rx, 2 * ry))
        self.color = tuple(color)
        self.width = int(width)
        self.fill = bool(fill)

    def draw(self, screen=None):
        if screen is None:
            screen = ctx.window
        if self.fill:
            py.draw.ellipse(screen, self.color, self.rect, 0)
        else:
            py.draw.ellipse(screen, self.color, self.rect, self.width)