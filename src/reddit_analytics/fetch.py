"""CLI entry point to fetch recent subreddit activity."""

from __future__ import annotations

import argparse
import logging
from datetime import datetime, timedelta, timezone
from typing import List

try:  # Optional convenience for local development
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover
    load_dotenv = None

from . import config as config_module
from .auth import load_credentials_from_env
from .client import RedditClient
from .storage import (
    CommentRecord,
    PostRecord,
    init_db,
    make_engine,
    session_factory,
    upsert_comments,
    upsert_posts,
)

LOGGER = logging.getLogger(__name__)


def snippet(text: str | None, limit: int) -> str | None:
    if not text:
        return None
    clean = text.strip()
    if not clean or clean in {"[deleted]", "[removed]"}:
        return None
    if len(clean) <= limit:
        return clean
    return clean[: limit - 1] + "…"


def to_datetime(timestamp: float) -> datetime:
    return datetime.fromtimestamp(timestamp, tz=timezone.utc)


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Fetch recent Reddit posts and comments.")
    parser.add_argument("--config", default="config.toml", help="Path to TOML config file.")
    parser.add_argument(
        "--since-hours",
        type=int,
        default=6,
        help="Fetch posts created within the past N hours.",
    )
    parser.add_argument(
        "--qpm",
        type=int,
        default=60,
        help="Soft queries-per-minute throttle (<=100 required by Reddit).",
    )
    return parser


def main(argv: List[str] | None = None) -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    args = build_arg_parser().parse_args(argv)

    if load_dotenv is not None:
        load_dotenv()

    cfg = config_module.load_config(args.config)
    creds = load_credentials_from_env()
    client = RedditClient(creds, qpm=min(args.qpm, 100))

    engine = make_engine(cfg.storage.database_path)
    init_db(engine)
    Session = session_factory(engine)

    since_cutoff = datetime.now(timezone.utc) - timedelta(hours=max(args.since_hours, 0))
    LOGGER.info(
        "Fetching posts created after %s for %d subreddits.",
        since_cutoff.isoformat(),
        len(cfg.reddit.subreddits),
    )

    with Session() as session:
        for subreddit in cfg.reddit.subreddits:
            posts_json = client.fetch_new_posts(subreddit, cfg.reddit.posts_per_subreddit)
            recent_posts = [p for p in posts_json if to_datetime(p["created_utc"]) >= since_cutoff]
            post_records: list[PostRecord] = []
            comment_records: list[CommentRecord] = []
            for post in recent_posts:
                post_records.append(
                    PostRecord(
                        id=post["id"],
                        subreddit=subreddit,
                        created_utc=to_datetime(post["created_utc"]),
                        title=post.get("title", ""),
                        selftext_snippet=snippet(post.get("selftext"), 600),
                        score=int(post.get("score", 0)),
                        num_comments=int(post.get("num_comments", 0)),
                        flair=post.get("link_flair_text"),
                        is_self=bool(post.get("is_self", False)),
                    )
                )
                comments_json = client.fetch_top_level_comments(post["id"], cfg.reddit.comments_per_post)
                for comment in comments_json:
                    body = snippet(comment.get("body"), 400)
                    if body is None:
                        continue
                    comment_records.append(
                        CommentRecord(
                            id=comment["id"],
                            link_id=post["id"],
                            created_utc=to_datetime(comment["created_utc"]),
                            body_snippet=body,
                            score=int(comment.get("score", 0)),
                        )
                    )

            upsert_posts(session, post_records)
            upsert_comments(session, comment_records)
            LOGGER.info(
                "Stored %d posts and %d comments for r/%s",
                len(post_records),
                len(comment_records),
                subreddit,
            )

        session.commit()


if __name__ == "__main__":  # pragma: no cover
    main()
