from __future__ import annotations
import pygame as py
from pyvidplayer2 import Video

from spg.core.renderable import Renderable
from spg.widgettypes import W, resolve_pos, resolve_size
from spg.logger import dev
from spg.context import ctx

class VideoPlayer(Renderable):
    widget_type = W.VIDEO
    DEFAULT_SIZE = (320, 240)

    def __init__(self, uid, video_path: str = "", size=(320, 240), pos=(0, 0), *, 
                 loop: bool = False, volume: float = 1.0):
        self.uid = uid
        self.video_path = video_path
        self.volume = volume

        # --- Geometry resolution ---
        w, h = resolve_size(size)
        x, y = resolve_pos(pos, (w, h))
        super().__init__(uid, py.Rect(x, y, w, h))

        # --- Initialize Video ---
        if self.video_path:
            # Pass dimensions into pyvidplayer2's resize argument during init
            self.video = Video(self.video_path)
            self.video.resize((w, h))
            self.video.set_volume(self.volume)
            if loop:
                if self.is_ended: 
                    self.video.restart()
        else:
            self.video = None

        dev.debug("VideoPlayer initialized with path: %s", video_path)

    # --- Playback Controls ---
    def play(self) -> None:
        if self.video:
            self.video.resume()

    def pause(self) -> None:
        if self.video:
            self.video.pause()

    def toggle_pause(self) -> None:
        if self.video:
            self.video.toggle_pause()

    def stop(self) -> None:
        if self.video:
            self.video.stop()

    # --- Lifecycle Hooks Override ---
    def update(self, dt: float) -> None:
        super().update(dt)
        if self.video and self.visible:
            self.video.update()

    def draw(self, screen=None) -> None:
        if screen is None:
            screen = ctx.window
        if self.visible and self.video:
            # pyvidplayer2 draws directly onto the target surface at the given coordinates
            self.video.draw(screen, self.rect.topleft)


    def resize(self, size: tuple[int, int]) -> None:
        w, h = max(1, int(size[0])), max(1, int(size[1]))
        self.rect.width, self.rect.height = w, h
        if self.video:
            # Using resize() instead of set_size() here
            self.video.resize((w, h))
        self._dirty = True

    def close(self) -> None:
        if self.video:
            self.video.close()

    def handle_event(self, event: py.event.Event) -> None:
            if event.type == py.KEYDOWN:
                if event.key == py.K_SPACE:
                    self.toggle_pause()
                elif event.key == py.K_r:
                    if self.video:
                        self.video.restart()

    @property
    def video_filepath(self):
        return self.video_path

    @video_filepath.setter
    def video_filepath(self, new_path):
        self.video_path = new_path

    @property
    def video_volume(self):
        return self.volume

    @video_volume.setter
    def video_volume(self, new_volume):
        self.volume = new_volume
        if self.video is not None:
            self.video.set_volume(new_volume)

    @property
    def is_ended(self) -> bool:
        if self.video:
            # pyvidplayer2 sets active to False when the video finishes
            return not self.video.active
        return False