import os
import pytest

from marcus import config
from marcus.ambient.runtime import marcus_core
from marcus.plugin_manager.plugin_manager import PluginManager, Plugin

from tests.utils import create_mock_plugin_zip, get_mock_plugin_info


# async_client bootstraps Marcus in the test's own event loop (no blocking
# TestClient portal inside an async test), so marcus_core() is live here. The core
# suite is core-only, so Marcus boots with zero plugins.
@pytest.fixture(scope="function")
async def plugin_manager(async_client):
    yield marcus_core().plugin_manager


# installation tests will be run for both flat and nested plugin
@pytest.mark.parametrize("plugin_is_flat", [True, False])
async def test_plugin_install(plugin_manager: PluginManager, plugin_is_flat):
    # core-only baseline: no plugins before install
    assert set(plugin_manager.plugins.keys()) == set()

    # install plugin
    new_plugin_zip_path = create_mock_plugin_zip(flat=plugin_is_flat)
    await plugin_manager.install_plugin(new_plugin_zip_path)

    # archive extracted
    assert os.path.exists(os.path.join(config.PLUGINS_PATH, "mock_plugin"))

    # plugins list updated
    assert set(plugin_manager.plugins.keys()) == {"mock_plugin"}
    assert isinstance(plugin_manager.plugins["mock_plugin"], Plugin)
    # plugin starts active
    assert "mock_plugin" in await plugin_manager.get_active_plugins()

    # plugin contains Marcus decorators (v2 Plugin: hooks / endpoints / services)
    plugin = plugin_manager.plugins["mock_plugin"]
    assert len(plugin.hooks) == get_mock_plugin_info()["hooks"]
    assert len(plugin.endpoints) == get_mock_plugin_info()["endpoints"]
    assert len(plugin.services) == get_mock_plugin_info()["services"]

    # hooks carry the owning plugin id
    for h in plugin.hooks:
        assert h.plugin_id == "mock_plugin"

    # hooks are cached in plugin_manager, sorted by priority (mock sets 3 then 2)
    cached_hooks = plugin_manager.hooks["after_agent_run"]
    assert [h.priority for h in cached_hooks] == [3, 2]
    for cached_hook in cached_hooks:
        assert cached_hook.name == "after_agent_run"
        assert cached_hook.plugin_id == "mock_plugin"
        assert id(cached_hook) in {id(h) for h in plugin.hooks}  # same objects

    # list of active plugins in DB is correct
    assert "mock_plugin" in await plugin_manager.get_active_plugins()


async def test_plugin_uninstall_non_existent(plugin_manager: PluginManager):
    # core-only baseline
    assert set(plugin_manager.plugins.keys()) == set()

    with pytest.raises(Exception):
        await plugin_manager.uninstall_plugin("wrong_plugin")

    # still the same plugins
    assert set(plugin_manager.plugins.keys()) == set()
    assert set(await plugin_manager.get_active_plugins()) == set()


@pytest.mark.parametrize("plugin_is_flat", [True, False])
async def test_plugin_uninstall(plugin_manager: PluginManager, plugin_is_flat):
    # install plugin
    new_plugin_zip_path = create_mock_plugin_zip(flat=plugin_is_flat)
    await plugin_manager.install_plugin(new_plugin_zip_path)

    # uninstall
    await plugin_manager.uninstall_plugin("mock_plugin")

    # directory removed
    assert not os.path.exists(os.path.join(config.PLUGINS_PATH, "mock_plugin"))

    # plugins list updated
    assert "mock_plugin" not in plugin_manager.plugins.keys()

    # list of active plugins in DB is correct
    assert set(await plugin_manager.get_active_plugins()) == set()
