from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any

from utils.datetime_helpers import combine_datetime, get_now


class Database:
    def __init__(self, db_path: Path | str) -> None:
        self.db_path = str(db_path)
        self.connection = sqlite3.connect(self.db_path, check_same_thread=False)
        self.connection.row_factory = sqlite3.Row
        self.connection.execute("PRAGMA foreign_keys = ON")

    def init(self) -> None:
        with self.connection:
            self.connection.execute(
                """
                CREATE TABLE IF NOT EXISTS working_days (
                    work_date TEXT PRIMARY KEY,
                    is_closed INTEGER NOT NULL DEFAULT 0
                )
                """
            )
            self.connection.execute(
                """
                CREATE TABLE IF NOT EXISTS time_slots (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    work_date TEXT NOT NULL,
                    slot_time TEXT NOT NULL,
                    UNIQUE(work_date, slot_time),
                    FOREIGN KEY(work_date) REFERENCES working_days(work_date) ON DELETE CASCADE
                )
                """
            )
            self.connection.execute(
                """
                CREATE TABLE IF NOT EXISTS appointments (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    username TEXT,
                    full_name TEXT NOT NULL,
                    phone_number TEXT NOT NULL,
                    work_date TEXT NOT NULL,
                    slot_time TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    UNIQUE(work_date, slot_time)
                )
                """
            )
            self.connection.execute(
                """
                CREATE TABLE IF NOT EXISTS schedule_posts (
                    work_date TEXT PRIMARY KEY,
                    message_id INTEGER NOT NULL
                )
                """
            )
            self.connection.execute(
                """
                CREATE TABLE IF NOT EXISTS app_settings (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                )
                """
            )

    def close(self) -> None:
        self.connection.close()

    def add_working_day(self, work_date: str) -> None:
        with self.connection:
            self.connection.execute(
                """
                INSERT INTO working_days(work_date, is_closed)
                VALUES(?, 0)
                ON CONFLICT(work_date) DO NOTHING
                """,
                (work_date,),
            )

    def day_exists(self, work_date: str) -> bool:
        row = self.connection.execute(
            "SELECT 1 FROM working_days WHERE work_date = ?",
            (work_date,),
        ).fetchone()
        return row is not None

    def set_day_closed(self, work_date: str, is_closed: bool) -> None:
        self.add_working_day(work_date)
        with self.connection:
            self.connection.execute(
                "UPDATE working_days SET is_closed = ? WHERE work_date = ?",
                (int(is_closed), work_date),
            )

    def is_day_closed(self, work_date: str) -> bool:
        row = self.connection.execute(
            "SELECT is_closed FROM working_days WHERE work_date = ?",
            (work_date,),
        ).fetchone()
        return bool(row["is_closed"]) if row else False

    def add_time_slot(self, work_date: str, slot_time: str) -> bool:
        self.add_working_day(work_date)
        try:
            with self.connection:
                self.connection.execute(
                    "INSERT INTO time_slots(work_date, slot_time) VALUES(?, ?)",
                    (work_date, slot_time),
                )
        except sqlite3.IntegrityError:
            return False
        return True

    def delete_time_slot(self, work_date: str, slot_time: str) -> bool:
        booked = self.get_appointment_by_slot(work_date, slot_time)
        if booked:
            return False

        with self.connection:
            cursor = self.connection.execute(
                "DELETE FROM time_slots WHERE work_date = ? AND slot_time = ?",
                (work_date, slot_time),
            )
        return cursor.rowcount > 0

    def get_slots_for_date(self, work_date: str) -> list[dict[str, Any]]:
        rows = self.connection.execute(
            """
            SELECT
                ts.slot_time,
                a.id AS appointment_id,
                a.user_id,
                a.username,
                a.full_name,
                a.phone_number
            FROM time_slots ts
            LEFT JOIN appointments a
                ON a.work_date = ts.work_date
               AND a.slot_time = ts.slot_time
            WHERE ts.work_date = ?
            ORDER BY ts.slot_time
            """,
            (work_date,),
        ).fetchall()
        return [dict(row) for row in rows]

    def get_available_slots(self, work_date: str) -> list[str]:
        rows = self.connection.execute(
            """
            SELECT ts.slot_time
            FROM time_slots ts
            LEFT JOIN appointments a
                ON a.work_date = ts.work_date
               AND a.slot_time = ts.slot_time
            LEFT JOIN working_days wd
                ON wd.work_date = ts.work_date
            WHERE ts.work_date = ?
              AND a.id IS NULL
              AND COALESCE(wd.is_closed, 0) = 0
            ORDER BY ts.slot_time
            """,
            (work_date,),
        ).fetchall()
        return [row["slot_time"] for row in rows]

    def get_available_dates(self, start_date: str, end_date: str) -> set[str]:
        rows = self.connection.execute(
            """
            SELECT DISTINCT ts.work_date
            FROM time_slots ts
            LEFT JOIN appointments a
                ON a.work_date = ts.work_date
               AND a.slot_time = ts.slot_time
            LEFT JOIN working_days wd
                ON wd.work_date = ts.work_date
            WHERE ts.work_date BETWEEN ? AND ?
              AND a.id IS NULL
              AND COALESCE(wd.is_closed, 0) = 0
            """,
            (start_date, end_date),
        ).fetchall()
        return {row["work_date"] for row in rows}

    def get_day_record(self, work_date: str) -> dict[str, Any] | None:
        row = self.connection.execute(
            "SELECT work_date, is_closed FROM working_days WHERE work_date = ?",
            (work_date,),
        ).fetchone()
        return dict(row) if row else None

    def create_appointment(
        self,
        user_id: int,
        username: str | None,
        full_name: str,
        phone_number: str,
        work_date: str,
        slot_time: str,
    ) -> int | None:
        try:
            with self.connection:
                cursor = self.connection.execute(
                    """
                    INSERT INTO appointments(
                        user_id, username, full_name, phone_number,
                        work_date, slot_time, created_at
                    )
                    VALUES(?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        user_id,
                        username,
                        full_name,
                        phone_number,
                        work_date,
                        slot_time,
                        get_now().isoformat(),
                    ),
                )
        except sqlite3.IntegrityError:
            return None
        return int(cursor.lastrowid)

    def get_user_active_booking(self, user_id: int) -> dict[str, Any] | None:
        rows = self.connection.execute(
            """
            SELECT *
            FROM appointments
            WHERE user_id = ?
            ORDER BY work_date, slot_time
            """,
            (user_id,),
        ).fetchall()
        now = get_now()
        for row in rows:
            if combine_datetime(row["work_date"], row["slot_time"]) >= now:
                return dict(row)
        return None

    def get_appointment(self, appointment_id: int) -> dict[str, Any] | None:
        row = self.connection.execute(
            "SELECT * FROM appointments WHERE id = ?",
            (appointment_id,),
        ).fetchone()
        return dict(row) if row else None

    def get_appointment_by_slot(self, work_date: str, slot_time: str) -> dict[str, Any] | None:
        row = self.connection.execute(
            """
            SELECT *
            FROM appointments
            WHERE work_date = ? AND slot_time = ?
            """,
            (work_date, slot_time),
        ).fetchone()
        return dict(row) if row else None

    def cancel_appointment(self, appointment_id: int) -> dict[str, Any] | None:
        appointment = self.get_appointment(appointment_id)
        if not appointment:
            return None

        with self.connection:
            self.connection.execute(
                "DELETE FROM appointments WHERE id = ?",
                (appointment_id,),
            )
        return appointment

    def cancel_user_appointment(self, user_id: int) -> dict[str, Any] | None:
        appointment = self.get_user_active_booking(user_id)
        if not appointment:
            return None
        return self.cancel_appointment(int(appointment["id"]))

    def get_appointments_for_date(self, work_date: str) -> list[dict[str, Any]]:
        rows = self.connection.execute(
            """
            SELECT *
            FROM appointments
            WHERE work_date = ?
            ORDER BY slot_time
            """,
            (work_date,),
        ).fetchall()
        return [dict(row) for row in rows]

    def get_future_appointments(self) -> list[dict[str, Any]]:
        rows = self.connection.execute(
            """
            SELECT *
            FROM appointments
            ORDER BY work_date, slot_time
            """
        ).fetchall()
        now = get_now()
        future_items: list[dict[str, Any]] = []
        for row in rows:
            row_dict = dict(row)
            if combine_datetime(row_dict["work_date"], row_dict["slot_time"]) >= now:
                future_items.append(row_dict)
        return future_items

    def get_schedule_post(self, work_date: str) -> int | None:
        row = self.connection.execute(
            "SELECT message_id FROM schedule_posts WHERE work_date = ?",
            (work_date,),
        ).fetchone()
        return int(row["message_id"]) if row else None

    def save_schedule_post(self, work_date: str, message_id: int) -> None:
        with self.connection:
            self.connection.execute(
                """
                INSERT INTO schedule_posts(work_date, message_id)
                VALUES(?, ?)
                ON CONFLICT(work_date)
                DO UPDATE SET message_id = excluded.message_id
                """,
                (work_date, message_id),
            )

    def delete_schedule_post(self, work_date: str) -> None:
        with self.connection:
            self.connection.execute(
                "DELETE FROM schedule_posts WHERE work_date = ?",
                (work_date,),
            )

    def get_setting(self, key: str) -> str | None:
        row = self.connection.execute(
            "SELECT value FROM app_settings WHERE key = ?",
            (key,),
        ).fetchone()
        return str(row["value"]) if row else None

    def set_setting(self, key: str, value: str) -> None:
        with self.connection:
            self.connection.execute(
                """
                INSERT INTO app_settings(key, value)
                VALUES(?, ?)
                ON CONFLICT(key)
                DO UPDATE SET value = excluded.value
                """,
                (key, value),
            )

    def get_setting_int(self, key: str) -> int | None:
        value = self.get_setting(key)
        if value is None:
            return None
        try:
            return int(value)
        except ValueError:
            return None
