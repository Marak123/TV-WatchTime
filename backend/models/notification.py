from backend.extensions import db
from datetime import datetime, timezone


class Notification(db.Model):
    __tablename__ = "notifications"
    __table_args__ = (db.Index("idx_notifications_read", "is_read", "created_at"),)

    id = db.Column(db.Integer, primary_key=True)
    type = db.Column(db.String(50), nullable=False)  # 'new_episode', 'new_season', 'movie_release'
    show_id = db.Column(db.Integer, db.ForeignKey("shows.id", ondelete="SET NULL"))
    episode_id = db.Column(db.Integer, db.ForeignKey("episodes.id", ondelete="SET NULL"))
    movie_id = db.Column(db.Integer, db.ForeignKey("movies.id", ondelete="SET NULL"))
    title = db.Column(db.String(500), nullable=False)
    body = db.Column(db.Text)
    is_read = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    def to_dict(self):
        return {
            "id": self.id,
            "type": self.type,
            "show_id": self.show_id,
            "episode_id": self.episode_id,
            "movie_id": self.movie_id,
            "title": self.title,
            "body": self.body or "",
            "is_read": self.is_read,
            "created_at": self.created_at.isoformat() if self.created_at else "",
        }
