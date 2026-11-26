import sys
from typing import TYPE_CHECKING

from marcus import log
from marcus.ambient.runtime import set_marcus_core
from marcus.plugin_manager.plugin_manager import PluginManager
from marcus.services.factory import Registry

if TYPE_CHECKING:
    from marcus.services.service import Service
    from marcus.plugin_manager.plugin import Plugin


class Marcus:
    """
    The framework core.

    The one Marcus instance per process (reached internally via `marcus_core()`).
    It is internal plumbing behind the `marcus` package front door — user code never
    names it; it reaches ambient state with `from marcus import ...`.
    """

    async def bootstrap(self, fastapi_app):
        """Marcus initialization.

        At bootstraps it loads all main components and services added by plugins.
        """

        # register this as the one Marcus instance for the process
        set_marcus_core(self)

        # the registry: a plain dict of service classes + a singleton cache
        self.registry = Registry(self)

        try:
            # reference to the FastAPI object
            self.fastapi_app = fastapi_app

            # instantiate the plugin manager
            self.plugin_manager = PluginManager()
            self.plugin_manager.on_refresh_callbacks.append(
                self.on_plugins_refresh
            )
            # Trigger plugin discovery
            await self.plugin_manager.find_plugins()

            # allows plugins to do something before Marcus components are loaded
            await self.plugin_manager.execute_hook("before_marcus_bootstrap", None)

            # allows plugins to do something after the Marcus bootstrap is complete
            await self.plugin_manager.execute_hook("after_marcus_bootstrap", None)

        except Exception:
            log.error("Error during Marcus bootstrap. Exiting.")
            sys.exit()

    async def on_plugins_refresh(self):
        """Refresh Marcus components when the plugin manager is refreshed."""

        # reindex and warmup services
        await self.refresh_registry()

        # update endpoints
        self.refresh_endpoints()

        # allow plugins to hook the refresh
        await self.plugin_manager.execute_hook("after_plugins_reload", None)

        log.welcome()

    async def refresh_registry(self):
        """Re-register core + plugin service classes (no eager construction)."""

        # avoid circular imports
        from marcus.services.auths.default import DefaultAuth
        from marcus.services.agents.default import DefaultAgent
        from marcus.services.model_providers.openai_compatible import OpenAICompatibleProvider
        from marcus.services.model_providers.default import DefaultModelProvider
        from marcus.services.core_settings import CoreSettings

        # Reset registry (shutdown existing singletons and clear classes)
        await self.registry.teardown()

        # Register default services (all core-provided, one place). Core ships
        # exactly one model provider — the generic OpenAI-compatible engine; the
        # named vendor presets live in the scaffolded `llms` plugin.
        core_defaults = [CoreSettings, DefaultAgent, DefaultModelProvider, OpenAICompatibleProvider]

        # DefaultAuth is just the `Auth` base with a slug — it only exists so a
        # plugin-less core can still verify JWTs and the master key. The moment a
        # plugin registers its own auth handler, it steps aside (the plugin
        # handler inherits the same verification from the base).
        if not self.plugin_manager.service_classes.get("auths"):
            core_defaults.insert(1, DefaultAuth)

        for ServiceClass in core_defaults:
            ServiceClass.plugin_id = "core"
            self.registry.register(ServiceClass)

        # Register all services from plugins
        for service_type, services in self.plugin_manager.service_classes.items():
            for slug, ServiceClass in services.items():
                self.registry.register(ServiceClass)

    def refresh_endpoints(self):
        """Sync plugin endpoints in the fastapi app."""

        # remove all plugin Endpoint routes from fastapi app
        routes_to_remove = []
        for route in self.fastapi_app.routes:
            # A plugin endpoint can surface in `app.routes` as:
            #   - a plain APIRoute whose `.endpoint` (or the route itself) we tagged
            #     with `plugin_id` (older Starlette flattened included routers), or
            #   - an `_IncludedRouter` mount referencing the original tagged router
            #     via `.original_router` (Starlette >= 1.0 keeps the router intact).
            if hasattr(getattr(route, "endpoint", None), 'plugin_id') \
                    or hasattr(route, "plugin_id") \
                    or hasattr(getattr(route, "original_router", None), 'plugin_id'):
                routes_to_remove.append(route)
        for route in routes_to_remove:
            self.fastapi_app.routes.remove(route)

        # add the new list
        for e in self.plugin_manager.endpoints:
            self.fastapi_app.include_router(e)

        # reset openapi schema
        self.fastapi_app.openapi_schema = None

    async def get(
        self,
        type: str,
        slug: str,
        raise_error: bool = True
    ) -> "Service | None":
        """
        Get a service instance by type and slug.
        """
        return await self.registry.get(type, slug, raise_error=raise_error)

    async def get_all(self, type: str) -> "dict[str, Service]":
        """All service instances of a given type, keyed by slug."""
        return await self.registry.get_all(type)

    @property
    def plugin(self) -> "Plugin":
        """Access to the Plugin that provided this service, if any."""
        return self.plugin_manager.get_plugin()
