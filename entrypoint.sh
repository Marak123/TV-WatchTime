#!/bin/sh
set -e

cd /app

# Create all tables (if they don't exist yet)
python -c "
from backend.wsgi import app
from backend.extensions import db
with app.app_context():
    db.create_all()
    print('Database tables ensured.')
"

# Auto-migrate CSV data on first run (empty database)
python -c "
from backend.wsgi import app
from backend.extensions import db
with app.app_context():
    try:
        result = db.session.execute(db.text('SELECT COUNT(*) FROM shows')).scalar()
        if result == 0:
            print('Empty database detected, running CSV migration...')
            import subprocess
            subprocess.run(['python', '-m', 'scripts.migrate_csv_to_db'], check=True)
    except Exception as e:
        print(f'Migration check skipped: {e}')
"

# Add new columns if they don't exist yet (safe ALTER TABLE)
python -c "
from backend.wsgi import app
from backend.extensions import db
with app.app_context():
    migrations = [
        \"ALTER TABLE shows ADD COLUMN IF NOT EXISTS is_favorite BOOLEAN DEFAULT FALSE\",
        \"ALTER TABLE shows ADD COLUMN IF NOT EXISTS watch_status VARCHAR(20) DEFAULT 'watching'\",
        \"ALTER TABLE movies ADD COLUMN IF NOT EXISTS is_favorite BOOLEAN DEFAULT FALSE\",
        \"ALTER TABLE movies ADD COLUMN IF NOT EXISTS watch_status VARCHAR(20) DEFAULT 'to_watch'\",
    ]
    for sql in migrations:
        try:
            db.session.execute(db.text(sql))
        except Exception as e:
            print(f'Migration note: {e}')
    db.session.commit()
    print('Column migrations done.')
"

# Migrate watch_status for existing data
python -c "
from backend.wsgi import app
from backend.extensions import db
from datetime import date
with app.app_context():
    try:
        # Check if columns exist by trying to query them
        db.session.execute(db.text('SELECT watch_status FROM shows LIMIT 1'))
        # Set initial watch_status for shows
        db.session.execute(db.text(\"\"\"
            UPDATE shows SET watch_status = 'watching'
            WHERE episodes_seen > 0 AND is_followed = true AND (watch_status IS NULL OR watch_status = 'watching')
        \"\"\"))
        db.session.execute(db.text(\"\"\"
            UPDATE shows SET watch_status = 'not_started'
            WHERE episodes_seen = 0 AND is_followed = true AND (watch_status IS NULL OR watch_status = 'watching')
        \"\"\"))
        # Set initial watch_status for movies
        db.session.execute(db.text(\"\"\"
            UPDATE movies SET watch_status = 'watched'
            WHERE id IN (SELECT DISTINCT movie_id FROM movie_watches) AND (watch_status IS NULL OR watch_status = 'to_watch')
        \"\"\"))
        today = date.today().isoformat()
        db.session.execute(db.text(f\"\"\"
            UPDATE movies SET watch_status = 'upcoming'
            WHERE release_date > '{today}' AND id NOT IN (SELECT DISTINCT movie_id FROM movie_watches) AND (watch_status IS NULL OR watch_status = 'to_watch')
        \"\"\"))
        db.session.commit()
        print('Watch status migration done.')
    except Exception as e:
        db.session.rollback()
        print(f'Watch status migration skipped: {e}')
"

exec "$@"
