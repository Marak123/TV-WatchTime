# export_data/

This folder is the **optional** input for the one-time CSV import
(`scripts/migrate_csv_to_db.py`). It lets you seed the database with your own
viewing history exported from **TV Time** (GDPR data export).

**The application runs perfectly fine without any files here.** If the folder is
empty, the import is simply skipped and you start with an empty library that you
fill in through the app (search, "Add to library", follow shows, etc.).

## Privacy

Everything in this folder except `.gitkeep` and this `README.md` is
**git-ignored on purpose** (see `.gitignore`). A personal data export contains
sensitive information (email, password hashes, tokens, IP addresses, …) and must
**never** be committed or published.

## How to use it

1. Request your data export from TV Time and unzip it.
2. Copy the CSV files into this folder, e.g.:
   - `followed_tv_show.csv`, `user_tv_show_data.csv`
   - `tracking-prod-records.csv`, `tracking-prod-records-v2.csv`
   - `ratings-live-votes.csv`, `emotions-live-votes.csv`
   - `ratings-3-prod-episode_votes.csv`, `emotions-3-prod-episode_votes.csv`
   - `comments-prod-comments.csv`
   - (any others are ignored automatically)
3. Run the import:
   ```bash
   docker compose run --rm app python -m scripts.migrate_csv_to_db
   ```
   With Docker Compose the import also runs automatically the first time the
   database is empty (see `entrypoint.sh`).

Missing files are skipped individually, so a partial export works too.
