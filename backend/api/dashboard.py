from datetime import date
from flask import Blueprint, jsonify
from backend.extensions import db
from backend.models.show import Show, Episode, Season
from backend.models.movie import Movie
from backend.models.watch import EpisodeWatch, MovieWatch

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/recently-watched")
def recently_watched():
    """Last 20 watched episodes, ordered by watched_at DESC."""
    rows = (
        db.session.query(EpisodeWatch, Episode, Season, Show)
        .join(Episode, EpisodeWatch.episode_id == Episode.id)
        .join(Season, Episode.season_id == Season.id)
        .join(Show, Episode.show_id == Show.id)
        .order_by(EpisodeWatch.watched_at.desc())
        .limit(20)
        .all()
    )
    results = []
    for ew, ep, season, show in rows:
        results.append({
            "show_id": show.id,
            "show_name": show.name_pl or show.name,
            "show_poster": f"https://image.tmdb.org/t/p/w342{show.poster_path}" if show.poster_path else "",
            "season_number": season.season_number,
            "episode_number": ep.episode_number,
            "episode_name": ep.name or f"Episode {ep.episode_number}",
            "episode_id": ep.id,
            "watched_at": ew.watched_at.isoformat() if ew.watched_at else "",
        })
    return jsonify(results)


@dashboard_bp.route("/not-started")
def not_started():
    """Shows in library with 0 episodes watched."""
    shows = Show.query.filter(
        Show.is_followed == True,
        Show.episodes_seen == 0,
    ).order_by(Show.created_at.desc()).limit(20).all()
    return jsonify([s.to_dict() for s in shows])


@dashboard_bp.route("/stopped")
def stopped_shows():
    """Shows marked as stopped."""
    shows = Show.query.filter(
        Show.watch_status == "stopped",
    ).order_by(Show.updated_at.desc()).limit(20).all()
    return jsonify([s.to_dict() for s in shows])


@dashboard_bp.route("/movies-to-watch")
def movies_to_watch():
    """Movies not yet watched (no MovieWatch records)."""
    watched_ids = db.session.query(MovieWatch.movie_id).distinct().subquery()
    movies = (
        Movie.query
        .outerjoin(watched_ids, Movie.id == watched_ids.c.movie_id)
        .filter(watched_ids.c.movie_id.is_(None))
        .order_by(Movie.created_at.desc())
        .limit(20)
        .all()
    )
    return jsonify([m.to_dict() for m in movies])


@dashboard_bp.route("/movies-upcoming")
def movies_upcoming():
    """Movies with future release date."""
    today = date.today()
    movies = (
        Movie.query
        .filter(Movie.release_date > today)
        .order_by(Movie.release_date.asc())
        .limit(20)
        .all()
    )
    results = []
    for m in movies:
        d = m.to_dict()
        d["days_until"] = (m.release_date - today).days if m.release_date else None
        results.append(d)
    return jsonify(results)
