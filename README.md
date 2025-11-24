# reddit-analytics-sampler

A small, **non-commercial, read-only** analytics tool that uses the Reddit Data API to collect recent posts and top-level comments from a fixed list of public subreddits and compute anonymized, subreddit-level aggregates (activity over time, flair distribution, engagement trends).

## What this project does

- Authenticates with Reddit via OAuth2 using a descriptive User-Agent string (e.g. `script:reddit-analytics-sampler:0.1 (by /u/OkSavings8236)`).
- Fetches the most recent posts and optional top-level comments for the configured subreddits only.
- Stores a minimal subset of fields (IDs, subreddit, timestamps, score, flair, short text snippets) in a local SQLite database with no usernames or user IDs.
- Provides scripts and a Jupyter notebook that turn the stored data into subreddit-level charts and tables.
- Includes a `sync_deleted` routine that removes content locally whenever Reddit reports that it has been deleted or removed.

## What this project will never do

- No posting, commenting, messaging, voting, or moderation actions; only `GET` requests are implemented in the API client.
- No profiling of individual Redditors or inference of sensitive attributes (politics, health, sexual orientation, etc.).
- No resale/licensing of data, and strictly no ML/AI model training or ad targeting using the collected content.
- No fetching outside the explicit subreddit whitelist provided in `config.toml`.

## Quickstart

1. **Clone** the repository and create a virtual environment (Python 3.10+).
2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```
3. **Create `config.toml`** (based on `config.example.toml`) to list the subreddits you want to monitor and set per-run limits.
4. **Set environment variables** (e.g. via `.env` and `python-dotenv`):
   - `REDDIT_CLIENT_ID`
   - `REDDIT_CLIENT_SECRET`
   - `REDDIT_USERNAME`
   - `REDDIT_PASSWORD`
   - `REDDIT_USER_AGENT` (must follow `platform:app-id:version (by /u/<username>)`).
5. **Fetch recent activity**:
   ```bash
   python -m reddit_analytics.fetch --config config.toml --since-hours 6
   ```
6. **Generate CSV aggregates**:
   ```bash
   python scripts/run_aggregations.py --database reddit_analytics.db --output-dir artifacts
   ```
7. **Explore the notebook** under `notebooks/01_basic_stats.ipynb` to visualize subreddit-level trends.

## Keeping data fresh (and deleted data gone)

- Run `python -m reddit_analytics.sync_deleted --config config.toml` at least every 24–48 hours. The command samples stored IDs, re-fetches them, and removes anything Reddit now reports as deleted/removed, satisfying the "delete within 48 hours" guidance.
- The local SQLite file (`reddit_analytics.db`) should remain on your personal machine and must not be shared or redistributed.

## Configuration reference

```toml
[reddit]
subreddits = ["dataisbeautiful", "japan"]
posts_per_subreddit = 25
comments_per_post = 20

[storage]
database_path = "./reddit_analytics.db"
```

- Every fetch run iterates **only** over the listed subreddits.
- Comment retrieval is optional—set `comments_per_post = 0` to skip.

## Compliance highlights

- **OAuth + unique User-Agent**: handled in `reddit_analytics.auth` and `reddit_analytics.client`.
- **Rate limiting**: the client throttles at 60 QPM (below the 100 QPM limit) and logs the `X-Ratelimit-*` headers on every response.
- **Read-only**: `client.py` implements only `GET` requests under `oauth.reddit.com`.
- **Minimal fields**: schemas in `reddit_analytics.models` intentionally exclude usernames and user IDs.
- **Deletion policy**: `reddit_analytics.sync_deleted` enforces the 48-hour deletion guidance.
- **Non-commercial clause**: this is an experimental personal analytics project. Using the collected data for ML/AI training, targeted advertising, resale/licensing, or any commercial purpose is prohibited.

See `docs/DATA_POLICY.md` and `docs/PRIVACY.md` for the detailed policy mapping.

## License

MIT. Code is open, but data gathered with this tool must remain private and comply with Reddit's Responsible Builder Policy.
