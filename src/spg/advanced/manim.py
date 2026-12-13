import os
import pygame as py

from spg.widgettypes import resolve_pos, resolve_size
from spg.core.renderable import Renderable
from spg.context import ctx
from spg.logger import dev

class ManimWidget(Renderable):
    def __init__(
        self,
        pos: tuple[int, int] | str = (0, 0),
        size: tuple[int, int] | str = (640, 360)
    ):
        w_width, w_height = py.display.get_surface().get_size() if py.display.get_init() else (1920, 1080)
        
        parsed_pos = resolve_pos(pos) if isinstance(pos, str) else pos
        parsed_size = resolve_size(size) if isinstance(size, str) else size

        rect = py.Rect(int(parsed_pos[0]), int(parsed_pos[1]), int(parsed_size[0]), int(parsed_size[1]))
        super().__init__(rect)

        self.surface = py.Surface((self.rect.width, self.rect.height))
        
        # Store original raw surfaces so we can re-scale them if resized
        self._raw_frames: list[py.Surface] = []
        self.frames: list[py.Surface] = []
        
        self.current_frame_idx = 0
        self.fps = 30
        self.is_playing = False
        self.loop = True
        self.frame_timer = 0

    def load_frame_sequence(self, folder_path: str):
        """Loads pre-rendered Manim PNG frames from a directory."""
        self._raw_frames.clear()
        self.frames.clear()
        
        if not os.path.exists(folder_path):
            dev.error(f"Manim frame directory not found: {folder_path}")
            return

        # Sort frame filenames numerically/lexicographically
        frame_files = sorted(
            [f for f in os.listdir(folder_path) if f.endswith(('.png', '.jpg'))]
        )
        
        for file in frame_files:
            full_path = os.path.join(folder_path, file)
            img = py.image.load(full_path).convert_alpha()
            self._raw_frames.append(img)

        # Scale frames to current dimensions
        self._rescale_frames()
        dev.info(f"Loaded {len(self.frames)} Manim frames into ManimWidget.")
        self.current_frame_idx = 0

    def _rescale_frames(self):
        self.frames = [
            py.transform.smoothscale(img, (max(1, self.rect.width), max(1, self.rect.height)))
            for img in self._raw_frames
        ]
        self.surface = py.Surface((max(1, self.rect.width), max(1, self.rect.height)))

    def play(self):
        self.is_playing = True

    def pause(self):
        self.is_playing = False

    def step_forward(self):
        if self.frames:
            self.current_frame_idx = (self.current_frame_idx + 1) % len(self.frames)

    def update_animation(self, dt: float):
        """Advances the frame timer according to target FPS without blocking UI."""
        super().update(dt)
        
        if self.is_playing and self.frames:
            self.frame_timer += dt
            frame_duration = 1.0 / self.fps

            if self.frame_timer >= frame_duration:
                self.frame_timer -= frame_duration
                self.current_frame_idx += 1

                if self.current_frame_idx >= len(self.frames):
                    if self.loop:
                        self.current_frame_idx = 0
                    else:
                        self.current_frame_idx = len(self.frames) - 1
                        self.is_playing = False

    def draw(self, screen=None):
        """Matches Renderable.draw() signature (no extra arguments)."""
        if screen is None:
            from spg.context import ctx as _ctx
            screen = _ctx.window
        super().draw(screen)
        
        from spg.context import ctx as _ctx
        if not _ctx.has_app:
            return
        win = _ctx.window
        if win:
            if self.frames and self.current_frame_idx < len(self.frames):
                win.blit(self.frames[self.current_frame_idx], self.rect.topleft)
            else:
                self.surface.fill((15, 15, 20))
                win.blit(self.surface, self.rect.topleft)

    # --- PROPERTY HOOKS FOR RESIZING ---

    def resize(self, size):
        """Automatically called whenever widget.size is modified."""
        if self._raw_frames:
            self._rescale_frames()