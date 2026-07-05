from concurrent.futures import ThreadPoolExecutor, as_completed
from flask import current_app
from backend.extensions import db
from backend.models.show import Show
from backend.models.movie import Movie
from backend.services.tmdb_service import TMDBService
from backend.services.thetvdb_service import TheTVDBService
from backend.services.omdb_service import OMDBService
from backend.services.filmweb_service import FilmwebService


class SearchService:
    """Federated search across multiple platforms."""

    @staticmethod
    def search(query, content_type="all"):
        """
        Search across local DB, TMDB, TheTVDB, OMDb, and Filmweb.
        Returns unified results with source attribution.
        content_type: 'all', 'movie', 'series'
        """
        results = []
        errors = []

        # Always search local database first
        local_results = _search_local_db(query, content_type)
        results.extend(local_results)

        # Get app reference for thread context
        app = current_app._get_current_object()

        # Build list of search tasks for external APIs
        tasks = {}
        with ThreadPoolExecutor(max_workers=4) as executor:
            # TMDB search
            if current_app.config.get("TMDB_API_KEY"):
                tasks[executor.submit(_search_tmdb, app, query)] = "TMDB"

            # TheTVDB search
            if current_app.config.get("THETVDB_API_KEY"):
                tvdb_type = None
                if content_type == "series":
                    tvdb_type = "series"
                elif content_type == "movie":
                    tvdb_type = "movie"
                tasks[executor.submit(_search_thetvdb, app, query, tvdb_type)] = "TheTVDB"

            # OMDb search
            if current_app.config.get("OMDB_API_KEY"):
                omdb_type = content_type if content_type != "all" else None
                tasks[executor.submit(_search_omdb, app, query, omdb_type)] = "OMDb"

            # Filmweb search (no API key needed)
            fw_type = content_type if content_type != "all" else None
            tasks[executor.submit(_search_filmweb, app, query, fw_type)] = "Filmweb"

            for future in as_completed(tasks, timeout=15):
                source = tasks[future]
                try:
                    items = future.result()
                    if items:
                        results.extend(items)
                except Exception as e:
                    errors.append({"source": source, "error": str(e)})

        # Filter by content type
        if content_type and content_type != "all":
            results = [r for r in results if r.get("type") == content_type]

        # Deduplicate by name similarity (basic)
        seen = set()
        unique = []
        for r in results:
            key = (r.get("name", "").lower().strip(), r.get("type", ""))
            if key not in seen:
                seen.add(key)
                unique.append(r)

        return {"results": unique, "errors": errors}


def _search_local_db(query, content_type="all"):
    """Search local database for shows and movies."""
    results = []
    q = query.lower()
    try:
        if content_type in ("all", "series"):
            filters = [db.func.lower(Show.name).contains(q)]
            if hasattr(Show, 'name_pl'):
                filters.append(db.func.coalesce(db.func.lower(Show.name_pl), '').contains(q))
            shows = Show.query.filter(db.or_(*filters)).limit(10).all()
            for s in shows:
                results.append({
                    "source": "Biblioteka",
                    "type": "series",
                    "name": s.name_pl or s.name,
                    "tmdb_id": s.tmdb_id,
                    "local_id": s.id,
                    "overview": (s.overview_pl or s.overview or "")[:200],
                    "poster_path": s.poster_path or "",
                    "first_air_date": s.first_air_date.isoformat() if s.first_air_date else "",
                    "vote_average": s.vote_average or 0,
                    "filmweb_rating": s.filmweb_rating,
                })
        if content_type in ("all", "movie"):
            m_filters = [db.func.lower(Movie.name).contains(q)]
            if hasattr(Movie, 'name_pl'):
                m_filters.append(db.func.coalesce(db.func.lower(Movie.name_pl), '').contains(q))
            movies = Movie.query.filter(db.or_(*m_filters)).limit(10).all()
            for m in movies:
                results.append({
                    "source": "Biblioteka",
                    "type": "movie",
                    "name": m.name_pl or m.name,
                    "tmdb_id": m.tmdb_id,
                    "local_id": m.id,
                    "overview": (m.overview_pl or m.overview or "")[:200],
                    "poster_path": m.poster_path or "",
                    "release_date": m.release_date.isoformat() if m.release_date else "",
                    "vote_average": m.vote_average or 0,
                    "filmweb_rating": m.filmweb_rating,
                })
    except Exception:
        pass
    return results


def _search_tmdb(app, query):
    with app.app_context():
        try:
            return TMDBService.search_multi(query) or []
        except Exception:
            return []


def _search_thetvdb(app, query, content_type=None):
    with app.app_context():
        try:
            return TheTVDBService.search(query, content_type) or []
        except Exception:
            return []


def _search_omdb(app, query, content_type=None):
    with app.app_context():
        try:
            return OMDBService.search(query, content_type) or []
        except Exception:
            return []


def _search_filmweb(app, query, content_type=None):
    with app.app_context():
        try:
            return FilmwebService.search(query, content_type) or []
        except Exception:
            return []
