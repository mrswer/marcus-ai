import pytest

from marcus.ambient.runtime import marcus_core
from marcus.plugin_manager.plugin_manager import PluginManager
from marcus.services.model_providers.openai_compatible import (
    OpenAICompatibleProvider,
    NO_KEY_MESSAGE,
)


# async_client bootstraps Marcus in the test's own event loop (no blocking
# TestClient portal inside an async test), so marcus_core() is the live instance.
# The core suite is core-only: Marcus boots with zero plugins.
@pytest.fixture(scope="function")
async def marcus_instance(async_client):
    yield marcus_core()


async def test_main_modules_loaded(marcus_instance):
    assert isinstance(marcus_instance.plugin_manager, PluginManager)


async def test_default_provider_loaded(marcus_instance):
    # OpenAICompatibleProvider is a core-provided default provider.
    provider = await marcus_instance.get("model_providers", "openai_compatible")
    assert isinstance(provider, OpenAICompatibleProvider)
    # No key configured in tests: no live models, and llm() replies with a
    # clear next step instead of raising.
    assert await provider.list_llms() == []
    reply = await provider.llm("gpt-4o-mini", messages=[])
    assert reply.text == NO_KEY_MESSAGE


async def test_get_returns_none_when_not_found(marcus_instance):
    result = await marcus_instance.get("model_providers", "nonexistent", raise_error=False)
    assert result is None


async def test_get_raises_when_not_found(marcus_instance):
    with pytest.raises(Exception, match="not found"):
        await marcus_instance.get("model_providers", "nonexistent")


async def test_get_all_auths_core_only(marcus_instance):
    # Core-only: no auth plugin is active, so the core "default" fallback handler
    # is present (plugins like simple_oauth would replace it — tested in their
    # own suites).
    auths = await marcus_instance.get_all("auths")
    assert isinstance(auths, dict)
    assert "default" in auths


async def test_get_all_empty_type(marcus_instance):
    result = await marcus_instance.get_all("nonexistent_type")
    assert result == {}
