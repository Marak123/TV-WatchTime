from backend.extensions import db


class Person(db.Model):
    __tablename__ = "people"

    id = db.Column(db.Integer, primary_key=True)
    tmdb_person_id = db.Column(db.Integer, unique=True, index=True)
    name = db.Column(db.String(300), nullable=False)
    profile_path = db.Column(db.String(500))
    known_for = db.Column(db.String(100))
    biography = db.Column(db.Text)
    birthday = db.Column(db.Date)
    place_of_birth = db.Column(db.String(300))

    cast_roles = db.relationship("CastMember", backref="person", lazy="dynamic", cascade="all, delete-orphan")

    def to_dict(self):
        return {
            "id": self.id,
            "tmdb_person_id": self.tmdb_person_id,
            "name": self.name,
            "profile": f"https://image.tmdb.org/t/p/w185{self.profile_path}" if self.profile_path else "",
            "known_for": self.known_for or "",
            "biography": self.biography or "",
            "birthday": self.birthday.isoformat() if self.birthday else "",
            "place_of_birth": self.place_of_birth or "",
        }


class CastMember(db.Model):
    __tablename__ = "cast_members"

    id = db.Column(db.Integer, primary_key=True)
    person_id = db.Column(db.Integer, db.ForeignKey("people.id", ondelete="CASCADE"), nullable=False)
    content_type = db.Column(db.String(20), nullable=False)  # 'show' or 'movie'
    content_id = db.Column(db.Integer, nullable=False)
    character_name = db.Column(db.String(500))
    display_order = db.Column(db.Integer, default=0)
    department = db.Column(db.String(50), default="Acting")

    __table_args__ = (db.Index("idx_cast_content", "content_type", "content_id"),)

    def to_dict(self):
        return {
            "id": self.id,
            "person": self.person.to_dict() if self.person else {},
            "character_name": self.character_name or "",
            "department": self.department or "Acting",
        }
