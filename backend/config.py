import os

basedir = os.path.abspath(os.path.dirname(__file__))


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "tv-watchtime-dev-key")
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL", "postgresql://tvwatchtime:changeme@localhost:5432/tvwatchtime"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # External API keys (all optional; features degrade gracefully without them)
    TMDB_API_KEY = os.environ.get("TMDB_API_KEY", "")
    THETVDB_API_KEY = os.environ.get("THETVDB_API_KEY", "")
    OMDB_API_KEY = os.environ.get("OMDB_API_KEY", "")
    FANART_API_KEY = os.environ.get("FANART_API_KEY", "")

    # Language used when fetching content metadata from TMDB (e.g. en-US, pl-PL)
    TMDB_LANGUAGE = os.environ.get("TMDB_LANGUAGE", "en-US")

    # Scheduler
    SCHEDULER_API_ENABLED = False


class DevelopmentConfig(Config):
    DEBUG = True


class ProductionConfig(Config):
    DEBUG = False


config = {
    "development": DevelopmentConfig,
    "production": ProductionConfig,
    "default": DevelopmentConfig,
}
