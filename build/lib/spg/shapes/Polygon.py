import math
import pygame as py
from spg.core.renderable import Renderable
from spg.widgettypes import resolve_pos, resolve_size
from spg.context import ctx

class ShapePolygon(Renderable):
    def __init__(self, uid, sides=3, radius=80, pos=("center", "center"), fill=None, outline_color=(0, 210, 255), outline_width=3, draw_duration=1.0, **kwargs):
        self.uid = uid
        self._sides = max(3, sides)
        self.radius = radius
        self.fill = fill
        self.outline_color = outline_color
        self.outline_width = outline_width
        
        # Custom points override list for vertex dragging
        self._custom_points = None
        
        # Birth animation variables
        self.draw_progress = 0.0  # Goes from 0.0 to 1.0
        self.draw_duration = draw_duration
        self.is_animating_in = True
        
        w, h = resolve_size((radius * 2, radius * 2))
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
            self.bake()  # Re-render every frame during birth animation

    def bake(self) -> None:
        size = self.rect.width
        if getattr(self, "_baked", None) is None or self._baked.get_size() != (size, size):
            self._baked = py.Surface((size, size), py.SRCALPHA)
        else:
            self._baked.fill((0, 0, 0, 0))
        surface = self._baked
        center = size // 2
        
        # Properly check and use custom points if they exist
        if self._custom_points and len(self._custom_points) == self._sides:
            all_points = [(p.x - self.rect.x, p.y - self.rect.y) for p in self._custom_points]
        else:
            all_points = []
            for i in range(self._sides):
                angle = (i * 2 * math.pi / self._sides) - (math.pi / 2)
                px = center + int(self.radius * math.cos(angle))
                py_coord = center + int(self.radius * math.sin(angle))
                all_points.append((px, py_coord))
            
        if len(all_points) >= 3 and self.draw_progress > 0:
            # Determine how many full vertices to draw based on progress
            total_edges = len(all_points)
            current_edge_float = self.draw_progress * total_edges
            completed_edges = int(current_edge_float)
            fraction = current_edge_float - completed_edges
            
            # Build partial point list for progressive drawing
            render_points = all_points[:completed_edges + 1]
            
            if completed_edges < total_edges and len(render_points) >= 2:
                # Interpolate the final active line segment
                p1 = all_points[completed_edges - 1] if completed_edges > 0 else all_points[-1]
                p2 = all_points[completed_edges % total_edges]
                interpolated_x = p1[0] + (p2[0] - p1[0]) * fraction
                interpolated_y = p1[1] + (p2[1] - p1[1]) * fraction
                render_points[-1] = (int(interpolated_x), int(interpolated_y))
            
            # Draw outline progressively
            if len(render_points) >= 2:
                py.draw.lines(surface, self.outline_color, False, render_points, width=self.outline_width)
                
            if self.draw_progress >= 1.0:
                pts = all_points + [all_points[0]]
                py.draw.lines(surface, self.outline_color, False, pts, width=self.outline_width)
            elif len(render_points) >= 2:
                py.draw.lines(surface, self.outline_color, False, render_points, width=self.outline_width)
                        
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

    @property
    def points(self) -> list[py.Vector2]:
        if self._custom_points and len(self._custom_points) == self._sides:
            return self._custom_points
        
        cx, cy = self.rect.center
        pts = []
        for i in range(self._sides):
            angle = (i * 2 * math.pi / self._sides) - (math.pi / 2)
            pts.append(py.Vector2(
                cx + self.radius * math.cos(angle),
                cy + self.radius * math.sin(angle),
            ))
        return pts

    @points.setter
    def points(self, new_points):
        self._custom_points = list(new_points)
        self._dirty = True
        self.bake()