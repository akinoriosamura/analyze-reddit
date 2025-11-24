"""OAuth helper utilities for Reddit script apps."""

from __future__ import annotations

import base64
import logging
import os
import time
from dataclasses import dataclass
from typing import Optional

import requests

LOGGER = logging.getLogger(__name__)
TOKEN_URL = "https://www.reddit.com/api/v1/access_token"


@dataclass(slots=True)
class Credentials:
    client_id: str
    client_secret: str
    username: str
    password: str
    user_agent: str


class TokenManager:
    """Fetch and cache an OAuth access token."""

    def __init__(self, credentials: Credentials) -> None:
        self.credentials = credentials
        self._access_token: Optional[str] = None
        self._expires_at: float = 0.0

    @staticmethod
    def _basic_auth_header(client_id: str, client_secret: str) -> str:
        token = base64.b64encode(f"{client_id}:{client_secret}".encode()).decode()
        return f"Basic {token}"

    def _request_token(self) -> tuple[str, int]:
        data = {
            "grant_type": "password",
            "username": self.credentials.username,
            "password": self.credentials.password,
        }
        headers = {
            "Authorization": self._basic_auth_header(
                self.credentials.client_id, self.credentials.client_secret
            ),
            "User-Agent": self.credentials.user_agent,
        }
        response = requests.post(TOKEN_URL, data=data, headers=headers, timeout=30)
        response.raise_for_status()
        payload = response.json()
        access_token = payload["access_token"]
        expires_in = int(payload.get("expires_in", 3600))
        LOGGER.info("Fetched new OAuth token (expires in %s seconds)", expires_in)
        return access_token, expires_in

    def get_token(self) -> str:
        now = time.time()
        if self._access_token and now < self._expires_at - 30:
            return self._access_token

        token, expires_in = self._request_token()
        self._access_token = token
        self._expires_at = now + expires_in
        return token


def load_credentials_from_env() -> Credentials:
    """Load OAuth credentials from required environment variables."""

    env = os.environ
    required = {
        "client_id": env.get("REDDIT_CLIENT_ID"),
        "client_secret": env.get("REDDIT_CLIENT_SECRET"),
        "username": env.get("REDDIT_USERNAME"),
        "password": env.get("REDDIT_PASSWORD"),
        "user_agent": env.get("REDDIT_USER_AGENT"),
    }
    missing = [name for name, value in required.items() if not value]
    if missing:
        raise RuntimeError(
            "Missing required environment variables: "
            + ", ".join(f"REDDIT_{name.upper()}" for name in missing)
        )

    user_agent = required["user_agent"] or ""
    if "/u/" not in user_agent:
        LOGGER.warning(
            "User-Agent '%s' does not include Reddit username; please follow policy format.",
            user_agent,
        )

    return Credentials(
        client_id=required["client_id"],
        client_secret=required["client_secret"],
        username=required["username"],
        password=required["password"],
        user_agent=user_agent,
    )
