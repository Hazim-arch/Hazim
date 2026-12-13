import difflib
from typing import Self

import numpy as np
import pygame as py

from typing import TYPE_CHECKING, Any, Self
from spg.cfr import CFR, ti
from spg.core.renderable import Renderable
from spg.context import ctx
from spg.widgettypes import (
    ColorSpec,
    PosSpec,
    SizeSpec,
    W,
    resolve_color,
    resolve_pos,
    resolve_size,
)

if TYPE_CHECKING:
    U8Image3D = Any
    U8Image4D = Any
    F32Vec4 = Any
    TiInt = int
    TiFloat = float
else:
    U8Image3D = ti.types.ndarray(dtype=ti.u8, ndim=3)
    U8Image4D = ti.types.ndarray(dtype=ti.u8, ndim=4)
    F32Vec4 = ti.types.vector(4, ti.f32)
    TiInt = ti.i32
    TiFloat = ti.f32

@CFR
def _bilinear_gradient_kernel(
    out: U8Image3D,
    c00: F32Vec4,
    c10: F32Vec4,
    c01: F32Vec4,
    c11: F32Vec4,
    w: TiInt,
    h: TiInt,
):
    inv_w = 1.0 / ti.max(1, w - 1)
    inv_h = 1.0 / ti.max(1, h - 1)
    for y, x in ti.ndrange(h, w):
        fx = ti.cast(x, ti.f32) * inv_w
        fy = ti.cast(y, ti.f32) * inv_h
        w00 = (1.0 - fy) * (1.0 - fx)
        w10 = (1.0 - fy) * fx
        w01 = fy * (1.0 - fx)
        w11 = fy * fx
        color = w00 * c00 + w10 * c10 + w01 * c01 + w11 * c11
        for c in ti.static(range(4)):
            out[y, x, c] = ti.cast(ti.min(255.0, ti.max(0.0, color[c])), ti.u8)


