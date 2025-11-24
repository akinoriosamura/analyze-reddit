"""Thin Reddit API client focused on read-only GET requests."""

from __future__ import annotations

import logging
import time
from collections import deque
from typing import Any, Dict, Iterable, List, Sequence
from urllib.parse import urljoin

import requests

from .auth import Credentials, TokenManager

LOGGER = logging.getLogger(__name__)
BASE_URL = "https://oauth.reddit.com/"


class RequestThrottle:
    """Simple sliding window rate limiter."""

    def __init__(self, max_per_minute: int) -> None:
        self.max_per_minute = max_per_minute
        self._timestamps: deque[float] = deque()

    def wait(self) -> None:
        while True:
            now = time.time()
            window_start = now - 60
            while self._timestamps and self._timestamps[0] < window_start:
                self._timestamps.popleft()

            if len(self._timestamps) < self.max_per_minute:
                self._timestamps.append(now)
                return

            sleep_for = max(0.0, 60 - (now - self._timestamps[0]))
            if sleep_for > 0:
                LOGGER.info("Throttling for %.2f seconds to honor QPM limit", sleep_for)
                time.sleep(sleep_for)


class RedditClient:
    """Read-only Reddit API client with rate-limit logging."""

    def __init__(self, credentials: Credentials, qpm: int = 60) -> None:
        self.credentials = credentials
        self.token_manager = TokenManager(credentials)
        self.session = requests.Session()
        self.throttle = RequestThrottle(qpm)

    def _headers(self) -> Dict[str, str]:
        return {
            "Authorization": f"bearer {self.token_manager.get_token()}",
            "User-Agent": self.credentials.user_agent,
        }

    def _log_rate_headers(self, headers: Dict[str, str]) -> None:
        remaining = headers.get("x-ratelimit-remaining")
        used = headers.get("x-ratelimit-used")
        reset = headers.get("x-ratelimit-reset")
        LOGGER.debug(
            "Rate limit - remaining=%s used=%s reset=%ss",
            remaining,
            used,
            reset,
        )

    def _get(self, path: str, params: Dict[str, Any] | None = None) -> Dict[str, Any]:
        url = urljoin(BASE_URL, path.lstrip("/"))
        self.throttle.wait()
        response = self.session.get(url, headers=self._headers(), params=params, timeout=30)
        self._log_rate_headers(response.headers)
        response.raise_for_status()
        return response.json()

    def fetch_new_posts(self, subreddit: str, limit: int) -> List[Dict[str, Any]]:
        safe_limit = max(1, min(limit, 100))
        data = self._get(f"/r/{subreddit}/new", params={"limit": safe_limit, "raw_json": 1})
        return [child["data"] for child in data.get("data", {}).get("children", [])]

    def fetch_top_level_comments(self, post_id: str, limit: int) -> List[Dict[str, Any]]:
        if limit <= 0:
            return []
        safe_limit = max(1, min(limit, 100))
        listing = self._get(
            f"/comments/{post_id}",
            params={"limit": safe_limit, "depth": 1, "sort": "top", "raw_json": 1},
        )
        if not isinstance(listing, list) or len(listing) < 2:
            return []
        comments_section = listing[1]
        return [child["data"] for child in comments_section.get("data", {}).get("children", []) if child.get("kind") == "t1"]

    def fetch_posts_by_ids(self, fullnames: Sequence[str]) -> List[Dict[str, Any]]:
        if not fullnames:
            return []
        joined = ",".join(fullnames)
        payload = self._get("/by_id/" + joined)
        return [child["data"] for child in payload.get("data", {}).get("children", [])]

    def fetch_comments_by_ids(self, fullnames: Sequence[str]) -> List[Dict[str, Any]]:
        if not fullnames:
            return []
        joined = ",".join(fullnames)
        payload = self._get("/api/info", params={"id": joined, "raw_json": 1})
        return [child["data"] for child in payload.get("data", {}).get("children", []) if child.get("kind") == "t1"]


def chunked(iterable: Sequence[Any], size: int) -> Iterable[Sequence[Any]]:
    """Yield chunks from a sequence."""

    for i in range(0, len(iterable), size):
        yield iterable[i : i + size]
