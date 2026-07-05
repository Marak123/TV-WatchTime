import time
import requests
from flask import current_app
from backend.services.cache_service import CacheService

# Fallback genre names, used when TMDB does not return genre names inline
# (e.g. /find and trending/popular list endpoints return only genre ids).
TV_GENRES = {
    10759: "Action & Adventure", 16: "Animation", 35: "Comedy", 80: "Crime",
    99: "Documentary", 18: "Drama", 10751: "Family", 10762: "Kids",
    9648: "Mystery", 10763: "News", 10764: "Reality", 10765: "Sci-Fi & Fantasy",
    10766: "Soap", 10767: "Talk", 10768: "War & Politics", 37: "Western",
}
MOVIE_GENRES = {
    28: "Action", 12: "Adventure", 16: "Animation", 35: "Comedy", 80: "Crime",
    99: "Documentary", 18: "Drama", 10751: "Family", 14: "Fantasy", 36: "History",
    27: "Horror", 10402: "Music", 9648: "Mystery", 10749: "Romance",
    878: "Science Fiction", 10770: "TV Movie", 53: "Thriller", 10752: "War", 37: "Western",
}


class TMDBService:
    BASE_URL = "https://api.themoviedb.org/3"

    @staticmethod
    def _get_api_key():
        return current_app.config.get("TMDB_API_KEY", "")

    @staticmethod
    def _request(endpoint, params=None, retry=True):
        api_key = TMDBService._get_api_key()
        if not api_key:
            return None
        if params is None:
            params = {}
        params["api_key"] = api_key
        params.setdefault("language", current_app.config.get("TMDB_LANGUAGE", "en-US"))
        try:
            r = requests.get(f"{TMDBService.BASE_URL}{endpoint}", params=params, timeout=10)
            if r.status_code == 429 and retry:
                time.sleep(2)
                return TMDBService._request(endpoint, params, retry=False)
            return r.json() if r.status_code == 200 else None
        except Exception:
            return None

    @staticmethod
    def find_show_by_tvdb(tvdb_id):
        def fetch():
            data = TMDBService._request(f"/find/{tvdb_id}", {"external_source": "tvdb_id"})
            if not data:
                return None
            results = data.get("tv_results", [])
            if not results:
                return {}
            s = results[0]
            return {
                "tmdb_id": s.get("id"),
                "name": s.get("name", ""),
                "overview": s.get("overview", ""),
                "poster_path": s.get("poster_path", ""),
                "backdrop_path": s.get("backdrop_path", ""),
                "first_air_date": s.get("first_air_date", ""),
                "vote_average": s.get("vote_average", 0),
                "genre_ids": s.get("genre_ids", []),
            }
        return CacheService.get_or_fetch("tmdb", f"show_{tvdb_id}", fetch)

    @staticmethod
    def search_movie(name, year=None):
        cache_key = f"movie_{name}"

        def fetch():
            params = {"query": name}
            if year:
                params["year"] = year
            data = TMDBService._request("/search/movie", params)
            if not data:
                return None
            results = data.get("results", [])
            if not results:
                return {}
            m = results[0]
            return {
                "tmdb_id": m.get("id"),
                "title": m.get("title", ""),
                "overview": m.get("overview", ""),
                "poster_path": m.get("poster_path", ""),
                "backdrop_path": m.get("backdrop_path", ""),
                "release_date": m.get("release_date", ""),
                "vote_average": m.get("vote_average", 0),
                "genre_ids": m.get("genre_ids", []),
            }
        return CacheService.get_or_fetch("tmdb", cache_key, fetch)

    @staticmethod
    def get_season(tmdb_id, season_num):
        cache_key = f"season_{tmdb_id}_{season_num}"

        def fetch():
            data = TMDBService._request(f"/tv/{tmdb_id}/season/{season_num}")
            if not data:
                return None
            episodes = []
            for ep in data.get("episodes", []):
                episodes.append({
                    "episode_number": ep.get("episode_number"),
                    "name": ep.get("name", ""),
                    "overview": ep.get("overview", ""),
                    "air_date": ep.get("air_date", ""),
                    "still_path": ep.get("still_path", ""),
                    "vote_average": ep.get("vote_average", 0),
                    "runtime": ep.get("runtime", 0),
                })
            return {
                "season_number": data.get("season_number"),
                "name": data.get("name", ""),
                "overview": data.get("overview", ""),
                "poster_path": data.get("poster_path", ""),
                "air_date": data.get("air_date", ""),
                "episodes": episodes,
            }
        return CacheService.get_or_fetch("tmdb", cache_key, fetch)

    @staticmethod
    def get_show_details(tmdb_id):
        cache_key = f"show_detail_{tmdb_id}"

        def fetch():
            data = TMDBService._request(f"/tv/{tmdb_id}", {"append_to_response": "credits,external_ids"})
            if not data:
                return None
            return {
                "tmdb_id": data.get("id"),
                "name": data.get("name", ""),
                "overview": data.get("overview", ""),
                "poster_path": data.get("poster_path", ""),
                "backdrop_path": data.get("backdrop_path", ""),
                "first_air_date": data.get("first_air_date", ""),
                "vote_average": data.get("vote_average", 0),
                "status": data.get("status", ""),
                "number_of_seasons": data.get("number_of_seasons", 0),
                "genres": [g.get("name", "") for g in data.get("genres", [])],
                "imdb_id": data.get("external_ids", {}).get("imdb_id"),
                "seasons": [
                    {
                        "season_number": s.get("season_number"),
                        "name": s.get("name", ""),
                        "episode_count": s.get("episode_count", 0),
                        "poster_path": s.get("poster_path", ""),
                        "air_date": s.get("air_date", ""),
                    }
                    for s in data.get("seasons", [])
                ],
                "next_episode_to_air": data.get("next_episode_to_air"),
                "last_episode_to_air": data.get("last_episode_to_air"),
                "cast": [
                    {
                        "id": c.get("id"),
                        "name": c.get("name", ""),
                        "character": c.get("character", ""),
                        "profile_path": c.get("profile_path", ""),
                        "order": c.get("order", 0),
                    }
                    for c in data.get("credits", {}).get("cast", [])[:20]
                ],
            }
        return CacheService.get_or_fetch("tmdb", cache_key, fetch)

    @staticmethod
    def get_movie_details(tmdb_id):
        cache_key = f"movie_detail_{tmdb_id}"

        def fetch():
            data = TMDBService._request(f"/movie/{tmdb_id}", {"append_to_response": "credits,external_ids"})
            if not data:
                return None
            return {
                "tmdb_id": data.get("id"),
                "title": data.get("title", ""),
                "overview": data.get("overview", ""),
                "poster_path": data.get("poster_path", ""),
                "backdrop_path": data.get("backdrop_path", ""),
                "release_date": data.get("release_date", ""),
                "runtime": data.get("runtime", 0),
                "vote_average": data.get("vote_average", 0),
                "imdb_id": data.get("imdb_id"),
                "genres": [g.get("name", "") for g in data.get("genres", [])],
                "cast": [
                    {
                        "id": c.get("id"),
                        "name": c.get("name", ""),
                        "character": c.get("character", ""),
                        "profile_path": c.get("profile_path", ""),
                        "order": c.get("order", 0),
                    }
                    for c in data.get("credits", {}).get("cast", [])[:20]
                ],
            }
        return CacheService.get_or_fetch("tmdb", cache_key, fetch)

    @staticmethod
    def search_multi(query):
        """Search for movies and TV shows."""
        cache_key = f"search_multi_{query}"

        def fetch():
            data = TMDBService._request("/search/multi", {"query": query})
            if not data:
                return []
            results = []
            for item in data.get("results", [])[:20]:
                media_type = item.get("media_type")
                if media_type == "tv":
                    results.append({
                        "source": "TMDB",
                        "type": "series",
                        "tmdb_id": item.get("id"),
                        "name": item.get("name", ""),
                        "overview": (item.get("overview", "") or "")[:200],
                        "poster_path": item.get("poster_path", ""),
                        "first_air_date": item.get("first_air_date", ""),
                        "vote_average": item.get("vote_average", 0),
                    })
                elif media_type == "movie":
                    results.append({
                        "source": "TMDB",
                        "type": "movie",
                        "tmdb_id": item.get("id"),
                        "name": item.get("title", ""),
                        "overview": (item.get("overview", "") or "")[:200],
                        "poster_path": item.get("poster_path", ""),
                        "release_date": item.get("release_date", ""),
                        "vote_average": item.get("vote_average", 0),
                    })
            return results
        return CacheService.get_or_fetch("search", cache_key, fetch, ttl_hours=24)

    @staticmethod
    def get_trending(media_type, time_window="week"):
        """Get trending TV or movies. media_type: 'tv' or 'movie'."""
        cache_key = f"trending_{media_type}_{time_window}"

        def fetch():
            data = TMDBService._request(f"/trending/{media_type}/{time_window}")
            if not data:
                return []
            results = []
            for item in data.get("results", [])[:20]:
                is_tv = media_type == "tv" or item.get("media_type") == "tv"
                genre_ids = item.get("genre_ids", [])
                results.append({
                    "tmdb_id": item.get("id"),
                    "name": item.get("name" if is_tv else "title", item.get("title", "")),
                    "type": "series" if is_tv else "movie",
                    "overview": (item.get("overview", "") or "")[:200],
                    "poster_path": item.get("poster_path", ""),
                    "backdrop_path": item.get("backdrop_path", ""),
                    "vote_average": item.get("vote_average", 0),
                    "first_air_date": item.get("first_air_date", "") if is_tv else "",
                    "release_date": item.get("release_date", "") if not is_tv else "",
                    "genres": TMDBService.resolve_genre_names(genre_ids, "tv" if is_tv else "movie"),
                })
            return results
        return CacheService.get_or_fetch("tmdb", cache_key, fetch, ttl_hours=24)

    @staticmethod
    def get_popular(media_type):
        """Get popular TV or movies. media_type: 'tv' or 'movie'."""
        cache_key = f"popular_{media_type}"

        def fetch():
            data = TMDBService._request(f"/{media_type}/popular")
            if not data:
                return []
            results = []
            for item in data.get("results", [])[:20]:
                is_tv = media_type == "tv"
                genre_ids = item.get("genre_ids", [])
                results.append({
                    "tmdb_id": item.get("id"),
                    "name": item.get("name" if is_tv else "title", item.get("title", "")),
                    "type": "series" if is_tv else "movie",
                    "overview": (item.get("overview", "") or "")[:200],
                    "poster_path": item.get("poster_path", ""),
                    "backdrop_path": item.get("backdrop_path", ""),
                    "vote_average": item.get("vote_average", 0),
                    "first_air_date": item.get("first_air_date", "") if is_tv else "",
                    "release_date": item.get("release_date", "") if not is_tv else "",
                    "genres": TMDBService.resolve_genre_names(genre_ids, "tv" if is_tv else "movie"),
                })
            return results
        return CacheService.get_or_fetch("tmdb", cache_key, fetch, ttl_hours=24)

    @staticmethod
    def get_person(person_id):
        cache_key = f"person_{person_id}"

        def fetch():
            data = TMDBService._request(f"/person/{person_id}", {"append_to_response": "combined_credits"})
            if not data:
                return None
            credits = []
            for c in data.get("combined_credits", {}).get("cast", [])[:30]:
                credits.append({
                    "media_type": c.get("media_type"),
                    "id": c.get("id"),
                    "name": c.get("title") or c.get("name", ""),
                    "character": c.get("character", ""),
                    "poster_path": c.get("poster_path", ""),
                    "vote_average": c.get("vote_average", 0),
                    "release_date": c.get("release_date") or c.get("first_air_date", ""),
                })
            return {
                "id": data.get("id"),
                "name": data.get("name", ""),
                "biography": data.get("biography", ""),
                "profile_path": data.get("profile_path", ""),
                "birthday": data.get("birthday", ""),
                "place_of_birth": data.get("place_of_birth", ""),
                "known_for_department": data.get("known_for_department", ""),
                "credits": credits,
            }
        return CacheService.get_or_fetch("tmdb", cache_key, fetch)

    @staticmethod
    def resolve_genre_names(genre_ids, content_type="show"):
        genre_map = TV_GENRES if content_type == "show" else MOVIE_GENRES
        return [genre_map.get(gid, "") for gid in (genre_ids or []) if genre_map.get(gid)]
