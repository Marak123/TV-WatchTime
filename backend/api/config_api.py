import threading
from flask import Blueprint, jsonify, request, current_app
from backend.extensions import db
from backend.models.cache import ApiCache
from backend.models.show import Show
from backend.models.movie import Movie
from backend.services.tmdb_service import TMDBService

config_bp = Blueprint("config", __name__)

# Global progress tracker
_refresh_progress = {
    "running": False,
    "current": 0,
    "total": 0,
    "phase": "",
    "updated": 0,
    "errors": 0,
}


@config_bp.route("", methods=["GET"])
def get_config():
    return jsonify({
        "tmdb_key": bool(current_app.config.get("TMDB_API_KEY")),
        "thetvdb_key": bool(current_app.config.get("THETVDB_API_KEY")),
        "omdb_key": bool(current_app.config.get("OMDB_API_KEY")),
        "fanart_key": bool(current_app.config.get("FANART_API_KEY")),
        "cached_items": ApiCache.query.count(),
        "total_shows": Show.query.count(),
        "total_movies": Movie.query.count(),
    })


@config_bp.route("", methods=["POST"])
def update_config():
    data = request.json
    updated = {}

    for key_name in ["tmdb_api_key", "thetvdb_api_key", "omdb_api_key", "fanart_api_key"]:
        value = data.get(key_name)
        if value is not None:
            config_key = key_name.upper()
            current_app.config[config_key] = value
            updated[key_name] = bool(value)

    return jsonify({"status": "ok", "updated": updated})


@config_bp.route("/refresh-metadata", methods=["POST"])
def refresh_metadata():
    """Trigger background metadata refresh for all shows and movies."""
    global _refresh_progress

    if _refresh_progress["running"]:
        return jsonify({"status": "already_running", "progress": _refresh_progress})

    app = current_app._get_current_object()

    def refresh():
        global _refresh_progress
        # `phase` is an i18n key resolved by the frontend, not display text.
        _refresh_progress = {"running": True, "current": 0, "total": 0, "phase": "initializing", "updated": 0, "errors": 0}

        with app.app_context():
            shows = Show.query.all()
            movies = Movie.query.all()
            _refresh_progress["total"] = len(shows) + len(movies)

            # Update shows
            _refresh_progress["phase"] = "updating_shows"
            for i, show in enumerate(shows):
                _refresh_progress["current"] = i + 1
                try:
                    if show.tvdb_id:
                        tmdb_data = TMDBService.find_show_by_tvdb(show.tvdb_id)
                        if tmdb_data and tmdb_data.get("tmdb_id"):
                            show.tmdb_id = tmdb_data["tmdb_id"]
                            show.poster_path = tmdb_data.get("poster_path") or show.poster_path
                            show.backdrop_path = tmdb_data.get("backdrop_path") or show.backdrop_path
                            show.overview = tmdb_data.get("overview") or show.overview
                            show.vote_average = tmdb_data.get("vote_average") or show.vote_average
                            if tmdb_data.get("first_air_date"):
                                try:
                                    from datetime import date
                                    show.first_air_date = date.fromisoformat(tmdb_data["first_air_date"])
                                except ValueError:
                                    pass
                            genres = TMDBService.resolve_genre_names(tmdb_data.get("genre_ids", []), "show")
                            if genres:
                                show.genres = genres
                            _refresh_progress["updated"] += 1
                except Exception:
                    _refresh_progress["errors"] += 1

                # Commit every 20 items to avoid huge transactions
                if (i + 1) % 20 == 0:
                    try:
                        db.session.commit()
                    except Exception:
                        db.session.rollback()

            try:
                db.session.commit()
            except Exception:
                db.session.rollback()

            # Update movies
            _refresh_progress["phase"] = "updating_movies"
            for j, movie in enumerate(movies):
                _refresh_progress["current"] = len(shows) + j + 1
                try:
                    year = movie.release_date.year if movie.release_date else None
                    tmdb_data = TMDBService.search_movie(movie.name, year)
                    if tmdb_data and tmdb_data.get("tmdb_id"):
                        movie.tmdb_id = tmdb_data["tmdb_id"]
                        movie.poster_path = tmdb_data.get("poster_path") or movie.poster_path
                        movie.backdrop_path = tmdb_data.get("backdrop_path") or movie.backdrop_path
                        movie.overview = tmdb_data.get("overview") or movie.overview
                        movie.vote_average = tmdb_data.get("vote_average") or movie.vote_average
                        genres = TMDBService.resolve_genre_names(tmdb_data.get("genre_ids", []), "movie")
                        if genres:
                            movie.genres = genres
                        _refresh_progress["updated"] += 1
                except Exception:
                    _refresh_progress["errors"] += 1

                if (j + 1) % 20 == 0:
                    try:
                        db.session.commit()
                    except Exception:
                        db.session.rollback()

            try:
                db.session.commit()
            except Exception:
                db.session.rollback()

            _refresh_progress["phase"] = "done"
            _refresh_progress["running"] = False

    threading.Thread(target=refresh, daemon=True).start()
    return jsonify({"status": "started"})


@config_bp.route("/refresh-progress", methods=["GET"])
def refresh_progress():
    """Get current refresh progress."""
    return jsonify(_refresh_progress)
