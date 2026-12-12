from spg.core.interwidgets import InterWidgets
from spg.widgettypes import SizeSpec, PosSpec, resolve_size, resolve_pos
from spg.widgets.label import Label
from spg.widgets.layout import VBox
from spg.context import ctx


class SettingsUI(InterWidgets):
    def __init__(self, uid: str, size: SizeSpec, pos: PosSpec, spacing: int = 5) -> None:
        super().__init__(uid)

        self.uid = uid
        self.size = resolve_size(size, ctx.size)
        self.pos = resolve_pos(pos, self.size, ctx.size)
        self.settings = {}

        self.settings_Vbox = VBox(uid + "VBox", self.pos, spacing)

    def string(self):
        pass