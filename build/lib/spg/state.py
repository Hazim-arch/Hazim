from __future__ import annotations
from typing import Callable, Any, Optional

from spg.logger import dev
from spg.core.renderable import Renderable


class StateMachine(Renderable):
    __slots__ = ("uid", "_states", "_current", "_started", "_on_change", "_app", "_state_widgets", "_global_actions")

    def __init__(self, uid: str,
                 states: Optional[dict[str, Callable[[], Any]]] = None,
                 initial: Optional[str] = None,
                 on_change: Optional[Callable[[str, str], None]] = None,
                 app: Optional[Any] = None):
        self.uid = uid
        self._states: dict[str, Callable[[], Any]] = dict(states or {})
        self._current: Optional[str] = None
        self._started = False
        self._app = app
        self._state_widgets: dict[str, list[Renderable]] = {}
        self._global_actions: list[tuple[Callable[[str], Any], set[str]]] = []

        if on_change is None and self._app is not None:
            self._on_change = self._auto_cleanup_on_change
        else:
            self._on_change = on_change

        if initial is not None:
            if initial not in self._states:
                raise ValueError(f"initial state {initial!r} not in {list(self._states)}")
            self._current = initial
        elif self._states:
            self._current = next(iter(self._states))

        dev.debug("StateMachine %r initial=%r", uid, self._current)

    @property
    def current(self) -> Optional[str]:
        return self._current

    def add(self, name: str, action: Callable[[], Any]) -> None:
        if name in self._states:
            raise ValueError(f"state {name!r} already exists")
        self._states[name] = action
        if self._current is None:
            self._current = name

    def add_widget(self, state_name: str, widget: Renderable) -> None:
        """Adds a widget and binds it to a specific state for automatic cleanup."""
        if state_name not in self._state_widgets:
            self._state_widgets[state_name] = []
        
        self._state_widgets[state_name].append(widget)
        if self._app is not None:
            self._app.add(widget)

    def _auto_cleanup_on_change(self, prev: str, name: str) -> None:
        """Automatically removes widgets belonging to the previous state."""
        if prev in self._state_widgets:
            dev.debug("StateMachine %r cleaning up widgets for state %r", self.uid, prev)
            for widget in self._state_widgets[prev]:
                if self._app is not None:
                    self._app.remove(widget)
            self._state_widgets[prev].clear()

    def all_states_do(self, callback: Callable[[str], Any], expect: list[str] | str | None = None) -> None:
        """Register a function to run on every state entry, skipping any states in 'expect'."""
        if isinstance(expect, str):
            expect = [expect]
        expect_set = set(expect or [])
        self._global_actions.append((callback, expect_set))

    def start(self) -> Any:
        if self._started:
            return None
        self._started = True
        return self._enter(self._current, None)

    def to(self, name: str) -> Any:
        if name not in self._states:
            raise ValueError(f"state {name!r} not in {list(self._states)}")
        if name == self._current:
            return None
        prev, self._current = self._current, name
        self._started = True
        return self._enter(name, prev)

    def _enter(self, name: Optional[str], prev: Optional[str]) -> Any:
        if name is None:
            return None
        if self._on_change is not None and prev is not None:
            self._on_change(prev, name)
        
        dev.debug("StateMachine %r: %s -> %s", self.uid, prev, name)
        
        # 1. Run the specific state's action function
        result = self._states[name]()

        # 2. Run any registered global actions for this state (if not skipped)
        for callback, expect_set in self._global_actions:
            if name not in expect_set:
                callback(name)

        return result