import requests
from bs4 import BeautifulSoup
from backend.services.cache_service import CacheService

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept-Language": "pl-PL,pl;q=0.9",
}


class FDBService:
    """Best-effort FDB.pl (Filmowa Baza Danych) scraper for Polish titles and descriptions."""

    BASE_URL = "https://fdb.pl"

    @staticmethod
    def search(query):
        cache_key = f"fdb_search_{query}"

        def fetch():
            try:
                r = requests.get(
                    f"{FDBService.BASE_URL}/szukaj",
                    params={"q": query},
                    headers=HEADERS,
                    timeout=10,
                )
                if r.status_code != 200:
                    return []
                soup = BeautifulSoup(r.text, "html.parser")
                results = []
                items = soup.select(".filmBox, .searchResultItem, .film-item")
                for item in items[:10]:
                    link = item.select_one("a[href]")
                    if not link:
                        continue
                    href = link.get("href", "")
                    title = link.get_text(strip=True) if link else ""
                    year_el = item.select_one(".year, .film-year")
                    year = year_el.get_text(strip=True) if year_el else ""
                    results.append({
                        "source": "FDB.pl",
                        "name": title,
                        "year": year,
                        "fdb_url": href if href.startswith("http") else f"{FDBService.BASE_URL}{href}",
                    })
                return results
            except Exception:
                return []

        return CacheService.get_or_fetch("fdb", cache_key, fetch, ttl_hours=720)

    @staticmethod
    def get_polish_data(title, year=None):
        """Try to get Polish title and description from FDB.pl."""
        cache_key = f"fdb_data_{title}_{year or ''}"

        def fetch():
            try:
                results = FDBService.search(f"{title} {year}" if year else title)
                if not results:
                    return None
                url = results[0].get("fdb_url", "")
                if not url:
                    return None
                r = requests.get(url, headers=HEADERS, timeout=10)
                if r.status_code != 200:
                    return None
                soup = BeautifulSoup(r.text, "html.parser")
                pl_title = None
                title_el = soup.select_one("h1, .filmTitle")
                if title_el:
                    pl_title = title_el.get_text(strip=True)
                description = None
                desc_el = soup.select_one(".filmDesc, .description, [itemprop='description']")
                if desc_el:
                    description = desc_el.get_text(strip=True)
                return {
                    "name_pl": pl_title,
                    "overview_pl": description,
                    "fdb_url": url,
                }
            except Exception:
                return None

        return CacheService.get_or_fetch("fdb", cache_key, fetch, ttl_hours=720)
