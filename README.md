# TV-WatchTime

A self-hosted web app for tracking the TV shows and movies you watch — episodes,
ratings, emotions, comments and statistics — enriched with data from TMDB,
TheTVDB, OMDb/IMDb, Fanart.tv, Filmweb and FDB.

The UI ships in **English (default)** and **Polish**, switchable at runtime from
Settings.

## Table of contents

- [Features](#features)
- [Tech stack](#tech-stack)
- [Prerequisites](#prerequisites)
- [Quick start](#quick-start)
- [What happens on first run](#what-happens-on-first-run)
- [Configuration](#configuration)
- [Using the app](#using-the-app)
- [How it works](#how-it-works)
- [Importing your history](#importing-your-history)
- [Development](#development)
- [Managing the stack](#managing-the-stack)
- [Troubleshooting](#troubleshooting)
- [Project structure](#project-structure)
- [License](#license)

## Features

- **Library** — track TV shows and movies, per-episode watch state and season progress
- **Dashboard** — next episode to watch, recently watched, not started, upcoming
- **Discover** — trending and popular titles from TMDB, add to your library in one click
- **Search** — federated across TMDB, TheTVDB, OMDb/IMDb and Filmweb
- **Ratings & emotions** — rate on a 5-point scale and tag how a title made you feel
- **Comments** — write personal notes on any title
- **Statistics** — watch time, top genres, top shows, rating and emotion distribution
- **Notifications** — automatic new-episode alerts for followed shows
- **External ratings** — IMDb, Rotten Tomatoes, Metacritic and Filmweb scores
- **Themes** — dark, midnight and light
- **Bilingual UI** — English / Polish with an in-app switcher

## Tech stack

| Layer     | Technologies                                                         |
| --------- | -------------------------------------------------------------------- |
| Backend   | Python 3.12, Flask, SQLAlchemy, Flask-Migrate, APScheduler, Gunicorn |
| Database  | PostgreSQL 16                                                        |
| Frontend  | Vue 3, Vite, Pinia, Vue Router, vue-i18n, Axios                       |
| Packaging | Docker, Docker Compose                                                |

## Prerequisites

- **Docker** with the **Compose** plugin (Docker Desktop on Windows/macOS, or
  Docker Engine + `docker compose` on Linux). That is the only requirement —
  Python, Node and PostgreSQL all run inside containers.

To check:

```bash
docker --version
docker compose version
```

## Quick start

```bash
git clone https://github.com/Marak123/TV-WatchTime.git
cd TV-WatchTime

# Optional but recommended: add a TMDB key for posters/metadata (see Configuration)
cp .env.example .env

docker compose up --build
```

Then open **http://localhost:5000**.

The command builds two images (the Vue frontend is compiled and bundled into the
Flask backend image) and starts two containers:

| Service           | Container         | Port  | Purpose                          |
| ----------------- | ----------------- | ----- | -------------------------------- |
| `app`             | `tvwatchtime-app` | 5000  | Flask API + compiled Vue SPA     |
| `db`              | `tvwatchtime-db`  | 5432  | PostgreSQL 16                    |

To run it in the background, add `-d`: `docker compose up --build -d`.

## What happens on first run

The container entrypoint prepares the database automatically before the web
server starts (see [entrypoint.sh](entrypoint.sh)):

1. **Creates all tables** if they do not exist yet.
2. **Imports CSV data** *only if* the database is empty **and** you placed an
   export in `export_data/` (see [Importing your history](#importing-your-history)).
   With no export, this step is skipped and you start with an empty library.
3. **Applies lightweight column migrations** (safe `ALTER TABLE ... IF NOT EXISTS`).

You can then start adding titles through Search and Discover.

## Configuration

All configuration is done with environment variables. Copy `.env.example` to
`.env` and edit. Every value has a sensible default, so the app boots with an
empty `.env`.

| Variable          | Default          | Description                                        |
| ----------------- | ---------------- | -------------------------------------------------- |
| `DB_USER`         | `tvwatchtime`    | PostgreSQL user (Compose)                           |
| `DB_PASSWORD`     | `changeme`       | PostgreSQL password (Compose)                       |
| `DATABASE_URL`    | Compose Postgres | Full SQLAlchemy connection string (optional)        |
| `FLASK_ENV`       | `production`     | `production` or `development`                        |
| `SECRET_KEY`      | dev key          | Session signing key — set a random value in prod     |
| `TMDB_LANGUAGE`   | `en-US`          | Language for content fetched from TMDB (e.g. `pl-PL`)|
| `TMDB_API_KEY`    | *(empty)*        | TMDB — posters, metadata, discover, search           |
| `THETVDB_API_KEY` | *(empty)*        | TheTVDB — additional show/episode metadata           |
| `OMDB_API_KEY`    | *(empty)*        | OMDb/IMDb — IMDb, Rotten Tomatoes, Metacritic        |
| `FANART_API_KEY`  | *(empty)*        | Fanart.tv — extra artwork                            |

After editing `.env`, recreate the app container so it picks up the new values:
`docker compose up -d`.

### API keys (optional but recommended)

The app runs without any keys, but each provider unlocks more data. **TMDB is by
far the most useful** — it powers posters, overviews, cast, genres, Discover and
most of search. Get free keys here:

| Provider  | Where to get a key                                        | Adds                                   |
| --------- | --------------------------------------------------------- | -------------------------------------- |
| TMDB      | https://www.themoviedb.org/settings/api                   | Posters, metadata, cast, discover      |
| TheTVDB   | https://thetvdb.com/dashboard/account/apikey              | Show/episode data                      |
| OMDb      | https://www.omdbapi.com/apikey.aspx (free: 1000/day)      | IMDb / Rotten Tomatoes / Metacritic    |
| Fanart.tv | https://fanart.tv/get-an-api-key/                         | Extra artwork                          |

> **Filmweb.pl** and **FDB.pl** need no key (they scrape public pages for Polish
> ratings and descriptions).

Put keys in `.env` for a persistent, container-wide setup (recommended). You can
also paste them at runtime under **Settings → API keys**, but that is a
per-session override that is lost on restart — prefer `.env`. Never commit real
keys; `.env` and `config.json` are git-ignored.

## Using the app

TV-WatchTime starts empty. The typical workflow:

### 1. Add titles

- **Search** (top bar or the Search page) queries your library plus TMDB,
  TheTVDB and OMDb/IMDb at once. Click a result to add it — shows are added and
  **followed** automatically.
- **Discover** shows trending and popular titles from TMDB; the **+ Add** button
  drops them straight into your library.

### 2. Track what you watch

- Open a **show** to see its seasons and episodes. Click the check button on an
  episode to mark it watched; marking again records a **rewatch**. Following a
  show includes it in new-episode notifications.
- Open a **movie** and toggle **watched**; repeats are counted as rewatches.

### 3. Rate, feel, comment

- **Rate** episodes and movies on a 5-point scale: *bad, ok, good, great, wow*.
- Tag one or more of **11 emotions** (shocked, frustrated, sad, reflective,
  touched, amused, bored, understood, thrilled, confused, tense).
- Leave **comments** (personal notes) on any title.

### 4. Review your habits

- The **Dashboard** surfaces the next episode to watch, recently watched items,
  shows you have not started and upcoming releases.
- **Upcoming** lists episodes and movies grouped by when they air/release.
- **Statistics** aggregates watch time, top genres, top shows, and your rating
  and emotion distributions.
- **Notifications** collects new-episode alerts (generated automatically for
  followed shows — see below).

### 5. Personalize

- Switch **language** (English / Polish) and **theme** (dark / midnight / light)
  under **Settings**. Both preferences are stored in your browser.

## How it works

```
        Browser  ──  Vue 3 SPA (Pinia, Vue Router, vue-i18n)
           │
           │  HTTP  /api/*
           ▼
        Flask backend (Gunicorn)
           ├─ /api/* blueprints ── SQLAlchemy ── PostgreSQL
           ├─ services ── TMDB · TheTVDB · OMDb/IMDb · Fanart · Filmweb · FDB
           ├─ DB-backed response cache  (api_cache table)
           └─ APScheduler ── new-episode checks · cache cleanup
```

- **One image, one origin.** The Vue app is compiled by Vite and served as static
  files by Flask, which also exposes the JSON API under `/api`. No separate web
  server or CORS setup is needed in production.
- **Your data lives in PostgreSQL.** Shows, seasons, episodes, movies, watches,
  ratings, emotions, comments and notifications are all stored locally.
- **External metadata is fetched on demand and cached.** Every provider call goes
  through a DB-backed cache (`api_cache`) with per-provider TTLs (TMDB/TheTVDB/
  OMDb ≈ 7 days, Fanart/FDB ≈ 30 days, Filmweb & search ≈ 1 day), so repeated
  views are fast and stay within provider rate limits.

### Data sources

| Source     | Key? | Provides                                             |
| ---------- | ---- | ---------------------------------------------------- |
| TMDB       | yes  | Posters, backdrops, overviews, cast, genres, search, trending/popular |
| TheTVDB    | yes  | Series and episode data, search                      |
| OMDb/IMDb  | yes  | IMDb, Rotten Tomatoes and Metacritic ratings, plot   |
| Fanart.tv  | yes  | Additional artwork                                   |
| Filmweb.pl | no   | Polish ratings and descriptions (scraped)            |
| FDB.pl     | no   | Polish titles and descriptions (scraped)             |

### Automatic TMDB linking

Titles you add from search/discover already carry their TMDB id. Titles that come
from a **CSV import** initially have only a TVDB id (shows) or a name (movies).
The first time you open such an item, the backend **resolves its TMDB id
automatically** — shows via their TVDB id, movies via a title + year search — then
pulls the poster, overview and cast and saves the link, so it loads instantly
afterwards.

To backfill the **whole** imported library at once (so grid thumbnails show
posters without opening each item), run **Settings → Refresh metadata**. It walks
every show and movie, links them to TMDB and updates artwork and details, with a
live progress bar.

### Background jobs

An APScheduler runs inside the app (see [scheduler.py](backend/tasks/scheduler.py)):

- **New-episode check** — every 6 hours it looks at followed, still-running shows
  and creates notifications for episodes that aired in the last few days.
- **Cache cleanup** — daily, it deletes expired `api_cache` rows.

## Importing your history

You can seed the database with your own history exported from **TV Time** (their
GDPR data export). This is optional — without it you start empty and build your
library through the app.

1. Copy your export CSV files into `export_data/`.
2. Import them:
   ```bash
   docker compose run --rm app python -m scripts.migrate_csv_to_db
   ```
   (With Compose, this also runs automatically the first time the database is
   empty.)

`export_data/` is git-ignored (except its README) because an export contains
sensitive data. See [export_data/README.md](export_data/README.md) for the
expected files. After importing, open items to auto-link them to TMDB, or run
**Refresh metadata** to backfill everything.

## Development

Run the database and API in Docker, and the frontend with Vite for hot reload:

```bash
# Backend + database
docker compose up db app

# Frontend dev server (separate terminal)
cd frontend
npm install
npm run dev
```

The dev server runs on **http://localhost:5173** and proxies `/api` to the
backend on port 5000. For a production build, run `npm run build`; the output in
`frontend/dist` is what the backend serves.

After changing **backend** code, rebuild the app image:

```bash
docker compose up -d --build app
```

## Managing the stack

```bash
docker compose ps                 # container status
docker compose logs -f app        # follow app logs
docker compose stop               # stop (keeps data)
docker compose up -d              # start again
docker compose down               # remove containers (keeps the DB volume)
docker compose down -v            # remove containers AND wipe the database
```

The database is stored in the named Docker volume `pgdata`, so it survives
`stop`/`down`. Use `down -v` only when you want a clean slate.

## Troubleshooting

- **Imported items show no posters.** They are linked to TMDB the first time you
  open them; to fill the whole library at once, run **Settings → Refresh
  metadata**. This needs a valid `TMDB_API_KEY`.
- **No external data at all / keys "active" but nothing loads.** Make sure the
  key is in `.env` and that you recreated the container afterwards
  (`docker compose up -d`). Verify a key directly, e.g.
  `curl "https://api.themoviedb.org/3/configuration?api_key=YOUR_KEY"` should
  return HTTP 200.
- **Port 5000 or 5432 already in use.** Change the host port mapping in
  [docker-compose.yml](docker-compose.yml) (e.g. `"5001:5000"`).
- **Frontend shows "Frontend not built".** You are running the backend without a
  compiled SPA — run `docker compose up --build` (production) or the Vite dev
  server (development).

## Project structure

```
TV-WatchTime/
├── backend/            # Flask API (application factory)
│   ├── api/            # Route blueprints (shows, movies, stats, search, ...)
│   ├── models/         # SQLAlchemy models
│   ├── services/       # TMDB, TheTVDB, OMDb, Fanart, Filmweb, FDB clients + cache
│   ├── tasks/          # APScheduler background jobs
│   ├── app.py          # create_app()
│   ├── config.py       # Configuration
│   └── wsgi.py         # Gunicorn entrypoint (backend.wsgi:app)
├── frontend/           # Vue 3 + Vite single-page app
│   └── src/
│       ├── views/      # Pages
│       ├── components/ # Reusable components
│       └── i18n/       # en.json, pl.json
├── scripts/            # migrate_csv_to_db.py (optional import)
├── export_data/        # Optional personal CSV import (git-ignored)
├── Dockerfile
├── docker-compose.yml
├── entrypoint.sh
└── .env.example
```

## License

Released under the [MIT License](LICENSE) © 2026 Marak123.
