from backend.extensions import db
from datetime import datetime, timezone


class Show(db.Model):
    __tablename__ = "shows"

    id = db.Column(db.Integer, primary_key=True)
    tvdb_id = db.Column(db.Integer, unique=True, nullable=False, index=True)
    tmdb_id = db.Column(db.Integer, unique=True, index=True)
    imdb_id = db.Column(db.String(20))
    name = db.Column(db.String(500), nullable=False)
    name_pl = db.Column(db.String(500))
    overview = db.Column(db.Text)
    overview_pl = db.Column(db.Text)
    poster_path = db.Column(db.String(500))
    backdrop_path = db.Column(db.String(500))
    first_air_date = db.Column(db.Date)
    status = db.Column(db.String(50))
    vote_average = db.Column(db.Float, default=0)
    imdb_rating = db.Column(db.Float)
    filmweb_rating = db.Column(db.Float)
    genres = db.Column(db.JSON, default=list)
    is_followed = db.Column(db.Boolean, default=False)
    is_favorite = db.Column(db.Boolean, default=False)
    watch_status = db.Column(db.String(20), default="watching")  # watching, not_started, stopped, completed, waiting_premiere
    episodes_seen = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    seasons = db.relationship("Season", backref="show", lazy="dynamic", cascade="all, delete-orphan")

    def to_dict(self):
        return {
            "id": self.id,
            "tvdb_id": self.tvdb_id,
            "tmdb_id": self.tmdb_id,
            "imdb_id": self.imdb_id,
            "name": self.name,
            "name_pl": self.name_pl,
            "overview": self.overview,
            "overview_pl": self.overview_pl,
            "poster": f"https://image.tmdb.org/t/p/w342{self.poster_path}" if self.poster_path else "",
            "backdrop": f"https://image.tmdb.org/t/p/w1280{self.backdrop_path}" if self.backdrop_path else "",
            "first_air_date": self.first_air_date.isoformat() if self.first_air_date else "",
            "status": self.status or "",
            "vote_average": self.vote_average or 0,
            "imdb_rating": self.imdb_rating,
            "filmweb_rating": self.filmweb_rating,
            "genres": self.genres or [],
            "is_followed": self.is_followed,
            "is_favorite": self.is_favorite or False,
            "watch_status": self.watch_status or "watching",
            "episodes_seen": self.episodes_seen or 0,
            "type": "series",
            "created_at": self.created_at.isoformat() if self.created_at else "",
        }


class Season(db.Model):
    __tablename__ = "seasons"
    __table_args__ = (db.UniqueConstraint("show_id", "season_number"),)

    id = db.Column(db.Integer, primary_key=True)
    show_id = db.Column(db.Integer, db.ForeignKey("shows.id", ondelete="CASCADE"), nullable=False)
    season_number = db.Column(db.Integer, nullable=False)
    name = db.Column(db.String(500))
    overview = db.Column(db.Text)
    poster_path = db.Column(db.String(500))
    air_date = db.Column(db.Date)
    episode_count = db.Column(db.Integer, default=0)

    episodes = db.relationship("Episode", backref="season", lazy="dynamic", cascade="all, delete-orphan")

    def to_dict(self):
        return {
            "id": self.id,
            "season_number": self.season_number,
            "name": self.name or f"Season {self.season_number}",
            "overview": self.overview or "",
            "poster": f"https://image.tmdb.org/t/p/w342{self.poster_path}" if self.poster_path else "",
            "air_date": self.air_date.isoformat() if self.air_date else "",
            "episode_count": self.episode_count or 0,
        }


class Episode(db.Model):
    __tablename__ = "episodes"
    __table_args__ = (db.UniqueConstraint("season_id", "episode_number"),)

    id = db.Column(db.Integer, primary_key=True)
    season_id = db.Column(db.Integer, db.ForeignKey("seasons.id", ondelete="CASCADE"), nullable=False)
    show_id = db.Column(db.Integer, db.ForeignKey("shows.id", ondelete="CASCADE"), nullable=False, index=True)
    tvdb_episode_id = db.Column(db.Integer, index=True)
    episode_number = db.Column(db.Integer, nullable=False)
    name = db.Column(db.String(500))
    overview = db.Column(db.Text)
    air_date = db.Column(db.Date)
    still_path = db.Column(db.String(500))
    runtime = db.Column(db.Integer)
    vote_average = db.Column(db.Float, default=0)

    watches = db.relationship("EpisodeWatch", backref="episode", lazy="dynamic", cascade="all, delete-orphan")

    def to_dict(self):
        return {
            "id": self.id,
            "episode_number": self.episode_number,
            "name": self.name or f"Episode {self.episode_number}",
            "overview": self.overview or "",
            "air_date": self.air_date.isoformat() if self.air_date else "",
            "still": f"https://image.tmdb.org/t/p/w300{self.still_path}" if self.still_path else "",
            "runtime": self.runtime or 0,
            "vote_average": self.vote_average or 0,
        }
