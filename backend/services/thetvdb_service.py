import requests
from flask import current_app
from backend.services.cache_service import CacheService

_jwt_token = None


class TheTVDBService:
    BASE_URL = "https://api4.thetvdb.com/v4"

    @staticmethod
    def _get_token():
        global _jwt_token
        if _jwt_token:
            return _jwt_token
        api_key = current_app.config.get("THETVDB_API_KEY", "")
        if not api_key:
            return None
        try:
            r = requests.post(f"{TheTVDBService.BASE_URL}/login", json={"apikey": api_key}, timeout=10)
            if r.status_code == 200:
                _jwt_token = r.json().get("data", {}).get("token")
                return _jwt_token
        except Exception:
            pass
        return None

    @staticmethod
    def _request(endpoint, params=None):
        token = TheTVDBService._get_token()
        if not token:
            return None
        try:
            headers = {"Authorization": f"Bearer {token}"}
            r = requests.get(
                f"{TheTVDBService.BASE_URL}{endpoint}",
                headers=headers,
                params=params or {},
                timeout=10,
            )
            if r.status_code == 401:
                global _jwt_token
                _jwt_token = None
                token = TheTVDBService._get_token()
                if not token:
                    return None
                headers = {"Authorization": f"Bearer {token}"}
                r = requests.get(
                    f"{TheTVDBService.BASE_URL}{endpoint}",
                    headers=headers,
                    params=params or {},
                    timeout=10,
                )
            return r.json().get("data") if r.status_code == 200 else None
        except Exception:
            return None

    @staticmethod
    def search(query, content_type=None):
        cache_key = f"search_{query}_{content_type or 'all'}"

        def fetch():
            params = {"query": query}
            if content_type:
                params["type"] = content_type  # 'series' or 'movie'
            data = TheTVDBService._request("/search", params)
            if not data:
                return []
            results = []
            for item in data[:15]:
                results.append({
                    "source": "TheTVDB",
                    "type": "series" if item.get("type") == "series" else "movie",
                    "tvdb_id": item.get("tvdb_id") or item.get("id"),
                    "name": item.get("name", ""),
                    "overview": (item.get("overview") or "")[:200],
                    "poster_path": item.get("image_url") or item.get("thumbnail", ""),
                    "first_air_date": item.get("first_air_time", ""),
                    "year": item.get("year", ""),
                    "status": item.get("status", ""),
                })
            return results
        return CacheService.get_or_fetch("search", cache_key, fetch, ttl_hours=24)

    @staticmethod
    def get_series(tvdb_id):
        cache_key = f"series_{tvdb_id}"

        def fetch():
            data = TheTVDBService._request(f"/series/{tvdb_id}/extended")
            if not data:
                return None
            return {
                "tvdb_id": data.get("id"),
                "name": data.get("name", ""),
                "overview": data.get("overview", ""),
                "image": data.get("image", ""),
                "first_aired": data.get("firstAired", ""),
                "status": data.get("status", {}).get("name", ""),
                "genres": [g.get("name", "") for g in data.get("genres", [])],
                "seasons": [
                    {
                        "id": s.get("id"),
                        "number": s.get("number"),
                        "type": s.get("type", {}).get("name", ""),
                    }
                    for s in data.get("seasons", [])
                    if s.get("type", {}).get("name") == "Aired Order"
                ],
            }
        return CacheService.get_or_fetch("thetvdb", cache_key, fetch)

    @staticmethod
    def get_series_episodes(tvdb_id, season_number):
        cache_key = f"episodes_{tvdb_id}_s{season_number}"

        def fetch():
            data = TheTVDBService._request(
                f"/series/{tvdb_id}/episodes/default",
                {"season": season_number},
            )
            if not data:
                return None
            episodes = data.get("episodes", [])
            return [
                {
                    "tvdb_episode_id": ep.get("id"),
                    "episode_number": ep.get("number"),
                    "name": ep.get("name", ""),
                    "overview": ep.get("overview", ""),
                    "air_date": ep.get("aired", ""),
                    "image": ep.get("image", ""),
                    "runtime": ep.get("runtime"),
                }
                for ep in episodes
            ]
        return CacheService.get_or_fetch("thetvdb", cache_key, fetch)
