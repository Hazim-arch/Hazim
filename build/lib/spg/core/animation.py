from __future__ import annotations

import pygame as py
import math

class Animation:
    _bake_on_finish = False
    def __init__(self, target):
        self.target = target

    def update(self, dt: float) -> bool:
        return True

    def render(self, screen: py.Surface) -> None:
        pass

    def finish(self) -> None:
        if self._bake_on_finish:
            base = getattr(self.target, "base_surface", None)
            if base is not None:
                # Snap to the end state and render once more, into base.
                self.render(base)


def _fill_overlay(rect: py.Rect, color, alpha: int) -> py.Surface:
    s = py.Surface((rect.width, rect.height), py.SRCALPHA)
    s.fill((color[0], color[1], color[2], alpha))
    return s


# ---------------------------------------------------------------------------
# Fade — one-shot overlay that fades an alpha tint in or out
# ---------------------------------------------------------------------------

class Fade(Animation):
    def __init__(self, target, a0: float, a1: float, duration: float,
                 color=(0, 0, 0)):
        super().__init__(target)
        self.a0 = float(a0)
        self.a1 = float(a1)
        self.duration = max(0.001, duration)
        self.color = color
        self._t = 0.0

    def update(self, dt: float) -> bool:
        self._t += dt
        return self._t >= self.duration

    def render(self, screen: py.Surface) -> None:
        p = min(1.0, self._t / self.duration)
        a = self.a0 + (self.a1 - self.a0) * p
        if a <= 0.001:
            return
        r = self.target.rect
        if r.width <= 0 or r.height <= 0:
            return
        screen.blit(_fill_overlay(r, self.color, int(a * 255)), r.topleft)


# ---------------------------------------------------------------------------
# HoverHighlight — sticky tint that follows the hover state
# ---------------------------------------------------------------------------

class HoverHighlight(Animation):
    def __init__(self, target, color=(255, 255, 255),
                 max_alpha=0.35, speed=6.0):
        super().__init__(target)
        self.color = color
        self.max_alpha = max_alpha
        self.speed = speed
        self._a = 0.0

    def update(self, dt: float) -> bool:
        target = self.max_alpha if self.target.hovered else 0.0
        step = self.speed * dt * self.max_alpha
        if self._a < target:
            self._a = min(target, self._a + step)
        elif self._a > target:
            self._a = max(target, self._a - step)
        return False  # sticky

    def render(self, screen: py.Surface) -> None:
        if self._a <= 0.001:
            return
        r = self.target.rect
        screen.blit(_fill_overlay(r, self.color, int(self._a * 255)), r.topleft)


# ---------------------------------------------------------------------------
# Translate — ease-out lerp to a new position
# ---------------------------------------------------------------------------

class Translate(Animation):
    def __init__(self, target, to: tuple[int, int], duration: float = 0.3):
        super().__init__(target)
        self.start = py.Vector2(target.rect.topleft)
        self.end = py.Vector2(to)
        self.duration = max(0.001, duration)
        self._t = 0.0

    def update(self, dt: float) -> bool:
        self._t += dt
        p = min(1.0, self._t / self.duration)
        e = 1 - (1 - p) ** 3      # ease-out cubic
        self.target.rect.topleft = (
            int(self.start.x + (self.end.x - self.start.x) * e),
            int(self.start.y + (self.end.y - self.start.y) * e),
        )
        self.target._dirty = True
        return p >= 1.0


# ---------------------------------------------------------------------------
# Pulse — one-shot flash
# ---------------------------------------------------------------------------

class Pulse(Animation):
    def __init__(self, target, color=(255, 255, 255), duration: float = 0.15):
        super().__init__(target)
        self.color = color
        self.duration = max(0.001, duration)
        self._t = 0.0

    def update(self, dt: float) -> bool:
        self._t += dt
        return self._t >= self.duration

    def render(self, screen: py.Surface) -> None:
        p = self._t / self.duration
        a = int((1.0 - p) * 180)
        if a <= 0:
            return
        r = self.target.rect
        screen.blit(_fill_overlay(r, self.color, a), r.topleft)

# --------------------------------------------------------------------------- #
# Line
# --------------------------------------------------------------------------- #