@CFR
def _blur_h_kernel(
    src: U8Image3D,
    dst: U8Image3D,
    w: TiInt,
    h: TiInt,
    radius: TiInt,
):
    for y, x in ti.ndrange(h, w):
        r_sum = 0
        g_sum = 0
        b_sum = 0
        count = 0
        for dx in range(-radius, radius + 1):
            nx = ti.min(w - 1, ti.max(0, x + dx))
            r_sum += ti.cast(src[y, nx, 0], ti.i32)
            g_sum += ti.cast(src[y, nx, 1], ti.i32)
            b_sum += ti.cast(src[y, nx, 2], ti.i32)
            count += 1
        dst[y, x, 0] = ti.cast(r_sum // count, ti.u8)
        dst[y, x, 1] = ti.cast(g_sum // count, ti.u8)
        dst[y, x, 2] = ti.cast(b_sum // count, ti.u8)


@CFR
def _blur_v_kernel(
    src: U8Image3D,
    dst: U8Image3D,
    w: TiInt,
    h: TiInt,
    radius: TiInt,
    tint_r: TiInt,
    tint_g: TiInt,
    tint_b: TiInt,
    tint_alpha: TiFloat,
):
    inv_alpha = 1.0 - tint_alpha
    for y, x in ti.ndrange(h, w):
        r_sum = 0
        g_sum = 0
        b_sum = 0
        count = 0
        for dy in range(-radius, radius + 1):
            ny = ti.min(h - 1, ti.max(0, y + dy))
            r_sum += ti.cast(src[ny, x, 0], ti.i32)
            g_sum += ti.cast(src[ny, x, 1], ti.i32)
            b_sum += ti.cast(src[ny, x, 2], ti.i32)
            count += 1

        avg_r = ti.cast(r_sum // count, ti.f32)
        avg_g = ti.cast(g_sum // count, ti.f32)
        avg_b = ti.cast(b_sum // count, ti.f32)

        out_r = avg_r * inv_alpha + ti.cast(tint_r, ti.f32) * tint_alpha
        out_g = avg_g * inv_alpha + ti.cast(tint_g, ti.f32) * tint_alpha
        out_b = avg_b * inv_alpha + ti.cast(tint_b, ti.f32) * tint_alpha

        dst[y, x, 0] = ti.cast(ti.min(255.0, ti.max(0.0, out_r)), ti.u8)
        dst[y, x, 1] = ti.cast(ti.min(255.0, ti.max(0.0, out_g)), ti.u8)
        dst[y, x, 2] = ti.cast(ti.min(255.0, ti.max(0.0, out_b)), ti.u8)


class Label(Renderable):
    widget_type: W = W.LABEL
    DEFAULT_SIZE: tuple[int, int] = (100, 50)
    DEFAULT_COLOR: tuple[int, int, int] = (60, 60, 60)
    DEFAULT_TEXT_COLOR: tuple[int, int, int] = (240, 240, 240)
    DEFAULT_FONT_SIZE: int = 20

    def __init__(
        self,
        uid: str,
        text: str = "",
        align: str = "center",
        size: SizeSpec = (100, 50),
        pos: PosSpec = (0, 0),
        *,
        font: py.font.Font | None = None,
        color: ColorSpec | None = None,
        gradient: dict[str, ColorSpec] | list[ColorSpec] | None = None,
        gradient_dir: str = "horizontal",
        text_color: ColorSpec | None = None,
        text_size: int = DEFAULT_FONT_SIZE,
        border_color: ColorSpec | None = None,
        border_width: int = 2,
        border_radius: int = 0,
        padding_x: int = 10,
    ) -> None:
        self.uid: str = uid
        self.align: str = align
        self.padding_x: int = padding_x

        # --- text offsets ---
        self.text_offset_x: int = 0
        self.text_offset_y: int = 0

        # --- text ---
        self.text: str = "" if text is None else str(text)
        self.font: py.font.Font = font or py.font.SysFont("Arial", text_size)
        self._text_color: ColorSpec | None = text_color

        # --- background ---
        self.gradient: dict[str, ColorSpec] | list[ColorSpec] | None = gradient
        self.gradient_dir: str = gradient_dir
        self._bg_color: ColorSpec | None = (
            None if gradient else (color or self.DEFAULT_COLOR)
        )

        # --- border ---
        self.border_color: ColorSpec | None = border_color
        self.border_width: int = border_width
        self.border_radius: int = border_radius

        # --- frosted-glass blur ---
        self._blur_intensity: float = 0.0
        self._blur_tint: py.Color = py.Color(20, 18, 35)
        self._blur_tint_alpha: float = 0.25

        # --- geometry ---
        w, h = resolve_size(size)
        x, y = resolve_pos(pos, (w, h))
        super().__init__(uid, py.Rect(x, y, w, h))

        self._rendered_text: py.Surface | None = None
        self._baked: py.Surface | None = None
        self.bake()

    # --- props -----------------------------------------------------------

    @property
    def bg_color(self) -> ColorSpec | None:
        """Return the Background color of the Label."""
        return self._bg_color

    @bg_color.setter
    def bg_color(self, value: ColorSpec | None) -> None:
        self._bg_color = value
        self.gradient = None
        self.bake()

    @property
    def text_color(self) -> ColorSpec | None:
        """Returns the Text color of the Label."""
        return self._text_color

    @text_color.setter
    def text_color(self, value: ColorSpec | None) -> None:
        self._text_color = value
        self.bake()

    # --- rendering -------------------------------------------------------

    def set_text_offset(self, dx: int, dy: int) -> None:
        """Offsets just the text position inside the label box."""
        self.text_offset_x = dx
        self.text_offset_y = dy
        self.bake()

    def bake(self) -> None:
        """Recreates the Label."""
        w, h = max(1, self.rect.width), max(1, self.rect.height)
        surface = py.Surface((w, h), py.SRCALPHA)

        if self.gradient:
            surface = self._bake_gradient(surface, w, h)
        elif self._bg_color is not None:
            surface.fill(self._bg_color)

        if self.border_radius:
            mask = py.Surface((w, h), py.SRCALPHA)
            py.draw.rect(
                mask,
                (255, 255, 255, 255),
                (0, 0, w, h),
                border_radius=self.border_radius,
            )
            surface.blit(mask, (0, 0), special_flags=py.BLEND_RGBA_MIN)

        if self.text:
            self._rendered_text = self.font.render(
                self.text,
                True,
                self._text_color or self._auto_text_color(),
            )
            text_rect = self._rendered_text.get_rect()

            if self.align == "left":
                text_rect.x = self.padding_x + self.text_offset_x
            elif self.align == "right":
                text_rect.right = w - self.padding_x + self.text_offset_x
            else:
                text_rect.centerx = w // 2 + self.text_offset_x

            text_rect.centery = h // 2 + self.text_offset_y
            surface.blit(self._rendered_text, text_rect)
        else:
            self._rendered_text = None

        if self.border_color:
            py.draw.rect(
                surface,
                self.border_color,
                (0, 0, w, h),
                width=self.border_width,
                border_radius=self.border_radius,
            )

        self._baked = surface
        self._dirty = False

    def _bake_gradient(self, surface: py.Surface, w: int, h: int) -> py.Surface:
        if not self.gradient:
            return surface

        def to_rgba(c: ColorSpec) -> tuple[int, int, int, int]:
            resolved = resolve_color(c)
            return (resolved.r, resolved.g, resolved.b, resolved.a)

        expected_corners: set[str] = {"corner1", "corner2", "corner3", "corner4"}

        if isinstance(self.gradient, dict):
            keys = set(self.gradient.keys())
            is_four_corner_attempt = len(keys) == 4 or any("corn" in k for k in keys)

            if is_four_corner_attempt:
                for k in keys:
                    if k not in expected_corners:
                        matches = difflib.get_close_matches(
                            k, expected_corners, n=1, cutoff=0.6
                        )
                        suggestion = f' Did you mean "{matches[0]}"?' if matches else ""
                        raise KeyError(f'KeyValue "{k}" is not recognized.{suggestion}')

        is_four_corner = isinstance(self.gradient, dict) and all(
            k in self.gradient for k in expected_corners
        )

        if is_four_corner:
            grad_dict: dict[str, ColorSpec] = self.gradient  # type: ignore[assignment]
            c00 = ti.math.vec4(*to_rgba(grad_dict["corner1"]))
            c10 = ti.math.vec4(*to_rgba(grad_dict["corner2"]))
            c01 = ti.math.vec4(*to_rgba(grad_dict["corner3"]))
            c11 = ti.math.vec4(*to_rgba(grad_dict["corner4"]))

            img_array = np.empty((h, w, 4), dtype=np.uint8)
            _bilinear_gradient_kernel(img_array, c00, c10, c01, c11, w, h)

            grad_surf = py.image.frombuffer(img_array.tobytes(), (w, h), "RGBA")
            surface.blit(grad_surf, (0, 0))
            return surface

        if isinstance(self.gradient, dict):
            colors = [to_rgba(v) for v in self.gradient.values()]
        else:
            colors = [to_rgba(c) for c in self.gradient]

        n = len(colors)
        if n == 0:
            return surface
        if n == 1:
            surface.fill(colors[0])
            return surface

        if self.gradient_dir == "vertical":
            strip = py.Surface((1, n), py.SRCALPHA)
            for i, color in enumerate(colors):
                strip.set_at((0, i), color)
        else:
            strip = py.Surface((n, 1), py.SRCALPHA)
            for i, color in enumerate(colors):
                strip.set_at((i, 0), color)

        scaled = py.transform.smoothscale(strip, (w, h))
        surface.blit(scaled, (0, 0))
        return surface

    def _auto_text_color(self) -> tuple[int, int, int]:
        """Auto turns Text from black on light bgs to white on dark bgs."""
        base: ColorSpec | None = None
        if self.gradient and isinstance(self.gradient, dict):
            base = self.gradient.get("corner1")
        elif self._bg_color:
            base = self._bg_color
        if not base:
            return self.DEFAULT_TEXT_COLOR
        resolved = resolve_color(base)
        r, g, b = resolved.r, resolved.g, resolved.b
        return (
            (20, 20, 20)
            if (0.299 * r + 0.587 * g + 0.114 * b) > 140
            else self.DEFAULT_TEXT_COLOR
        )

    def _render_frosted_bg(self, screen: py.Surface) -> None:
        """Fast frosted glass that stays 60+ FPS even while moving."""
        clip_rect = self.rect.clip(screen.get_rect())
        bw, bh = clip_rect.width, clip_rect.height
        if bw <= 0 or bh <= 0:
            return

        # 1. Always skip every 2nd frame if size matches (works even while moving!)
        tick = getattr(self, "_blur_tick", 0)
        self._blur_tick = tick + 1
        cached = getattr(self, "_cached_frosted_out", None)

        if cached is not None and cached.get_size() == (bw, bh) and (tick % 2 == 1):
            screen.blit(cached, clip_rect.topleft)
            return

        # 2. Fast 2-step C smoothscale pyramid (no .convert() allocation overhead)
        factor = max(2, int(round(self._blur_intensity * 12)))
        mid_w, mid_h = max(1, bw // 4), max(1, bh // 4)
        tiny_w, tiny_h = max(1, bw // factor), max(1, bh // factor)

        snap = screen.subsurface(clip_rect)
        step1 = py.transform.smoothscale(snap, (mid_w, mid_h))
        step2 = py.transform.smoothscale(step1, (tiny_w, tiny_h))
        frosted = py.transform.smoothscale(step2, (bw, bh))

        # 3. Reuse cached tint surface
        if self._blur_tint_alpha > 0.001:
            tint_key = (
                bw, bh,
                self._blur_tint.r, self._blur_tint.g, self._blur_tint.b,
                int(self._blur_tint_alpha * 255),
            )
            if getattr(self, "_cached_tint_key", None) != tint_key:
                tint_surf = py.Surface((bw, bh), py.SRCALPHA)
                tint_surf.fill((tint_key[2], tint_key[3], tint_key[4], tint_key[5]))
                self._cached_tint_surf = tint_surf
                self._cached_tint_key = tint_key
            frosted.blit(self._cached_tint_surf, (0, 0))

        # 4. Reuse cached rounded-corner mask
        if self.border_radius > 0:
            mask_key = (bw, bh, self.border_radius)
            if getattr(self, "_cached_mask_key", None) != mask_key:
                mask = py.Surface((bw, bh), py.SRCALPHA)
                py.draw.rect(
                    mask,
                    (255, 255, 255, 255),
                    (0, 0, bw, bh),
                    border_radius=self.border_radius,
                )
                self._cached_mask = mask
                self._cached_mask_key = mask_key

            masked = self._cached_mask.copy()
            masked.blit(frosted, (0, 0), special_flags=py.BLEND_RGBA_MIN)
            frosted = masked

        self._cached_frosted_out = frosted
        screen.blit(frosted, clip_rect.topleft)


    # --- lifecycle -------------------------------------------------------

    def draw(self, screen=None) -> None:
        if screen is None:
            screen = ctx.window
        if self._blur_intensity > 0.0:
            self._render_frosted_bg(screen)
        if self._dirty or self._baked is None:
            self.bake()
        if self._baked:
            alpha = getattr(self, "_alpha", 255)
            if alpha < 255:
                faded = self._baked.copy()
                faded.set_alpha(alpha)
                screen.blit(faded, self.rect.topleft)
            else:
                screen.blit(self._baked, self.rect.topleft)

    # --- legacy shim -----------------------------------------------------

    def animation_highlight(self, enabled: bool = True) -> None:
        """Makes the Label brighter when hovered."""
        if enabled:
            self.animator.highlight_on_hover()
        else:
            self.animator.stop_hover_highlight()

    def add_outer_border(
        self,
        color: ColorSpec = (255, 0, 255),
        width: int = 2,
        radius: int = 6,
    ) -> None:
        """Adds an outer border to the label."""
        self.border_color = color
        self.border_width = width
        self.border_radius = radius
        self.bake()

    def blur(
        self,
        intensity: float = 1.0,
        tint: ColorSpec = (20, 18, 35),
        tint_alpha: float | None = None,
        static: bool = False,
    ) -> Self:
        """Enable frosted-glass blur behind this widget."""
        self._blur_intensity = max(0.0, float(intensity))
        self._blur_tint = resolve_color(tint)
        self._blur_tint_alpha = (
            min(0.65, 0.25 * self._blur_intensity)
            if tint_alpha is None
            else float(tint_alpha)
        )
        self._blur_static = static
        self._cached_frosted: py.Surface | None = None
        self._dirty = True
        return self

    def resize(self, size: SizeSpec) -> None:
        w, h = resolve_size(size)
        self.rect.width = max(1, w)
        self.rect.height = max(1, h)
        self._dirty = True
        self.bake()
