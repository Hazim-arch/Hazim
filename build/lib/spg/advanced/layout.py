from ezpg.base_widgets.layout import LayoutContainer
from ezpg.widgettypes import WidgetTypes
from ezpg.logger import logger

class VBox(LayoutContainer):
    widget_type = WidgetTypes.VBOX
    
    def __init__(self, ID, *args, **kwargs):
        self._id = ID
        logger.info(f"creating VBox [{self._id}]")
        super().__init__(ID, *args, **kwargs)

    def reposition(self):
        logger.debug(f"repositioning for VBox [{self._id}]")
        current_y = self.rect.y
        for child in self.children:
            child.rect.x = self.rect.x
            child.rect.y = current_y
            current_y += child.rect.height + self.spacing

    @property
    def widget_id(self):
        return self._id


class HBox(LayoutContainer):
    widget_type = WidgetTypes.HBOX
    
    def __init__(self, ID, *args, **kwargs):
        self._id = ID
        logger.info(f"creating HBox [{self._id}]")
        super().__init__(ID, *args, **kwargs)

    def reposition(self):
        logger.debug(f"repositioning for HBox [{self._id}]")
        current_x = self.rect.x
        for child in self.children:
            child.rect.x = current_x
            child.rect.y = self.rect.y
            current_x += child.rect.width + self.spacing

    @property
    def widget_id(self):
        return self._id