
# ==========================================
# JARVIS V7.8.1 - NOTIFICATION MANAGER
# ==========================================

import sqlite3
import tempfile
from datetime import datetime, timezone, timedelta
from pathlib import Path
from contextlib import contextmanager


DB_PATH = (
    Path(__file__).resolve().parent
    / "data"
    / "jarvis_notifications.db"
)

VALID_PRIORITIES = {"LOW", "NORMAL", "HIGH", "CRITICAL"}


def utc_now():
    return datetime.now(timezone.utc)



@contextmanager
def connect_db(db_path=None):
    path = Path(db_path) if db_path is not None else DB_PATH
    path.parent.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(str(path), timeout=10)

    try:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS notifications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                event_type TEXT NOT NULL,
                title TEXT NOT NULL,
                message TEXT NOT NULL,
                priority TEXT NOT NULL,
                dedupe_key TEXT NOT NULL,
                delivered INTEGER NOT NULL DEFAULT 0
            )
        """)

        connection.commit()

        try:
            yield connection
        except Exception:
            connection.rollback()
            raise
        else:
            connection.commit()

    finally:
        connection.close()

def create_notification(
    event_type,
    title,
    message,
    priority="NORMAL",
    dedupe_key=None,
    cooldown_seconds=300,
    db_path=None
):
    """
    Save a notification.

    Duplicate events with the same dedupe key are
    suppressed during the cooldown period.

    This does NOT display a Windows notification yet.
    """

    if priority not in VALID_PRIORITIES:
        raise ValueError("Invalid notification priority")

    if not isinstance(event_type, str) or not event_type.strip():
        raise ValueError("Event type is required")

    if not isinstance(title, str) or not title.strip():
        raise ValueError("Notification title is required")

    if not isinstance(message, str) or not message.strip():
        raise ValueError("Notification message is required")

    if not isinstance(cooldown_seconds, int) or cooldown_seconds < 0:
        raise ValueError("Invalid cooldown")

    event_type = event_type.strip()[:100]
    title = title.strip()[:150]
    message = message.strip()[:500]

    key = (
        str(dedupe_key)
        if dedupe_key is not None
        else event_type + ":" + title
    )

    now = utc_now()
    cutoff = now - timedelta(seconds=cooldown_seconds)

    with connect_db(db_path) as db:

        if cooldown_seconds > 0:
            duplicate = db.execute("""
                SELECT id
                FROM notifications
                WHERE dedupe_key = ?
                AND created_at >= ?
                LIMIT 1
            """, (key, cutoff.isoformat())).fetchone()

            if duplicate:
                return {
                    "created": False,
                    "reason": "DUPLICATE",
                    "id": duplicate[0]
                }

        cursor = db.execute("""
            INSERT INTO notifications (
                created_at,
                event_type,
                title,
                message,
                priority,
                dedupe_key
            )
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            now.isoformat(),
            event_type,
            title,
            message,
            priority,
            key
        ))

        return {
            "created": True,
            "reason": "CREATED",
            "id": cursor.lastrowid
        }


def get_notifications(limit=10, db_path=None):

    if type(limit) is not int or limit < 1:
        raise ValueError("Limit must be a positive integer")

    with connect_db(db_path) as db:

        db.row_factory = sqlite3.Row

        rows = db.execute("""
            SELECT *
            FROM notifications
            ORDER BY id DESC
            LIMIT ?
        """, (limit,)).fetchall()

        return [dict(row) for row in rows]


def get_pending_notifications(db_path=None):

    with connect_db(db_path) as db:

        db.row_factory = sqlite3.Row

        rows = db.execute("""
            SELECT *
            FROM notifications
            WHERE delivered = 0
            ORDER BY id ASC
        """).fetchall()

        return [dict(row) for row in rows]


def mark_delivered(notification_id, db_path=None):

    with connect_db(db_path) as db:

        cursor = db.execute("""
            UPDATE notifications
            SET delivered = 1
            WHERE id = ?
            AND delivered = 0
        """, (notification_id,))

        return cursor.rowcount == 1


# ==========================================
# STANDALONE TESTS
# ==========================================

if __name__ == "__main__":

    print("\nJARVIS V7.8.1 - NOTIFICATION TEST\n")

    # Use a temporary database.
    # Tests do not affect your real notifications.

    with tempfile.TemporaryDirectory() as folder:

        test_db = Path(folder) / "test_notifications.db"

        first = create_notification(
            event_type="ACTION_FAILED",
            title="Spotify command failed",
            message="Pause command could not be completed.",
            priority="HIGH",
            dedupe_key="spotify_pause_failure",
            db_path=test_db
        )

        assert first["created"] is True
        print("TEST 1: PASS - Notification created")

        second = create_notification(
            event_type="ACTION_FAILED",
            title="Spotify command failed",
            message="Another failure occurred.",
            priority="HIGH",
            dedupe_key="spotify_pause_failure",
            db_path=test_db
        )

        assert second["created"] is False
        assert second["reason"] == "DUPLICATE"
        print("TEST 2: PASS - Duplicate prevented")

        pending = get_pending_notifications(test_db)

        assert len(pending) == 1
        assert pending[0]["priority"] == "HIGH"
        print("TEST 3: PASS - Pending notifications")

        success = mark_delivered(first["id"], test_db)

        assert success is True
        assert get_pending_notifications(test_db) == []
        print("TEST 4: PASS - Delivery status updated")

    print("\nNOTIFICATION MANAGER RESULT: 4/4 tests passed")
