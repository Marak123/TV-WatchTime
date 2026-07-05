from datetime import datetime, timedelta, timezone
from backend.extensions import db
from backend.models.cache import ApiCache


class CacheService:
    """DB-backed API cache layer."""

    DEFAULT_TTL = {
        "tmdb": 7 * 24,       # 7 days
        "thetvdb": 7 * 24,
        "omdb": 7 * 24,
        "fanart": 30 * 24,    # 30 days
        "fdb": 30 * 24,
        "filmweb": 24,         # 1 day for ratings
        "search": 24,          # 1 day for search results
    }

    @staticmethod
    def get(provider, cache_key):
        entry = ApiCache.query.filter_by(provider=provider, cache_key=cache_key).first()
        if entry and not entry.is_expired():
            return entry.data
        return None

    @staticmethod
    def set(provider, cache_key, data, ttl_hours=None):
        if ttl_hours is None:
            ttl_hours = CacheService.DEFAULT_TTL.get(provider, 7 * 24)

        now = datetime.now(timezone.utc)
        expires_at = now + timedelta(hours=ttl_hours)

        entry = ApiCache.query.filter_by(provider=provider, cache_key=cache_key).first()
        if entry:
            entry.data = data
            entry.fetched_at = now
            entry.expires_at = expires_at
        else:
            entry = ApiCache(
                provider=provider,
                cache_key=cache_key,
                data=data,
                fetched_at=now,
                expires_at=expires_at,
            )
            db.session.add(entry)
        db.session.commit()
        return data

    @staticmethod
    def get_or_fetch(provider, cache_key, fetch_fn, ttl_hours=None):
        cached = CacheService.get(provider, cache_key)
        if cached is not None:
            return cached
        data = fetch_fn()
        if data is not None:
            CacheService.set(provider, cache_key, data, ttl_hours)
        return data

    @staticmethod
    def cleanup_expired():
        now = datetime.now(timezone.utc)
        ApiCache.query.filter(ApiCache.expires_at < now).delete()
        db.session.commit()
