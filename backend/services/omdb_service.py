import requests
from flask import current_app
from backend.services.cache_service import CacheService


class OMDBService:
    BASE_URL = "http://www.omdbapi.com/"

    @staticmethod
    def _get_api_key():
        return current_app.config.get("OMDB_API_KEY", "")

    @staticmethod
    def _request(params):
        api_key = OMDBService._get_api_key()
        if not api_key:
            return None
        params["apikey"] = api_key
        try:
            r = requests.get(OMDBService.BASE_URL, params=params, timeout=10)
            data = r.json()
            if data.get("Response") == "True":
                return data
            return None
        except Exception:
            return None

    @staticmethod
    def get_by_imdb_id(imdb_id):
        if not imdb_id:
            return None
        cache_key = f"imdb_{imdb_id}"

        def fetch():
            data = OMDBService._request({"i": imdb_id, "plot": "full"})
            if not data:
                return None
            ratings = {}
            for r in data.get("Ratings", []):
                source = r.get("Source", "")
                if "Internet Movie Database" in source:
                    ratings["imdb"] = r.get("Value", "")
                elif "Rotten Tomatoes" in source:
                    ratings["rotten_tomatoes"] = r.get("Value", "")
                elif "Metacritic" in source:
                    ratings["metacritic"] = r.get("Value", "")
            return {
                "imdb_id": data.get("imdbID", ""),
                "title": data.get("Title", ""),
                "year": data.get("Year", ""),
                "rated": data.get("Rated", ""),
                "runtime": data.get("Runtime", ""),
                "genre": data.get("Genre", ""),
                "director": data.get("Director", ""),
                "actors": data.get("Actors", ""),
                "plot": data.get("Plot", ""),
                "poster": data.get("Poster", ""),
                "imdb_rating": data.get("imdbRating", ""),
                "imdb_votes": data.get("imdbVotes", ""),
                "metascore": data.get("Metascore", ""),
                "ratings": ratings,
                "awards": data.get("Awards", ""),
                "country": data.get("Country", ""),
                "language": data.get("Language", ""),
            }
        return CacheService.get_or_fetch("omdb", cache_key, fetch)

    @staticmethod
    def search(query, content_type=None):
        cache_key = f"search_{query}_{content_type or 'all'}"

        def fetch():
            params = {"s": query}
            if content_type == "movie":
                params["type"] = "movie"
            elif content_type == "series":
                params["type"] = "series"
            data = OMDBService._request(params)
            if not data:
                return []
            results = []
            for item in data.get("Search", [])[:10]:
                results.append({
                    "source": "OMDb/IMDb",
                    "type": "series" if item.get("Type") == "series" else "movie",
                    "imdb_id": item.get("imdbID", ""),
                    "name": item.get("Title", ""),
                    "year": item.get("Year", ""),
                    "poster_path": item.get("Poster", "") if item.get("Poster") != "N/A" else "",
                })
            return results
        return CacheService.get_or_fetch("search", cache_key, fetch, ttl_hours=24)
