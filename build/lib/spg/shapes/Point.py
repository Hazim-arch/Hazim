from spg.core.renderable import Renderable
from spg.widgettypes import resolve_pos, resolve_size
from spg.context import ctx
import pygame as py

class ShapePoint(Renderable):
    def __init__(self, uid, pos=("center", "center"), radius=6, color=(255, 255, 255), draw_duration=0.5, **kwargs):
        self.uid = uid
        self.target_radius = radius
        self._current_radius = 0.0
        self.color = color
        
        self.draw_progress = 0.0
        self.draw_duration = max(0.001, draw_duration)
        self.is_animating_in = True

        self.points: list[py.Vector2] = []
        
        size = radius * 2
        w, h = resolve_size((size, size))
        x, y = resolve_pos(pos, (w, h))
        super().__init__(uid, py.Rect(x, y, w, h))
        self.bake()

    def update(self, dt: float) -> None:
        super().update(dt)
        if self.is_animating_in:
            self.draw_progress += dt / self.draw_duration
            if self.draw_progress >= 1.0:
                self.draw_progress = 1.0
                self.is_animating_in = False
            
            # Ease-out scale effect
            self._current_radius = self.target_radius * self.draw_progress
            self.bake()

    def bake(self) -> None:
        size = self.rect.width
        surface = py.Surface((size, size), py.SRCALPHA)
        center = size // 2
        
        if self._current_radius > 0:
            py.draw.circle(surface, self.color, (center, center), int(self._current_radius))
            py.draw.circle(surface, (40, 90, 180), (center, center), int(self._current_radius), width=1)
            
        self._baked = surface
        self._dirty = False

    def draw(self, screen=None) -> None:
        if screen is None:
            screen = ctx.window
        if self._dirty or self._baked is None:
            self.bake()
            alpha = getattr(self, "_alpha", 255)
            if alpha < 255:
                faded = self._baked.copy()
                faded.set_alpha(alpha)
                screen.blit(faded, self.rect.topleft)
            else:
                screen.blit(self._baked, self.rect.topleft)