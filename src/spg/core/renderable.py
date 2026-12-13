from __future__ import annotations
from typing import Optional
import pygame as py
from spg.core.animation import Animator
from spg.logger import dev
from spg.context import ctx


def _make_rounded_mask(width: int, height: int, radius: int, scale: int = 2) -> py.Surface:
    """Creates a smooth anti-aliased alpha mask surface using supersampling."""
    w, h = max(1, int(width)), max(1, int(height))
    r = max(0, min(int(radius), min(w, h) // 2))
    if r == 0:
        mask = py.Surface((w, h), py.SRCALPHA)
        mask.fill((255, 255, 255, 255))
        return mask

    sw, sh = w * scale, h * scale
    sr = r * scale
    big = py.Surface((sw, sh), py.SRCALPHA)
    py.draw.rect(big, (255, 255, 255, 255), py.Rect(0, 0, sw, sh), border_radius=sr)
    return py.transform.smoothscale(big, (w, h))


class Renderable:
    widget_type = None
    DEFAULT_SIZE = (100, 50)

    def __init__(self, uid, rect: Optional[py.Rect] = None,
                 surface: Optional[py.Surface] = None):
        self.uid = uid
        if rect is None:
            rect = surface.get_rect() if surface is not None else py.Rect(0, 0, *self.DEFAULT_SIZE)

        self.rect = rect
        self.surface = surface
        self.visible = True
        self.enabled = True
        self._dirty = True
        self._alpha: int = 255
        self._last_drawn_rect: py.Rect | None = None
        self.border_radius = 0
        self._rounded_mask: py.Surface | None = None
        self.animator = Animator(self)
        dev.debug("new %s uid=%r rect=%s", type(self).__name__, uid, tuple(rect))

        self._tooltip_text: str | None = None
        self._tooltip_widget = None
        self._tooltip_hover_time: float = 0.0
        self._tooltip_delay: float = 0.4
        self._tooltip_opts: dict = {
            "bg": (30, 35, 30),
            "fg": (220, 230, 220),
            "border": (0, 160, 80),
            "font_size": 12,
            "padding": 8,
            "radius": 6,
        }

    def rounded(self, radius: int = 0) -> "Renderable":
        """Applies a rounded corner radius to the widget. Chainable."""
        self.border_radius = max(0, int(radius))
        self._rounded_mask = None
        self._dirty = True
        if hasattr(self, "bake"):
            self.bake()
        return self

    def _get_rounded_surface(self) -> py.Surface | None:
        if self.surface is None:
            return None
        if self.border_radius <= 0:
            return self.surface

        w, h = self.surface.get_size()
        if self._rounded_mask is None or self._rounded_mask.get_size() != (w, h):
            self._rounded_mask = _make_rounded_mask(w, h, self.border_radius)

        # Copy so we don't permanently wipe out the underlying surface if radius changes later
        clipped = self.surface.copy()
        if clipped.get_alpha() is None and not (clipped.get_flags() & py.SRCALPHA):
            clipped = clipped.convert_alpha()
        clipped.blit(self._rounded_mask, (0, 0), special_flags=py.BLEND_RGBA_MIN)
        return clipped

    def apply_rounded_corners(self, surf: py.Surface) -> py.Surface:
        """Apply the widget's rounded corners to any surface. Efficient: reuses cached mask."""
        if self.border_radius <= 0:
            return surf
        w, h = surf.get_size()
        if self._rounded_mask is None or self._rounded_mask.get_size() != (w, h):
            self._rounded_mask = _make_rounded_mask(w, h, self.border_radius)
        clipped = surf.copy()
        if clipped.get_alpha() is None and not (clipped.get_flags() & py.SRCALPHA):
            clipped = clipped.convert_alpha()
        clipped.blit(self._rounded_mask, (0, 0), special_flags=py.BLEND_RGBA_MIN)
        return clipped

    # --- geometry shortcuts --
    @property
    def pos(self) -> tuple[int, int]:
        return (self.rect.x, self.rect.y)

    @pos.setter
    def pos(self, v) -> None:
        self.rect.x, self.rect.y = int(v[0]), int(v[1])
        self._dirty = True

    @property
    def size(self) -> tuple[int, int]:
        return (self.rect.width, self.rect.height)

    @size.setter
    def size(self, v) -> None:
        self.rect.width, self.rect.height = max(1, int(v[0])), max(1, int(v[1]))
        self._rounded_mask = None
        self._dirty = True

    @property
    def hovered(self) -> bool:
        return self.rect.collidepoint(py.mouse.get_pos())

    @property
    def tooltip(self) -> str | None:
        return self._tooltip_text

    @tooltip.setter
    def tooltip(self, text):
        self._tooltip_text = str(text) if text else None
        if not text:
            self._destroy_tooltip()

    def style_tooltip(self, *, delay=None, **style):
        if delay is not None:
            self._tooltip_delay = max(0.0, float(delay))
        self._tooltip_opts.update(style)
        if self._tooltip_widget is not None:
            self._destroy_tooltip()

    # --- lifecycle hooks --
    def handle_event(self, event: py.event.Event) -> None:
        pass

    def update(self, dt: float) -> None:
        self.animator.update(dt)
        self._tick_tooltip(dt)

    def draw(self, screen=None) -> None:
        if screen is None:
            screen = ctx.window
        if self.surface is None or not self.visible:
            return
        target_surf = self._get_rounded_surface()
        if target_surf is None:
            return
        if self._alpha < 255:
            # Never mutate the cached/underlying surface — work on a copy.
            target_surf = target_surf.copy()
            target_surf.set_alpha(self._alpha)
        screen.blit(target_surf, self.rect.topleft)

    def draw_overlay(self, screen: py.Surface) -> None:
        self.animator.render(screen)

    def resize(self, size: tuple[int, int]) -> None:
        self._rounded_mask = None

    def bake(self):
        pass

    def _destroy_tooltip(self):
        from spg import ctx as _ctx
        if self._tooltip_widget is not None:
            if self._tooltip_widget in _ctx.app.widgets:
                _ctx.app.remove(self._tooltip_widget)
            self._tooltip_widget = None
        self._tooltip_hover_time = 0.0

    def _tick_tooltip(self, dt: float):
        if not self._tooltip_text:
            return
        if not hasattr(self, "rect") or self.rect is None:
            return
        from spg import ctx as _ctx
        mouse = py.mouse.get_pos()
        if self.rect.collidepoint(mouse):
            self._tooltip_hover_time += dt
            if self._tooltip_hover_time >= self._tooltip_delay:
                if self._tooltip_widget is None:
                    self._tooltip_widget = Tooltip(self, self._tooltip_text)
                    _ctx.app.add(self._tooltip_widget)
                else:
                    self._tooltip_widget.follow_owner()
        else:
            self._destroy_tooltip()

class Tooltip(Renderable):
    def __init__(self, owner: "Renderable", text: str):
        opts = owner._tooltip_opts
        font = py.font.SysFont("Arial", opts["font_size"])
        tw, th = font.size(text)[0], font.get_height()
        w = tw + opts["padding"] * 2
        h = th + opts["padding"] * 2

        super().__init__(f"_tooltip_{id(owner)}", py.Rect(0, 0, w, h))

        self.owner = owner
        self.text = text
        self._font_size = opts["font_size"]
        self._bg = tuple(opts["bg"])
        self._fg = tuple(opts["fg"])
        self._border = tuple(opts["border"])
        self._padding = opts["padding"]
        self._radius = opts.get("radius", 6)
        self.follow_owner()

    def follow_owner(self):
        from spg import ctx as _ctx
        if not _ctx.has_app:
            return
        sw, sh = _ctx.size
        o = self.owner.rect
        x = o.centerx - self.rect.width // 2
        y = o.top - self.rect.height - 6
        if y < 4:
            y = o.bottom + 6
        x = max(4, min(sw - self.rect.width - 4, x))
        y = max(4, min(sh - self.rect.height - 4, y))
        self.rect.topleft = (x, y)

    def update(self, dt: float):
        # Override base — no recursion, just owner liveness + position
        from spg import ctx as _ctx
        if self.owner not in _ctx.app.widgets:
            if self in _ctx.app.widgets:
                _ctx.app.remove(self)
            return
        self.follow_owner()

    def draw(self, screen=None):
        if screen is None:
            screen = ctx.window
        py.draw.rect(screen, self._bg, self.rect, border_radius=self._radius)
        py.draw.rect(screen, self._border, self.rect, 1, border_radius=self._radius)
        font = py.font.SysFont("Arial", self._font_size)
        txt = font.render(self.text, True, self._fg)
        screen.blit(txt, (self.rect.x + self._padding, self.rect.y + self._padding))