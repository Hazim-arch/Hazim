# SPG — Simplified Pygame

A tiny widget framework on top of pygame. Build an `App`, add widgets, done.

**Features**
- Fast: cached surfaces, dirty-rect baking, animator overlays (no per-frame re-render)
- Small API: one class per widget, clear names
- Animations bundled into the widget: `widget.animator.fade_in()` just works
- Custom widgets: subclass `Renderable` in ~10 lines
- YAML config helper included
- Friendly logs for users and developers

## Install

```bash
pip install spg pygame pyyaml

## Hello world

import spg

class MyApp(spg.App):
    def __init__(self):
        super().__init__("SPG demo")
        self.add(spg.Label("greeting", "Hello, world!", pos="center"))

MyApp().run()