from spg.widgets.label import Label

class Typewriter(Label):
    def __init__(self, uid, full_text: str, size, pos, speed=0.04, **kwargs):
        super().__init__(uid, text="", size=size, pos=pos, **kwargs)
        self.full_text = full_text
        self.speed = speed          # Seconds per character
        self.timer = 0.0
        self.char_index = 0
        self.is_finished = False

    def update(self, dt: float) -> None:
        super().update(dt)
        if not self.is_finished:
            self.timer += dt
            if self.timer >= self.speed:
                self.timer = 0.0
                self.char_index += 1
                
                # Update text up to current index
                self.text = self.full_text[:self.char_index]
                self.bake() # Re-render the text surface
                
                if self.char_index >= len(self.full_text):
                    self.is_finished = True