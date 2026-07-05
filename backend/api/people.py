from flask import Blueprint, jsonify
from backend.services.tmdb_service import TMDBService

people_bp = Blueprint("people", __name__)


@people_bp.route("/<int:person_id>")
def person_detail(person_id):
    data = TMDBService.get_person(person_id)
    if not data:
        return jsonify({"error": "not found"}), 404
    return jsonify(data)
