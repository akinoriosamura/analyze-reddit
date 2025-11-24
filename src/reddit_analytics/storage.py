"""SQLite storage utilities for Reddit analytics."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Iterable, List, Sequence

from sqlalchemy import create_engine, delete, func, select
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from .models import Base, Comment, Post


@dataclass(slots=True)
class PostRecord:
    id: str
    subreddit: str
    created_utc: datetime
    title: str
    selftext_snippet: str | None
    score: int
    num_comments: int
    flair: str | None
    is_self: bool


@dataclass(slots=True)
class CommentRecord:
    id: str
    link_id: str
    created_utc: datetime
    body_snippet: str
    score: int


def make_engine(database_path: str) -> Engine:
    path = Path(database_path).expanduser().resolve()
    path.parent.mkdir(parents=True, exist_ok=True)
    url = f"sqlite+pysqlite:///{path}"
    return create_engine(url, future=True)


def init_db(engine: Engine) -> None:
    Base.metadata.create_all(engine)


def session_factory(engine: Engine) -> sessionmaker[Session]:
    return sessionmaker(bind=engine, expire_on_commit=False, future=True)


def upsert_posts(session: Session, posts: Sequence[PostRecord]) -> None:
    for record in posts:
        session.merge(
            Post(
                id=record.id,
                subreddit=record.subreddit,
                created_utc=record.created_utc,
                title=record.title,
                selftext_snippet=record.selftext_snippet,
                score=record.score,
                num_comments=record.num_comments,
                flair=record.flair,
                is_self=record.is_self,
            )
        )


def upsert_comments(session: Session, comments: Sequence[CommentRecord]) -> None:
    for record in comments:
        session.merge(
            Comment(
                id=record.id,
                link_id=record.link_id,
                created_utc=record.created_utc,
                body_snippet=record.body_snippet,
                score=record.score,
            )
        )


def sample_post_ids(session: Session, limit: int) -> List[str]:
    stmt = select(Post.id).order_by(func.random()).limit(limit)
    return [row[0] for row in session.execute(stmt)]


def sample_comment_ids(session: Session, limit: int) -> List[str]:
    stmt = select(Comment.id).order_by(func.random()).limit(limit)
    return [row[0] for row in session.execute(stmt)]


def delete_posts(session: Session, ids: Iterable[str]) -> int:
    ids_list = list(ids)
    if not ids_list:
        return 0
    stmt = delete(Post).where(Post.id.in_(ids_list))
    result = session.execute(stmt)
    return result.rowcount or 0


def delete_comments(session: Session, ids: Iterable[str]) -> int:
    ids_list = list(ids)
    if not ids_list:
        return 0
    stmt = delete(Comment).where(Comment.id.in_(ids_list))
    result = session.execute(stmt)
    return result.rowcount or 0
