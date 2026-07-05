import requests
from flask import current_app
from backend.services.cache_service import CacheService


class FanartService:
    BASE_URL = "http://webservice.fanart.tv/v3"

    @staticmethod
    def _get_api_key():
        return current_app.config.get("FANART_API_KEY", "")

    @staticmethod
    def _request(endpoint):
        api_key = FanartService._get_api_key()
        if not api_key:
            return None
        try:
            r = requests.get(
                f"{FanartService.BASE_URL}{endpoint}",
                params={"api_key": api_key},
                timeout=10,
            )
            return r.json() if r.status_code == 200 else None
        except Exception:
            return None

    @staticmethod
    def get_show_images(tvdb_id):
        cache_key = f"show_art_{tvdb_id}"

        def fetch():
            data = FanartService._request(f"/tv/{tvdb_id}")
            if not data:
                return None
            return {
                "posters": [
                    {"url": img.get("url", ""), "lang": img.get("lang", ""), "likes": int(img.get("likes", 0))}
                    for img in data.get("tvposters", [])[:5]
                ],
                "backgrounds": [
                    {"url": img.get("url", ""), "likes": int(img.get("likes", 0))}
                    for img in data.get("showbackground", [])[:5]
                ],
                "banners": [
                    {"url": img.get("url", ""), "lang": img.get("lang", ""), "likes": int(img.get("likes", 0))}
                    for img in data.get("tvbanners", [])[:3]
                ],
                "logos": [
                    {"url": img.get("url", ""), "lang": img.get("lang", ""), "likes": int(img.get("likes", 0))}
                    for img in data.get("hdtvlogos", data.get("clearlogo", []))[:3]
                ],
            }
        return CacheService.get_or_fetch("fanart", cache_key, fetch)

    @staticmethod
    def get_movie_images(tmdb_id):
        cache_key = f"movie_art_{tmdb_id}"

        def fetch():
            data = FanartService._request(f"/movies/{tmdb_id}")
            if not data:
                return None
            return {
                "posters": [
                    {"url": img.get("url", ""), "lang": img.get("lang", ""), "likes": int(img.get("likes", 0))}
                    for img in data.get("movieposter", [])[:5]
                ],
                "backgrounds": [
                    {"url": img.get("url", ""), "likes": int(img.get("likes", 0))}
                    for img in data.get("moviebackground", [])[:5]
                ],
                "logos": [
                    {"url": img.get("url", ""), "lang": img.get("lang", ""), "likes": int(img.get("likes", 0))}
                    for img in data.get("hdmovielogo", data.get("movielogo", []))[:3]
                ],
            }
        return CacheService.get_or_fetch("fanart", cache_key, fetch)
