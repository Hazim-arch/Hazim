import inspect
import typing
import taichi as ti
from taichi.lang.kernel_impl import _kernel_impl

_INITIALIZED = False

def init_cfr(gpu: bool = True) -> None:
    global _INITIALIZED
    if not _INITIALIZED:
        try:
            ti.init(arch=ti.vulkan if gpu else ti.cpu, offline_cache=True)
        except Exception:
            ti.init(arch=ti.cpu)
        _INITIALIZED = True

def CFR(fn):
    """C Fast Rendering / Compute decorator powered by Taichi."""
    init_cfr()
    try:
        resolved = typing.get_type_hints(fn, globalns=fn.__globals__, localns=fn.__globals__)
        if resolved.get("return") is None:
            resolved.pop("return", None)
        fn.__annotations__ = resolved
        if hasattr(fn, "__signature__"):
            delattr(fn, "__signature__")
    except Exception as e:
        raise TypeError(f"@CFR failed to resolve type hints for {fn.__name__}: {e}") from e

    sig = inspect.signature(fn)
    if "self" in sig.parameters and sig.parameters["self"].annotation is inspect.Parameter.empty:
        fn.__annotations__["self"] = ti.template()
    return _kernel_impl(fn, level_of_class_stackframe=3)


def cfr_func(fn):
    """Helper function decorator callable from inside @CFR kernels."""
    init_cfr()
    return ti.func(fn)
