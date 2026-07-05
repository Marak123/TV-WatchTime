from flask import Blueprint, jsonify
from sqlalchemy import func
from backend.extensions import db
from backend.models.show import Show
from backend.models.movie import Movie
from backend.models.watch import EpisodeWatch, MovieWatch
from backend.models.rating import Rating, Emotion, EMOTION_EMOJI, EMOTION_LABELS

stats_bp = Blueprint("stats", __name__)


@stats_bp.route("")
def get_stats():
    total_shows = Show.query.count()
    total_movies = Movie.query.count()
    total_episodes = db.session.query(db.func.coalesce(db.func.sum(Show.episodes_seen), 0)).scalar()

    total_movie_min = db.session.query(db.func.coalesce(db.func.sum(Movie.runtime_min), 0)).scalar()
    total_runtime_hours = round((total_movie_min + total_episodes * 42) / 60)

    # Rating distribution
    rating_dist = {"bad": 0, "ok": 0, "good": 0, "great": 0, "wow": 0}
    ratings = db.session.query(Rating.rating_name, db.func.count(Rating.id)).filter(
        Rating.content_type == "movie"
    ).group_by(Rating.rating_name).all()
    for name, count in ratings:
        if name in rating_dist:
            rating_dist[name] = count

    # Emotion distribution
    emotion_dist = {}
    emotions = db.session.query(Emotion.emotion_name, db.func.count(Emotion.id)).filter(
        Emotion.content_type == "movie"
    ).group_by(Emotion.emotion_name).all()
    for name, count in emotions:
        emotion_dist[name] = count

    # Counts
    rated_movies = Rating.query.filter_by(content_type="movie").count()
    emoted_movies = db.session.query(Emotion.content_id).filter_by(
        content_type="movie"
    ).distinct().count()

    # Rewatched movies (more than 1 watch record)
    rewatched_sub = db.session.query(
        MovieWatch.movie_id, db.func.count(MovieWatch.id).label("cnt")
    ).group_by(MovieWatch.movie_id).having(db.func.count(MovieWatch.id) > 1).subquery()
    rewatched_movies = db.session.query(rewatched_sub).count()

    # Top shows
    top_shows = Show.query.order_by(Show.episodes_seen.desc()).limit(20).all()

    return jsonify({
        "total_shows": total_shows,
        "total_movies": total_movies,
        "total_episodes": total_episodes,
        "total_runtime_hours": total_runtime_hours,
        "total_movie_hours": round(total_movie_min / 60) if total_movie_min else 0,
        "top_shows": [s.to_dict() for s in top_shows],
        "rating_distribution": rating_dist,
        "emotion_distribution": emotion_dist,
        "rated_movies": rated_movies,
        "emoted_movies": emoted_movies,
        "rewatched_movies": rewatched_movies,
        "emotion_emoji": EMOTION_EMOJI,
        "emotion_labels": EMOTION_LABELS,
    })


@stats_bp.route("/shows")
def show_stats():
    """Detailed stats for TV shows."""
    total_shows = Show.query.count()
    followed = Show.query.filter_by(is_followed=True).count()
    total_episodes = db.session.query(func.coalesce(func.sum(Show.episodes_seen), 0)).scalar()
    runtime_hours = round(total_episodes * 42 / 60)

    # Status distribution
    status_dist = {}
    status_rows = db.session.query(Show.watch_status, func.count(Show.id)).filter(
        Show.is_followed == True
    ).group_by(Show.watch_status).all()
    for status, count in status_rows:
        status_dist[status or "watching"] = count

    # Top genres
    genre_counts = {}
    shows_with_genres = Show.query.filter(Show.genres.isnot(None), Show.is_followed == True).all()
    for s in shows_with_genres:
        for g in (s.genres or []):
            genre_counts[g] = genre_counts.get(g, 0) + 1
    top_genres = sorted(genre_counts.items(), key=lambda x: x[1], reverse=True)[:10]

    # Top shows by episodes
    top_shows = Show.query.order_by(Show.episodes_seen.desc()).limit(10).all()

    return jsonify({
        "total_shows": total_shows,
        "followed_shows": followed,
        "total_episodes": total_episodes,
        "runtime_hours": runtime_hours,
        "status_distribution": status_dist,
        "top_genres": [{"name": g, "count": c} for g, c in top_genres],
        "top_shows": [{"name": s.name_pl or s.name, "episodes": s.episodes_seen, "poster": s.to_dict()["poster"]} for s in top_shows],
    })


@stats_bp.route("/movies")
def movie_stats():
    """Detailed stats for movies."""
    total_movies = Movie.query.count()
    watched_count = db.session.query(func.count(func.distinct(MovieWatch.movie_id))).scalar()
    total_runtime = db.session.query(func.coalesce(func.sum(Movie.runtime_min), 0)).scalar()
    runtime_hours = round(total_runtime / 60) if total_runtime else 0

    # Rating distribution
    rating_dist = {"bad": 0, "ok": 0, "good": 0, "great": 0, "wow": 0}
    ratings = db.session.query(Rating.rating_name, func.count(Rating.id)).filter(
        Rating.content_type == "movie"
    ).group_by(Rating.rating_name).all()
    for name, count in ratings:
        if name in rating_dist:
            rating_dist[name] = count

    # Emotion distribution
    emotion_dist = {}
    emotions = db.session.query(Emotion.emotion_name, func.count(Emotion.id)).filter(
        Emotion.content_type == "movie"
    ).group_by(Emotion.emotion_name).all()
    for name, count in emotions:
        emotion_dist[name] = count

    # Top genres
    genre_counts = {}
    movies_with_genres = Movie.query.filter(Movie.genres.isnot(None)).all()
    for m in movies_with_genres:
        for g in (m.genres or []):
            genre_counts[g] = genre_counts.get(g, 0) + 1
    top_genres = sorted(genre_counts.items(), key=lambda x: x[1], reverse=True)[:10]

    # Rewatched movies
    rewatched_sub = db.session.query(
        MovieWatch.movie_id, func.count(MovieWatch.id).label("cnt")
    ).group_by(MovieWatch.movie_id).having(func.count(MovieWatch.id) > 1).subquery()
    rewatched = db.session.query(rewatched_sub).count()

    return jsonify({
        "total_movies": total_movies,
        "watched_movies": watched_count,
        "runtime_hours": runtime_hours,
        "rating_distribution": rating_dist,
        "emotion_distribution": emotion_dist,
        "top_genres": [{"name": g, "count": c} for g, c in top_genres],
        "rewatched_movies": rewatched,
        "emotion_emoji": EMOTION_EMOJI,
        "emotion_labels": EMOTION_LABELS,
    })