class Line(Animation):
    _bake_on_finish = True
    def __init__(self, target, start_pos=(0, 0), end_pos=(0, 0), color=(255, 255, 255), duration: float = 0.15, width: int = 2):
        super().__init__(target)
        self.start_pos = py.Vector2(start_pos)
        self.end_pos = py.Vector2(end_pos)
        self.color = color
        self.duration = max(0.001, duration)
        self.width = width
        self._t = 0.0

    def update(self, dt: float) -> bool:
        self._t += dt
        return self._t >= self.duration

    def render(self, screen: py.Surface) -> None:
        p = min(1.0, self._t / self.duration)
        current_end = self.start_pos.lerp(self.end_pos, p)
        py.draw.line(screen, self.color, self.start_pos, current_end, self.width)

# --------------------------------------------------------------------------- #
# Rect (Fixed parameter assignments)
# --------------------------------------------------------------------------- #

class Rect(Animation):
    _bake_on_finish = True
    def __init__(self, target, top_left=(0,0), bottom_right=(0,0), color=(255, 255, 255), duration: float = 0.15, width: int = 2):
        super().__init__(target)
        self.top_left = py.Vector2(top_left)
        self.bottom_right = py.Vector2(bottom_right)
        self.color = color
        self.duration = max(0.001, duration)
        self.width = width
        self._t = 0.0

    def update(self, dt: float) -> bool:
        self._t += dt
        return self._t >= self.duration

    def render(self, screen: py.Surface) -> None:
        p = min(1.0, self._t / self.duration)
        w = (self.bottom_right.x - self.top_left.x) * p
        h = (self.bottom_right.y - self.top_left.y) * p
        x = min(self.top_left.x, self.top_left.x + w)
        y = min(self.top_left.y, self.top_left.y + h)
        py.draw.rect(screen, self.color, py.Rect(int(x), int(y), int(abs(w)), int(abs(h))), self.width)
# --------------------------------------------------------------------------- #
# Triangle
# --------------------------------------------------------------------------- #

class Triangle(Animation):
    _bake_on_finish = True
    def __init__(self, target, pointA=(0, 0), pointB=(0, 0), pointC=(0, 0), color=(255, 255, 255), duration: float = 0.15, width: int = 2):
        super().__init__(target)
        self.ptA = py.Vector2(pointA)
        self.ptB = py.Vector2(pointB)
        self.ptC = py.Vector2(pointC)
        self.color = color
        self.duration = max(0.001, duration)
        self.width = width
        self._t = 0.0

    def update(self, dt: float) -> bool:
        self._t += dt
        return self._t >= self.duration

    def render(self, screen: py.Surface) -> None:
        p = min(1.0, self._t / self.duration)
        if p < 0.333:
            p_side = p / 0.333
            curr_B = self.ptA.lerp(self.ptB, p_side)
            py.draw.line(screen, self.color, self.ptA, curr_B, self.width)
        elif p < 0.666:
            p_side = (p - 0.333) / 0.333
            curr_C = self.ptB.lerp(self.ptC, p_side)
            py.draw.line(screen, self.color, self.ptA, self.ptB, self.width)
            py.draw.line(screen, self.color, self.ptB, curr_C, self.width)
        else:
            p_side = (p - 0.666) / 0.334
            curr_A = self.ptC.lerp(self.ptA, p_side)
            py.draw.line(screen, self.color, self.ptA, self.ptB, self.width)
            py.draw.line(screen, self.color, self.ptB, self.ptC, self.width)
            py.draw.line(screen, self.color, self.ptC, curr_A, self.width)

# --------------------------------------------------------------------------- #
# Circle
# --------------------------------------------------------------------------- #

class Circle(Animation):
    _bake_on_finish = True
    def __init__(self, target, center=(0, 0), radius=10, color=(255, 255, 255), duration: float = 0.15, width: int = 2):
        super().__init__(target)
        self.center = center
        self.radius = radius
        self.color = color
        self.duration = max(0.001, duration)
        self.width = width
        self._t = 0.0

    def update(self, dt: float) -> bool:
        self._t += dt
        return self._t >= self.duration

    def render(self, screen: py.Surface) -> None:
        p = min(1.0, self._t / self.duration)
        curr_radius = max(1, int(self.radius * p))
        py.draw.circle(screen, self.color, self.center, curr_radius, self.width)

