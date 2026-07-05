from datetime import datetime, timezone
from flask import Blueprint, jsonify, request
from backend.extensions import db
from backend.models.show import Show, Season, Episode
from backend.models.movie import Movie
from backend.models.watch import EpisodeWatch, MovieWatch
from backend.models.rating import Rating, Emotion, RATING_STARS

watch_bp = Blueprint("watch", __name__)


@watch_bp.route("/episode", methods=["POST"])
def watch_episode():
    data = request.json
    episode_id = data.get("episode_id")
    watched_at = data.get("watched_at")

    if not episode_id:
        return jsonify({"error": "episode_id required"}), 400

    episode = Episode.query.get_or_404(episode_id)

    if watched_at:
        try:
            watched_at = datetime.fromisoformat(watched_at)
        except ValueError:
            watched_at = datetime.now(timezone.utc)
    else:
        watched_at = datetime.now(timezone.utc)

    # Count existing watches for rewatch number
    existing = EpisodeWatch.query.filter_by(episode_id=episode.id).count()

    watch = EpisodeWatch(
        episode_id=episode.id,
        watched_at=watched_at,
        rewatch_number=existing,
        source="manual",
    )
    db.session.add(watch)

    # Update show episodes_seen count
    show = Show.query.get(episode.show_id)
    if show:
        total_watched = db.session.query(EpisodeWatch).join(Episode).filter(
            Episode.show_id == show.id
        ).distinct(EpisodeWatch.episode_id).count()
        show.episodes_seen = total_watched + 1  # +1 for the new one

    db.session.commit()
    return jsonify(watch.to_dict()), 201


@watch_bp.route("/episode/<int:episode_id>", methods=["DELETE"])
def unwatch_episode(episode_id):
    episode = Episode.query.get_or_404(episode_id)
    # Remove the latest watch
    watch = EpisodeWatch.query.filter_by(episode_id=episode.id).order_by(
        EpisodeWatch.watched_at.desc()
    ).first()
    if watch:
        db.session.delete(watch)
        # Update show count
        show = Show.query.get(episode.show_id)
        if show:
            total = db.session.query(EpisodeWatch).join(Episode).filter(
                Episode.show_id == show.id
            ).distinct(EpisodeWatch.episode_id).count()
            show.episodes_seen = max(0, total - 1)
        db.session.commit()
    return jsonify({"status": "ok"})


@watch_bp.route("/movie", methods=["POST"])
def watch_movie():
    data = request.json
    movie_id = data.get("movie_id")
    watched_at = data.get("watched_at")

    if not movie_id:
        return jsonify({"error": "movie_id required"}), 400

    movie = Movie.query.get_or_404(movie_id)

    if watched_at:
        try:
            watched_at = datetime.fromisoformat(watched_at)
        except ValueError:
            watched_at = datetime.now(timezone.utc)
    else:
        watched_at = datetime.now(timezone.utc)

    existing = MovieWatch.query.filter_by(movie_id=movie.id).count()
    watch = MovieWatch(
        movie_id=movie.id,
        watched_at=watched_at,
        rewatch_number=existing,
        source="manual",
    )
    db.session.add(watch)
    db.session.commit()
    return jsonify(watch.to_dict()), 201


@watch_bp.route("/movie/<int:movie_id>", methods=["DELETE"])
def unwatch_movie(movie_id):
    movie = Movie.query.get_or_404(movie_id)
    watch = MovieWatch.query.filter_by(movie_id=movie.id).order_by(
        MovieWatch.watched_at.desc()
    ).first()
    if watch:
        db.session.delete(watch)
        db.session.commit()
    return jsonify({"status": "ok"})


@watch_bp.route("/episode/<int:episode_id>/rating", methods=["POST"])
def rate_episode(episode_id):
    Episode.query.get_or_404(episode_id)
    data = request.json
    rating_name = data.get("rating_name", "")

    if rating_name not in RATING_STARS:
        return jsonify({"error": "invalid rating_name"}), 400

    rating = Rating.query.filter_by(content_type="episode", content_id=episode_id).first()
    if rating:
        rating.rating_name = rating_name
        rating.rating_value = RATING_STARS[rating_name]
    else:
        rating = Rating(
            content_type="episode",
            content_id=episode_id,
            rating_name=rating_name,
            rating_value=RATING_STARS[rating_name],
        )
        db.session.add(rating)
    db.session.commit()
    return jsonify(rating.to_dict())


