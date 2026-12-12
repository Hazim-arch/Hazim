import logging
import os
import sys

_COLORS = {
    "DEBUG": "\033[38;5;208m",
    "INFO":  "\033[1;32m",
    "WARN":  "\033[1;33m",
    "ERROR": "\033[1;31m",
    "RESET": "\033[0m",
}


class _UserFormatter(logging.Formatter):
    def format(self, record):
        c = _COLORS.get(record.levelname, _COLORS["RESET"])
        return f"{c}SPG{_COLORS['RESET']} {record.getMessage()}"


class _DevFormatter(logging.Formatter):
    def format(self, record):
        c = _COLORS.get(record.levelname, _COLORS["RESET"])
        loc = f"{record.filename}:{record.lineno}"
        return f"{c}[{record.levelname}]{_COLORS['RESET']} {loc}  {record.getMessage()}"


def _build(name: str, level: int, fmt: logging.Formatter, propagate: bool = False):
    lg = logging.getLogger(name)
    lg.setLevel(level)
    lg.propagate = propagate
    if not lg.handlers:
        h = logging.StreamHandler(sys.stdout)
        h.setFormatter(fmt)
        lg.addHandler(h)
    return lg


_console_level = logging.DEBUG if os.environ.get("SPG_LOG", "").lower() == "debug" else logging.INFO
log = _build("spg", logging.INFO, _UserFormatter())
dev = _build("spg.dev", _console_level, _DevFormatter())

# File handler on the root SPG logger — captures everything at DEBUG.
_root = logging.getLogger("spg")
_root.setLevel(logging.DEBUG)
if not any(isinstance(h, logging.FileHandler) for h in _root.handlers):
    _fh = logging.FileHandler("spg.log", mode="w", encoding="utf-8")
    _fh.setLevel(logging.DEBUG)
    _fh.setFormatter(logging.Formatter(
        "%(asctime)s [%(levelname)s] %(name)s %(filename)s:%(lineno)d  %(message)s"
    ))
    _root.addHandler(_fh)


def enable_debug():
    """Turn on dev-level console output at runtime."""
    dev.setLevel(logging.DEBUG)


def disable_debug():
    dev.setLevel(logging.INFO)