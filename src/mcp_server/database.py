import sqlite3
from contextlib import closing
from pathlib import Path

project_root = Path(__file__).resolve().parents[2]
data_dir = project_root / "data"
db_path = data_dir / "tasks.db"

FIELDS = ("task_id", "title", "description", "priority", "status", "due_date", "tags")


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    data_dir.mkdir(parents=True, exist_ok=True)
    with closing(_connect()) as conn, conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS tasks(
                task_id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                description TEXT NOT NULL,
                priority TEXT NOT NULL DEFAULT 'medium',
                status TEXT NOT NULL DEFAULT 'todo'
            )
        """)
        # Add new columns to an old table without losing its tasks
        existing = {row["name"] for row in conn.execute("PRAGMA table_info(tasks)")}
        for column in ("due_date", "tags"):
            if column not in existing:
                conn.execute(
                    f"ALTER TABLE tasks ADD COLUMN {column} TEXT NOT NULL DEFAULT ''"
                )


def save_tasks(task: dict) -> None:
    values = [task.get(field, "") for field in FIELDS]
    with closing(_connect()) as conn, conn:
        conn.execute(
            f"INSERT INTO tasks({','.join(FIELDS)}) VALUES(?,?,?,?,?,?,?)", values
        )


def update_task_in_db(task_id: str, changes: dict) -> dict:
    changes = {k: v for k, v in changes.items() if k in FIELDS[1:] and v is not None}
    with closing(_connect()) as conn, conn:
        if changes:
            columns = ", ".join(f"{name} = ?" for name in changes)
            conn.execute(
                f"UPDATE tasks SET {columns} WHERE task_id = ?",
                (*changes.values(), task_id),
            )
        record = conn.execute(
            "SELECT * FROM tasks WHERE task_id = ?", (task_id,)
        ).fetchone()

    if record is None:
        return {"error": f"the task_id {task_id} does not exist"}
    return dict(record)


def update_task_status_in_db(task_id: str, status: str) -> dict:
    return update_task_in_db(task_id, {"status": status})


def delete_task_in_db(task_id: str) -> dict:
    with closing(_connect()) as conn, conn:
        count = conn.execute(
            "DELETE FROM tasks WHERE task_id = ?", (task_id,)
        ).rowcount
    if not count:
        return {"error": f"the task_id {task_id} does not exist"}
    return {"deleted": task_id}


def get_all_tasks() -> list[dict]:
    with closing(_connect()) as conn:
        rows = conn.execute("SELECT * FROM tasks").fetchall()
    return [dict(row) for row in rows]


if __name__ == "__main__":
    init_db()
    print(get_all_tasks())