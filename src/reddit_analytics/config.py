"""Configuration loading utilities for reddit_analytics."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import List

try:  # Python 3.11+
    import tomllib as toml_loader  # type: ignore
except ModuleNotFoundError:  # pragma: no cover - fallback for 3.10
    import tomli as toml_loader  # type: ignore


@dataclass(slots=True)
class RedditSection:
    subreddits: List[str]
    posts_per_subreddit: int
    comments_per_post: int


@dataclass(slots=True)
class StorageSection:
    database_path: str


@dataclass(slots=True)
class AppConfig:
    reddit: RedditSection
    storage: StorageSection


def load_config(path: str | Path) -> AppConfig:
    """Load configuration data from a TOML file."""

    config_path = Path(path).expanduser().resolve()
    if not config_path.exists():
        raise FileNotFoundError(f"Config file not found: {config_path}")

    with config_path.open("rb") as fp:
        data = toml_loader.load(fp)

    reddit_data = data.get("reddit") or {}
    storage_data = data.get("storage") or {}

    subreddits = reddit_data.get("subreddits")
    if not subreddits:
        raise ValueError("Config must define reddit.subreddits list with at least one entry")

    reddit_section = RedditSection(
        subreddits=list(dict.fromkeys(subreddits)),
        posts_per_subreddit=int(reddit_data.get("posts_per_subreddit", 25)),
        comments_per_post=int(reddit_data.get("comments_per_post", 20)),
    )

    if reddit_section.posts_per_subreddit <= 0:
        raise ValueError("posts_per_subreddit must be > 0")

    if reddit_section.comments_per_post < 0:
        raise ValueError("comments_per_post must be >= 0")

    storage_section = StorageSection(
        database_path=str(storage_data.get("database_path") or "./reddit_analytics.db")
    )

    return AppConfig(reddit=reddit_section, storage=storage_section)
