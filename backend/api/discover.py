from flask import Blueprint, jsonify, current_app
from backend.services.tmdb_service import TMDBService

discover_bp = Blueprint("discover", __name__)


@discover_bp.route("/trending/<media_type>")
def trending(media_type):
    """Get trending shows or movies from TMDB. media_type: 'shows' or 'movies'."""
    if not current_app.config.get("TMDB_API_KEY"):
        return jsonify([])
    tmdb_type = "tv" if media_type == "shows" else "movie"
    results = TMDBService.get_trending(tmdb_type) or []
    return jsonify(results)


@discover_bp.route("/popular/<media_type>")
def popular(media_type):
    """Get popular shows or movies from TMDB. media_type: 'shows' or 'movies'."""
    if not current_app.config.get("TMDB_API_KEY"):
        return jsonify([])
    tmdb_type = "tv" if media_type == "shows" else "movie"
    results = TMDBService.get_popular(tmdb_type) or []
    return jsonify(results)
