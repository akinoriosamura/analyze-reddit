# Privacy and Data Handling

This project intentionally limits the volume and sensitivity of data that it stores:

- Only subreddit-level aggregates are used outside of the SQLite database.
- Usernames, user IDs, and profile metadata are never stored or derived.
- Text fields are truncated snippets meant solely for short-term context while validating trends.
- The `sync_deleted` command must be run at least once every 24–48 hours to purge any posts or comments that have been removed on Reddit.
- The SQLite database should remain on the operator's local machine and must not be redistributed.

If you clone or fork this repository, you are expected to uphold these guardrails and respect Reddit users' privacy expectations.
