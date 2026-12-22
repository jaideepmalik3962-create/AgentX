import sqlite3

from datetime import date, datetime, timezone
from pathlib import Path
from uuid import uuid4


class TaskManager:
    """
    Manages student tasks using SQLite storage.
    """

    VALID_PRIORITIES = {
        "Low",
        "Medium",
        "High",
    }

    VALID_STATUSES = {
        "Pending",
        "In Progress",
        "Completed",
    }

    def __init__(self, db_path=":memory:"):

        self.db_path = str(db_path)

        self._memory_connection = None

        if self.db_path == ":memory:":
            self._memory_connection = sqlite3.connect(":memory:")

        else:
            Path(self.db_path).parent.mkdir(
                parents=True,
                exist_ok=True,
            )

        self._initialize_database()

    def _get_connection(self):

        if self._memory_connection is not None:
            return self._memory_connection

        return sqlite3.connect(self.db_path)

    def _initialize_database(self):

        with self._get_connection() as connection:

            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS tasks (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    description TEXT NOT NULL,
                    priority TEXT NOT NULL,
                    status TEXT NOT NULL,
                    due_date TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )

    def _validate_due_date(self, due_date):

        if due_date is None or due_date == "":
            return None

        if not isinstance(due_date, str):
            raise ValueError("Due date must be a string.")

        try:
            date.fromisoformat(due_date)

        except ValueError:
            raise ValueError(
                "Due date must use YYYY-MM-DD format."
            )

        return due_date

    def _save_task(self, task):

        with self._get_connection() as connection:

            connection.execute(
                """
                INSERT INTO tasks (
                    id,
                    title,
                    description,
                    priority,
                    status,
                    due_date,
                    created_at,
                    updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)

                ON CONFLICT(id) DO UPDATE SET
                    title = excluded.title,
                    description = excluded.description,
                    priority = excluded.priority,
                    status = excluded.status,
                    due_date = excluded.due_date,
                    updated_at = excluded.updated_at
                """,
                (
                    task["id"],
                    task["title"],
                    task["description"],
                    task["priority"],
                    task["status"],
                    task["due_date"],
                    task["created_at"],
                    task["updated_at"],
                ),
            )

    def create_task(
        self,
        title,
        description="",
        priority="Medium",
        due_date=None,
    ):

        if not isinstance(title, str) or not title.strip():
            raise ValueError("Task title cannot be empty.")

        if not isinstance(description, str):
            raise ValueError("Description must be a string.")

        if priority not in self.VALID_PRIORITIES:
            raise ValueError("Invalid task priority.")

        due_date = self._validate_due_date(due_date)

        task_id = str(uuid4())

        now = datetime.now(
            timezone.utc
        ).isoformat()

        task = {
            "id": task_id,
            "title": title.strip(),
            "description": description.strip(),
            "priority": priority,
            "status": "Pending",
            "due_date": due_date,
            "created_at": now,
            "updated_at": now,
        }

        self._save_task(task)

        return task_id

    def get_task(self, task_id):

        with self._get_connection() as connection:

            row = connection.execute(
                """
                SELECT *
                FROM tasks
                WHERE id = ?
                """,
                (task_id,),
            ).fetchone()

        if row is None:
            raise ValueError("Task not found.")

        keys = [
            "id",
            "title",
            "description",
            "priority",
            "status",
            "due_date",
            "created_at",
            "updated_at",
        ]

        return dict(zip(keys, row))

    def get_all_tasks(
        self,
        status=None,
        priority=None,
    ):

        if status is not None and status not in self.VALID_STATUSES:
            raise ValueError("Invalid task status.")

        if priority is not None and priority not in self.VALID_PRIORITIES:
            raise ValueError("Invalid task priority.")

        query = "SELECT * FROM tasks WHERE 1=1"

        parameters = []

        if status is not None:

            query += " AND status = ?"

            parameters.append(status)

        if priority is not None:

            query += " AND priority = ?"

            parameters.append(priority)

        query += """
            ORDER BY
                CASE priority
                    WHEN 'High' THEN 1
                    WHEN 'Medium' THEN 2
                    WHEN 'Low' THEN 3
                END,
                due_date ASC
        """

        with self._get_connection() as connection:

            rows = connection.execute(
                query,
                parameters,
            ).fetchall()

        keys = [
            "id",
            "title",
            "description",
            "priority",
            "status",
            "due_date",
            "created_at",
            "updated_at",
        ]

        return [
            dict(zip(keys, row))
            for row in rows
        ]

    def update_task_status(self, task_id, new_status):

        if new_status not in self.VALID_STATUSES:
            raise ValueError("Invalid task status.")

        task = self.get_task(task_id)

        task["status"] = new_status

        task["updated_at"] = datetime.now(
            timezone.utc
        ).isoformat()

        self._save_task(task)

    def update_task(
        self,
        task_id,
        title,
        description,
        priority,
        due_date=None,
    ):

        if not isinstance(title, str) or not title.strip():
            raise ValueError("Task title cannot be empty.")

        if not isinstance(description, str):
            raise ValueError("Description must be a string.")

        if priority not in self.VALID_PRIORITIES:
            raise ValueError("Invalid task priority.")

        task = self.get_task(task_id)

        task["title"] = title.strip()

        task["description"] = description.strip()

        task["priority"] = priority

        task["due_date"] = self._validate_due_date(due_date)

        task["updated_at"] = datetime.now(
            timezone.utc
        ).isoformat()

        self._save_task(task)

    def delete_task(self, task_id):

        self.get_task(task_id)

        with self._get_connection() as connection:

            connection.execute(
                "DELETE FROM tasks WHERE id = ?",
                (task_id,),
            )

    def clear_all(self):

        with self._get_connection() as connection:

            connection.execute(
                "DELETE FROM tasks"
            )