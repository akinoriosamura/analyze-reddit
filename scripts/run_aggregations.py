"""Generate CSV summaries from the local SQLite database."""

from __future__ import annotations

import argparse
from pathlib import Path

from reddit_analytics.aggregate import (
    daily_activity,
    flair_summary,
    get_engine_from_path,
    hourly_post_volume,
)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run standard subreddit-level aggregations.")
    parser.add_argument("--database", default="./reddit_analytics.db", help="Path to SQLite DB.")
    parser.add_argument("--output-dir", default="./artifacts", help="Directory for CSV output.")
    args = parser.parse_args()

    engine = get_engine_from_path(args.database)
    outdir = Path(args.output_dir)
    outdir.mkdir(parents=True, exist_ok=True)

    daily_activity(engine).to_csv(outdir / "daily_activity.csv", index=False)
    flair_summary(engine).to_csv(outdir / "flair_summary.csv", index=False)
    hourly_post_volume(engine).to_csv(outdir / "hourly_post_volume.csv", index=False)

    print(f"Saved CSV summaries under {outdir.resolve()}")


if __name__ == "__main__":  # pragma: no cover
    main()
