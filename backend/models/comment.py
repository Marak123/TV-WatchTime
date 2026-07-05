from backend.extensions import db
from datetime import datetime, timezone


class Comment(db.Model):
    __tablename__ = "comments"
    __table_args__ = (db.Index("idx_comments_content", "content_type", "content_id"),)

    id = db.Column(db.Integer, primary_key=True)
    content_type = db.Column(db.String(20), nullable=False)  # 'episode', 'movie', 'show'
    content_id = db.Column(db.Integer, nullable=False)
    body = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    def to_dict(self):
        return {
            "id": self.id,
            "content_type": self.content_type,
            "content_id": self.content_id,
            "body": self.body,
            "created_at": self.created_at.isoformat() if self.created_at else "",
            "updated_at": self.updated_at.isoformat() if self.updated_at else "",
        }
