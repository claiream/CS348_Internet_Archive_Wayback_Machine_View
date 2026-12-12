from datetime import date

from flask import Blueprint, render_template, request, jsonify
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError

from . import db
from .models import Work, Author, Tag

main_bp = Blueprint("main", __name__)
api_bp = Blueprint("api", __name__)

STATUSES = ("Complete", "In Progress")


# HTML routes
@main_bp.route("/")
def index():
    return render_template("index.html")


@main_bp.route("/works")
def works():                 # Requirement 2 page (filter + report)
    return render_template("works.html")


@main_bp.route("/manage")
def manage():                # Requirement 1 page (add/edit/delete)
    return render_template("manage.html")


# API: lookup data for dynamic drop-downs/checkboxes
@api_bp.route("/authors", methods=["GET"])
def get_authors():
    authors = Author.query.order_by(Author.name).all()
    return jsonify([{"author_id": a.author_id, "name": a.name} for a in authors])


@api_bp.route("/tags", methods=["GET"])
def get_tags():
    tags = Tag.query.order_by(Tag.name).all()
    return jsonify([{"tag_id": t.tag_id, "name": t.name} for t in tags])




# adding in new authors and tags
@api_bp.route("/authors", methods=["POST"])
def create_author():
    name = ((request.get_json() or {}).get("name") or "").strip()
    if not name:
        return jsonify({"error": "Name is required"}), 400
    try:
        author = Author(name=name)
        db.session.add(author)
        db.session.commit()
        return jsonify({"author_id": author.author_id, "name": author.name}), 201
    except IntegrityError:
        db.session.rollback()
        return jsonify({"error": "Author already exists"}), 409


@api_bp.route("/tags", methods=["POST"])
def create_tag():
    name = ((request.get_json() or {}).get("name") or "").strip()
    if not name:
        return jsonify({"error": "Name is required"}), 400
    try:
        tag = Tag(name=name)
        db.session.add(tag)
        db.session.commit()
        return jsonify({"tag_id": tag.tag_id, "name": tag.name}), 201
    except IntegrityError:
        db.session.rollback()
        return jsonify({"error": "Tag already exists"}), 409

    
# API: filtering (shared by list and stats)
def _filters():
    """Build SQLAlchemy filter conditions from query params (all bound parameters)."""
    a = request.args
    conds = []
    if a.get("author_id", type=int):
        conds.append(Work.author_id == a.get("author_id", type=int))
    if a.get("status") in STATUSES:
        conds.append(Work.status == a["status"])
    if a.get("tag_id", type=int):
        conds.append(Work.tags.any(Tag.tag_id == a.get("tag_id", type=int)))
    if a.get("kudos_min", type=int) is not None:
        conds.append(Work.kudos >= a.get("kudos_min", type=int))
    if a.get("kudos_max", type=int) is not None:
        conds.append(Work.kudos <= a.get("kudos_max", type=int))
    if a.get("date_from"):
        conds.append(Work.edit_date >= date.fromisoformat(a["date_from"]))
    if a.get("date_to"):
        conds.append(Work.edit_date <= date.fromisoformat(a["date_to"]))
    return conds


@api_bp.route("/works", methods=["GET"])
def get_works():
    """
    Filters: author_id, status (Complete|In Progress), tag_id,
             kudos_min, kudos_max, date_from, date_to (YYYY-MM-DD)
    """
    try:
        conds = _filters()
    except ValueError:
        return jsonify({"error": "Dates must be YYYY-MM-DD"}), 400
    works = Work.query.filter(*conds).order_by(Work.edit_date.desc()).all()
    return jsonify([w.to_dict() for w in works])


@api_bp.route("/works/stats", methods=["GET"])
def works_stats():
    try:
        conds = _filters()
    except ValueError:
        return jsonify({"error": "Dates must be YYYY-MM-DD"}), 400
    total, avg_kudos = db.session.query(
        func.count(Work.work_id), func.avg(Work.kudos)
    ).filter(*conds).one()
    by_status = (
        db.session.query(Work.status, func.count(Work.work_id))
        .filter(*conds).group_by(Work.status).all()
    )
    return jsonify({
        "total": total,
        "avg_kudos": round(avg_kudos, 1) if avg_kudos is not None else None,
        "by_status": {s: c for s, c in by_status},
    })


# API: CRUD on works (+ work_tags)
def _parse_work(data, work):
    """Validate input and copy it onto a Work. Returns an error string or None."""
    title = (data.get("title") or "").strip()
    author_id = data.get("author_id")
    status = data.get("status", "In Progress")
    kudos = data.get("kudos")

    if not title or not author_id:
        return "title and author_id are required"
    if status not in STATUSES:
        return "Invalid status"
    if kudos in ("", None):
        kudos = None
    else:
        try:
            kudos = int(kudos)
        except (TypeError, ValueError):
            return "kudos must be a whole number"
        if kudos < 0:
            return "kudos cannot be negative"
    if db.session.get(Author, author_id) is None:
        return "Unknown author"

    cap = data.get("edit_date")
    try:
        cap = date.fromisoformat(cap) if cap else None
        ao3_id = int(data["ao3_work_id"]) if data.get("ao3_work_id") else None
    except ValueError:
        return "edit_date must be YYYY-MM-DD and ao3_work_id a number"

    url = (data.get("wayback_url") or "").strip() ## 12/9
    if url and not url.startswith(("http://", "https://")):
        return "wayback_url must start with http:// or https://"
    work.title = title
    work.author_id = author_id
    work.status = status
    work.kudos = kudos
    work.summary = data.get("summary")
    work.ao3_work_id = ao3_id
    work.wayback_url = url or None ## 12/9
    work.edit_date = cap

    tag_ids = data.get("tag_ids", [])
    work.tags = Tag.query.filter(Tag.tag_id.in_(tag_ids)).all() if tag_ids else []
    return None


@api_bp.route("/works", methods=["POST"])
def create_work():
    data = request.get_json() or {}
    work = Work()
    # transaction: work row + work_tags rows are committed together or not at all
    try:
        err = _parse_work(data, work)
        if err:
            return jsonify({"error": err}), 400
        db.session.add(work)
        db.session.commit()
        return jsonify(work.to_dict()), 201
    except Exception:
        db.session.rollback()
        return jsonify({"error": "Could not save the work."}), 500


@api_bp.route("/works/<int:work_id>", methods=["GET"])
def get_work(work_id):
    return jsonify(db.get_or_404(Work, work_id).to_dict())


@api_bp.route("/works/<int:work_id>", methods=["PUT"])
def update_work(work_id):
    work = db.get_or_404(Work, work_id)
    data = request.get_json() or {}
    try:
        err = _parse_work(data, work)
        if err:
            db.session.rollback()   # discard partial changes to the loaded object
            return jsonify({"error": err}), 400
        db.session.commit()
        return jsonify(work.to_dict())
    except Exception:
        db.session.rollback()
        return jsonify({"error": "Could not save the work."}), 500


@api_bp.route("/works/<int:work_id>", methods=["DELETE"])
def delete_work(work_id):
    work = db.get_or_404(Work, work_id)
    try:
        work.tags = []              # removes the work_tags rows first
        db.session.delete(work)
        db.session.commit()
        return jsonify({"message": f"Work {work_id} deleted"}), 200
    except Exception:
        db.session.rollback()
        return jsonify({"error": "Could not save the work."}), 500