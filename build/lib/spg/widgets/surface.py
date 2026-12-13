from __future__ import annotations
from spg.core.renderable import Renderable
from spg.widgettypes import W, resolve_pos, resolve_size
from spg.context import ctx
import pygame as py

class Surface(Renderable):
    widget_type = W.SURFACE
    
    def __init__(self, uid, size=(100, 100), pos=(100, 100), color=(100, 100, 100)):
        # Resolve size and position using spg framework standards
        resolved_size = resolve_size(size)
        resolved_pos = resolve_pos(pos, resolved_size)
        
        # Create the Pygame surface
        self.Surface = py.surface.Surface(resolved_size)
        self.color = color
        
        # Construct rect (x, y, w, h) for Renderable
        rect = py.Rect(resolved_pos[0], resolved_pos[1], resolved_size[0], resolved_size[1])
        
        super().__init__(uid, rect, self.Surface)

    def draw(self, screen=None):
        if screen is None:
            screen = ctx.window
        # 1. Update the internal surface content
        self.Surface.fill(self.color)
        
        # 2. CRITICAL: Blit (draw) the surface onto the main window screen at its rect position!
        screen.blit(self.Surface, self.rect)

    @property
    def fill(self):
        return self.color

    @fill.setter
    def fill(self, new_fill: tuple[int, int, int]):
        self.color = new_fill