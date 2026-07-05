from backend.extensions import db
from datetime import datetime, timezone


class EpisodeWatch(db.Model):
    __tablename__ = "episode_watches"

    id = db.Column(db.Integer, primary_key=True)
    episode_id = db.Column(db.Integer, db.ForeignKey("episodes.id", ondelete="CASCADE"), nullable=False, index=True)
    watched_at = db.Column(db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
    rewatch_number = db.Column(db.Integer, default=0)  # 0 = first watch
    source = db.Column(db.String(50), default="manual")  # 'csv_import' or 'manual'
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    def to_dict(self):
        return {
            "id": self.id,
            "episode_id": self.episode_id,
            "watched_at": self.watched_at.isoformat() if self.watched_at else "",
            "rewatch_number": self.rewatch_number,
            "source": self.source,
        }


class MovieWatch(db.Model):
    __tablename__ = "movie_watches"

    id = db.Column(db.Integer, primary_key=True)
    movie_id = db.Column(db.Integer, db.ForeignKey("movies.id", ondelete="CASCADE"), nullable=False, index=True)
    watched_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    rewatch_number = db.Column(db.Integer, default=0)
    source = db.Column(db.String(50), default="manual")
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    def to_dict(self):
        return {
            "id": self.id,
            "movie_id": self.movie_id,
            "watched_at": self.watched_at.isoformat() if self.watched_at else "",
            "rewatch_number": self.rewatch_number,
            "source": self.source,
        }
