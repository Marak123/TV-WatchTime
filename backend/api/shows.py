from datetime import date
from flask import Blueprint, jsonify, request
from backend.extensions import db
from backend.models.show import Show, Season, Episode
from backend.models.watch import EpisodeWatch
from backend.models.rating import Rating, Emotion, EMOTION_EMOJI, EMOTION_LABELS
from backend.services.tmdb_service import TMDBService
from backend.services.omdb_service import OMDBService
from backend.services.filmweb_service import FilmwebService
from backend.services.fdb_service import FDBService

shows_bp = Blueprint("shows", __name__)


@shows_bp.route("")
def list_shows():
    q = request.args.get("q", "").strip().lower()
    sort = request.args.get("sort", "episodes")
    followed_only = request.args.get("followed_only", "").lower() == "true"
    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 100, type=int)

    query = Show.query
    if q:
        query = query.filter(db.func.lower(Show.name).contains(q))
    if followed_only:
        query = query.filter_by(is_followed=True)

    sort_map = {
        "episodes": Show.episodes_seen.desc(),
        "name": Show.name.asc(),
        "date": Show.created_at.desc(),
        "rating": Show.vote_average.desc(),
    }
    query = query.order_by(sort_map.get(sort, Show.episodes_seen.desc()))

    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    shows = [s.to_dict() for s in pagination.items]
    return jsonify({
        "items": shows,
        "total": pagination.total,
        "page": page,
        "pages": pagination.pages,
    })


@shows_bp.route("/next-episodes")
def next_episodes():
    """Return the next unwatched episode for each show that has one."""
    today = date.today()
    # Subquery: all watched episode IDs
    watched_ids = db.session.query(EpisodeWatch.episode_id).distinct().subquery()

    # Find unwatched episodes that have already aired
    unwatched = (
        db.session.query(Episode, Season, Show)
        .join(Season, Episode.season_id == Season.id)
        .join(Show, Episode.show_id == Show.id)
        .outerjoin(watched_ids, Episode.id == watched_ids.c.episode_id)
        .filter(watched_ids.c.episode_id.is_(None))
        .filter(Episode.air_date <= today)
        .filter(Season.season_number > 0)
        .order_by(Show.id, Season.season_number, Episode.episode_number)
        .all()
    )

    # Group by show_id, pick first unwatched per show
    seen_shows = set()
    results = []
    for ep, season, show in unwatched:
        if show.id in seen_shows:
            continue
        seen_shows.add(show.id)
        results.append({
            "show_id": show.id,
            "show_name": show.name_pl or show.name,
            "show_poster": f"https://image.tmdb.org/t/p/w154{show.poster_path}" if show.poster_path else "",
            "season_number": season.season_number,
            "episode_number": ep.episode_number,
            "episode_name": ep.name or f"Episode {ep.episode_number}",
            "episode_id": ep.id,
            "air_date": ep.air_date.isoformat() if ep.air_date else "",
        })
        if len(results) >= 30:
            break

    # Sort by air_date desc
    results.sort(key=lambda x: x.get("air_date", ""), reverse=True)
    return jsonify(results)


@shows_bp.route("/<int:show_id>/favorite", methods=["PUT"])
def toggle_favorite_show(show_id):
    show = Show.query.get_or_404(show_id)
    show.is_favorite = not show.is_favorite
    db.session.commit()
    return jsonify({"is_favorite": show.is_favorite})


@shows_bp.route("/<int:show_id>/status", methods=["PUT"])
def set_show_status(show_id):
    show = Show.query.get_or_404(show_id)
    new_status = request.json.get("status", "watching")
    if new_status in ("watching", "not_started", "stopped", "completed", "waiting_premiere"):
        show.watch_status = new_status
        db.session.commit()
    return jsonify({"watch_status": show.watch_status})


@shows_bp.route("/upcoming-episodes")
def upcoming_episodes():
    """Get future episodes for followed shows."""
    today = date.today()
    upcoming = (
        db.session.query(Episode, Season, Show)
        .join(Season, Episode.season_id == Season.id)
        .join(Show, Episode.show_id == Show.id)
        .filter(Show.is_followed == True)
        .filter(Episode.air_date > today)
        .filter(Season.season_number > 0)
        .order_by(Episode.air_date.asc())
        .limit(50)
        .all()
    )
    results = []
    for ep, season, show in upcoming:
        days_until = (ep.air_date - today).days if ep.air_date else None
        results.append({
            "show_id": show.id,
            "show_name": show.name_pl or show.name,
            "show_poster": f"https://image.tmdb.org/t/p/w342{show.poster_path}" if show.poster_path else "",
            "season_number": season.season_number,
            "episode_number": ep.episode_number,
            "episode_name": ep.name or f"Episode {ep.episode_number}",
            "air_date": ep.air_date.isoformat() if ep.air_date else "",
            "days_until": days_until,
        })
    return jsonify(results)


