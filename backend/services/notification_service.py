from datetime import datetime, timezone, date
from backend.extensions import db
from backend.models.show import Show
from backend.models.notification import Notification
from backend.services.tmdb_service import TMDBService


class NotificationService:
    """Service for managing notifications about new episodes."""

    @staticmethod
    def check_new_episodes():
        """Check all followed returning shows for new episodes."""
        shows = Show.query.filter_by(is_followed=True).filter(
            Show.status.in_(["Returning Series", "In Production"])
        ).all()

        new_notifications = 0
        today = date.today()

        for show in shows:
            if not show.tmdb_id:
                continue
            try:
                details = TMDBService.get_show_details(show.tmdb_id)
                if not details:
                    continue

                for season_info in details.get("seasons", []):
                    season_num = season_info.get("season_number", 0)
                    if season_num == 0:
                        continue  # Skip specials

                    season_data = TMDBService.get_season(show.tmdb_id, season_num)
                    if not season_data:
                        continue

                    for ep in season_data.get("episodes", []):
                        air_date_str = ep.get("air_date", "")
                        if not air_date_str:
                            continue
                        try:
                            air_date = datetime.strptime(air_date_str, "%Y-%m-%d").date()
                        except ValueError:
                            continue

                        # Only notify about episodes that aired in last 3 days
                        days_diff = (today - air_date).days
                        if 0 <= days_diff <= 3:
                            ep_num = ep.get("episode_number", 0)
                            ep_name = ep.get("name", f"Episode {ep_num}")

                            # Check if notification already exists
                            existing = Notification.query.filter_by(
                                type="new_episode",
                                show_id=show.id,
                                title=f"{show.name} S{season_num:02d}E{ep_num:02d}",
                            ).first()

                            if not existing:
                                notification = Notification(
                                    type="new_episode",
                                    show_id=show.id,
                                    title=f"{show.name} S{season_num:02d}E{ep_num:02d}",
                                    body=f"New episode: {ep_name} ({air_date_str})",
                                )
                                db.session.add(notification)
                                new_notifications += 1

            except Exception:
                continue

        if new_notifications > 0:
            db.session.commit()

        return new_notifications

    @staticmethod
    def get_unread_count():
        return Notification.query.filter_by(is_read=False).count()

    @staticmethod
    def get_notifications(page=1, per_page=20):
        return Notification.query.order_by(
            Notification.is_read.asc(),
            Notification.created_at.desc(),
        ).paginate(page=page, per_page=per_page, error_out=False)

    @staticmethod
    def mark_read(notification_id):
        n = Notification.query.get(notification_id)
        if n:
            n.is_read = True
            db.session.commit()
        return n

    @staticmethod
    def mark_all_read():
        Notification.query.filter_by(is_read=False).update({"is_read": True})
        db.session.commit()
