from backend.extensions import db
from datetime import datetime, timezone


class ApiCache(db.Model):
    __tablename__ = "api_cache"
    __table_args__ = (
        db.UniqueConstraint("provider", "cache_key"),
        db.Index("idx_api_cache_lookup", "provider", "cache_key"),
        db.Index("idx_api_cache_expires", "expires_at"),
    )

    id = db.Column(db.Integer, primary_key=True)
    provider = db.Column(db.String(30), nullable=False)  # 'tmdb', 'thetvdb', 'omdb', 'fanart', 'filmweb', 'fdb'
    cache_key = db.Column(db.String(500), nullable=False)
    data = db.Column(db.JSON, nullable=False)
    fetched_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    expires_at = db.Column(db.DateTime, nullable=False)

    def is_expired(self):
        return datetime.now(timezone.utc) > self.expires_at.replace(tzinfo=timezone.utc)


class ExternalReview(db.Model):
    __tablename__ = "external_reviews"
    __table_args__ = (db.Index("idx_ext_reviews", "content_type", "content_id", "source"),)

    id = db.Column(db.Integer, primary_key=True)
    content_type = db.Column(db.String(20), nullable=False)  # 'movie' or 'show'
    content_id = db.Column(db.Integer, nullable=False)
    source = db.Column(db.String(30), nullable=False)  # 'filmweb', 'imdb'
    author = db.Column(db.String(200))
    body = db.Column(db.Text)
    rating = db.Column(db.Float)
    review_date = db.Column(db.Date)
    fetched_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    def to_dict(self):
        return {
            "id": self.id,
            "source": self.source,
            "author": self.author or "",
            "body": self.body or "",
            "rating": self.rating,
            "review_date": self.review_date.isoformat() if self.review_date else "",
        }


class Artwork(db.Model):
    __tablename__ = "artwork"
    __table_args__ = (db.Index("idx_artwork", "content_type", "content_id", "art_type"),)

    id = db.Column(db.Integer, primary_key=True)
    content_type = db.Column(db.String(20), nullable=False)
    content_id = db.Column(db.Integer, nullable=False)
    art_type = db.Column(db.String(50), nullable=False)  # 'poster', 'banner', 'background', 'logo', 'thumb'
    url = db.Column(db.String(1000), nullable=False)
    source = db.Column(db.String(30), default="fanart")
    language = db.Column(db.String(10))
    likes = db.Column(db.Integer, default=0)
