from flask import Blueprint, jsonify, request
from backend.services.search_service import SearchService

search_bp = Blueprint("search", __name__)


@search_bp.route("")
def search():
    q = request.args.get("q", "").strip()
    content_type = request.args.get("type", "all") or "all"  # 'all', 'movie', 'series'

    if not q or len(q) < 2:
        return jsonify({"results": [], "errors": []})

    result = SearchService.search(q, content_type)
    return jsonify(result)
