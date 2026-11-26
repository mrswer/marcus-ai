"""
The single Marcus instance per process.

`marcus_core()` returns the one running instance; `set_marcus_core()` registers it once at
bootstrap (see `Marcus.bootstrap`). A plain module global, not a contextvar
— there is exactly one instance per process, shared by every request.

Internal plumbing behind the `marcus` package front door: user code never names
`marcus_core()`, it reaches ambient state with `from marcus import ...`. The per-request
context lives in `marcus.ambient.context_vars`.
"""

from contextlib import contextmanager
from contextvars import ContextVar
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from marcus.core.marcus import Marcus


_marcus_core: "Marcus | None" = None


def marcus_core() -> "Marcus":
    """Return the one Marcus instance. Internal usage only."""
    if _marcus_core is None:
        raise RuntimeError("Marcus is not bootstrapped yet.")
    return _marcus_core


def set_marcus_core(instance: "Marcus") -> None:
    """Register the process-wide Marcus instance (called at bootstrap)."""
    global _marcus_core
    _marcus_core = instance


# Which plugin's code is currently executing. Set by the framework wherever it
# dispatches into a plugin (endpoint handler, hook, tool), reset on the way out.
# A contextvar rather than a call-stack walk: frames lie once a decorator or a
# wrapper sits between the framework and the plugin function, and each asyncio
# Task gets its own copy so concurrent requests never see each other's plugin.
_plugin_id: ContextVar["str | None"] = ContextVar("marcus_plugin_id", default=None)


@contextmanager
def use_plugin(plugin_id: "str | None"):
    """Mark the plugin owning the code about to run (set + reset)."""
    token = _plugin_id.set(plugin_id)
    try:
        yield
    finally:
        _plugin_id.reset(token)


class _PluginProxy:
    """Live proxy to the plugin that owns the calling code.

    `from marcus import plugin` binds this once; every attribute read resolves the
    plugin whose code is currently executing. Lets plugin code reach its own
    metadata/path — `plugin.path` — without importing Marcus handle or
    threading `self`.
    """

    def _plugin(self):
        plugin_id = _plugin_id.get()
        if plugin_id is None:
            raise RuntimeError(
                "`plugin` is only available inside plugin code the framework "
                "dispatched into — an endpoint handler, a hook, or a tool. "
                "It cannot be read at import time or from core."
            )
        return marcus_core().plugin_manager.plugins[plugin_id]

    def __getattr__(self, name):
        return getattr(self._plugin(), name)

    def __repr__(self):
        plugin_id = _plugin_id.get()
        if plugin_id is None:
            return "<marcus.plugin (outside plugin code)>"
        return f"<marcus.plugin {plugin_id}>"


plugin = _PluginProxy()
