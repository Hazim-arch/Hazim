from __future__ import annotations
import pygame as py

from spg.context import ctx
from spg.core.renderable import Renderable

from typing import Iterable, Any

class SubApp(Renderable):
    def __init__(self, uid: str, size: tuple[int, int], pos: tuple[int, int] = (0, 0)):
        super().__init__(uid)
        self.uid = uid
        self.size = size
        self.pos = pos
        
        # Create an internal Pygame surface for off-screen / isolated rendering
        self.surface = py.Surface(size, py.SRCALPHA)
        
        # Widget registry and lists mimicking App
        self._widgets: list[Renderable] = []
        self._by_uid: dict[str, Renderable] = {}
        
        # Rect for positioning and event handling offset
        self.rect = py.Rect(pos[0], pos[1], size[0], size[1])

    def _children_of(self, widget: Any) -> Iterable[Any]:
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
            self._by_uid[uid] = w

    def add(self, widget: Renderable) -> None:
        if widget is None:
            raise ValueError("SubApp.add(None)")
        if widget not in self._widgets:
            self._widgets.append(widget)
        self._register(widget)

    def remove(self, widget: Renderable) -> None:
        if widget is None:
            raise ValueError("SubApp.remove(None)")
        if widget in self._widgets:
            self._widgets.remove(widget)
            for w in self._walk(widget):
                uid = getattr(w, "uid", None)
                if uid is not None:
                    self._by_uid.pop(uid, None)

    add_widget = add
    remove_widget = remove

    @property
    def widgets(self) -> list[Renderable]:
        return self._widgets

    def handle_event(self, event: py.event.Event) -> None:
        if hasattr(event, "pos"):
            # Create a copy or modify the event position relative to this SubApp's position
            original_pos = event.pos
            local_pos = (original_pos[0] - self.pos[0], original_pos[1] - self.pos[1])
            
            # Temporarily replace event pos for children
            event.pos = local_pos
            
            for w in self._widgets:
                if hasattr(w, "handle_event"):
                    w.handle_event(event)
            
            # Restore original pos for other system handlers
            event.pos = original_pos
        else:
            # Non-mouse events (like keyboard events) don't have a pos
            for w in self._widgets:
                if hasattr(w, "handle_event"):
                    w.handle_event(event)

    def update(self, dt: float) -> None:
        """Update all widgets inside this sub-app."""
        for w in self._widgets:
            if hasattr(w, "update"):
                w.update(dt)

    def draw(self, screen=None) -> None:
        if screen is None:
            screen = ctx.window
        """Draw all internal widgets onto the sub-app surface, then blit to main screen."""
        # Clear the sub-app surface (transparent background)
        self.surface.fill((0, 0, 0, 0))
        
        # Draw all internal widgets onto self.surface
        for w in self._widgets:
            if hasattr(w, "draw"):
                w.draw(self.surface)
            if hasattr(w, "draw_overlay"):
                w.draw_overlay(self.surface)
                
        # Blit the sub-app surface onto the main window screen at its position
        screen.blit(self.surface, self.pos)

    def draw_overlay(self, screen: py.Surface) -> None:
        pass

    def resize(self, size: tuple[int, int]) -> None:
        """Resize the sub-app surface and propagate resize to children."""
        self.size = size
        self.surface = py.Surface(size, py.SRCALPHA)
        self.rect.size = size
        for w in self._widgets:
            if hasattr(w, "resize"):
                w.resize(size)