# --------------------------------------------------------------------------- #
# PolyLine
# --------------------------------------------------------------------------- #

class PolyLine(Animation):
    _bake_on_finish = True
    def __init__(self, target, points: list[tuple[float, float]], color=(255, 255, 255), duration: float = 0.3, width: int = 2):
        super().__init__(target)
        self.points = [py.Vector2(pt) for pt in points]
        self.color = color
        self.duration = max(0.001, duration)
        self.width = width
        self._t = 0.0

    def update(self, dt: float) -> bool:
        self._t += dt
        return self._t >= self.duration

    def render(self, screen: py.Surface) -> None:
        if len(self.points) < 2:
            return
        p = min(1.0, self._t / self.duration)
        total_segments = len(self.points) - 1
        active_segments_float = p * total_segments
        completed_segments = int(active_segments_float)

        if completed_segments > 0:
            pts = [(int(pt.x), int(pt.y)) for pt in self.points[:completed_segments + 1]]
            py.draw.lines(screen, self.color, False, pts, self.width)

        if completed_segments < total_segments:
            seg_p = active_segments_float - completed_segments
            start = self.points[completed_segments]
            end = self.points[completed_segments + 1]
            current_end = start.lerp(end, seg_p)
            py.draw.line(screen, self.color, start, current_end, self.width)

# --------------------------------------------------------------------------- #
# Polygon (Fixed Infinite loop & Indentation bugs)
# --------------------------------------------------------------------------- #

class Polygon(Animation):
    _bake_on_finish = True

    def __init__(self, target, center=(0, 0), radius=10, sides=5,
                 color=(255, 255, 255), duration: float = 0.3,
                 width: int = 2, _points=None):
        super().__init__(target)
        self.color = color
        self.duration = max(0.001, duration)
        self.width = width
        self._t = 0.0
        self.points = []

        if _points is not None:
            self.points = [py.Vector2(p) for p in _points]
        else:
            cx, cy = center
            for i in range(sides):
                angle = (2 * math.pi * i / sides) - (math.pi / 2)
                x = cx + radius * math.cos(angle)
                y = cy + radius * math.sin(angle)
                self.points.append(py.Vector2(x, y))
            if self.points:
                self.points.append(py.Vector2(self.points[0]))

    def update(self, dt: float) -> bool:
        self._t += dt
        return self._t >= self.duration

    def render(self, screen: py.Surface) -> None:
        if not self.points:
            return
        p = min(1.0, self._t / self.duration)
        total_segments = len(self.points) - 1
        active_segments_float = p * total_segments
        completed_segments = int(active_segments_float)
        
        if completed_segments > 0:
            pts = [(int(pt.x), int(pt.y)) for pt in self.points[:completed_segments + 1]]
            py.draw.lines(screen, self.color, False, pts, self.width)
            
        if completed_segments < total_segments:
            seg_p = active_segments_float - completed_segments
            start = self.points[completed_segments]
            end = self.points[completed_segments + 1]
            current_end = start.lerp(end, seg_p)
            py.draw.line(screen, self.color, start, current_end, self.width)

# --------------------------------------------------------------------------- #
# Point Animation (Scaling pop-in effect)
# --------------------------------------------------------------------------- #

class Point(Animation):
    _bake_on_finish = True

    def __init__(self, target, center=(0, 0), radius=5, color=(255, 255, 255), duration: float = 0.2):
        super().__init__(target)
        self.center = center
        self.target_radius = radius
        self.color = color
        self.duration = max(0.001, duration)
        self._t = 0.0

    def update(self, dt: float) -> bool:
        self._t += dt
        return self._t >= self.duration

    def render(self, screen: py.Surface) -> None:
        p = min(1.0, self._t / self.duration)
        curr_radius = max(1, int(self.target_radius * p))
        py.draw.circle(screen, self.color, self.center, curr_radius)
        py.draw.circle(screen, (40, 90, 180), self.center, curr_radius, width=1)

# ---------------------------------------------------------------------------
# Math Tex
# ---------------------------------------------------------------------------

