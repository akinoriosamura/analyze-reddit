"""Aggregation helpers for subreddit-level analytics."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
from sqlalchemy.engine import Engine

from .storage import make_engine

POSTS_QUERY = "SELECT id, subreddit, created_utc, score, num_comments, flair FROM posts"
COMMENTS_QUERY = (
    "SELECT c.id, c.link_id, c.created_utc, c.score, p.subreddit "
    "FROM comments c INNER JOIN posts p ON p.id = c.link_id"
)


def get_engine_from_path(database_path: str | Path) -> Engine:
    return make_engine(str(database_path))


def load_posts_dataframe(engine: Engine) -> pd.DataFrame:
    return pd.read_sql(POSTS_QUERY, engine, parse_dates=["created_utc"])


def load_comments_dataframe(engine: Engine) -> pd.DataFrame:
    return pd.read_sql(COMMENTS_QUERY, engine, parse_dates=["created_utc"])


def daily_activity(engine: Engine) -> pd.DataFrame:
    posts = load_posts_dataframe(engine)
    if posts.empty:
        return pd.DataFrame(columns=["subreddit", "date", "post_count", "avg_post_score", "reported_comment_total", "comment_count", "avg_comment_score"])
    posts["date"] = posts["created_utc"].dt.date
    posts_daily = (
        posts.groupby(["subreddit", "date"], as_index=False)
        .agg(
            post_count=("id", "count"),
            avg_post_score=("score", "mean"),
            reported_comment_total=("num_comments", "sum"),
        )
    )

    comments = load_comments_dataframe(engine)
    if comments.empty:
        comments_daily = pd.DataFrame(columns=["subreddit", "date", "comment_count", "avg_comment_score"])
    else:
        comments["date"] = comments["created_utc"].dt.date
        comments_daily = (
            comments.groupby(["subreddit", "date"], as_index=False)
            .agg(comment_count=("id", "count"), avg_comment_score=("score", "mean"))
        )

    merged = posts_daily.merge(comments_daily, on=["subreddit", "date"], how="left")
    return merged.fillna({"comment_count": 0, "avg_comment_score": 0.0})


def flair_summary(engine: Engine) -> pd.DataFrame:
    posts = load_posts_dataframe(engine)
    if posts.empty:
        return pd.DataFrame(columns=["subreddit", "flair", "post_count", "avg_score"])
    posts["flair"] = posts["flair"].fillna("(none)")
    return (
        posts.groupby(["subreddit", "flair"], as_index=False)
        .agg(post_count=("id", "count"), avg_score=("score", "mean"))
        .sort_values(by=["subreddit", "post_count"], ascending=[True, False])
    )


def hourly_post_volume(engine: Engine) -> pd.DataFrame:
    posts = load_posts_dataframe(engine)
    if posts.empty:
        return pd.DataFrame(columns=["subreddit", "hour", "post_count"])
    posts["hour"] = posts["created_utc"].dt.hour
    return (
        posts.groupby(["subreddit", "hour"], as_index=False)
        .size()
        .rename(columns={"size": "post_count"})
        .sort_values(by=["subreddit", "hour"])
    )
