from backend.extensions import db
from datetime import datetime, timezone


class Movie(db.Model):
    __tablename__ = "movies"

    id = db.Column(db.Integer, primary_key=True)
    uuid = db.Column(db.String(200), unique=True, nullable=False, index=True)
    tmdb_id = db.Column(db.Integer, unique=True, index=True)
    imdb_id = db.Column(db.String(20))
    name = db.Column(db.String(500), nullable=False)
    name_pl = db.Column(db.String(500))
    overview = db.Column(db.Text)
    overview_pl = db.Column(db.Text)
    poster_path = db.Column(db.String(500))
    backdrop_path = db.Column(db.String(500))
    release_date = db.Column(db.Date)
    runtime_min = db.Column(db.Integer, default=0)
    vote_average = db.Column(db.Float, default=0)
    imdb_rating = db.Column(db.Float)
    filmweb_rating = db.Column(db.Float)
    genres = db.Column(db.JSON, default=list)
    is_favorite = db.Column(db.Boolean, default=False)
    watch_status = db.Column(db.String(20), default="to_watch")  # to_watch, watched, upcoming
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    watches = db.relationship("MovieWatch", backref="movie", lazy="dynamic", cascade="all, delete-orphan")

    def to_dict(self):
        return {
            "id": self.id,
            "uuid": self.uuid,
            "tmdb_id": self.tmdb_id,
            "imdb_id": self.imdb_id,
            "name": self.name,
            "name_pl": self.name_pl,
            "overview": self.overview,
            "overview_pl": self.overview_pl,
            "poster": f"https://image.tmdb.org/t/p/w342{self.poster_path}" if self.poster_path else "",
            "backdrop": f"https://image.tmdb.org/t/p/w1280{self.backdrop_path}" if self.backdrop_path else "",
            "release_date": self.release_date.isoformat() if self.release_date else "",
            "runtime_min": self.runtime_min or 0,
            "vote_average": self.vote_average or 0,
            "imdb_rating": self.imdb_rating,
            "filmweb_rating": self.filmweb_rating,
            "genres": self.genres or [],
            "is_favorite": self.is_favorite or False,
            "watch_status": self.watch_status or "to_watch",
            "type": "movie",
            "created_at": self.created_at.isoformat() if self.created_at else "",
        }