class MathTexWrite(Animation):
    """Manim-inspired Write animation: traces glyph outlines first, then fades in solid fill."""
    _bake_on_finish = True

    def __init__(self, target, surface: py.Surface, pos: tuple[int, int], duration: float = 1.2):
        super().__init__(target)
        self.surface = surface
        self.pos = pos
        self.duration = max(0.001, duration)
        self._t = 0.0

        # Precompute an outline-only surface using Pygame masks (runs once on init)
        self.outline_surface = self._build_outline_surface(surface)

    @staticmethod
    def _build_outline_surface(surf: py.Surface) -> py.Surface:
        w, h = surf.get_size()
        outline_surf = py.Surface((w, h), py.SRCALPHA)
        mask = py.mask.from_surface(surf, threshold=60)

        # Sample the dominant foreground color from the center/opaque pixels
        fg_color = (255, 255, 255, 255)
        for y in range(h):
            for x in range(w):
                c = surf.get_at((x, y))
                if c.a > 180:
                    fg_color = (c.r, c.g, c.b, 255)
                    break
            if fg_color != (255, 255, 255, 255):
                break

        # Extract connected glyph masks and draw crisp 1px vector outlines
        for component in mask.connected_components():
            pts = component.outline()
            if len(pts) >= 2:
                py.draw.lines(outline_surf, fg_color, True, pts, 1)

        return outline_surf

    def update(self, dt: float) -> bool:
        self._t += dt
        return self._t >= self.duration

    def render(self, screen: py.Surface) -> None:
        p = min(1.0, self._t / self.duration)
        w, h = self.surface.get_size()

        # Phase 1 (0.0 -> 0.75): Draw the vector outlines across the equation
        stroke_p = min(1.0, p / 0.75)
        ease_stroke = 1 - (1 - stroke_p) ** 2
        reveal_w = int(w * ease_stroke)

        if reveal_w > 0:
            # Fade out the harsh outline slightly as the solid fill takes over
            outline_alpha = int(255 * (1.0 - max(0.0, (p - 0.5) / 0.5) * 0.6))
            temp_outline = self.outline_surface.copy()
            temp_outline.set_alpha(outline_alpha)
            screen.blit(temp_outline, self.pos, area=py.Rect(0, 0, reveal_w, h))

        # Phase 2 (0.45 -> 1.0): Smoothly fade in the solid anti-aliased LaTeX fill
        if p > 0.45:
            fill_p = min(1.0, (p - 0.45) / 0.55)
            fill_alpha = int(255 * (fill_p ** 2))
            temp_fill = self.surface.copy()
            temp_fill.set_alpha(fill_alpha)
            screen.blit(temp_fill, self.pos, area=py.Rect(0, 0, reveal_w, h))




class TypewriterReveal(Animation):
    """Typewriter animation for Canvas text that bakes onto base_surface when finished."""
    _bake_on_finish = True

    def __init__(
        self,
        target,
        full_text: str,
        pos: tuple[int, int],
        color: ColorSpec[int, int, int] = (255, 255, 255),
        size: int = 20,
        font_name: str = "Arial",
        speed: float = 0.03,
        center: bool = False,
    ):
        super().__init__(target)
        self.full_text = str(full_text)
        self.pos = pos
        self.color = tuple(color)[:3]
        self.size = int(size)
        self.font_name = font_name
        self.speed = max(0.005, speed)
        self.center = center

        self._timer = 0.0
        self._char_index = 0
        self._cached_index = -1
        self._cached_surf: py.Surface | None = None

    def update(self, dt: float) -> bool:
        if not self.full_text:
            return True
        self._timer += dt
        while self._timer >= self.speed and self._char_index < len(self.full_text):
            self._timer -= self.speed
            self._char_index += 1
        return self._char_index >= len(self.full_text)

    def render(self, screen: py.Surface) -> None:
        if not self.full_text:
            return

        # Snap to full text if finish() was triggered
        idx = len(self.full_text) if self._char_index >= len(self.full_text) else max(1, self._char_index)
        partial = self.full_text[:idx]

        if idx != self._cached_index or self._cached_surf is None:
            font = self.target._font(self.size, self.font_name)
            self._cached_surf = font.render(partial, True, self.color)
            self._cached_index = idx

        if self._cached_surf:
            r = self._cached_surf.get_rect()
            if self.center:
                r.center = self.pos
            else:
                r.topleft = self.pos
            screen.blit(self._cached_surf, r.topleft)


