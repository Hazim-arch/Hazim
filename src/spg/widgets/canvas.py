from __future__ import annotations

import pygame as py

from spg.core.renderable import Renderable
from spg.core.animation import Animator, Rect, Circle, Line
from spg.widgettypes import W, resolve_pos, resolve_size
from spg.context import ctx

class Canvas(Renderable):
    widget_type = W.CANVAS
    _font_cache: dict[tuple[str, int], py.font.Font] = {}

    def __init__(self, uid, size=(400, 300), pos=(0, 0), color=(255, 255, 255)):
        self.uid = uid
        self.bg_color = tuple(color)[:3]
        w, h = resolve_size(size)
        x, y = resolve_pos(pos, (w, h))
        super().__init__(uid, py.Rect(x, y, w, h))

        self.base_surface = py.Surface((w, h)).convert()
        self.base_surface.fill(self.bg_color)
        self.surface = py.Surface((w, h)).convert()

        # Custom animator: its animations render iteratively into self.surface
        self.shape_animator = Animator(self)

    # --- font ------------------------------------------------------------

    @classmethod
    def _font(cls, size: int = 20, name: str = "Arial") -> py.font.Font:
        key = (name, int(size))
        f = cls._font_cache.get(key)
        if f is None:
            if not py.font.get_init():
                py.font.init()
            try:
                f = py.font.SysFont(name, int(size))
            except Exception:
                f = py.font.Font(None, int(size))
            cls._font_cache[key] = f
        return f

    # --- base surface ----------------------------------------------------

    def redraw_base(self) -> None:
        self.base_surface.fill(self.bg_color)

    # --- direct drawing (Animated into shape_animator) -------------------

    def clear(self) -> None:
        self.redraw_base()
        self.shape_animator.clear()

    def line(self, start, end, color=(0, 0, 0), width: int = 2, duration: float = 0.5) -> None:
        anim = Line(target=self, start_pos=start, end_pos=end, color=color, duration=duration, width=width)
        self.shape_animator.add(anim)

    def rectangle(self, r: py.Rect, color=(0, 0, 0), width: int = 2, duration: float = 0.5) -> None:
        anim = Rect(target=self, top_left=r.topleft, bottom_right=r.bottomright, color=color, duration=duration, width=width)
        self.shape_animator.add(anim)

    def circle(self, center, radius: int, color=(0, 0, 0), width: int = 2, duration: float = 0.5) -> None:
        anim = Circle(target=self, center=center, radius=radius, color=color, duration=duration, width=width)
        self.shape_animator.add(anim)

    def triangle(self, a, b, c, color=(0, 0, 0), width: int = 2, duration: float = 0.5) -> None:
        from spg.core.animation import Triangle
        self.shape_animator.add(Triangle(self, a, b, c, color, duration, width))

    def polyline(self, points, color=(0, 0, 0), width: int = 2, duration: float = 0.5) -> None:
        from spg.core.animation import PolyLine
        self.shape_animator.add(PolyLine(self, points, color, duration, width))

    def polygon(self, center, radius, sides=5, color=(0, 0, 0), width: int = 2, duration: float = 0.5) -> None:
        from spg.core.animation import Polygon
        self.shape_animator.add(Polygon(self, center, radius, sides, color, duration, width))

    def latex(self, surface: py.Surface, pos=(0, 0), duration: float = 1.0) -> None:
        from spg.core.animation import MathTexWrite
        anim = MathTexWrite(target=self, surface=surface, pos=pos, duration=duration)
        self.shape_animator.add(anim)

    def blit(self, other: py.Surface, pos=(0, 0)) -> None:
        self.base_surface.blit(other, pos)

    def text(self, message, pos=(0, 0), color=(0, 0, 0), size: int = 20,
             font: str = "Arial", *, center: bool = False,
             anchor: str = "topleft") -> py.Rect:
        if not message:
            return py.Rect(pos, (0, 0))
        surf = self._font(size, font).render(str(message), True, tuple(color)[:3])
        r = surf.get_rect()
        if center:
            r.center = pos
        else:
            setattr(r, anchor, pos)
        self.base_surface.blit(surf, r.topleft)
        return r

    # --- grid ------------------------------------------------------------

    def grids(self, square_size=(40, 40), color=(200, 200, 200),
              width: int = 1, *, center: bool = True,
              axis_color=None, axis_width: int = 2) -> None:
        if isinstance(square_size, int):
            cw = ch = square_size
        else:
            cw, ch = square_size
        cw, ch = max(1, int(cw)), max(1, int(ch))

        w, h = self.base_surface.get_size()
        sx = (w // 2) % cw if center else 0
        sy = (h // 2) % ch if center else 0

        x = sx
        while x <= w:
            py.draw.line(self.base_surface, color, (x, 0), (x, h), width)
            x += cw
        y = sy
        while y <= h:
            py.draw.line(self.base_surface, color, (0, y), (w, y), width)
            y += ch

        if axis_color is not None:
            cx, cy = w // 2, h // 2
            py.draw.line(self.base_surface, axis_color, (cx, 0), (cx, h), axis_width)
            py.draw.line(self.base_surface, axis_color, (0, cy), (w, cy), axis_width)

    # --- lifecycle -------------------------------------------------------

    def resize(self, size) -> None:
        if isinstance(size, tuple):
            w, h = size
        else:
            from spg.context import ctx
            if not ctx.has_app:
                raise RuntimeError("Canvas.resize requires tuple size or active App")
            w, h = ctx.size
        w, h = max(1, int(w)), max(1, int(h))
        old_base = self.base_surface
        self.rect.width, self.rect.height = w, h
        self.base_surface = py.Surface((w, h)).convert()
        self.base_surface.fill(self.bg_color)
        self.base_surface.blit(old_base, (0, 0))
        self.surface = py.Surface((w, h)).convert()

    def update(self, dt: float) -> None:
        super().update(dt)               # updates parent layout / self.animator
        self.shape_animator.update(dt)   # ticks shape animations sequentially

    def draw(self, screen=None) -> None:
        if screen is None:
            screen = ctx.window
        # Step 1: Lay down the static base background / grids
        self.surface.blit(self.base_surface, (0, 0))
        # Step 2: Overlay active shape animations running inside canvas space
        self.shape_animator.render(self.surface)
        # Step 3: Draw the final composite canvas to the core display screen
        final_surf = self.apply_rounded_corners(self.surface)
        screen.blit(final_surf, self.rect.topleft)

    def draw_overlay(self, screen: py.Surface) -> None:
        super().draw_overlay(screen)
