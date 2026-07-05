"""
Migrate CSV data from TV Time export to PostgreSQL database.
Run: python -m scripts.migrate_csv_to_db
"""
import csv
import json
import os
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.app import create_app
from backend.extensions import db
from backend.models.show import Show, Season, Episode
from backend.models.movie import Movie
from backend.models.watch import EpisodeWatch, MovieWatch
from backend.models.rating import Rating, Emotion, RATING_MAP, RATING_STARS, EMOTION_MAP
from backend.models.comment import Comment
from backend.models.cache import ApiCache

DATA_DIR = Path(__file__).parent.parent / "export_data"
CACHE_FILE = Path(__file__).parent.parent / "tmdb_cache.json"


def read_csv(filename):
    path = DATA_DIR / filename
    if not path.exists():
        print(f"  [skip] {filename} not found")
        return []
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def parse_datetime(s):
    if not s:
        return None
    try:
        s = s.strip()
        for fmt in ["%Y-%m-%dT%H:%M:%S.%fZ", "%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d"]:
            try:
                return datetime.strptime(s, fmt).replace(tzinfo=timezone.utc)
            except ValueError:
                continue
        return datetime.fromisoformat(s.replace("Z", "+00:00"))
    except Exception:
        return None


def parse_date(s):
    if not s:
        return None
    try:
        from datetime import date
        return date.fromisoformat(s[:10])
    except (ValueError, TypeError):
        return None


