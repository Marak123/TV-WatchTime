from flask import Blueprint, jsonify, request
from backend.services.notification_service import NotificationService

notifications_bp = Blueprint("notifications", __name__)


@notifications_bp.route("")
def list_notifications():
    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 20, type=int)

    pagination = NotificationService.get_notifications(page, per_page)
    return jsonify({
        "items": [n.to_dict() for n in pagination.items],
        "total": pagination.total,
        "page": page,
        "pages": pagination.pages,
    })


@notifications_bp.route("/unread-count")
def unread_count():
    count = NotificationService.get_unread_count()
    return jsonify({"count": count})


@notifications_bp.route("/<int:notification_id>/read", methods=["PUT"])
def mark_read(notification_id):
    n = NotificationService.mark_read(notification_id)
    if not n:
        return jsonify({"error": "not found"}), 404
    return jsonify(n.to_dict())


@notifications_bp.route("/read-all", methods=["PUT"])
def mark_all_read():
    NotificationService.mark_all_read()
    return jsonify({"status": "ok"})
