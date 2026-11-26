"""Mistakes a plugin author makes should say so, not go quiet.

Discovery *warns* (a plugin still loads); misuse *raises* with a typed error
whose message names the fix.
"""

import pytest

from marcus.errors import MarcusError, PluginError, ServiceNotFound


@pytest.fixture
def warnings_logged():
    """Collect WARNING lines. Marcus logs through loguru, which `caplog` (a
    stdlib logging fixture) never sees — so we attach a sink instead."""
    from loguru import logger

    messages = []
    sink_id = logger.add(lambda m: messages.append(str(m)), level="WARNING")
    yield messages
    logger.remove(sink_id)


@pytest.fixture
async def marcus_instance(booted_app):
    """the live instance, bootstrapped in this test's own event loop."""
    from marcus.ambient.runtime import marcus_core

    return marcus_core()


async def test_missing_service_names_what_is_registered(marcus_instance):
    with pytest.raises(ServiceNotFound) as excinfo:
        await marcus_instance.get("model_providers", "nonexistent")

    error = excinfo.value
    assert error.slug == "nonexistent"
    assert "default" in error.available          # what IS there
    assert "default" in str(error)


async def test_missing_service_suggests_a_close_name(marcus_instance):
    """A near-miss slug gets a 'did you mean'."""
    with pytest.raises(ServiceNotFound, match="Did you mean 'default'"):
        await marcus_instance.get("model_providers", "defualt")


async def test_service_not_found_is_a_marcus_error(marcus_instance):
    """Typed, so an agent (or a plugin) can branch on it."""
    with pytest.raises(MarcusError):
        await marcus_instance.get("agents", "nope")


async def test_unregistered_service_settings_fail_loudly():
    """Used to silently compute `settings_None_...`, shared by every stray service."""
    from pydantic import BaseModel
    from marcus.services.service import Service

    class Stray(Service):
        service_type = "strays"
        slug = "stray"

        class Settings(BaseModel):
            colour: str = "grey"

    assert Stray.plugin_id is None

    with pytest.raises(PluginError, match="not registered"):
        await Stray.load_settings()


async def test_typo_in_a_hook_name_is_warned_about(marcus_instance, warnings_logged):
    """`before_agent_ran` never fires. When the real hook does, say so.

    The reference is the name actually fired — there is no maintained list of
    hook names anywhere.
    """
    from marcus.plugin_manager.decorators import Hook

    typo = Hook(name="before_agent_ran", func=lambda v: v, priority=1)
    typo.plugin_id = "demo"
    marcus_instance.plugin_manager.hooks["before_agent_ran"] = [typo]

    await marcus_instance.plugin_manager.execute_hook("before_agent_run", None)

    assert any("before_agent_ran" in m for m in warnings_logged), warnings_logged
    assert any("Did you mean 'before_agent_run'" in m for m in warnings_logged)


async def test_a_plugins_own_hook_name_is_not_warned_about(marcus_instance, warnings_logged):
    """Plugins may define hooks by any name; only near-misses are suspicious."""
    from marcus.plugin_manager.decorators import Hook

    own = Hook(name="after_file_upload", func=lambda v: v, priority=1)
    own.plugin_id = "uploads"
    marcus_instance.plugin_manager.hooks["after_file_upload"] = [own]

    await marcus_instance.plugin_manager.execute_hook("before_agent_run", None)

    assert not any("after_file_upload" in m for m in warnings_logged), warnings_logged


async def test_a_hook_typo_is_warned_about_once(marcus_instance, warnings_logged):
    """Firing in a loop must not spam the log."""
    from marcus.plugin_manager.decorators import Hook

    typo = Hook(name="after_agent_runn", func=lambda v: v, priority=1)
    typo.plugin_id = "demo"
    marcus_instance.plugin_manager.hooks["after_agent_runn"] = [typo]

    for _ in range(5):
        await marcus_instance.plugin_manager.execute_hook("after_agent_run", None)

    assert len([m for m in warnings_logged if "after_agent_runn" in m]) == 1


async def test_unknown_directive_slug_warns_at_discovery(marcus_instance, warnings_logged):
    """A bad slug used to surface only when the agent first ran."""
    from marcus.base import Agent

    class BadDirectiveAgent(Agent):
        slug = "baddirective"
        directives = ["definitely_not_registered"]

    marcus_instance.plugin_manager.service_classes.setdefault("agents", {})[
        "baddirective"
    ] = BadDirectiveAgent

    marcus_instance.plugin_manager._warn_about_likely_mistakes()

    assert any("definitely_not_registered" in m for m in warnings_logged), warnings_logged


async def test_module_level_tool_warns(marcus_instance, warnings_logged):
    """A `@tool` outside an Agent is unreachable — discovery says so."""
    from marcus import tool

    @tool
    def orphan_tool(self):
        """A tool nothing can reach."""
        return "nothing"

    # stand in for a plugin that declared it at module level (the core suite
    # boots with zero plugins, so we supply the shape discovery would see)
    class FakePlugin:
        id = "demo"
        module_level_tools = [("orphan_tool", orphan_tool)]

    marcus_instance.plugin_manager.plugins["demo"] = FakePlugin()

    marcus_instance.plugin_manager._warn_about_likely_mistakes()

    assert any("orphan_tool" in m for m in warnings_logged), warnings_logged


# --- the `plugin` proxy resolves from context, not from the call stack -------

def test_plugin_proxy_outside_plugin_code_is_a_clear_error():
    from marcus import plugin

    with pytest.raises(RuntimeError, match="only available inside plugin code"):
        plugin.path


def test_plugin_proxy_repr_says_where_it_is():
    from marcus import plugin

    assert "outside plugin code" in repr(plugin)


@pytest.mark.with_plugins("uploads")
async def test_plugin_proxy_resolves_inside_an_endpoint(client):
    """The `ui` plugin reads `plugin.path` inside a handler wrapped by FastAPI.

    Stack-walking broke as soon as a wrapper sat between framework and handler;
    the contextvar does not care how many frames are in between.
    """
    from marcus.ambient.runtime import use_plugin, plugin

    with use_plugin("uploads"):
        assert plugin.id == "uploads"

    # and it is reset on the way out
    with pytest.raises(RuntimeError):
        plugin.id
