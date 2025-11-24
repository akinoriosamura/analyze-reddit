"""SQLAlchemy ORM models for Reddit posts and comments."""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class Post(Base):
    __tablename__ = "posts"

    id: Mapped[str] = mapped_column(String(16), primary_key=True)
    subreddit: Mapped[str] = mapped_column(String(80), index=True)
    created_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    title: Mapped[str] = mapped_column(Text)
    selftext_snippet: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    score: Mapped[int] = mapped_column(Integer, default=0)
    num_comments: Mapped[int] = mapped_column(Integer, default=0)
    flair: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    is_self: Mapped[bool] = mapped_column(Boolean, default=False)

    comments: Mapped[list["Comment"]] = relationship("Comment", back_populates="post", cascade="all, delete-orphan")


class Comment(Base):
    __tablename__ = "comments"

    id: Mapped[str] = mapped_column(String(16), primary_key=True)
    link_id: Mapped[str] = mapped_column(String(16), ForeignKey("posts.id", ondelete="CASCADE"), index=True)
    created_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    body_snippet: Mapped[str] = mapped_column(Text)
    score: Mapped[int] = mapped_column(Integer, default=0)

    post: Mapped[Post] = relationship("Post", back_populates="comments")