class Orbit(Animation):
    def __init__(self, target, center: tuple[float, float] | py.Vector2 = (0, 0), 
                 radius: float = 50.0, speed: float = 2.0, initial_angle: float = 0.0):
        super().__init__(target)
        self.center = center  # Can be a (x, y) tuple/Vector2 or another renderable target object
        self.radius = float(radius)
        self.speed = float(speed)
        self.angle = float(initial_angle)

    def update(self, dt: float) -> bool:
        # Increment angle based on angular speed (radians per second)
        self.angle += self.speed * dt
        self.angle %= (2 * math.pi)

        cx, cy = self.center

        # Calculate orbital coordinates
        target_x = cx + self.radius * math.cos(self.angle)
        target_y = cy + self.radius * math.sin(self.angle)

        # Update the target's position (centering the rect on the orbital coordinate)
        if hasattr(self.target, 'rect'):
            self.target.rect.center = (int(target_x), int(target_y))
            if hasattr(self.target, 'bake'):
                self.target.bake()
            self.target._dirty = True

        return False

# ---------------------------------------------------------------------------
# ChangeColor — smoothly lerps a color attribute from start to end color
# ---------------------------------------------------------------------------

class ChangeColor(Animation):
    def __init__(self, target, obj: str, end_color: ColorSpec[int, int, int], duration: float = 0.3, start_color: ColorSpec[int, int, int] | None = None):
        super().__init__(target)
        self.obj= obj
        self.end_color = py.Color(end_color)
        self.duration = max(0.001, duration)
        self._t = 0.0

        # Grab initial color from the target attribute if start_color is not given
        if start_color is not None:
            self.start_color = py.Color(start_color)
        else:
            current_val = getattr(target, obj, (255, 255, 255))
            if current_val is None:
                current_val = (255, 255, 255)
            self.start_color = py.Color(current_val[:3])

    def update(self, dt: float) -> bool:
        self._t += dt
        p = min(1.0, self._t / self.duration)
        
        # Smooth interpolation (lerp) for RGB channels
        r = int(self.start_color.r + (self.end_color.r - self.start_color.r) * p)
        g = int(self.start_color.g + (self.end_color.g - self.start_color.g) * p)
        b = int(self.start_color.b + (self.end_color.b - self.start_color.b) * p)
        
        new_color = (r, g, b)
        
        # Set attribute on target and trigger re-bake if available
        setattr(self.target, self.obj, new_color)
        if hasattr(self.target, "bake"):
            self.target.bake()
        self.target._dirty = True

        return p >= 1.0


# ---------------------------------------------------------------------------
# ColorLift — sticky color shift that smoothly lifts/blends toward a target color
# ---------------------------------------------------------------------------

class ColorLift(Animation):
    def __init__(self, target, obj: str, lift_color: ColorSpec[int, int, int], 
                 speed: float = 6.0, active_check=None):
        super().__init__(target)
        self.obj = obj
        self.lift_color = py.Color(lift_color)
        self.speed = speed
        self.active_check = active_check # Optional function/lambda to check if lift is active
        
        # Save the original base color so we can restore when inactive
        current_val = getattr(target, obj, (255, 255, 255))
        self.base_color = py.Color(current_val[:3] if current_val else (255, 255, 255))
        self._current_factor = 0.0 # 0.0 = base color, 1.0 = fully lifted color

    def update(self, dt: float) -> bool:
        # Determine if the lift effect should be active
        if self.active_check is not None:
            is_active = self.active_check(self.target)
        else:
            # Default fallback: check if target is hovered if available
            is_active = getattr(self.target, "hovered", False)

        target_factor = 1.0 if is_active else 0.0
        step = self.speed * dt

        # Smoothly adjust factor towards target factor
        if self._current_factor < target_factor:
            self._current_factor = min(target_factor, self._current_factor + step)
        elif self._current_factor > target_factor:
            self._current_factor = max(target_factor, self._current_factor - step)

        # Blend base color and lift color based on current factor
        r = int(self.base_color.r + (self.lift_color.r - self.base_color.r) * self._current_factor)
        g = int(self.base_color.g + (self.lift_color.g - self.base_color.g) * self._current_factor)
        b = int(self.base_color.b + (self.lift_color.b - self.base_color.b) * self._current_factor)

        setattr(self.target, self.obj, (r, g, b))
        if hasattr(self.target, "bake"):
            self.target.bake()
        self.target._dirty = True

        return False  # Sticky/Continuous animation

