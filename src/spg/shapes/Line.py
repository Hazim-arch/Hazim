from __future__ import annotations
import pygame as py
import math
from spg.core.renderable import Renderable
from spg.context import ctx


class ShapeLine(Renderable):
    def __init__(self, uid: str, center: tuple[int, int], length: int, color=(255, 255, 255), width=2, stop_rotation=False):
        super().__init__(uid)
        self.center = py.Vector2(center)
        self.length = length
        self.color = color
        self.width = width
        self.angle = 0.0
        self.speed = 1.0  # Default slow speed (sleeping / low processing)
        self.stop_rotation = stop_rotation
        
        # Bounding rect for layout and movement (translate/move_to)
        self.rect = py.Rect(center[0] - length, center[1] - length, length * 2, length * 2)

    def update(self, dt: float) -> None:
        super().update(dt)
        # Keep center synced if rect is moved by an animation
        self.center = py.Vector2(self.rect.center)

        if not self.stop_rotation:
        # Continuously update rotation angle based on current speed state
            self.angle += self.speed * dt
            self.angle %= (2 * math.pi)

    def draw(self, screen=None) -> None:
        if screen is None:
            screen = ctx.window
        # Calculate endpoints on both sides of the center (spanning the full diameter)
        start_x = self.center.x - self.length * math.cos(self.angle)
        start_y = self.center.y - self.length * math.sin(self.angle)
        
        end_x = self.center.x + self.length * math.cos(self.angle)
        end_y = self.center.y + self.length * math.sin(self.angle)
        
        py.draw.line(
            screen, 
            self.color, 
            (int(start_x), int(start_y)), 
            (int(end_x), int(end_y)), 
            self.width
        )