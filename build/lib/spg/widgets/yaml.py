from __future__ import annotations
from typing import Any

import os
import yaml as _yaml

from spg.logger import dev
from spg.core.interwidgets import InterWidgets

class YAML(InterWidgets):
    def __init__(self, uid: str = "yaml", filepath: str = "YAML.yaml"):
        self.filepath = filepath
        super().__init__(uid)

    # --- read / write whole file ----------------------------------------

    def load(self, default: dict | None = None) -> dict:
        default = default or {}
        if not os.path.exists(self.filepath):
            dev.debug("YAML %r missing; writing defaults", self.filepath)
            self.save(default)
            return default
        try:
            with open(self.filepath, "r", encoding="utf-8") as f:
                data = _yaml.safe_load(f)
            if data is None:
                return default
            if not isinstance(data, dict):
                dev.warn("YAML %r top-level is %s; using defaults",
                         self.filepath, type(data).__name__)
                return default
            return data
        except Exception as e:
            dev.error("YAML %r load failed: %s", self.filepath, e)
            return default

    def save(self, data: dict) -> bool:
        try:
            os.makedirs(os.path.dirname(os.path.abspath(self.filepath)),
                        exist_ok=True)
            with open(self.filepath, "w", encoding="utf-8") as f:
                _yaml.dump(data, f, default_flow_style=False)
            return True
        except Exception as e:
            dev.error("YAML %r save failed: %s", self.filepath, e)
            return False

    # --- entry helpers ---------------------------------------------------

    def get(self, entry: str, default: Any = None) -> Any:
        keys, _ = self._parse(entry)
        if keys is None:
            return default
        data = self._read()
        if data is None:
            return default
        node = data
        for k in keys:
            if isinstance(node, dict) and k in node:
                node = node[k]
            else:
                return default
        return node

    def add(self, entry: str) -> bool:
        keys, raw = self._parse(entry)
        if keys is None:
            return False
        if raw is None:
            dev.warn("YAML add(%r): missing '=value'", entry)
            return False
        data = self._read()
        if data is None:
            return False

        node = data
        for k in keys[:-1]:
            child = node.get(k)
            if child is None:
                child = node[k] = {}
            elif not isinstance(child, dict):
                dev.warn("YAML add(%r): %r is a value, not a section", entry, k)
                return False
            node = child

        last = keys[-1]
        if isinstance(node.get(last), dict):
            dev.warn("YAML add(%r): %r is a section", entry, last)
            return False
        node[last] = self._parse_value(raw)
        return self.save(data)

    def remove(self, entry: str) -> bool:
        keys, raw = self._parse(entry)
        if keys is None:
            return False
        data = self._read()
        if data is None:
            return False
        node = data
        for k in keys[:-1]:
            node = node.get(k)
            if not isinstance(node, dict):
                return False
        last = keys[-1]
        if last not in node:
            return False
        if raw is not None and node[last] != self._parse_value(raw):
            dev.warn("YAML remove(%r): value mismatch", entry)
            return False
        del node[last]
        return self.save(data)

    @property
    def data(self) -> dict[str, Any]:
        loaded = self._read()
        return loaded if isinstance(loaded, dict) else {}
    
    # --- internals -------------------------------------------------------

    @staticmethod
    def _parse(entry: str):
        path, sep, raw = entry.partition("=")
        path = path.strip()
        if not path:
            dev.warn("YAML entry %r has no path", entry)
            return None, None
        keys = [k.strip() for k in path.split("/") if k.strip()]
        if not keys:
            return None, None
        return keys, (raw.strip() if sep else None)

    @staticmethod
    def _parse_value(raw):
        try:
            v = _yaml.safe_load(raw)
        except _yaml.YAMLError:
            return raw
        return raw if v is None and raw != "" else v

    def _read(self) -> dict | None:
        try:
            with open(self.filepath, "r", encoding="utf-8") as f:
                data = _yaml.safe_load(f)
        except FileNotFoundError:
            return {}
        except Exception as e:
            dev.error("YAML %r read failed: %s", self.filepath, e)
            return None
        if data is None:
            return {}
        if not isinstance(data, dict):
            return None
        return data