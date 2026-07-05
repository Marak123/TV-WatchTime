from backend.extensions import db
from datetime import datetime, timezone

RATING_MAP = {1: "bad", 27: "ok", 28: "good", 29: "great", 3: "wow"}
RATING_STARS = {"bad": 1, "ok": 2, "good": 3, "great": 4, "wow": 5}
EMOTION_MAP = {
    28: "shocked", 29: "frustrated", 30: "sad", 31: "reflective",
    32: "touched", 33: "amused", 35: "bored", 36: "understood",
    37: "thrilled", 38: "confused", 39: "tense",
}
EMOTION_EMOJI = {
    "shocked": "\U0001f635", "frustrated": "\U0001f624", "sad": "\U0001f62d",
    "reflective": "\U0001f914", "touched": "\U0001f97a", "amused": "\U0001f929",
    "bored": "\U0001f611", "understood": "\U0001f60c", "thrilled": "\U0001f606",
    "confused": "\U0001f630", "tense": "\U0001f62c",
}
# English fallback labels. The frontend localizes emotions by key via i18n;
# `emotion_name` (the dict key) is the language-neutral identifier.
EMOTION_LABELS = {
    "shocked": "Shocked", "frustrated": "Frustrated", "sad": "Sad",
    "reflective": "Reflective", "touched": "Touched", "amused": "Amused",
    "bored": "Bored", "understood": "Understood", "thrilled": "Thrilled",
    "confused": "Confused", "tense": "Tense",
}


class Rating(db.Model):
    __tablename__ = "ratings"
    __table_args__ = (db.UniqueConstraint("content_type", "content_id"),)

    id = db.Column(db.Integer, primary_key=True)
    content_type = db.Column(db.String(20), nullable=False)  # 'episode' or 'movie'
    content_id = db.Column(db.Integer, nullable=False)
    rating_name = db.Column(db.String(20))  # 'bad','ok','good','great','wow'
    rating_value = db.Column(db.SmallInteger)  # 1-5
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    def to_dict(self):
        return {
            "id": self.id,
            "content_type": self.content_type,
            "content_id": self.content_id,
            "rating_name": self.rating_name,
            "rating_value": self.rating_value,
        }


class Emotion(db.Model):
    __tablename__ = "emotions"
    __table_args__ = (
        db.UniqueConstraint("content_type", "content_id", "emotion_name"),
        db.Index("idx_emotions_content", "content_type", "content_id"),
    )

    id = db.Column(db.Integer, primary_key=True)
    content_type = db.Column(db.String(20), nullable=False)
    content_id = db.Column(db.Integer, nullable=False)
    emotion_name = db.Column(db.String(30), nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    def to_dict(self):
        return {
            "id": self.id,
            "content_type": self.content_type,
            "content_id": self.content_id,
            "emotion_name": self.emotion_name,
            "emoji": EMOTION_EMOJI.get(self.emotion_name, ""),
            "label": EMOTION_LABELS.get(self.emotion_name, self.emotion_name),
        }
