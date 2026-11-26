"""Regression tests for holes that would let someone take over the machine."""

import pytest

from marcus import config
from marcus.ambient.runtime import marcus_core

CALLBACK = f"{config.URL}/auth/callback/simple"


@pytest.mark.with_plugins("simple_oauth")
@pytest.mark.parametrize(
    "code", ["", "x", "a.b.c", "9999999999.00.deadbeef", "\u017c\u00f3\u0142\u0107"]
)
def test_forged_oauth_code_is_rejected(anon_client, code):
    response = anon_client.get(
        "/auth/callback/simple", params={"code": code}, follow_redirects=False
    )

    assert response.status_code == 403
    assert "access_token" not in response.cookies


@pytest.mark.with_plugins("simple_oauth")
def test_login_with_the_right_key_still_works(anon_client):
    login = anon_client.post(
        "/auth/internal-idp/login",
        data={"api_key": "marcus", "redirect_uri": CALLBACK},
        follow_redirects=False,
    )
    assert login.status_code == 303

    callback = anon_client.get(login.headers["location"], follow_redirects=False)
    assert "access_token" in callback.cookies


@pytest.mark.with_plugins("simple_oauth")
def test_code_is_not_sent_to_a_foreign_address(anon_client):
    response = anon_client.post(
        "/auth/internal-idp/login",
        data={"api_key": "marcus", "redirect_uri": "https://evil.example/cb"},
        follow_redirects=False,
    )

    assert response.status_code == 400
    assert "location" not in response.headers


@pytest.mark.with_plugins("simple_oauth")
def test_expired_code_is_rejected(anon_client, monkeypatch):
    login = anon_client.post(
        "/auth/internal-idp/login",
        data={"api_key": "marcus", "redirect_uri": CALLBACK},
        follow_redirects=False,
    )
    import time

    later = time.time() + 3600
    monkeypatch.setattr(time, "time", lambda: later)
    callback = anon_client.get(login.headers["location"], follow_redirects=False)

    assert callback.status_code == 403


def test_other_websites_get_no_cors_access(anon_client):
    response = anon_client.options(
        "/me",
        headers={
            "Origin": "https://evil.example",
            "Access-Control-Request-Method": "GET",
            "Access-Control-Request-Headers": "authorization",
        },
    )

    assert "access-control-allow-origin" not in response.headers


@pytest.mark.with_plugins("tutorial")
@pytest.mark.parametrize(
    "command",
    [
        # harmless on purpose: if the hole returns, running tests deletes nothing
        "find . -maxdepth 0",
        "cat /etc/passwd",
        "cat ../../pyproject.toml",
        "grep --file=/etc/passwd -r x .",
        "grep -f/etc/passwd -r x .",
        "wc --files0-from=/etc/passwd",
    ],
)
async def test_tutorial_shell_stays_in_its_sandbox(booted_app, command):
    agent = await marcus_core().get("agents", "introspective")
    result = await agent.bash.func(agent, command)

    assert "not allowed" in result or "must stay inside" in result


@pytest.mark.with_plugins("tutorial")
async def test_tutorial_shell_still_reads_the_framework(booted_app):
    agent = await marcus_core().get("agents", "introspective")

    assert "class Agent" in await agent.bash.func(agent, 'grep -rn "class Agent" services')