# ---------------------------------------------------------------------------
# Animator — one per widget
# ---------------------------------------------------------------------------

class Animator:
    def __init__(self, target):
        self.target = target
        self._active: list[Animation] = []

    # --- one-shot --------------------------------------------------------

    def fade_in(self, duration: float = 0.2, color=(0, 0, 0)):
        """Fade a tint OUT (reveal)."""
        self._active.append(Fade(self.target, 1.0, 0.0, duration, color))

    def fade_out(self, duration: float = 0.2, color=(0, 0, 0)):
        """Fade a tint IN (obscure)."""
        self._active.append(Fade(self.target, 0.0, 1.0, duration, color))

    def flash(self, duration: float = 0.15, color=(255, 255, 255)):
        self._active.append(Pulse(self.target, color, duration))

    def move_to(self, to: tuple[int, int], duration: float = 0.3):
        self._active.append(Translate(self.target, to, duration))

    # --- sticky ----------------------------------------------------------

    def highlight_on_hover(self, color=(255, 255, 255),
                           max_alpha=0.35, speed=6.0):
        # Replace any existing hover highlight so we don't stack them.
        self._active = [a for a in self._active
                        if not isinstance(a, HoverHighlight)]
        self._active.append(HoverHighlight(self.target, color, max_alpha, speed))

    # --- control ---------------------------------------------------------

    def stop_hover_highlight(self):
        self._active = [a for a in self._active
                        if not isinstance(a, HoverHighlight)]

    def clear(self):
        self._active.clear()

    def change_color(self, obj: str, end_color, duration: float = 0.3):
        if not any(x > 255 for x in end_color):
            self._active.append(ChangeColor(self.target, obj, end_color, duration))

    # --- costom animations -----------------------------------------------
    def add(self, animation: Animation) -> Animation:
        self._active.append(animation)
        return animation

    def remove(self, animation: Animation) -> None:
        try:
            self._active.remove(animation)
        except ValueError:
            pass

    # --- lifecycle -------------------------------------------------------

    def update(self, dt: float) -> None:
        if not self._active:
            return
        alive = []
        for a in self._active:
            if not a.update(dt):
                alive.append(a)
            else:
                a.finish()
        self._active = alive

    def render(self, screen: py.Surface) -> None:
        for a in self._active:
            a.render(screen)


class ContinuousSpin(Animation):
    def __init__(self, target, center=(0, 0), radius=20, color=(255, 255, 255), speed=2.0, width=2):
        super().__init__(target)
        self.center_offset = py.Vector2(center)
        self.radius = radius
        self.color = color
        self.speed = speed  
        self.width = width
        self.angle = 0.0

    def update(self, dt: float) -> bool:
        # Accumulate angle continuously
        self.angle += self.speed * dt
        # Keep angle within 0 to 2*pi to avoid float overflow over time
        self.angle %= (2 * math.pi)
        return False  # Return False so it never finishes (sticky/continuous)

    def render(self, screen: py.Surface) -> None:
        # Get target's absolute position (or use offset relative to target rect)
        base_pos = py.Vector2(self.target.rect.topleft) if hasattr(self.target, 'rect') else py.Vector2(0, 0)
        center = base_pos + self.center_offset

        # Calculate line endpoints based on the spinning angle
        x1 = center.x + self.radius * math.cos(self.angle)
        y1 = center.y + self.radius * math.sin(self.angle)
        x2 = center.x + self.radius * math.cos(self.angle + math.pi)
        y2 = center.y + self.radius * math.sin(self.angle + math.pi)

        py.draw.line(screen, self.color, (int(x1), int(y1)), (int(x2), int(y2)), self.width)