@shows_bp.route("/<int:show_id>")
def show_detail(show_id):
    show = Show.query.get_or_404(show_id)
    data = show.to_dict()

    # Get seasons with episode counts and watched counts
    seasons = Season.query.filter_by(show_id=show.id).order_by(Season.season_number).all()
    seasons_data = []
    for s in seasons:
        total_eps = Episode.query.filter_by(season_id=s.id).count()
        watched_eps = db.session.query(EpisodeWatch).join(Episode).filter(
            Episode.season_id == s.id
        ).distinct(EpisodeWatch.episode_id).count()
        sd = s.to_dict()
        sd["total_episodes"] = total_eps
        sd["watched_episodes"] = watched_eps
        seasons_data.append(sd)

    data["seasons"] = seasons_data

    # Resolve TMDB id for imported shows that only have a TVDB id (lazy link)
    if not show.tmdb_id and show.tvdb_id:
        match = TMDBService.find_show_by_tvdb(show.tvdb_id)
        if match and match.get("tmdb_id"):
            show.tmdb_id = match["tmdb_id"]
            data["tmdb_id"] = show.tmdb_id
            try:
                db.session.commit()
            except Exception:
                db.session.rollback()

    # Get TMDB details with cast if available + auto-enrich missing metadata
    if show.tmdb_id:
        details = TMDBService.get_show_details(show.tmdb_id)
        if details:
            data["cast"] = details.get("cast", [])
            data["next_episode_to_air"] = details.get("next_episode_to_air")
            data["last_episode_to_air"] = details.get("last_episode_to_air")
            if not data["overview"]:
                data["overview"] = details.get("overview", "")

            # Auto-enrich: update DB with missing core metadata
            changed = False
            if not show.poster_path and details.get("poster_path"):
                show.poster_path = details["poster_path"]
                data["poster_path"] = show.poster_path
                changed = True
            if not show.overview and details.get("overview"):
                show.overview = details["overview"]
                data["overview"] = show.overview
                changed = True
            if not show.imdb_id and details.get("imdb_id"):
                show.imdb_id = details["imdb_id"]
                data["imdb_id"] = show.imdb_id
                changed = True
            if details.get("vote_average") and (not show.vote_average or show.vote_average == 0):
                show.vote_average = details["vote_average"]
                data["vote_average"] = show.vote_average
                changed = True
            if details.get("genres"):
                data["genres"] = details["genres"]
            if details.get("status"):
                data["tmdb_status"] = details["status"]
            if changed:
                try:
                    db.session.commit()
                except Exception:
                    db.session.rollback()

    # Get OMDb/IMDB data if available
    if show.imdb_id:
        omdb_data = OMDBService.get_by_imdb_id(show.imdb_id)
        if omdb_data:
            data["external_ratings"] = omdb_data.get("ratings", {})
            data["awards"] = omdb_data.get("awards", "")

    # Lazy enrichment: Polish metadata from Filmweb/FDB
    if not show.overview_pl or not show.filmweb_rating:
        try:
            year = show.first_air_date.year if show.first_air_date else None
            if not show.overview_pl:
                fdb_data = FDBService.get_polish_data(show.name, year)
                if fdb_data:
                    if fdb_data.get("name_pl") and not show.name_pl:
                        show.name_pl = fdb_data["name_pl"]
                        data["name_pl"] = show.name_pl
                    if fdb_data.get("overview_pl"):
                        show.overview_pl = fdb_data["overview_pl"]
                        data["overview_pl"] = show.overview_pl
            if not show.filmweb_rating:
                fw_data = FilmwebService.get_rating_by_title(show.name, year)
                if fw_data:
                    if fw_data.get("filmweb_rating"):
                        show.filmweb_rating = fw_data["filmweb_rating"]
                        data["filmweb_rating"] = show.filmweb_rating
                    if fw_data.get("description_pl") and not show.overview_pl:
                        show.overview_pl = fw_data["description_pl"]
                        data["overview_pl"] = show.overview_pl
            db.session.commit()
        except Exception:
            db.session.rollback()

    # Reflect any freshly enriched image paths in the derived URLs
    refreshed = show.to_dict()
    data["poster"] = refreshed["poster"]
    data["backdrop"] = refreshed["backdrop"]

    return jsonify(data)