def migrate():
    app = create_app()
    with app.app_context():
        db.create_all()

        # The import is optional: with no export files, this is a clean no-op
        # and the app simply starts with an empty library.
        csv_files = sorted(DATA_DIR.glob("*.csv")) if DATA_DIR.exists() else []
        if not csv_files:
            print(f"No CSV files found in {DATA_DIR} - nothing to import.")
            print("The app works fine with an empty library. To seed it, drop your")
            print("TV Time export into export_data/ (see export_data/README.md).")
            return

        print("=" * 60)
        print("TV-WatchTime: CSV -> PostgreSQL Migration")
        print("=" * 60)

        # ── Phase 1: Shows ──
        print("\n[1/7] Importing shows...")
        shows_map = {}  # tvdb_id -> Show object

        for row in read_csv("followed_tv_show.csv"):
            sid = row.get("tv_show_id", "")
            if not sid:
                continue
            tvdb_id = int(sid)
            if Show.query.filter_by(tvdb_id=tvdb_id).first():
                shows_map[sid] = Show.query.filter_by(tvdb_id=tvdb_id).first()
                continue
            show = Show(
                tvdb_id=tvdb_id,
                name=row.get("tv_show_name", "Unknown"),
                is_followed=str(row.get("active", "0")) == "1",
                created_at=parse_datetime(row.get("created_at")),
            )
            db.session.add(show)
            shows_map[sid] = show

        # user_tv_show_data.csv - episode counts
        for row in read_csv("user_tv_show_data.csv"):
            sid = row.get("tv_show_id", "")
            if not sid:
                continue
            eps = int(row.get("nb_episodes_seen", 0) or 0)
            tvdb_id = int(sid)
            if sid in shows_map:
                shows_map[sid].episodes_seen = max(shows_map[sid].episodes_seen or 0, eps)
            else:
                existing = Show.query.filter_by(tvdb_id=tvdb_id).first()
                if existing:
                    shows_map[sid] = existing
                    existing.episodes_seen = max(existing.episodes_seen or 0, eps)
                else:
                    show = Show(
                        tvdb_id=tvdb_id,
                        name=row.get("tv_show_name", "Unknown"),
                        episodes_seen=eps,
                        is_followed=str(row.get("is_followed", "0")) == "1",
                    )
                    db.session.add(show)
                    shows_map[sid] = show

        # tracking-prod-records.csv - more shows
        for row in read_csv("tracking-prod-records.csv"):
            if row.get("type") != "count-watch-episode-series":
                continue
            sid = row.get("series_id", "")
            name = row.get("series_name", "")
            wc = int(row.get("watch_count", 0) or 0)
            if sid and name:
                tvdb_id = int(sid)
                if sid in shows_map:
                    shows_map[sid].episodes_seen = max(shows_map[sid].episodes_seen or 0, wc)
                else:
                    existing = Show.query.filter_by(tvdb_id=tvdb_id).first()
                    if existing:
                        shows_map[sid] = existing
                    else:
                        show = Show(tvdb_id=tvdb_id, name=name, episodes_seen=wc, is_followed=True,
                                    created_at=parse_datetime(row.get("created_at")))
                        db.session.add(show)
                        shows_map[sid] = show

        # tracking-prod-records-v2.csv - count unique episodes
        ep_counts = defaultdict(set)
        for row in read_csv("tracking-prod-records-v2.csv"):
            sid = row.get("s_id", "")
            ep_id = row.get("episode_id", "")
            sname = row.get("series_name", "")
            key_val = row.get("key", "")
            if key_val.startswith("rewatch-episode-"):
                continue
            if sid and ep_id:
                ep_counts[sid].add(ep_id)
                if sid not in shows_map and sname:
                    tvdb_id = int(sid)
                    existing = Show.query.filter_by(tvdb_id=tvdb_id).first()
                    if existing:
                        shows_map[sid] = existing
                    else:
                        show = Show(tvdb_id=tvdb_id, name=sname, is_followed=True,
                                    created_at=parse_datetime(row.get("created_at")))
                        db.session.add(show)
                        shows_map[sid] = show

        for sid, eps in ep_counts.items():
            if sid in shows_map:
                shows_map[sid].episodes_seen = max(shows_map[sid].episodes_seen or 0, len(eps))

        db.session.flush()
        print(f"  → {len(shows_map)} shows")

        # ── Phase 2: Episodes & Watches ──
        print("[2/7] Importing episodes and watches...")
        episode_map = {}  # (show_id, season_num, ep_num) -> Episode
        season_map = {}   # (show_id, season_num) -> Season
        ep_rewatch_counts = defaultdict(int)

        # First pass: collect rewatch counts
        for row in read_csv("tracking-prod-records-v2.csv"):
            key_val = row.get("key", "")
            ep_id = row.get("episode_id", "")
            if key_val.startswith("rewatch-episode-") and ep_id:
                ep_rewatch_counts[ep_id] += 1

        # Second pass: create episodes and watches
        processed_eps = set()
        for row in read_csv("tracking-prod-records-v2.csv"):
            key_val = row.get("key", "")
            if key_val.startswith("rewatch-episode-"):
                continue
            sid = row.get("s_id", "")
            sn = row.get("season_number", row.get("s_no", ""))
            en = row.get("episode_number", row.get("ep_no", ""))
            ep_id_csv = row.get("episode_id", "")

            if not (sid and sn and en and sid in shows_map):
                continue

            show = shows_map[sid]
            try:
                sn_int = int(sn)
                en_int = int(en)
            except (ValueError, TypeError):
                continue

            # Get or create season
            season_key = (show.id, sn_int)
            if season_key not in season_map:
                season = Season.query.filter_by(show_id=show.id, season_number=sn_int).first()
                if not season:
                    season = Season(show_id=show.id, season_number=sn_int)
                    db.session.add(season)
                    db.session.flush()
                season_map[season_key] = season

            season = season_map[season_key]

            # Get or create episode
            ep_key = (show.id, sn_int, en_int)
            if ep_key not in episode_map:
                episode = Episode.query.filter_by(season_id=season.id, episode_number=en_int).first()
                if not episode:
                    episode = Episode(
                        season_id=season.id,
                        show_id=show.id,
                        episode_number=en_int,
                        tvdb_episode_id=int(ep_id_csv) if ep_id_csv.isdigit() else None,
                    )
                    db.session.add(episode)
                    db.session.flush()
                episode_map[ep_key] = episode

            episode = episode_map[ep_key]

            # Create watch record (avoid duplicates)
            watch_key = (episode.id, row.get("created_at", ""))
            if watch_key not in processed_eps:
                processed_eps.add(watch_key)
                watch = EpisodeWatch(
                    episode_id=episode.id,
                    watched_at=parse_datetime(row.get("created_at")) or datetime.now(timezone.utc),
                    rewatch_number=0,
                    source="csv_import",
                )
                db.session.add(watch)

                # Add rewatch records
                rewatch_count = ep_rewatch_counts.get(ep_id_csv, 0)
                for i in range(rewatch_count):
                    rw = EpisodeWatch(
                        episode_id=episode.id,
                        watched_at=parse_datetime(row.get("created_at")) or datetime.now(timezone.utc),
                        rewatch_number=i + 1,
                        source="csv_import",
                    )
                    db.session.add(rw)

        # Also process tracking-prod-records.csv type=watch
        for row in read_csv("tracking-prod-records.csv"):
            if row.get("type") != "watch":
                continue
            sid = row.get("series_id", "")
            sn = row.get("season_number", "")
            en = row.get("episode_number", "")
            ep_id_csv = row.get("episode_id", "")
            if not (sid and sn and en and sid in shows_map):
                continue
            show = shows_map[sid]
            try:
                sn_int = int(sn)
                en_int = int(en)
            except (ValueError, TypeError):
                continue
            ep_key = (show.id, sn_int, en_int)
            if ep_key in episode_map:
                continue  # Already handled in v2

            season_key = (show.id, sn_int)
            if season_key not in season_map:
                season = Season.query.filter_by(show_id=show.id, season_number=sn_int).first()
                if not season:
                    season = Season(show_id=show.id, season_number=sn_int)
                    db.session.add(season)
                    db.session.flush()
                season_map[season_key] = season

            season = season_map[season_key]
            episode = Episode.query.filter_by(season_id=season.id, episode_number=en_int).first()
            if not episode:
                episode = Episode(
                    season_id=season.id, show_id=show.id, episode_number=en_int,
                    tvdb_episode_id=int(ep_id_csv) if ep_id_csv.isdigit() else None,
                )
                db.session.add(episode)
                db.session.flush()
            episode_map[ep_key] = episode

            watch = EpisodeWatch(
                episode_id=episode.id,
                watched_at=parse_datetime(row.get("created_at")) or datetime.now(timezone.utc),
                source="csv_import",
            )
            db.session.add(watch)

        db.session.flush()
        print(f"  → {len(episode_map)} episodes, {len(processed_eps)} watch records")

        # ── Phase 3: Movies ──
        print("[3/7] Importing movies...")
        movies_map = {}  # uuid -> Movie

        for row in read_csv("tracking-prod-records.csv"):
            if row.get("type") != "follow" or row.get("entity_type") != "movie":
                continue
            uuid = row.get("uuid", "")
            name = row.get("movie_name", "").strip()
            if not uuid or not name:
                continue
            if Movie.query.filter_by(uuid=uuid).first():
                movies_map[uuid] = Movie.query.filter_by(uuid=uuid).first()
                continue
            runtime_sec = int(row.get("runtime", 0) or 0)
            movie = Movie(
                uuid=uuid,
                name=name,
                release_date=parse_date(row.get("release_date", "")),
                runtime_min=round(runtime_sec / 60) if runtime_sec else 0,
            )
            db.session.add(movie)
            movies_map[uuid] = movie

            # Create watch record
            watched_at = parse_datetime(row.get("created_at"))
            if watched_at:
                db.session.flush()
                watch = MovieWatch(
                    movie_id=movie.id,
                    watched_at=watched_at,
                    source="csv_import",
                )
                db.session.add(watch)

        # Rewatch handling
        rewatch_events = defaultdict(int)
        rewatch_counts_csv = {}
        for row in read_csv("tracking-prod-records.csv"):
            t = row.get("type", "")
            uuid = row.get("uuid", "")
            if t == "rewatch" and uuid:
                rewatch_events[uuid] += 1
            elif t == "rewatch_count" and uuid:
                try:
                    rewatch_counts_csv[uuid] = int(row.get("rewatch_count", 0) or 0)
                except ValueError:
                    pass

        db.session.flush()
        for uuid, movie in movies_map.items():
            rc = rewatch_counts_csv.get(uuid, rewatch_events.get(uuid, 0))
            for i in range(rc):
                rw = MovieWatch(
                    movie_id=movie.id,
                    watched_at=datetime.now(timezone.utc),
                    rewatch_number=i + 1,
                    source="csv_import",
                )
                db.session.add(rw)

        # Watch dates from datalake
        for row in read_csv("wm_uc_catalog.datalake.datalake_normalized_user_action_follow.csv"):
            if row.get("content_type") != "movie":
                continue
            wmg_id = row.get("content_wmg_id", "")
            if wmg_id in movies_map and not MovieWatch.query.filter_by(movie_id=movies_map[wmg_id].id).first():
                watched_at = parse_datetime(row.get("action_ts"))
                if watched_at:
                    watch = MovieWatch(
                        movie_id=movies_map[wmg_id].id,
                        watched_at=watched_at,
                        source="csv_import",
                    )
                    db.session.add(watch)

        db.session.flush()
        print(f"  → {len(movies_map)} movies")

        # ── Phase 4: Movie Ratings & Emotions ──
        print("[4/7] Importing ratings & emotions...")
        rating_count = 0
        emotion_count = 0

        for row in read_csv("ratings-live-votes.csv"):
            name = row.get("movie_name", "").strip()
            uuid = row.get("uuid", "")
            if not name or not uuid:
                continue

            # Ensure movie exists
            if uuid not in movies_map:
                existing = Movie.query.filter_by(uuid=uuid).first()
                if existing:
                    movies_map[uuid] = existing
                else:
                    movie = Movie(uuid=uuid, name=name)
                    db.session.add(movie)
                    db.session.flush()
                    movies_map[uuid] = movie

            vk = row.get("vote_key", "")
            parts = vk.rsplit("-", 1)
            if len(parts) == 2:
                try:
                    rid = int(parts[1])
                    rname = RATING_MAP.get(rid, "")
                    if rname:
                        movie = movies_map[uuid]
                        existing = Rating.query.filter_by(content_type="movie", content_id=movie.id).first()
                        if not existing:
                            r = Rating(
                                content_type="movie",
                                content_id=movie.id,
                                rating_name=rname,
                                rating_value=RATING_STARS.get(rname, 0),
                            )
                            db.session.add(r)
                            rating_count += 1
                except ValueError:
                    pass

        for row in read_csv("emotions-live-votes.csv"):
            name = row.get("movie_name", "").strip()
            uuid = row.get("uuid", "")
            if not name or not uuid:
                continue
            if uuid not in movies_map:
                existing = Movie.query.filter_by(uuid=uuid).first()
                if existing:
                    movies_map[uuid] = existing
                else:
                    movie = Movie(uuid=uuid, name=name)
                    db.session.add(movie)
                    db.session.flush()
                    movies_map[uuid] = movie

            vk = row.get("vote_key", "")
            parts = vk.rsplit("-", 1)
            if len(parts) == 2:
                try:
                    eid = int(parts[1])
                    emo = EMOTION_MAP.get(eid, "")
                    if emo:
                        movie = movies_map[uuid]
                        existing = Emotion.query.filter_by(
                            content_type="movie", content_id=movie.id, emotion_name=emo
                        ).first()
                        if not existing:
                            e = Emotion(content_type="movie", content_id=movie.id, emotion_name=emo)
                            db.session.add(e)
                            emotion_count += 1
                except ValueError:
                    pass

        # Datalake enrichments
        for row in read_csv("wm_uc_catalog.datalake.datalake_normalized_user_action_rating_vote.csv"):
            if row.get("content_type") != "movie":
                continue
            wmg_id = row.get("content_wmg_id", "")
            rn = row.get("rating_name", "")
            if wmg_id in movies_map and rn:
                movie = movies_map[wmg_id]
                existing = Rating.query.filter_by(content_type="movie", content_id=movie.id).first()
                if existing:
                    existing.rating_name = rn
                    try:
                        existing.rating_value = float(row.get("rating_5", 0))
                    except (ValueError, TypeError):
                        pass

        for row in read_csv("wm_uc_catalog.datalake.datalake_normalized_user_action_emotion_vote.csv"):
            if row.get("content_type") != "movie":
                continue
            wmg_id = row.get("content_wmg_id", "")
            emo = row.get("emotion_name", "")
            if wmg_id in movies_map and emo:
                movie = movies_map[wmg_id]
                existing = Emotion.query.filter_by(
                    content_type="movie", content_id=movie.id, emotion_name=emo
                ).first()
                if not existing:
                    e = Emotion(content_type="movie", content_id=movie.id, emotion_name=emo)
                    db.session.add(e)
                    emotion_count += 1

        db.session.flush()
        print(f"  → {rating_count} ratings, {emotion_count} emotions")

        # ── Phase 5: Episode Ratings & Emotions ──
        print("[5/7] Importing episode ratings & emotions...")
        ep_by_tvdb_id = {}  # tvdb_episode_id -> Episode
        for ep in Episode.query.filter(Episode.tvdb_episode_id.isnot(None)).all():
            ep_by_tvdb_id[str(ep.tvdb_episode_id)] = ep

        ep_rating_count = 0
        for row in read_csv("ratings-3-prod-episode_votes.csv"):
            ep_id = row.get("episode_id", "")
            vk = row.get("vote_key", "")
            parts = vk.rsplit("-", 1)
            if len(parts) == 2 and ep_id in ep_by_tvdb_id:
                try:
                    rid = int(parts[1])
                    rname = RATING_MAP.get(rid, "")
                    if rname:
                        episode = ep_by_tvdb_id[ep_id]
                        existing = Rating.query.filter_by(content_type="episode", content_id=episode.id).first()
                        if not existing:
                            r = Rating(content_type="episode", content_id=episode.id, rating_name=rname, rating_value=RATING_STARS.get(rname, 0))
                            db.session.add(r)
                            ep_rating_count += 1
                except ValueError:
                    pass

        ep_emotion_count = 0
        for row in read_csv("emotions-3-prod-episode_votes.csv"):
            ep_id = row.get("episode_id", "")
            vk = row.get("vote_key", "")
            parts = vk.rsplit("-", 1)
            if len(parts) == 2 and ep_id in ep_by_tvdb_id:
                try:
                    eid = int(parts[1])
                    emo = EMOTION_MAP.get(eid, "")
                    if emo:
                        episode = ep_by_tvdb_id[ep_id]
                        existing = Emotion.query.filter_by(content_type="episode", content_id=episode.id, emotion_name=emo).first()
                        if not existing:
                            e = Emotion(content_type="episode", content_id=episode.id, emotion_name=emo)
                            db.session.add(e)
                            ep_emotion_count += 1
                except ValueError:
                    pass

        # Datalake episode votes
        for row in read_csv("wm_uc_catalog.datalake.datalake_normalized_user_action_rating_vote.csv"):
            if row.get("content_type") != "episode":
                continue
            wmg_id = row.get("content_wmg_id", "")
            rn = row.get("rating_name", "")
            if wmg_id in ep_by_tvdb_id and rn:
                episode = ep_by_tvdb_id[wmg_id]
                existing = Rating.query.filter_by(content_type="episode", content_id=episode.id).first()
                if not existing:
                    r = Rating(content_type="episode", content_id=episode.id, rating_name=rn, rating_value=RATING_STARS.get(rn, 0))
                    db.session.add(r)
                    ep_rating_count += 1

        for row in read_csv("wm_uc_catalog.datalake.datalake_normalized_user_action_emotion_vote.csv"):
            if row.get("content_type") != "episode":
                continue
            wmg_id = row.get("content_wmg_id", "")
            emo = row.get("emotion_name", "")
            if wmg_id in ep_by_tvdb_id and emo:
                episode = ep_by_tvdb_id[wmg_id]
                existing = Emotion.query.filter_by(content_type="episode", content_id=episode.id, emotion_name=emo).first()
                if not existing:
                    e = Emotion(content_type="episode", content_id=episode.id, emotion_name=emo)
                    db.session.add(e)
                    ep_emotion_count += 1

        db.session.flush()
        print(f"  → {ep_rating_count} episode ratings, {ep_emotion_count} episode emotions")

        # ── Phase 6: Comments ──
        print("[6/7] Importing comments...")
        comment_count = 0
        for row in read_csv("comments-prod-comments.csv"):
            body = row.get("body", "").strip()
            if not body:
                continue
            comment = Comment(
                content_type="movie",
                content_id=0,  # placeholder
                body=body,
                created_at=parse_datetime(row.get("created_at")),
            )
            db.session.add(comment)
            comment_count += 1

        print(f"  → {comment_count} comments")

        # ── Phase 7: TMDB Cache ──
        print("[7/7] Importing TMDB cache...")
        cache_count = 0
        if CACHE_FILE.exists():
            with open(CACHE_FILE, encoding="utf-8") as f:
                tmdb_cache = json.load(f)
            from datetime import timedelta
            now = datetime.now(timezone.utc)
            expires = now + timedelta(days=30)
            for key, data in tmdb_cache.items():
                existing = ApiCache.query.filter_by(provider="tmdb", cache_key=key).first()
                if not existing:
                    entry = ApiCache(
                        provider="tmdb",
                        cache_key=key,
                        data=data,
                        fetched_at=now,
                        expires_at=expires,
                    )
                    db.session.add(entry)
                    cache_count += 1
            print(f"  → {cache_count} cache entries from tmdb_cache.json")
        else:
            print("  [skip] tmdb_cache.json not found")

        # ── Commit all ──
        print("\nCommitting to database...")
        db.session.commit()
        print("Done!")

        # ── Summary ──
        print("\n" + "=" * 60)
        print("Migration Summary:")
        print(f"  Shows:           {Show.query.count()}")
        print(f"  Seasons:         {Season.query.count()}")
        print(f"  Episodes:        {Episode.query.count()}")
        print(f"  Movies:          {Movie.query.count()}")
        print(f"  Episode Watches: {EpisodeWatch.query.count()}")
        print(f"  Movie Watches:   {MovieWatch.query.count()}")
        print(f"  Ratings:         {Rating.query.count()}")
        print(f"  Emotions:        {Emotion.query.count()}")
        print(f"  Comments:        {Comment.query.count()}")
        print(f"  API Cache:       {ApiCache.query.count()}")
        print("=" * 60)


if __name__ == "__main__":
    migrate()
