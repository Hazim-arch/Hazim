from typing import Any

class SGroup:
    def __init__(self, widgets: list[Any] | tuple[Any, ...]):
        self.widgets = list(widgets)

    def add(self, widget: Any):
        self.widgets.append(widget)

    def move(self, dx: int, dy: int):
        for widget in self.widgets:
            if hasattr(widget, "rect"):
                widget.rect.x += dx
                widget.rect.y += dy

    def animated_move(self, target_center: tuple[int, int], duration: float = 0.6):
        if not self.widgets:
            return
        
        # Use the first widget (eye_ball) as the reference anchor point
        anchor = self.widgets[0]
        if hasattr(anchor, "rect"):
            # Calculate the center delta (how far the group needs to travel)
            current_center = anchor.rect.center
            dx = target_center[0] - current_center[0]
            dy = target_center[1] - current_center[1]

            # Shift every widget's topleft destination by that exact same delta
            for widget in self.widgets:
                if hasattr(widget, "animator") and hasattr(widget, "rect"):
                    current_topleft = widget.rect.topleft
                    new_topleft = (current_topleft[0] + dx, current_topleft[1] + dy)
                    widget.animator.move_to(new_topleft, duration)