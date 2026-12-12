from flask import Flask
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


def create_app():
    app = Flask(__name__)
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///works.db"
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    app.config["SQLALCHEMY_ECHO"] = True
    db.init_app(app)

    from . import models
    from .routes import main_bp, api_bp
    app.register_blueprint(main_bp)
    app.register_blueprint(api_bp, url_prefix="/api")

    with app.app_context():
        db.create_all()
        _seed_data()

    return app

def _seed_data():
    """Seed initial authors, tags, and a few works if the tables are empty."""
    from datetime import date
    from .models import Author, Tag, Work

    if not Author.query.first():
        db.session.add_all([
            Author(name="ExampleAuthorOne"),
            Author(name="ExampleAuthorTwo"),
            Author(name="HopeStoryteller"),
        ])

    if not Tag.query.first():
        db.session.add_all([Tag(name=n) for n in [
            "Fluff", "Angst", "Slow Burn", "Hurt/Comfort",
            "Alternate Universe", "Established Relationship",
            "Enemies to Lovers", "Humor",
        ]])

    db.session.commit()   # commit first so authors/tags have IDs

    if not Work.query.first():
        a1 = Author.query.filter_by(name="HopeStoryteller").first()
        fluff = Tag.query.filter_by(name="Fluff").first()
        w = Work(
            title="there's blood on your lies", author=a1, status="In Progress", kudos=8193,
            edit_date=date(2025, 2, 6), ao3_work_id=37327144,
            wayback_url="https://web.archive.org/web/20241213135901/https://archiveofourown.org/works/37327144/",
            )
        w.tags = [fluff]
        db.session.add(w)
        db.session.commit()
