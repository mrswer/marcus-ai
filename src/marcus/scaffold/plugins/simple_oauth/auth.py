"""The Simple OAuth handler.

A full `Auth` subclass: it inherits JWT + API-key *verification* from the base
(so Marcus already trusts the sessions it mints) and adds the *login* half — an
OAuth dance against the built-in mock identity provider in `endpoints.py`.

This is the reference a real SSO plugin is cloned from: keep the two methods
below, point them at Google / Auth0 / your IdP, and you are in production. Core
never changes — it only ever verifies the JWT this flow produces.
"""

import hmac
import hashlib
import secrets
import time
from uuid import uuid5, NAMESPACE_DNS
from urllib.parse import urljoin
from typing import Dict

from marcus import config
from marcus.base import User
from marcus.base import Auth


# How long an authorization code stays valid.
CODE_TTL_SECONDS = 60


def _sign_code(payload: str) -> str:
    return hmac.new(
        config.JWT_SECRET.encode(),
        f"simple_oauth_code:{payload}".encode(),
        hashlib.sha256,
    ).hexdigest()


def issue_code() -> str:
    """A short-lived authorization code, signed so it cannot be forged."""
    payload = f"{int(time.time()) + CODE_TTL_SECONDS}.{secrets.token_hex(16)}"
    return f"{payload}.{_sign_code(payload)}"


def verify_code(code: str) -> bool:
    """True only for an unexpired code created by `issue_code`."""
    payload, _, signature = code.rpartition(".")
    if not hmac.compare_digest(signature.encode(), _sign_code(payload).encode()):
        return False
    return int(payload.split(".")[0]) >= time.time()


class SimpleOAuth(Auth):
    """Example OAuth login against a built-in mock IdP. Replace for production."""

    slug = "simple"
    name = "Simple OAuth"
    description = "Example OAuth login flow against a built-in mock identity provider."

    def get_admin(self) -> User:
        return User(
            id=uuid5(NAMESPACE_DNS, "admin"),
            name="admin",
            roles=["admin"],
        )

    async def get_provider_login_url(self, redirect_uri: str) -> str:
        """Where to send the browser to start the login — here, the mock IdP page.
        A real handler returns its provider's authorize URL."""
        return urljoin(config.URL, f"/auth/internal-idp?redirect_uri={redirect_uri}")

    async def authorize_user_from_oauth_code(
        self,
        redirect_uri: str,
        query_params: Dict,
    ) -> User | None:
        """Exchange the provider's `code` for a User. The mock IdP only emits a
        signed code once the API key matched, and only such a code authorizes
        admin. A real handler calls the provider's token endpoint here."""
        if verify_code(query_params.get("code") or ""):
            return self.get_admin()
        return None
