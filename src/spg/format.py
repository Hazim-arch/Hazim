from __future__ import annotations

import json
import re
from typing import Any


class Format:
    __slots__ = ("obj", "pattern", "required")

    def __init__(self, obj: Any, pattern: Any, *, required: bool = False):
        self.obj = obj
        self.pattern = pattern
        self.required = required

    # --- public ----------------------------------------------------------

    def apply(self) -> Any:
        result = self._apply(self.obj, self.pattern)
        if self.required and (result is None or result == [] or result == {}):
            raise ValueError(
                f"Format: required pattern {self.pattern!r} did not match "
                f"object of type {type(self.obj).__name__}"
            )
        return result

    __call__ = apply

    # --- internals -------------------------------------------------------

    def _apply(self, obj: Any, pattern: Any) -> Any:
        if pattern is None:
            return obj
        if pattern is Ellipsis:
            # "Optional/pass-through" marker: keep whatever the model sent.
            return obj
        if isinstance(pattern, _OneOf):
            return self._apply_oneof(obj, pattern)
        if callable(pattern) and not isinstance(pattern, type):
            return pattern(obj)
        if isinstance(pattern, type):
            return obj if isinstance(obj, pattern) else None
        if isinstance(pattern, str):
            return self._regex(obj, pattern)
        if isinstance(pattern, dict):
            return self._schema(obj, pattern)
        if isinstance(pattern, list):
            return self._list(obj, pattern)
        raise TypeError(f"unsupported pattern type: {type(pattern).__name__}")


    def _apply_oneof(self, obj: Any, pattern: _OneOf) -> Any:
        if not isinstance(obj, dict):
            return None
        kind = obj.get(pattern.key)
        sub = pattern.cases.get(kind)
        if sub is None:
            return None
        # Reject missing `type` at the value level too.
        if obj.get(pattern.key) != kind:
            return None
        return self._apply(obj, sub)

    def _regex(self, obj: Any, pattern: str) -> Any:
        if not isinstance(obj, str):
            return None
        m = re.search(pattern, obj, re.DOTALL)
        if not m:
            return None
        return m.group(1) if m.groups() else m.group(0)

    def _schema(self, obj: Any, pattern: dict) -> Any:
        if not isinstance(obj, dict):
            return None
        out = {}
        for key, sub in pattern.items():
            if key not in obj:
                # Marked optional via `...` in the pattern value
                if sub is Ellipsis:
                    continue
                return None
            out[key] = self._apply(obj[key], sub)
        return out

    def _list(self, obj: Any, pattern: list) -> Any:
        if not isinstance(obj, list):
            return None
        if not pattern:
            return obj
        sub = pattern[0]
        return [self._apply(item, sub) for item in obj]

    # --- helpers ---------------------------------------------------------

    @classmethod
    def extract_json(cls, text: str) -> Any:
        """Convenience: pull the first balanced JSON object out of `text`."""
        start = text.find("{")
        if start == -1:
            return None
        depth = 0
        in_string = False
        escape = False
        for i in range(start, len(text)):
            c = text[i]
            if escape:
                escape = False
                continue
            if c == "\\":
                escape = True
                continue
            if c == '"':
                in_string = not in_string
                continue
            if in_string:
                continue
            if c == "{":
                depth += 1
            elif c == "}":
                depth -= 1
                if depth == 0:
                    raw = text[start:i + 1]
                    try:
                        return json.loads(raw)
                    except json.JSONDecodeError:
                        return None
        return None

    @staticmethod
    def oneof(key: str, cases: dict) -> _OneOf:
        return _OneOf(key, cases)

class _OneOf:
    __slots__ = ("key", "cases")

    def __init__(self, key: str, cases: dict):
        self.key = key
        self.cases = cases