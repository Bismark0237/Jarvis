
# ==========================================
# JARVIS V7.12 - PROBLEM REGISTRY
# ==========================================

import sqlite3
import tempfile
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path


DB_PATH = (
    Path(__file__).resolve().parent.parent
    / "data"
    / "jarvis_problems.db"
)

VALID_STATUSES = {"OPEN", "RESOLVED"}


@contextmanager
def connect_db(db_path=None):
    path = Path(db_path) if db_path else DB_PATH
    path.parent.mkdir(parents=True, exist_ok=True)

    db = sqlite3.connect(str(path), timeout=10)
    db.row_factory = sqlite3.Row

    try:
        db.execute("""
            CREATE TABLE IF NOT EXISTS problems (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                resolved_at TEXT,
                program TEXT NOT NULL,
                problem_type TEXT NOT NULL,
                description TEXT NOT NULL,
                status TEXT NOT NULL,
                proposed_fix TEXT
            )
        """)

        db.commit()

        try:
            yield db
        except Exception:
            db.rollback()
            raise
        else:
            db.commit()
    finally:
        db.close()


def register_problem(
    program,
    problem_type,
    description,
    proposed_fix=None,
    db_path=None
):
    """Register a detected problem, without repairing it."""

    if not isinstance(program, str) or not program.strip():
        raise ValueError("Program is required.")

    if not isinstance(problem_type, str) or not problem_type.strip():
        raise ValueError("Problem type is required.")

    if not isinstance(description, str) or not description.strip():
        raise ValueError("Description is required.")

    with connect_db(db_path) as db:
        cursor = db.execute("""
            INSERT INTO problems (
                created_at,
                program,
                problem_type,
                description,
                status,
                proposed_fix
            )
            VALUES (?, ?, ?, ?, 'OPEN', ?)
        """, (
            datetime.now(timezone.utc).isoformat(),
            program.strip()[:100],
            problem_type.strip()[:100],
            description.strip()[:500],
            str(proposed_fix)[:200] if proposed_fix else None
        ))

        problem_id = cursor.lastrowid

    return problem_id


def get_problem(problem_id, db_path=None):
    with connect_db(db_path) as db:
        row = db.execute("""
            SELECT *
            FROM problems
            WHERE id = ?
        """, (problem_id,)).fetchone()

        return dict(row) if row else None


def get_latest_open_problem(db_path=None):
    """Find the most recently registered unresolved problem."""

    with connect_db(db_path) as db:
        row = db.execute("""
            SELECT *
            FROM problems
            WHERE status = 'OPEN'
            ORDER BY id DESC
            LIMIT 1
        """).fetchone()

        return dict(row) if row else None


def get_open_problems(db_path=None):
    with connect_db(db_path) as db:
        rows = db.execute("""
            SELECT *
            FROM problems
            WHERE status = 'OPEN'
            ORDER BY id DESC
        """).fetchall()

        return [dict(row) for row in rows]


def resolve_problem(problem_id, db_path=None):
    """Mark a problem resolved after verified recovery."""

    with connect_db(db_path) as db:
        cursor = db.execute("""
            UPDATE problems
            SET status = 'RESOLVED',
                resolved_at = ?
            WHERE id = ?
              AND status = 'OPEN'
        """, (
            datetime.now(timezone.utc).isoformat(),
            problem_id
        ))

        return cursor.rowcount == 1


# ==========================================
# STANDALONE TESTS
# ==========================================

if __name__ == "__main__":

    print("\nJARVIS V7.12 - PROBLEM REGISTRY TEST\n")

    # Temporary database: real Jarvis data stays untouched.
    with tempfile.TemporaryDirectory() as folder:

        test_db = Path(folder) / "test_problems.db"

        problem_id = register_problem(
            program="spotify",
            problem_type="APPLICATION_CRASH",
            description="Windows recorded Spotify crash evidence.",
            proposed_fix="RESTART_APPLICATION",
            db_path=test_db
        )

        assert isinstance(problem_id, int)
        print("TEST 1: PASS - Problem registered")

        problem = get_problem(problem_id, test_db)

        assert problem["program"] == "spotify"
        assert problem["status"] == "OPEN"
        print("TEST 2: PASS - Problem retrieved")

        latest = get_latest_open_problem(test_db)

        assert latest["id"] == problem_id
        print("TEST 3: PASS - Latest problem found")

        second_id = register_problem(
            program="test_worker",
            problem_type="PROCESS_STOPPED",
            description="Test worker is missing.",
            db_path=test_db
        )

        assert len(get_open_problems(test_db)) == 2
        assert get_latest_open_problem(test_db)["id"] == second_id

        print("TEST 4: PASS - Multiple problems supported")

        assert resolve_problem(second_id, test_db) is True
        assert get_latest_open_problem(test_db)["id"] == problem_id

        print("TEST 5: PASS - Problem resolved")

        assert resolve_problem(problem_id, test_db) is True
        assert get_latest_open_problem(test_db) is None

        print("TEST 6: PASS - No unresolved problems remain")

    print("\nPROBLEM REGISTRY RESULT: 6/6 tests passed")
