from spg.core.renderable import Renderable
from spg.context import ctx
import pygame as py

class PolyLine(Renderable):
    def __init__(self, uid, points, color=(200, 200, 200),
                 width=2, closed=False, fill=False):
        if not points:
            points = [(0, 0)]
        int_pts = [(int(p[0]), int(p[1])) for p in points]
        xs = [p[0] for p in int_pts]
        ys = [p[1] for p in int_pts]
        rect = py.Rect(min(xs), min(ys),
                       max(1, max(xs) - min(xs)),
                       max(1, max(ys) - min(ys)))
        super().__init__(uid, rect)
        self.points = int_pts
        self.color = tuple(color)
        self.width = int(width)
        self.closed = bool(closed)
        self.fill = bool(fill)

    def draw(self, screen=None):
        if screen is None:
            screen = ctx.window
        if len(self.points) < 2:
            return
        if self.fill and self.closed:
            py.draw.polygon(screen, self.color, self.points)
        elif self.closed:
            py.draw.polygon(screen, self.color, self.points, self.width)
        else:
            py.draw.lines(screen, self.color, False, self.points, self.width)