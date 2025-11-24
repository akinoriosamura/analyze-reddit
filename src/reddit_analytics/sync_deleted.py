"""CLI tool to remove deleted/removed content from the local DB."""

from __future__ import annotations

import argparse
import logging
from typing import Iterable, List, Set

try:  # Optional convenience for local development
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover
    load_dotenv = None

from . import config as config_module
from .auth import load_credentials_from_env
from .client import RedditClient, chunked
from .storage import (
    delete_comments,
    delete_posts,
    init_db,
    make_engine,
    sample_comment_ids,
    sample_post_ids,
    session_factory,
)

LOGGER = logging.getLogger(__name__)


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Remove deleted Reddit content from SQLite DB.")
    parser.add_argument("--config", default="config.toml", help="Path to TOML config file.")
    parser.add_argument("--sample-posts", type=int, default=100, help="Number of posts to sample.")
    parser.add_argument("--sample-comments", type=int, default=200, help="Number of comments to sample.")
    parser.add_argument("--qpm", type=int, default=60, help="Throttle for Reddit API requests.")
    return parser


def is_post_removed(post: dict) -> bool:
    if post.get("removed_by_category"):
        return True
    author = post.get("author")
    if author in {"[deleted]", "AutoModerator"} and post.get("selftext") in {"[deleted]", "[removed]"}:
        return True
    return False


def is_comment_removed(comment: dict) -> bool:
    if comment.get("collapsed_reason_code") == "DELETED" or comment.get("banned_at_utc"):
        return True
    body = comment.get("body")
    author = comment.get("author")
    if body in {"[deleted]", "[removed]"} or author == "[deleted]":
        return True
    return False


def detect_removed_posts(client: RedditClient, ids: Iterable[str]) -> Set[str]:
    targets = set(ids)
    to_delete: Set[str] = set()
    for chunk in chunked([f"t3_{pid}" for pid in targets], 25):
        chunk_ids = {fullname.split("_", 1)[1] for fullname in chunk}
        results = client.fetch_posts_by_ids(chunk)
        returned = {item.get("id") for item in results if item.get("id")}
        missing = chunk_ids.difference(returned)
        to_delete.update(missing)
        for item in results:
            if is_post_removed(item):
                to_delete.add(item["id"])
    return to_delete


def detect_removed_comments(client: RedditClient, ids: Iterable[str]) -> Set[str]:
    targets = set(ids)
    to_delete: Set[str] = set()
    for chunk in chunked([f"t1_{cid}" for cid in targets], 50):
        chunk_ids = {fullname.split("_", 1)[1] for fullname in chunk}
        results = client.fetch_comments_by_ids(chunk)
        returned = {item.get("id") for item in results if item.get("id")}
        missing = chunk_ids.difference(returned)
        to_delete.update(missing)
        for item in results:
            if is_comment_removed(item):
                to_delete.add(item["id"])
    return to_delete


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

    with Session() as session:
        post_ids = sample_post_ids(session, max(0, args.sample_posts))
        comment_ids = sample_comment_ids(session, max(0, args.sample_comments))

        LOGGER.info("Sampling %d posts and %d comments for deletion sync.", len(post_ids), len(comment_ids))

        posts_to_remove = detect_removed_posts(client, post_ids)
        comments_to_remove = detect_removed_comments(client, comment_ids)

        removed_posts = delete_posts(session, posts_to_remove)
        removed_comments = delete_comments(session, comments_to_remove)

        session.commit()

    LOGGER.info("Deleted %d posts and %d comments from local storage.", removed_posts, removed_comments)


if __name__ == "__main__":  # pragma: no cover
    main()
