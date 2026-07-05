from flask import Blueprint, jsonify, request
from backend.extensions import db
from backend.models.movie import Movie
from backend.models.watch import MovieWatch
from backend.models.rating import Rating, Emotion, RATING_STARS, EMOTION_EMOJI, EMOTION_LABELS
from backend.services.tmdb_service import TMDBService
from backend.services.omdb_service import OMDBService
from backend.services.filmweb_service import FilmwebService
from backend.services.fdb_service import FDBService

movies_bp = Blueprint("movies", __name__)


@movies_bp.route("")
def list_movies():
    q = request.args.get("q", "").strip().lower()
    sort = request.args.get("sort", "name")
    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 100, type=int)

    query = Movie.query

    if q:
        query = query.filter(db.func.lower(Movie.name).contains(q))

    # For sorting by rating/emotions we need subqueries
    if sort == "rating":
        query = query.outerjoin(Rating, db.and_(
            Rating.content_type == "movie",
            Rating.content_id == Movie.id,
        )).order_by(Rating.rating_value.desc().nullslast(), Movie.name.asc())
    elif sort == "date":
        query = query.outerjoin(MovieWatch).order_by(
            MovieWatch.watched_at.desc().nullslast(), Movie.name.asc()
        )
    elif sort == "tmdb_rating":
        query = query.order_by(Movie.vote_average.desc())
    else:
        query = query.order_by(Movie.name.asc())

    pagination = query.paginate(page=page, per_page=per_page, error_out=False)

    movies = []
    for m in pagination.items:
        d = m.to_dict()
        # Add watch data
        watches = MovieWatch.query.filter_by(movie_id=m.id).order_by(MovieWatch.watched_at.asc()).all()
        if watches:
            d["watched_at"] = watches[0].watched_at.isoformat() if watches[0].watched_at else ""
            d["rewatch_count"] = max(0, len(watches) - 1)
        else:
            d["watched_at"] = ""
            d["rewatch_count"] = 0

        # Rating
        rating = Rating.query.filter_by(content_type="movie", content_id=m.id).first()
        if rating:
            d["rating_name"] = rating.rating_name
            d["rating_5"] = rating.rating_value or RATING_STARS.get(rating.rating_name, 0)
        else:
            d["rating_name"] = ""
            d["rating_5"] = 0

        # Emotions
        emotions = Emotion.query.filter_by(content_type="movie", content_id=m.id).all()
        d["emotions"] = [e.emotion_name for e in emotions]

        movies.append(d)

    return jsonify({
        "items": movies,
        "total": pagination.total,
        "page": page,
        "pages": pagination.pages,
    })


@movies_bp.route("/<int:movie_id>/favorite", methods=["PUT"])
def toggle_favorite_movie(movie_id):
    movie = Movie.query.get_or_404(movie_id)
    movie.is_favorite = not movie.is_favorite
    db.session.commit()
    return jsonify({"is_favorite": movie.is_favorite})


@movies_bp.route("/<int:movie_id>/status", methods=["PUT"])
def set_movie_status(movie_id):
    movie = Movie.query.get_or_404(movie_id)
    new_status = request.json.get("status", "to_watch")
    if new_status in ("to_watch", "watched", "upcoming"):
        movie.watch_status = new_status
        db.session.commit()
    return jsonify({"watch_status": movie.watch_status})


