"""Слой работы с SQLite.

Модель данных:
  students   — ученики (имя, ставка за занятие)
  operations — операции: занятие ('lesson') либо оплата ('payment').
               В поле amount_rub хранится ЗНАКОВЫЙ эффект на баланс:
                 payment -> +сумма
                 lesson  -> -(количество × ставка на момент записи)
               Благодаря этому изменение ставки не меняет прошлые записи,
               а удаление операции автоматически пересчитывает баланс.
  users      — chat_id всех, кто запускал бота (кому слать напоминания)
  settings   — единственная строка с настройками алертов
"""
from __future__ import annotations

import sqlite3
from typing import Optional

from .config import config
from .utils import now_iso

_conn: sqlite3.Connection | None = None


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(config.db_path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def conn() -> sqlite3.Connection:
    global _conn
    if _conn is None:
        _conn = _connect()
    return _conn


def init_db() -> None:
    c = conn()
    c.executescript(
        """
        CREATE TABLE IF NOT EXISTS students (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            name       TEXT    NOT NULL,
            rate       INTEGER NOT NULL,
            created_at TEXT    NOT NULL
        );

        CREATE TABLE IF NOT EXISTS operations (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id  INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
            type        TEXT    NOT NULL,            -- 'lesson' | 'payment'
            quantity    INTEGER NOT NULL DEFAULT 0,  -- кол-во занятий (для оплаты 0)
            amount_rub  INTEGER NOT NULL,            -- знаковый эффект на баланс
            occurred_on TEXT    NOT NULL,            -- дата YYYY-MM-DD (Москва)
            created_at  TEXT    NOT NULL
        );

        CREATE TABLE IF NOT EXISTS student_parents (
            student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
            tg_id      INTEGER NOT NULL,
            created_at TEXT    NOT NULL,
            PRIMARY KEY (student_id, tg_id)
        );

        CREATE TABLE IF NOT EXISTS users (
            chat_id    INTEGER PRIMARY KEY,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS settings (
            id            INTEGER PRIMARY KEY CHECK (id = 1),
            alert_enabled INTEGER NOT NULL DEFAULT 1,
            alert_time    TEXT    NOT NULL
        );
        """
    )
    c.execute(
        "INSERT OR IGNORE INTO settings (id, alert_enabled, alert_time) VALUES (1, 1, ?)",
        (config.default_alert_time,),
    )
    c.commit()


# ---------- ученики ----------

def add_student(name: str, rate: int) -> int:
    c = conn()
    cur = c.execute(
        "INSERT INTO students (name, rate, created_at) VALUES (?, ?, ?)",
        (name, rate, now_iso()),
    )
    c.commit()
    return int(cur.lastrowid)


def get_student(student_id: int) -> Optional[sqlite3.Row]:
    return conn().execute(
        "SELECT * FROM students WHERE id = ?", (student_id,)
    ).fetchone()


def list_students() -> list[sqlite3.Row]:
    return conn().execute(
        "SELECT * FROM students ORDER BY name COLLATE NOCASE"
    ).fetchall()


def delete_student(student_id: int) -> None:
    c = conn()
    c.execute("DELETE FROM students WHERE id = ?", (student_id,))
    c.commit()


def update_student_name(student_id: int, name: str) -> None:
    c = conn()
    c.execute("UPDATE students SET name = ? WHERE id = ?", (name, student_id))
    c.commit()


def update_student_rate(student_id: int, rate: int) -> None:
    c = conn()
    c.execute("UPDATE students SET rate = ? WHERE id = ?", (rate, student_id))
    c.commit()


def student_balance(student_id: int) -> int:
    row = conn().execute(
        "SELECT COALESCE(SUM(amount_rub), 0) AS bal FROM operations WHERE student_id = ?",
        (student_id,),
    ).fetchone()
    return int(row["bal"])


# ---------- родители ----------

def add_parent(student_id: int, tg_id: int) -> None:
    c = conn()
    c.execute(
        "INSERT OR IGNORE INTO student_parents (student_id, tg_id, created_at) "
        "VALUES (?, ?, ?)",
        (student_id, tg_id, now_iso()),
    )
    c.commit()


def remove_parent(student_id: int, tg_id: int) -> None:
    c = conn()
    c.execute(
        "DELETE FROM student_parents WHERE student_id = ? AND tg_id = ?",
        (student_id, tg_id),
    )
    c.commit()


def list_parents(student_id: int) -> list[int]:
    rows = conn().execute(
        "SELECT tg_id FROM student_parents WHERE student_id = ? ORDER BY created_at",
        (student_id,),
    ).fetchall()
    return [r["tg_id"] for r in rows]


def students_for_parent(tg_id: int) -> list[sqlite3.Row]:
    return conn().execute(
        """SELECT s.* FROM students s
           JOIN student_parents p ON p.student_id = s.id
           WHERE p.tg_id = ?
           ORDER BY s.name COLLATE NOCASE""",
        (tg_id,),
    ).fetchall()


def is_parent_of(tg_id: int, student_id: int) -> bool:
    row = conn().execute(
        "SELECT 1 FROM student_parents WHERE student_id = ? AND tg_id = ?",
        (student_id, tg_id),
    ).fetchone()
    return row is not None


# ---------- статистика (для экрана родителя) ----------

def payments_total(student_id: int) -> tuple[int, int]:
    """Возвращает (сумма всех оплат, количество оплат)."""
    row = conn().execute(
        """SELECT COALESCE(SUM(amount_rub), 0) AS s, COUNT(*) AS n
           FROM operations WHERE student_id = ? AND type = 'payment'""",
        (student_id,),
    ).fetchone()
    return int(row["s"]), int(row["n"])


def lessons_in_month(student_id: int, year: int, month: int) -> list[sqlite3.Row]:
    """Занятия ученика за указанный месяц (по occurred_on), старые сверху."""
    prefix = f"{year:04d}-{month:02d}"
    return conn().execute(
        """SELECT * FROM operations
           WHERE student_id = ? AND type = 'lesson' AND occurred_on LIKE ?
           ORDER BY occurred_on, id""",
        (student_id, prefix + "%"),
    ).fetchall()


# ---------- операции ----------

def add_operation(
    student_id: int, op_type: str, quantity: int, amount_rub: int, occurred_on: str
) -> int:
    c = conn()
    cur = c.execute(
        """INSERT INTO operations (student_id, type, quantity, amount_rub, occurred_on, created_at)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (student_id, op_type, quantity, amount_rub, occurred_on, now_iso()),
    )
    c.commit()
    return int(cur.lastrowid)


def get_operation(op_id: int) -> Optional[sqlite3.Row]:
    return conn().execute(
        """SELECT o.*, s.name AS student_name, s.rate AS student_rate
           FROM operations o JOIN students s ON s.id = o.student_id
           WHERE o.id = ?""",
        (op_id,),
    ).fetchone()


def delete_operation(op_id: int) -> None:
    c = conn()
    c.execute("DELETE FROM operations WHERE id = ?", (op_id,))
    c.commit()


def count_operations() -> int:
    row = conn().execute("SELECT COUNT(*) AS n FROM operations").fetchone()
    return min(int(row["n"]), config.history_limit)


def list_operations(limit: int, offset: int) -> list[sqlite3.Row]:
    """Последние операции (новые сверху), в пределах history_limit."""
    return conn().execute(
        """SELECT o.*, s.name AS student_name
           FROM operations o JOIN students s ON s.id = o.student_id
           ORDER BY o.id DESC
           LIMIT ? OFFSET ?""",
        (limit, offset),
    ).fetchall()


# ---------- пользователи ----------

def add_user(chat_id: int) -> None:
    c = conn()
    c.execute(
        "INSERT OR IGNORE INTO users (chat_id, created_at) VALUES (?, ?)",
        (chat_id, now_iso()),
    )
    c.commit()


def all_user_ids() -> list[int]:
    return [r["chat_id"] for r in conn().execute("SELECT chat_id FROM users").fetchall()]


# ---------- настройки ----------

def get_settings() -> sqlite3.Row:
    return conn().execute("SELECT * FROM settings WHERE id = 1").fetchone()


def set_alert_enabled(enabled: bool) -> None:
    c = conn()
    c.execute("UPDATE settings SET alert_enabled = ? WHERE id = 1", (1 if enabled else 0,))
    c.commit()


def set_alert_time(time_str: str) -> None:
    c = conn()
    c.execute("UPDATE settings SET alert_time = ? WHERE id = 1", (time_str,))
    c.commit()
