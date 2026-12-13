from __future__ import annotations
from typing import Iterable, Any, overload
import os

import pygame as py

from spg.context import ctx
from spg.logger import log, dev, enable_debug
from spg.widgets.window import Window
from spg.core.renderable import Renderable
from spg.core.interwidgets import InterWidgets

type WidgetType = Renderable | InterWidgets

class App:
    def __init__(self, title: str = "SPG", debug: bool = False,
                 size=(800, 600)):
        """"Creates a Pygame Window (an SPG Window)"""

        os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "hide"
        ctx.app = self

        self.window = Window("window", title, size=size)
        py.scrap.init()
        self._widgets: list[Renderable] = []
        self._by_uid: dict[str, Any] = {}
        self.clock = self.window.clock
        self.target_fps = 60
        self.state = None

        if debug:
            enable_debug()

        log.info("App ready: %r  %dx%d", title, *self.window.size)
        self.delayed_tasks = []

    # --- registry --------------------------------------------------------

    @staticmethod
    def _children_of(widget: Any) -> Iterable[Any]:
        kids = getattr(widget, "children", None)
        if callable(kids):
            res = kids()
            if isinstance(res, Iterable):
                yield from res
        elif isinstance(kids, (list, tuple)):
            yield from kids

        items = getattr(widget, "items", None)
        if isinstance(items, list):
            for entry in items:
                if isinstance(entry, dict) and "widget" in entry:
                    yield entry["widget"]
                elif isinstance(entry, Renderable):
                    yield entry

    def _walk(self, root):
        if root is None:
            return
        seen = {id(root)}
        stack = [root]
        while stack:
            w = stack.pop()
            yield w
            for child in self._children_of(w):
                if id(child) in seen:
                    continue
                seen.add(id(child))
                stack.append(child)

    def _register(self, root) -> None:
        for w in self._walk(root):
            uid = getattr(w, "uid", None)
            if uid is None:
                continue
            existing = self._by_uid.get(uid)
            if existing is not None and existing is not w:
                raise ValueError(
                    f"Duplicate widget uid {uid!r}: "
                    f"{type(existing).__name__} vs {type(w).__name__}"
                )
            self._by_uid[uid] = w

    def add(self, widget: Renderable) -> None:
        """Draws and adds its uid to the Window"""
        if widget not in self._widgets:
            self._widgets.append(widget)
        self._register(widget)
        dev.debug("App.add uid=%r", widget.uid)

    def remove(self, widget: Renderable) -> None:
        """Deletes its visuals and removes its uid from the Window"""
        if widget in self._widgets:
            self._widgets.remove(widget)
            dev.debug("App.remove uid=%r", widget.uid)

            for w in self._walk(widget):
                uid = getattr(w, "uid", None)
                if uid is not None:
                    self._by_uid.pop(uid, None)

    def register(self, widget: Any) -> None:
        """Register by uid without making it visible."""
        self._register(widget)
        dev.debug("App.register uid=%r", getattr(widget, "uid", None))

    @overload
    def get(self, uid: str) -> WidgetType: ...

    @overload
    def get[T: WidgetType](self, uid: str, cls: type[T]) -> T: ...

    def get(self, uid: str, cls: type[Any] | None = None) -> Any:
        """Get an object (Renderable or InterWidget) by its UID."""
        try:
            widget = self._by_uid[uid]
        except KeyError:
            raise KeyError(f"No widget found with uid {uid!r}") from None

        if cls is not None and not isinstance(widget, cls):
            raise TypeError(
                f"Widget {uid!r} is {type(widget).__name__}, expected {cls.__name__}"
            )
        return widget

    # --- compat aliases --------------------------------------------------

    add_widget = add
    remove_widget = remove
    get_widget = get

    @property
    def widgets(self) -> list[Renderable]:
        return self._widgets

    # --- lifecycle -------------------------------------------------------

    def run(self) -> None:
        if self.state is not None and hasattr(self.state, "start"):
            self.state.start()

        self.resize(self.window.size)

        while self.window.running:
            dt = self.clock.tick(self.target_fps) / 1000.0

            resized_to: tuple[int, int] | None = None
            for event in py.event.get():
                if event.type == py.QUIT:
                    self.window.running = False
                    continue
                if event.type == py.VIDEORESIZE:
                    resized_to = (event.w, event.h)
                    continue

                ctx.set_event(event)
                for w in self._widgets:
                    w.handle_event(event)
                self.events()

            if resized_to is not None:
                self.resize(resized_to)

            for task in self.delayed_tasks[:]:
                task["time_left"] -= dt
                if task["time_left"] <= 0:
                    self.delayed_tasks.remove(task)
                    if task["callback"]:
                        try:
                            task["callback"]()
                        except Exception as e:
                            dev.error("wait callback error: %s", e)

            self.window.fill()
            pre_dirty_rects = [
                py.Rect(w.rect)
                for w in self._widgets
                if getattr(w, "_dirty", False) and getattr(w, "rect", None) is not None
            ]

            for w in self._widgets:
                w.update(dt)
            self.update(dt)
            dirty_rects = self.collect_dirty_rects(
                self._widgets,
                extra_rects=pre_dirty_rects,
                clear_dirty=True,
            )

            if resized_to is not None:
                self.window.fill()
                self.draw()
                for w in self._widgets:
                    if not getattr(w, "visible", True):
                        continue
                    self._blit_widget(w, self.window.screen)
                    w.draw_overlay(self.window.screen)
                self.window.flip()
                # Refresh last-drawn bookkeeping so next frame doesn't
                # think everything moved.
                self.collect_dirty_rects(self._widgets, clear_dirty=True)
            elif dirty_rects:
                for r in dirty_rects:
                    self.window.screen.fill(self.window.bg, r)
                self.draw()
                for w in self._widgets:
                    if not getattr(w, "visible", True):
                        continue
                    w_rect = getattr(w, "rect", None)
                    if w_rect is None or any(w_rect.colliderect(r) for r in dirty_rects):
                        self._blit_widget(w, self.window.screen)
                        w.draw_overlay(self.window.screen)
                self.present_dirty(dirty_rects)

        log.info("App closed")

    # --- hooks (override in subclass) ------------------------------------

    def events(self) -> None:
        """Called once per frame, after events are dispatched to widgets."""

    def draw(self) -> None:
        """Called once per frame, after widget draw, before flip."""

    def resize(self, size: tuple[int, int]) -> None:
        """Called with the new (w, h) when the window is resized."""

    def update(self, dt: float) -> None:
        pass

    def wait(self, seconds: float, callback):
        """Non-blocking delay. Runs callback after 'seconds' without freezing the app."""
        self.delayed_tasks.append({
            "time_left": seconds,
            "callback": callback,
        })

    def rotate_widget(self, widget: Renderable, angle: float):
        """Rotates a widget's surface by a specified angle while preserving its center position."""
        if not hasattr(widget, "surface") or widget.surface is None:
            return

        center_pos = widget.rect.center
        widget.surface = py.transform.rotate(widget.surface, angle)
        widget.rect = widget.surface.get_rect(center=center_pos)
        widget._dirty = True

    def collect_dirty_rects(
        self,
        widgets: Iterable[Any] | None = None,
        extra_rects: Iterable[py.Rect] = (),
        *,
        clear_dirty: bool = True,
    ) -> list[py.Rect]:
        """Collects clipped, non-empty rects from widgets (and any extra rects).

        Also picks up the previous on-screen rect when a widget moved, so
        moving widgets don't leave ghosts, and unions in each active
        animation's render_rect() so overlays drawn outside the widget
        rect get presented too.
        """
        target_widgets = self._widgets if widgets is None else widgets
        screen_rect = self.window.screen.get_rect()
        dirty: list[py.Rect] = []

        def _emit(r):
            if r is None:
                return
            clipped = py.Rect(r).clip(screen_rect)
            if clipped.width > 0 and clipped.height > 0:
                dirty.append(clipped)

        for w in target_widgets:
            rect = getattr(w, "rect", None)
            if rect is None:
                continue

            is_dirty = bool(getattr(w, "_dirty", False))
            prev = getattr(w, "_last_drawn_rect", None)
            moved = prev is not None and prev != rect

            if is_dirty or moved:
                _emit(rect)
                if moved:
                    _emit(prev)

            # Extend the dirty area for any animation that draws outside
            # the widget's own rect (shapes, spinning lines, LaTeX, etc.).
            animator = getattr(w, "animator", None)
            if animator is not None:
                for a in getattr(animator, "_active", ()):
                    rr = getattr(a, "render_rect", None)
                    if rr is None:
                        continue
                    extra = rr()
                    if extra is not None:
                        _emit(extra)

            if clear_dirty and hasattr(w, "_dirty"):
                w._dirty = False
            w._last_drawn_rect = py.Rect(rect)

        for r in extra_rects:
            _emit(r)

        return dirty

    def present_dirty(self, dirty_rects: list[py.Rect]) -> None:
        """Updates only the given dirty rects if non-empty."""
        if dirty_rects:
            py.display.update(dirty_rects)

    def _blit_widget(self, w, screen: py.Surface) -> None:
        """Draw a widget, honoring w._alpha even if w.draw() overrides."""
        alpha = getattr(w, "_alpha", 255)
        surf = getattr(w, "surface", None)
        if alpha >= 255 or surf is None:
            w.draw(screen)
            return
        # Temporarily swap surface with a faded copy so w.draw() blits it.
        faded = surf.copy()
        faded.set_alpha(alpha)
        w.surface = faded
        try:
            w.draw(screen)
        finally:
            w.surface = surf