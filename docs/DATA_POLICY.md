# Reddit Data Policy Alignment

This repository was designed to align with the Reddit Data API Terms, Developer Terms, and the Responsible Builder Policy:

1. **Read-only usage** – The code never posts, votes, moderates, or sends private messages. Only `GET` endpoints under `oauth.reddit.com` are invoked, and all requests include a descriptive User-Agent string in the `platform:app-id:version (by /u/username)` format.
2. **OAuth and rate limits** – Authentication uses the OAuth "script" flow. The client throttles requests to 60 QPM and logs every `X-Ratelimit-*` header for observability, leaving headroom below the 100 QPM ceiling.
3. **Limited scope** – Subreddits are explicitly whitelisted via `config.toml`. The tool never queries other communities.
4. **Minimal fields** – Stored data excludes usernames or user IDs. Only post/comment IDs, timestamps, subreddit names, flair, score, and short snippets are persisted so the focus stays on community-level behavior.
5. **Deletion compliance** – The `sync_deleted` command samples stored items, re-fetches them, and deletes local copies that Reddit reports as deleted or removed. Operators are instructed to run this command every 24–48 hours.
6. **Non-commercial intent** – The README states that this is a personal, non-commercial analytics project and bars redistribution, ML/AI training, or ad-targeting use of the collected data.
7. **Sensitive attribute avoidance** – Neither the code nor the accompanying notebooks attempt to infer political views, health status, sexual orientation, or other sensitive attributes.

If you modify or extend this tool, ensure that these safeguards remain intact.