@watch_bp.route("/episode/<int:episode_id>/emotion", methods=["POST"])
def add_episode_emotion(episode_id):
    Episode.query.get_or_404(episode_id)
    data = request.json
    emotion_name = data.get("emotion_name", "")

    existing = Emotion.query.filter_by(
        content_type="episode", content_id=episode_id, emotion_name=emotion_name
    ).first()
    if existing:
        db.session.delete(existing)
        db.session.commit()
        return jsonify({"status": "removed"})

    emotion = Emotion(
        content_type="episode",
        content_id=episode_id,
        emotion_name=emotion_name,
    )
    db.session.add(emotion)
    db.session.commit()
    return jsonify(emotion.to_dict()), 201


@watch_bp.route("/movie/<int:movie_id>/rating", methods=["POST"])
def rate_movie(movie_id):
    Movie.query.get_or_404(movie_id)
    data = request.json
    rating_name = data.get("rating_name", "")

    if rating_name not in RATING_STARS:
        return jsonify({"error": "invalid rating_name"}), 400

    rating = Rating.query.filter_by(content_type="movie", content_id=movie_id).first()
    if rating:
        rating.rating_name = rating_name
        rating.rating_value = RATING_STARS[rating_name]
    else:
        rating = Rating(
            content_type="movie",
            content_id=movie_id,
            rating_name=rating_name,
            rating_value=RATING_STARS[rating_name],
        )
        db.session.add(rating)
    db.session.commit()
    return jsonify(rating.to_dict())


@watch_bp.route("/movie/<int:movie_id>/emotion", methods=["POST"])
def add_movie_emotion(movie_id):
    Movie.query.get_or_404(movie_id)
    data = request.json
    emotion_name = data.get("emotion_name", "")

    existing = Emotion.query.filter_by(
        content_type="movie", content_id=movie_id, emotion_name=emotion_name
    ).first()
    if existing:
        db.session.delete(existing)
        db.session.commit()
        return jsonify({"status": "removed"})

    emotion = Emotion(
        content_type="movie",
        content_id=movie_id,
        emotion_name=emotion_name,
    )
    db.session.add(emotion)
    db.session.commit()
    return jsonify(emotion.to_dict()), 201


@watch_bp.route("/add-from-search", methods=["POST"])
def add_from_search():
    """Add a movie or show from search results to the local library."""
    data = request.json
    content_type = data.get("type")  # 'movie' or 'series'
    name = data.get("name", "")
    tmdb_id = data.get("tmdb_id")
    tvdb_id = data.get("tvdb_id")
    imdb_id = data.get("imdb_id")

    if not name:
        return jsonify({"error": "name required"}), 400

    if content_type == "series":
        # Check if already exists
        existing = None
        if tvdb_id:
            existing = Show.query.filter_by(tvdb_id=tvdb_id).first()
        if not existing and tmdb_id:
            existing = Show.query.filter_by(tmdb_id=tmdb_id).first()
        if existing:
            return jsonify({"status": "exists", "id": existing.id, "type": "series"})

        # Use negative tmdb_id as fallback tvdb_id (must be unique & non-null)
        fallback_tvdb = -(tmdb_id or abs(hash(name)) % 10000000)
        show = Show(
            name=name,
            tvdb_id=tvdb_id or fallback_tvdb,
            tmdb_id=tmdb_id,
            imdb_id=imdb_id,
            is_followed=True,
            poster_path=data.get("poster_path", ""),
            overview=data.get("overview", ""),
            vote_average=data.get("vote_average", 0),
        )
        # Parse first_air_date
        fad = data.get("first_air_date", "")
        if fad:
            try:
                from datetime import date
                show.first_air_date = date.fromisoformat(fad[:10])
            except ValueError:
                pass

        db.session.add(show)
        db.session.commit()
        return jsonify({"status": "added", "id": show.id, "type": "series"}), 201

    elif content_type == "movie":
        existing = None
        if tmdb_id:
            existing = Movie.query.filter_by(tmdb_id=tmdb_id).first()
        if existing:
            return jsonify({"status": "exists", "id": existing.id, "type": "movie"})

        import uuid as uuid_mod
        movie = Movie(
            uuid=str(uuid_mod.uuid4()),
            name=name,
            tmdb_id=tmdb_id,
            imdb_id=imdb_id,
            poster_path=data.get("poster_path", ""),
            overview=data.get("overview", ""),
            vote_average=data.get("vote_average", 0),
        )
        rd = data.get("release_date", "")
        if rd:
            try:
                from datetime import date
                movie.release_date = date.fromisoformat(rd[:10])
            except ValueError:
                pass

        db.session.add(movie)
        db.session.commit()
        return jsonify({"status": "added", "id": movie.id, "type": "movie"}), 201

    return jsonify({"error": "invalid type"}), 400
