from __future__ import annotations
import pygame as py
from spg.core.renderable import Renderable
from spg.context import ctx


class ShapeCircle(Renderable):
    def __init__(self, uid: str, center: tuple[int, int], radius: int, color=(255, 255, 255), width=2, fill=None, pos_center_align: bool = True):
        r = py.Rect(0, 0, radius * 2, radius * 2)
        r.center = center
        super().__init__(uid, r)
        self.center = py.Vector2(center)
        self.radius = radius
        self.color = color
        self.width = width
        self.fill = fill  # Can be a color tuple (R, G, B) or gradient dict if supported
        
        if pos_center_align:
            self.rect.center = center
        else:
            self.rect.topleft = center

    def update(self, dt: float) -> None:
        super().update(dt)
        # Keep center synced if rect is moved by an animation
        self.center = py.Vector2(self.rect.center)

    def draw(self, screen=None) -> None:
        if screen is None:
            screen = ctx.window
        cx, cy = int(self.center.x), int(self.center.y)
        
        # 1. Draw solid fill if provided
        if self.fill is not None:
            py.draw.circle(screen, self.fill, (cx, cy), self.radius, width=0)
            
        # 2. Draw outline border (if width > 0)
        if self.width > 0:
            py.draw.circle(screen, self.color, (cx, cy), self.radius, width=self.width)