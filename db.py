from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from states import UserState


class Database:
    def __init__(self, db_path: Path):
        self.db_path = db_path
    def get_internal_user_id(self, telegram_user_id: int) -> int | None:
        with self.connect() as conn:
            row = conn.execute(
                'SELECT id FROM users WHERE telegram_user_id = ?',
                (telegram_user_id,),
            ).fetchone()
            return row['id'] if row else None


    def get_survey_export_rows(self) -> list[dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute(
                '''
                SELECT
                    u.telegram_user_id,
                    u.full_name,
                    u.username,
                    u.phone,
                    sr.stage_day,
                    sr.adaptation_score,
                    sr.manager_score,
                    sr.task_clarity_score,
                    sr.improve_text,
                    sr.wants_hr_contact,
                    sr.contact_text,
                    sr.risk_flag,
                    sr.created_at
                FROM survey_responses sr
                JOIN users u ON u.id = sr.user_id
                ORDER BY sr.created_at DESC
                '''
            ).fetchall()

            return [dict(row) for row in rows] 

    def save_survey_response(
        self,
        telegram_user_id: int,
        stage_day: int,
        adaptation_score: int,
        manager_score: int,
        task_clarity_score: int,
        improve_text: str,
        wants_hr_contact: bool,
        contact_text: str | None,
        risk_flag: bool,
    ) -> None:
        with self.connect() as conn:
            user = conn.execute(
                'SELECT id FROM users WHERE telegram_user_id = ?',
                (telegram_user_id,),
            ).fetchone()
            if not user:
                raise ValueError('User not found')

            conn.execute(
                '''
                INSERT OR REPLACE INTO survey_responses
                (user_id, stage_day, adaptation_score, manager_score, task_clarity_score, improve_text, wants_hr_contact, contact_text, risk_flag, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''',
                (
                    user['id'],
                    stage_day,
                    adaptation_score,
                    manager_score,
                    task_clarity_score,
                    improve_text,
                    1 if wants_hr_contact else 0,
                    contact_text,
                    1 if risk_flag else 0,
                    self._now(),
                ),
            )

    def has_survey_response_for_stage(self, telegram_user_id: int, stage_day: int) -> bool:
        with self.connect() as conn:
            row = conn.execute(
                '''
                SELECT sr.id
                FROM survey_responses sr
                JOIN users u ON u.id = sr.user_id
                WHERE u.telegram_user_id = ? AND sr.stage_day = ?
                ''',
                (telegram_user_id, stage_day),
            ).fetchone()
            return row is not None

    def has_survey_notification(self, telegram_user_id: int, stage_day: int) -> bool:
        with self.connect() as conn:
            row = conn.execute(
                '''
                SELECT sn.id
                FROM survey_notifications sn
                JOIN users u ON u.id = sn.user_id
                WHERE u.telegram_user_id = ? AND sn.stage_day = ?
                ''',
                (telegram_user_id, stage_day),
            ).fetchone()
            return row is not None

    def save_survey_notification(self, telegram_user_id: int, stage_day: int) -> None:
        with self.connect() as conn:
            user = conn.execute(
                'SELECT id FROM users WHERE telegram_user_id = ?',
                (telegram_user_id,),
            ).fetchone()
            if not user:
                raise ValueError('User not found')

            conn.execute(
                '''
                INSERT OR IGNORE INTO survey_notifications (user_id, stage_day, sent_at)
                VALUES (?, ?, ?)
                ''',
                (user['id'], stage_day, self._now()),
            )

    def get_first_incomplete_survey_stage(self, telegram_user_id: int, ignore_due_date: bool = False) -> int | None:
        stages = (30, 60, 90)
        row = self.get_user_by_telegram_id(telegram_user_id)
        if not row:
            return None

        created_at = datetime.fromisoformat(row['created_at'])
        now = datetime.now(timezone.utc)

        for stage in stages:
            if self.has_survey_response_for_stage(telegram_user_id, stage):
                continue
            if ignore_due_date:
                return stage
            if (now - created_at).days >= stage:
                return stage
        return None

    def get_due_survey_targets(self) -> list[dict[str, Any]]:
        targets: list[dict[str, Any]] = []
        stages = (30, 60, 90)

        with self.connect() as conn:
            rows = conn.execute(
                '''
                SELECT telegram_user_id, full_name, created_at, phone
                FROM users
                WHERE phone IS NOT NULL
                '''
            ).fetchall()

        now = datetime.now(timezone.utc)

        for row in rows:
            telegram_user_id = row['telegram_user_id']
            created_at = datetime.fromisoformat(row['created_at'])

            for stage in stages:
                if (now - created_at).days < stage:
                    continue
                if self.has_survey_response_for_stage(telegram_user_id, stage):
                    continue
                if self.has_survey_notification(telegram_user_id, stage):
                    continue

                targets.append(
                    {
                        'telegram_user_id': telegram_user_id,
                        'full_name': row['full_name'],
                        'stage_day': stage,
                    }
                )
                break

        return targets
    @contextmanager
    def connect(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def init(self) -> None:
        with self.connect() as conn:
            conn.executescript(
                '''
                CREATE TABLE IF NOT EXISTS survey_responses (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    stage_day INTEGER NOT NULL,
                    adaptation_score INTEGER NOT NULL,
                    manager_score INTEGER NOT NULL,
                    task_clarity_score INTEGER NOT NULL,
                    improve_text TEXT,
                    wants_hr_contact INTEGER NOT NULL DEFAULT 0,
                    contact_text TEXT,
                    risk_flag INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL,
                    UNIQUE(user_id, stage_day),
                    FOREIGN KEY(user_id) REFERENCES users(id)
                );

                CREATE TABLE IF NOT EXISTS survey_notifications (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    stage_day INTEGER NOT NULL,
                    sent_at TEXT NOT NULL,
                    UNIQUE(user_id, stage_day),
                    FOREIGN KEY(user_id) REFERENCES users(id)
                );

                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    telegram_user_id INTEGER NOT NULL UNIQUE,
                    full_name TEXT,
                    username TEXT,
                    phone TEXT,
                    created_at TEXT NOT NULL,
                    current_state TEXT NOT NULL,
                    current_request_type TEXT,
                    temp_request_type TEXT
                );

                CREATE TABLE IF NOT EXISTS requests (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    type TEXT NOT NULL,
                    text TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY(user_id) REFERENCES users(id)
                );

                CREATE TABLE IF NOT EXISTS errors (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    text TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY(user_id) REFERENCES users(id)
                );

                CREATE TABLE IF NOT EXISTS employee_questions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    question_text TEXT NOT NULL,
                    category TEXT,
                    answer_text TEXT,
                    status TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY(user_id) REFERENCES users(id)
                );

                -- 🔥 НОВАЯ ТАБЛИЦА ДЛЯ ДОКУМЕНТОВ
                CREATE TABLE IF NOT EXISTS temp_data (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    key TEXT,
                    value TEXT
                );
                '''
            )

            self._ensure_column(conn, 'users', 'temp_request_type', 'TEXT')

    @staticmethod
    def _ensure_column(conn: sqlite3.Connection, table: str, column: str, column_type: str) -> None:
        columns = {row['name'] for row in conn.execute(f'PRAGMA table_info({table})').fetchall()}
        if column not in columns:
            conn.execute(f'ALTER TABLE {table} ADD COLUMN {column} {column_type}')

    @staticmethod
    def _now() -> str:
        return datetime.now(timezone.utc).isoformat()

    def get_or_create_user(self, telegram_user_id: int, username: str | None, full_name: str | None) -> sqlite3.Row:
        with self.connect() as conn:
            row = conn.execute('SELECT * FROM users WHERE telegram_user_id = ?', (telegram_user_id,)).fetchone()
            if row:
                return row

            created_at = self._now()

            conn.execute(
                '''
                INSERT INTO users (telegram_user_id, full_name, username, phone, created_at, current_state, current_request_type, temp_request_type)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ''',
                (
                    telegram_user_id,
                    full_name,
                    username,
                    None,
                    created_at,
                    UserState.WAITING_FOR_CONTACT.value,
                    None,
                    None,
                ),
            )

            return conn.execute('SELECT * FROM users WHERE telegram_user_id = ?', (telegram_user_id,)).fetchone()

    def get_user_by_telegram_id(self, telegram_user_id: int) -> sqlite3.Row | None:
        with self.connect() as conn:
            return conn.execute('SELECT * FROM users WHERE telegram_user_id = ?', (telegram_user_id,)).fetchone()

    def update_user_contact(self, telegram_user_id: int, full_name: str | None, username: str | None, phone: str) -> None:
        with self.connect() as conn:
            conn.execute(
                '''
                UPDATE users
                SET full_name = ?, username = ?, phone = ?, current_state = ?, current_request_type = NULL, temp_request_type = NULL
                WHERE telegram_user_id = ?
                ''',
                (full_name, username, phone, UserState.AFTER_CONTACT.value, telegram_user_id),
            )

    def update_user_state(self, telegram_user_id: int, state: UserState, request_type: str | None = None) -> None:
        with self.connect() as conn:
            if request_type is None:
                conn.execute(
                    'UPDATE users SET current_state = ? WHERE telegram_user_id = ?',
                    (state.value, telegram_user_id),
                )
            else:
                conn.execute(
                    'UPDATE users SET current_state = ?, current_request_type = ? WHERE telegram_user_id = ?',
                    (state.value, request_type, telegram_user_id),
                )

    def save_request(self, telegram_user_id: int, request_type: str, text: str) -> None:
        with self.connect() as conn:
            user = conn.execute('SELECT id FROM users WHERE telegram_user_id = ?', (telegram_user_id,)).fetchone()
            if not user:
                raise ValueError('User not found')

            conn.execute(
                'INSERT INTO requests (user_id, type, text, created_at) VALUES (?, ?, ?, ?)',
                (user['id'], request_type, text, self._now()),
            )

    def save_error(self, telegram_user_id: int, text: str) -> None:
        with self.connect() as conn:
            user = conn.execute('SELECT id FROM users WHERE telegram_user_id = ?', (telegram_user_id,)).fetchone()
            if not user:
                raise ValueError('User not found')

            conn.execute(
                'INSERT INTO errors (user_id, text, created_at) VALUES (?, ?, ?)',
                (user['id'], text, self._now()),
            )

    def save_employee_question(
        self,
        telegram_user_id: int,
        question_text: str,
        category: str | None,
        answer_text: str | None,
        status: str,
    ) -> None:
        with self.connect() as conn:
            user = conn.execute('SELECT id FROM users WHERE telegram_user_id = ?', (telegram_user_id,)).fetchone()
            if not user:
                raise ValueError('User not found')

            conn.execute(
                '''
                INSERT INTO employee_questions (user_id, question_text, category, answer_text, status, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                ''',
                (user['id'], question_text, category, answer_text, status, self._now()),
            )

    def user_has_contact(self, telegram_user_id: int) -> bool:
        row = self.get_user_by_telegram_id(telegram_user_id)
        return bool(row and row['phone'])

    def get_user_state(self, telegram_user_id: int) -> UserState | None:
        row = self.get_user_by_telegram_id(telegram_user_id)
        if not row:
            return None
        return UserState(row['current_state'])

    def get_current_request_type(self, telegram_user_id: int) -> str | None:
        row = self.get_user_by_telegram_id(telegram_user_id)
        if not row:
            return None
        return row['current_request_type']

    def clear_temp_request_type(self, telegram_user_id: int) -> None:
        with self.connect() as conn:
            conn.execute(
                'UPDATE users SET current_request_type = NULL WHERE telegram_user_id = ?',
                (telegram_user_id,),
            )

    def save_temp_kb_question(self, telegram_user_id: int, question_text: str) -> None:
        with self.connect() as conn:
            conn.execute(
                'UPDATE users SET temp_request_type = ? WHERE telegram_user_id = ?',
                (question_text, telegram_user_id),
            )

    def get_temp_kb_question(self, telegram_user_id: int) -> str | None:
        row = self.get_user_by_telegram_id(telegram_user_id)
        if not row:
            return None
        return row['temp_request_type']

    def clear_temp_kb_question(self, telegram_user_id: int) -> None:
        with self.connect() as conn:
            conn.execute(
                'UPDATE users SET temp_request_type = NULL WHERE telegram_user_id = ?',
                (telegram_user_id,),
            )

    # =========================
    # 🔥 НОВЫЕ МЕТОДЫ ДЛЯ ДОКУМЕНТОВ
    # =========================

    def save_temp_data(self, telegram_user_id: int, key: str, value: str):
        with self.connect() as conn:
            conn.execute(
                "INSERT INTO temp_data (user_id, key, value) VALUES (?, ?, ?)",
                (telegram_user_id, key, value),
            )

    def get_temp_data(self, telegram_user_id: int, key: str):
        with self.connect() as conn:
            row = conn.execute(
                "SELECT value FROM temp_data WHERE user_id = ? AND key = ? ORDER BY id DESC LIMIT 1",
                (telegram_user_id, key),
            ).fetchone()

            return row[0] if row else None

    def to_dict(self, row: sqlite3.Row | None) -> dict[str, Any] | None:
        if row is None:
            return None
        return dict(row)