@movies_bp.route("/<int:movie_id>")
def movie_detail(movie_id):
    movie = Movie.query.get_or_404(movie_id)
    data = movie.to_dict()

    # Watch data
    watches = MovieWatch.query.filter_by(movie_id=movie.id).order_by(MovieWatch.watched_at.asc()).all()
    if watches:
        data["watched_at"] = watches[0].watched_at.isoformat() if watches[0].watched_at else ""
        data["rewatch_count"] = max(0, len(watches) - 1)
    else:
        data["watched_at"] = ""
        data["rewatch_count"] = 0

    # Rating
    rating = Rating.query.filter_by(content_type="movie", content_id=movie.id).first()
    if rating:
        data["rating_name"] = rating.rating_name
        data["rating_5"] = rating.rating_value or RATING_STARS.get(rating.rating_name, 0)
    else:
        data["rating_name"] = ""
        data["rating_5"] = 0

    # Emotions
    emotions = Emotion.query.filter_by(content_type="movie", content_id=movie.id).all()
    data["emotions"] = [
        {"name": e.emotion_name, "emoji": EMOTION_EMOJI.get(e.emotion_name, ""), "label": EMOTION_LABELS.get(e.emotion_name, e.emotion_name)}
        for e in emotions
    ]

    # Resolve TMDB id for imported movies that only have a name (lazy link)
    if not movie.tmdb_id:
        year = movie.release_date.year if movie.release_date else None
        match = TMDBService.search_movie(movie.name, year)
        if match and match.get("tmdb_id"):
            movie.tmdb_id = match["tmdb_id"]
            data["tmdb_id"] = movie.tmdb_id
            try:
                db.session.commit()
            except Exception:
                db.session.rollback()

    # TMDB details with cast + auto-enrich missing metadata
    if movie.tmdb_id:
        details = TMDBService.get_movie_details(movie.tmdb_id)
        if details:
            data["cast"] = details.get("cast", [])
            if not data.get("overview"):
                data["overview"] = details.get("overview", "")

            # Auto-enrich: update DB with missing core metadata
            changed = False
            if not movie.poster_path and details.get("poster_path"):
                movie.poster_path = details["poster_path"]
                data["poster_path"] = movie.poster_path
                changed = True
            if not movie.overview and details.get("overview"):
                movie.overview = details["overview"]
                data["overview"] = movie.overview
                changed = True
            if not movie.imdb_id and details.get("imdb_id"):
                movie.imdb_id = details["imdb_id"]
                data["imdb_id"] = movie.imdb_id
                changed = True
            if details.get("vote_average") and (not movie.vote_average or movie.vote_average == 0):
                movie.vote_average = details["vote_average"]
                data["vote_average"] = movie.vote_average
                changed = True
            if details.get("runtime") and (not movie.runtime_min or movie.runtime_min == 0):
                movie.runtime_min = details["runtime"]
                data["runtime_min"] = movie.runtime_min
                changed = True
            if details.get("genres"):
                data["genres"] = details["genres"]
            if changed:
                try:
                    db.session.commit()
                except Exception:
                    db.session.rollback()

    # OMDb data
    if movie.imdb_id:
        omdb_data = OMDBService.get_by_imdb_id(movie.imdb_id)
        if omdb_data:
            data["external_ratings"] = omdb_data.get("ratings", {})
            data["awards"] = omdb_data.get("awards", "")
            data["director"] = omdb_data.get("director", "")
            data["actors"] = omdb_data.get("actors", "")

    # Lazy enrichment: Polish metadata from Filmweb/FDB
    if not movie.overview_pl or not movie.filmweb_rating:
        try:
            year = movie.release_date.year if movie.release_date else None
            if not movie.overview_pl:
                fdb_data = FDBService.get_polish_data(movie.name, year)
                if fdb_data:
                    if fdb_data.get("name_pl") and not movie.name_pl:
                        movie.name_pl = fdb_data["name_pl"]
                        data["name_pl"] = movie.name_pl
                    if fdb_data.get("overview_pl"):
                        movie.overview_pl = fdb_data["overview_pl"]
                        data["overview_pl"] = movie.overview_pl
            if not movie.filmweb_rating:
                fw_data = FilmwebService.get_rating_by_title(movie.name, year)
                if fw_data:
                    if fw_data.get("filmweb_rating"):
                        movie.filmweb_rating = fw_data["filmweb_rating"]
                        data["filmweb_rating"] = movie.filmweb_rating
                    if fw_data.get("description_pl") and not movie.overview_pl:
                        movie.overview_pl = fw_data["description_pl"]
                        data["overview_pl"] = movie.overview_pl
            db.session.commit()
        except Exception:
            db.session.rollback()

    # Reflect any freshly enriched image paths in the derived URLs
    refreshed = movie.to_dict()
    data["poster"] = refreshed["poster"]
    data["backdrop"] = refreshed["backdrop"]

    return jsonify(data)