@shows_bp.route("/<int:show_id>/seasons/<int:season_num>")
def season_detail(show_id, season_num):
    show = Show.query.get_or_404(show_id)
    season = Season.query.filter_by(show_id=show.id, season_number=season_num).first()

    episodes_data = []

    # Try TMDB season data
    if show.tmdb_id:
        tmdb_season = TMDBService.get_season(show.tmdb_id, season_num)
        if tmdb_season:
            for ep_tmdb in tmdb_season.get("episodes", []):
                ep_num = ep_tmdb.get("episode_number", 0)

                # Find local episode
                local_ep = None
                if season:
                    local_ep = Episode.query.filter_by(
                        season_id=season.id, episode_number=ep_num
                    ).first()

                watched = False
                watched_at = ""
                rewatch_count = 0
                my_rating = ""
                my_emotions = []

                if local_ep:
                    watches = EpisodeWatch.query.filter_by(episode_id=local_ep.id).order_by(
                        EpisodeWatch.watched_at.asc()
                    ).all()
                    if watches:
                        watched = True
                        watched_at = watches[0].watched_at.isoformat() if watches[0].watched_at else ""
                        rewatch_count = len(watches) - 1

                    rating = Rating.query.filter_by(
                        content_type="episode", content_id=local_ep.id
                    ).first()
                    if rating:
                        my_rating = rating.rating_name

                    emotions = Emotion.query.filter_by(
                        content_type="episode", content_id=local_ep.id
                    ).all()
                    my_emotions = [
                        {"name": e.emotion_name, "emoji": EMOTION_EMOJI.get(e.emotion_name, ""), "label": EMOTION_LABELS.get(e.emotion_name, e.emotion_name)}
                        for e in emotions
                    ]

                still = ep_tmdb.get("still_path", "")
                episodes_data.append({
                    "id": local_ep.id if local_ep else None,
                    "episode_number": ep_num,
                    "name": ep_tmdb.get("name", f"Episode {ep_num}"),
                    "overview": ep_tmdb.get("overview", ""),
                    "air_date": ep_tmdb.get("air_date", ""),
                    "still": f"https://image.tmdb.org/t/p/w300{still}" if still else "",
                    "runtime": ep_tmdb.get("runtime", 0),
                    "vote_average": ep_tmdb.get("vote_average", 0),
                    "watched": watched,
                    "watched_at": watched_at,
                    "rewatch_count": rewatch_count,
                    "my_rating": my_rating,
                    "my_emotions": my_emotions,
                })

            return jsonify({"season_number": season_num, "episodes": episodes_data, "source": "tmdb"})

    # Fallback: local data only
    if season:
        local_episodes = Episode.query.filter_by(season_id=season.id).order_by(Episode.episode_number).all()
        for ep in local_episodes:
            watches = EpisodeWatch.query.filter_by(episode_id=ep.id).order_by(EpisodeWatch.watched_at.asc()).all()
            rating = Rating.query.filter_by(content_type="episode", content_id=ep.id).first()
            emotions = Emotion.query.filter_by(content_type="episode", content_id=ep.id).all()

            episodes_data.append({
                "id": ep.id,
                "episode_number": ep.episode_number,
                "name": ep.name or f"Episode {ep.episode_number}",
                "overview": ep.overview or "",
                "air_date": ep.air_date.isoformat() if ep.air_date else "",
                "still": f"https://image.tmdb.org/t/p/w300{ep.still_path}" if ep.still_path else "",
                "runtime": ep.runtime or 0,
                "vote_average": ep.vote_average or 0,
                "watched": len(watches) > 0,
                "watched_at": watches[0].watched_at.isoformat() if watches else "",
                "rewatch_count": max(0, len(watches) - 1),
                "my_rating": rating.rating_name if rating else "",
                "my_emotions": [
                    {"name": e.emotion_name, "emoji": EMOTION_EMOJI.get(e.emotion_name, ""), "label": EMOTION_LABELS.get(e.emotion_name, e.emotion_name)}
                    for e in emotions
                ],
            })

    return jsonify({"season_number": season_num, "episodes": episodes_data, "source": "local"})


@shows_bp.route("/<int:show_id>/follow", methods=["PUT"])
def toggle_follow(show_id):
    show = Show.query.get_or_404(show_id)
    show.is_followed = not show.is_followed
    db.session.commit()
    return jsonify({"is_followed": show.is_followed})
