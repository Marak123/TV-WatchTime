import os
from flask import Flask, send_from_directory
from backend.config import config
from backend.extensions import db, migrate, scheduler


def create_app(config_name=None):
    if config_name is None:
        config_name = os.environ.get("FLASK_ENV", "default")

    dist_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "frontend", "dist")
    app = Flask(
        __name__,
        static_folder=os.path.join(dist_dir, "assets"),
        static_url_path="/assets",
    )
    app.config.from_object(config[config_name])

    # Initialize extensions
    db.init_app(app)
    migrate.init_app(app, db)

    # Import models so Alembic can detect them
    from backend import models  # noqa: F401

    # Register blueprints
    from backend.api.shows import shows_bp
    from backend.api.movies import movies_bp
    from backend.api.stats import stats_bp
    from backend.api.search import search_bp
    from backend.api.watch import watch_bp
    from backend.api.comments import comments_bp
    from backend.api.notifications import notifications_bp
    from backend.api.people import people_bp
    from backend.api.config_api import config_bp
    from backend.api.dashboard import dashboard_bp
    from backend.api.discover import discover_bp

    app.register_blueprint(shows_bp, url_prefix="/api/shows")
    app.register_blueprint(movies_bp, url_prefix="/api/movies")
    app.register_blueprint(stats_bp, url_prefix="/api/stats")
    app.register_blueprint(search_bp, url_prefix="/api/search")
    app.register_blueprint(watch_bp, url_prefix="/api/watch")
    app.register_blueprint(comments_bp, url_prefix="/api/comments")
    app.register_blueprint(notifications_bp, url_prefix="/api/notifications")
    app.register_blueprint(people_bp, url_prefix="/api/people")
    app.register_blueprint(config_bp, url_prefix="/api/config")
    app.register_blueprint(dashboard_bp, url_prefix="/api/dashboard")
    app.register_blueprint(discover_bp, url_prefix="/api/discover")

    # Init scheduler for background tasks
    if not app.config.get("TESTING"):
        from backend.tasks.scheduler import init_scheduler
        init_scheduler(app)

    # SPA catch-all
    @app.route("/", defaults={"path": ""})
    @app.route("/<path:path>")
    def serve_spa(path):
        if path and os.path.exists(os.path.join(dist_dir, path)):
            return send_from_directory(dist_dir, path)
        if os.path.exists(os.path.join(dist_dir, "index.html")):
            return send_from_directory(dist_dir, "index.html")
        return "<h1>TV WatchTime</h1><p>Frontend not built. Run <code>cd frontend && npm run build</code></p>", 200

    return app
