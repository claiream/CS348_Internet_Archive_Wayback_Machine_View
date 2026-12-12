from . import db


class Author(db.Model):
    __tablename__ = "authors"

    author_id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False, unique=True)


class Tag(db.Model):
    __tablename__ = "tags"

    tag_id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False, unique=True)


class Work(db.Model):
    __tablename__ = "works"

    work_id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(300), nullable=False)
    author_id = db.Column(db.Integer, db.ForeignKey("authors.author_id"), nullable=False, index=True)
    status = db.Column(
        db.Enum("Complete", "In Progress", name="status_enum"),
        nullable=False,
        default="In Progress",
    )
    kudos = db.Column(db.Integer, index=True)
    summary = db.Column(db.Text)
    ao3_work_id = db.Column(db.BigInteger)
    wayback_url = db.Column(db.String(500))
    edit_date = db.Column(db.Date, index=True)

    author = db.relationship("Author", backref="works")
    tags = db.relationship("Tag", secondary="work_tags", backref="works")

    def to_dict(self):
        return {
            "work_id": self.work_id,
            "title": self.title,
            "author_id": self.author_id,
            "author_name": self.author.name if self.author else None,
            "status": self.status,
            "kudos": self.kudos,
            "summary": self.summary,
            "ao3_work_id": self.ao3_work_id,
            "wayback_url": self.wayback_url,
            "edit_date": self.edit_date.isoformat() if self.edit_date else None,
            "tags": [t.name for t in self.tags],
        }


class WorkTag(db.Model):
    __tablename__ = "work_tags"

    work_id = db.Column(db.Integer, db.ForeignKey("works.work_id"), primary_key=True)
    tag_id = db.Column(db.Integer, db.ForeignKey("tags.tag_id"), primary_key=True, index=True) # 12/9 added index