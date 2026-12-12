from __future__ import annotations

from spg.context import ctx
from spg.widgets import Button
from spg.widgets.bar import Bar
from spg.widgettypes import ColorSpec


class Tabs:
    def __init__(
        self,
        uid: str,
        first_entry: str,
        pos: tuple[int, int],
        size: tuple[int, int],
        y_buffer: int,
        color: ColorSpec,
    ) -> None:
        self.uid: str = uid
        self.y_buffer: int = y_buffer

        # 1. Initialize Bar and auto-add to app
        self.bar: Bar = Bar(uid + "_bar", size=size, pos=pos, color=color)
        if ctx.has_app:
            ctx.app.add(self.bar)

        self.entries: list[Button] = []
        self.spacing: int = 10
        self.tab_width: int = 120

        # 2. Calculate uniform tab dimensions based on the Bar
        tab_height: int = size[1] - (self.y_buffer * 2)
        tab_pos: tuple[int, int] = (pos[0] + self.spacing, pos[1] + self.y_buffer)
        tab_size: tuple[int, int] = (self.tab_width, tab_height)

        self.First_entry: Button = Button(
            uid + "_" + first_entry,
            first_entry,
            None,
            tab_size,
            tab_pos,
            color=(30, 30, 30),
            text_color=(240, 240, 240),
            text_size=16,
        )
        self.First_entry.rounded(8)
        self.First_entry.add_outer_border((0, 255, 0), 1, 8)

        self.bar.add_item(self.First_entry)
        self.entries.append(self.First_entry)
        if ctx.has_app:
            ctx.app.add(self.First_entry)

    def add(
        self,
        entry: str,
        color: ColorSpec = (30, 30, 30),
        text_color: ColorSpec = (240, 240, 240),
        text_size: int = 16,
    ) -> Button:
        last_entry: Button = self.entries[-1]

        new_x: int = last_entry.rect.x + last_entry.rect.width + self.spacing
        new_y: int = self.bar.rect.y + self.y_buffer

        tab_height: int = self.bar.rect.height - (self.y_buffer * 2)
        tab_size: tuple[int, int] = (self.tab_width, tab_height)

        new_tab: Button = Button(
            f"{self.uid}_{entry}",
            entry,
            None,
            tab_size,
            (new_x, new_y),
            color=color,
            text_color=text_color,
            text_size=text_size,
        )
        new_tab.rounded(8)

        self.bar.add_item(new_tab)
        self.entries.append(new_tab)

        if ctx.has_app:
            ctx.app.add(new_tab)

        return new_tab

    def remove(self, entry_name: str) -> None:
        target_tab: Button | None = None
        target_index: int = -1

        for idx, tab in enumerate(self.entries):
            if tab.text == entry_name or tab.uid == f"{self.uid}_{entry_name}":
                target_tab = tab
                target_index = idx
                break

        if target_tab is not None:
            if hasattr(self.bar, "remove_item"):
                self.bar.remove_item(target_tab)
            if ctx.has_app and target_tab in ctx.app.widgets:
                ctx.app.remove(target_tab)

            self.entries.pop(target_index)
            self._reposition_tabs()

    def _reposition_tabs(self) -> None:
        tab_height: int = self.bar.rect.height - (self.y_buffer * 2)
        for idx, tab in enumerate(self.entries):
            if idx == 0:
                new_x: int = self.bar.rect.x + self.spacing
            else:
                prev_tab: Button = self.entries[idx - 1]
                new_x = prev_tab.rect.x + prev_tab.rect.width + self.spacing

            new_y: int = self.bar.rect.y + self.y_buffer

            tab.rect.x = new_x
            tab.rect.y = new_y
            tab.rect.height = tab_height
            tab.bake()
