from flask import Blueprint, jsonify, request
from backend.extensions import db
from backend.models.comment import Comment

comments_bp = Blueprint("comments", __name__)


@comments_bp.route("")
def list_comments():
    content_type = request.args.get("content_type", "")
    content_id = request.args.get("content_id", 0, type=int)

    if not content_type or not content_id:
        return jsonify({"error": "content_type and content_id required"}), 400

    comments = Comment.query.filter_by(
        content_type=content_type, content_id=content_id
    ).order_by(Comment.created_at.desc()).all()

    return jsonify([c.to_dict() for c in comments])


@comments_bp.route("", methods=["POST"])
def create_comment():
    data = request.json
    content_type = data.get("content_type")
    content_id = data.get("content_id")
    body = data.get("body", "").strip()

    if not content_type or not content_id or not body:
        return jsonify({"error": "content_type, content_id, body required"}), 400

    comment = Comment(
        content_type=content_type,
        content_id=content_id,
        body=body,
    )
    db.session.add(comment)
    db.session.commit()
    return jsonify(comment.to_dict()), 201


@comments_bp.route("/<int:comment_id>", methods=["PUT"])
def update_comment(comment_id):
    comment = Comment.query.get_or_404(comment_id)
    data = request.json
    body = data.get("body", "").strip()
    if not body:
        return jsonify({"error": "body required"}), 400
    comment.body = body
    db.session.commit()
    return jsonify(comment.to_dict())


@comments_bp.route("/<int:comment_id>", methods=["DELETE"])
def delete_comment(comment_id):
    comment = Comment.query.get_or_404(comment_id)
    db.session.delete(comment)
    db.session.commit()
    return jsonify({"status": "ok"})
