from backend.extensions import scheduler


def init_scheduler(app):
    """Initialize APScheduler with background jobs."""
    scheduler.init_app(app)

    @scheduler.task("interval", id="check_new_episodes", hours=6, misfire_grace_time=3600)
    def check_new_episodes_job():
        with app.app_context():
            from backend.services.notification_service import NotificationService
            count = NotificationService.check_new_episodes()
            if count:
                app.logger.info(f"Found {count} new episode notifications")

    @scheduler.task("interval", id="cleanup_cache", days=1, misfire_grace_time=3600)
    def cleanup_cache_job():
        with app.app_context():
            from backend.services.cache_service import CacheService
            CacheService.cleanup_expired()
            app.logger.info("Cleaned up expired cache entries")

    scheduler.start()
