import re
import requests
from bs4 import BeautifulSoup
from backend.services.cache_service import CacheService

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept-Language": "pl-PL,pl;q=0.9",
}


class FilmwebService:
    """Best-effort Filmweb.pl scraper for Polish ratings and reviews."""

    BASE_URL = "https://www.filmweb.pl"

    @staticmethod
    def search(query, content_type=None):
        """Search Filmweb for movies/series."""
        cache_key = f"fw_search_{query}_{content_type or 'all'}"

        def fetch():
            try:
                url = f"{FilmwebService.BASE_URL}/search"
                params = {"q": query}
                r = requests.get(url, params=params, headers=HEADERS, timeout=10)
                if r.status_code != 200:
                    return []
                soup = BeautifulSoup(r.text, "html.parser")
                results = []
                items = soup.select(".preview__card, .searchResult")
                for item in items[:10]:
                    link = item.select_one("a[href]")
                    if not link:
                        continue
                    href = link.get("href", "")
                    title_el = item.select_one(".preview__title, .filmPreview__title, h3")
                    title = title_el.get_text(strip=True) if title_el else ""
                    year_el = item.select_one(".preview__year, .filmPreview__year")
                    year = year_el.get_text(strip=True) if year_el else ""
                    rating_el = item.select_one(".preview__rating, .filmPreview__rateBox")
                    rating = rating_el.get_text(strip=True) if rating_el else ""

                    item_type = "series" if "/serial/" in href else "movie"
                    if content_type and item_type != content_type:
                        continue

                    results.append({
                        "source": "Filmweb",
                        "type": item_type,
                        "name": title,
                        "year": year,
                        "filmweb_url": f"{FilmwebService.BASE_URL}{href}" if href.startswith("/") else href,
                        "filmweb_rating": rating,
                    })
                return results
            except Exception:
                return []

        return CacheService.get_or_fetch("filmweb", cache_key, fetch, ttl_hours=24)

    @staticmethod
    def get_rating_by_title(title, year=None):
        """Try to get Filmweb rating for a title."""
        cache_key = f"fw_rating_{title}_{year or ''}"

        def fetch():
            try:
                search_results = FilmwebService.search(f"{title} {year}" if year else title)
                if not search_results:
                    return None
                first = search_results[0]
                url = first.get("filmweb_url", "")
                if not url:
                    return None
                r = requests.get(url, headers=HEADERS, timeout=10)
                if r.status_code != 200:
                    return None
                soup = BeautifulSoup(r.text, "html.parser")

                rating = None
                rating_el = soup.select_one("[itemprop='ratingValue'], .filmRating__value")
                if rating_el:
                    try:
                        rating = float(rating_el.get_text(strip=True).replace(",", "."))
                    except (ValueError, AttributeError):
                        pass

                vote_count = None
                votes_el = soup.select_one("[itemprop='ratingCount'], .filmRating__count")
                if votes_el:
                    text = votes_el.get_text(strip=True).replace(" ", "").replace("\xa0", "")
                    nums = re.findall(r"\d+", text)
                    if nums:
                        vote_count = int(nums[0])

                description = None
                desc_el = soup.select_one("[itemprop='description'], .filmPlot")
                if desc_el:
                    description = desc_el.get_text(strip=True)

                return {
                    "filmweb_url": url,
                    "filmweb_rating": rating,
                    "filmweb_votes": vote_count,
                    "description_pl": description,
                    "title": first.get("name", ""),
                }
            except Exception:
                return None

        return CacheService.get_or_fetch("filmweb", cache_key, fetch, ttl_hours=24)

    @staticmethod
    def get_reviews(filmweb_url, limit=5):
        """Fetch user reviews from a Filmweb page."""
        if not filmweb_url:
            return []
        cache_key = f"fw_reviews_{filmweb_url}"

        def fetch():
            try:
                reviews_url = f"{filmweb_url}/reviews"
                r = requests.get(reviews_url, headers=HEADERS, timeout=10)
                if r.status_code != 200:
                    return []
                soup = BeautifulSoup(r.text, "html.parser")
                reviews = []
                items = soup.select(".userReview, .reviewPreview")
                for item in items[:limit]:
                    author_el = item.select_one(".userReview__userName, .reviewPreview__author")
                    author = author_el.get_text(strip=True) if author_el else ""
                    body_el = item.select_one(".userReview__text, .reviewPreview__text")
                    body = body_el.get_text(strip=True) if body_el else ""
                    rating_el = item.select_one(".userReview__rating, .reviewPreview__rating")
                    rating = None
                    if rating_el:
                        try:
                            rating = float(rating_el.get_text(strip=True).replace(",", "."))
                        except (ValueError, AttributeError):
                            pass
                    if body:
                        reviews.append({
                            "source": "Filmweb",
                            "author": author,
                            "body": body[:500],
                            "rating": rating,
                        })
                return reviews
            except Exception:
                return []

        return CacheService.get_or_fetch("filmweb", cache_key, fetch, ttl_hours=168)
