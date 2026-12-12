from __future__ import annotations

from typing import Any

from spg.context import ctx
from spg.logger import dev
from spg.widgettypes import resolve_color
from spg.widgets.yaml import YAML
from spg.core.interwidgets import InterWidgets


class Settings(InterWidgets):
    """Declarative YAML-backed settings controller built on SPG's YAML helper."""

    def __init__(
        self,
        uid,
        schema: dict[str, dict[str, Any]],
        filepath: str = "settings.yml",
        defaults: dict[str, str] | None = None,
    ) -> None:
        super().__init__(uid)
        self.uid: str = uid
        self.schema: dict[str, dict[str, Any]] = schema
        self._yaml: YAML = YAML(uid=uid, filepath=filepath)
        self.current: dict[str, str] = {}

        # 1. Seed default choice for each group (explicit defaults or first option)
        seed_defaults: dict[str, Any] = {}
        for group, options in self.schema.items():
            if defaults and group in defaults:
                choice = defaults[group]
            elif options:
                choice = next(iter(options.keys()))
            else:
                continue
            self.current[group] = choice
            self._set_nested(seed_defaults, group, choice)

        # 2. Load saved settings from YAML (creates file with seed_defaults if missing)
        loaded: dict[str, Any] = self._yaml.load(default=seed_defaults)
        for group, options in self.schema.items():
            saved = self._yaml.get(group) if "/" in group else loaded.get(group)
            if isinstance(saved, str) and saved in options:
                self.current[group] = saved

        # 3. Apply initial active settings without animation on startup
        for group, choice in self.current.items():
            self._apply(group, choice, allow_animation=False)

    # --- public API ------------------------------------------------------

    def switch(self, group: str, option: str) -> None:
        """Switch a setting group to a new option, apply to widgets, and save via YAML."""
        if group not in self.schema:
            raise KeyError(f"Unknown settings group {group!r}")
        if option not in self.schema[group]:
            raise KeyError(f"Unknown option {option!r} for settings group {group!r}")

        self.current[group] = option
        self._apply(group, option, allow_animation=True)
        self._yaml.add(f"{group}={option}")
        dev.debug("Settings switched %s -> %s", group, option)

    def toggle(self, group: str) -> str:
        """Cycle to the next option in a settings group and return the new active option."""
        options = list(self.schema[group].keys())
        curr = self.current.get(group, options[0])
        next_idx = (options.index(curr) + 1) % len(options)
        next_opt = options[next_idx]
        self.switch(group, next_opt)
        return next_opt

    def get(self, group: str) -> str | None:
        """Return the currently active option name for a group."""
        return self.current.get(group)

    def bind(
        self,
        group: str,
        option: str,
        *,
        target: Any = None,
        targets: list[Any] | tuple[Any, ...] | None = None,
        property: str,
        value: Any,
        animation: bool = False,
        duration: float = 0.25,
    ) -> Settings:
        """Attach an additional widget rule to an existing option and apply if active."""
        rule: dict[str, Any] = {
            "property": property,
            "value": value,
            "animation": animation,
            "duration": duration,
        }
        if target is not None:
            rule["target"] = target
        if targets is not None:
            rule["targets"] = list(targets)

        group_map = self.schema.setdefault(group, {})
        existing = group_map.get(option)
        if existing is None:
            group_map[option] = [rule]
        elif isinstance(existing, list):
            existing.append(rule)
        else:
            group_map[option] = [existing, rule]

        if self.current.get(group) == option:
            self._apply_rules([rule], allow_animation=False)
        return self

    # --- internals -------------------------------------------------------

    @staticmethod
    def _set_nested(root: dict[str, Any], path: str, value: Any) -> None:
        keys = [k.strip() for k in path.split("/") if k.strip()]
        node = root
        for k in keys[:-1]:
            node = node.setdefault(k, {})
        if keys:
            node[keys[-1]] = value

    def _resolve_target(self, target: Any) -> Any:
        if isinstance(target, str) and ctx.has_app:
            return ctx.app.get(target)
        return target

    def _apply(self, group: str, option: str, allow_animation: bool = True) -> None:
        rules = self.schema.get(group, {}).get(option)
        if not rules:
            return
        rule_list: list[dict[str, Any]] = rules if isinstance(rules, list) else [rules]
        self._apply_rules(rule_list, allow_animation=allow_animation)

    def _apply_rules(
        self, rule_list: list[dict[str, Any]], allow_animation: bool = True
    ) -> None:
        for rule in rule_list:
            prop: str | None = rule.get("property")
            value: Any = rule.get("value")
            animate: bool = bool(rule.get("animation", False)) and allow_animation
            if not prop:
                continue

            raw_targets: list[Any] = []
            if "targets" in rule and isinstance(rule["targets"], (list, tuple)):
                raw_targets.extend(rule["targets"])
            if "target" in rule and rule["target"] is not None:
                raw_targets.append(rule["target"])

            is_color_prop = prop in (
                "bg_color",
                "_bg_color",
                "text_color",
                "_text_color",
                "border_color",
            )

            for raw_t in raw_targets:
                target = self._resolve_target(raw_t)
                if target is None:
                    continue

                if animate and is_color_prop and hasattr(target, "animator"):
                    anim_attr = (
                        "_bg_color"
                        if prop == "bg_color"
                        else ("_text_color" if prop == "text_color" else prop)
                    )
                    c = resolve_color(value)
                    target.animator.change_color(
                        anim_attr,
                        (c.r, c.g, c.b),
                        duration=float(rule.get("duration", 0.25)),
                    )
                else:
                    setattr(target, prop, value)
                    if hasattr(target, "bake"):
                        target.bake()
