# bot/gift/db.py
"""База данных для подарочных сертификатов."""
import sqlite3
from datetime import date

from bot.config import DB_PATH


def init_gift_db():
    """Инициализирует таблицу подарочных сертификатов."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS gift_certificates (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            code TEXT UNIQUE NOT NULL,
            amount REAL NOT NULL,
            recipient_name TEXT,
            issuer_name TEXT,
            issue_date DATE DEFAULT CURRENT_DATE,
            expiry_date DATE,
            status TEXT DEFAULT 'active',
            used_date DATE,
            booking_id TEXT,
            client_phone TEXT,
            client_email TEXT,
            created_by INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cursor.execute("CREATE INDEX IF NOT EXISTS idx_gift_code ON gift_certificates(code)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_gift_status ON gift_certificates(status)")

    conn.commit()
    conn.close()


def save_certificate(code: str, amount: int, recipient_name: str, issuer_name: str,
                      expiry_date: date, created_by: int, client_phone: str = None,
                      client_email: str = None) -> int:
    """Сохраняет сертификат в БД."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO gift_certificates
        (code, amount, recipient_name, issuer_name, expiry_date, created_by, client_phone, client_email)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (code, amount, recipient_name, issuer_name, expiry_date.isoformat(),
          created_by, client_phone, client_email))

    cert_id = cursor.lastrowid
    conn.commit()
    conn.close()

    return cert_id


def get_certificate_by_code(code: str) -> dict:
    """Получает сертификат по коду."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM gift_certificates WHERE code = ?", (code,))
    row = cursor.fetchone()
    conn.close()

    return dict(row) if row else None


def activate_certificate(code: str, booking_id: str = None) -> bool:
    """Активирует сертификат (помечает как использованный)."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("""
        UPDATE gift_certificates
        SET status = 'used', used_date = ?, booking_id = ?
        WHERE code = ? AND status = 'active'
    """, (date.today().isoformat(), booking_id, code))

    updated = cursor.rowcount
    conn.commit()
    conn.close()

    return updated > 0


def get_certificates_list(status: str = None, limit: int = 20) -> list:
    """Получает список сертификатов."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    if status:
        cursor.execute("""
            SELECT * FROM gift_certificates
            WHERE status = ?
            ORDER BY created_at DESC
            LIMIT ?
        """, (status, limit))
    else:
        cursor.execute("""
            SELECT * FROM gift_certificates
            ORDER BY created_at DESC
            LIMIT ?
        """, (limit,))

    rows = cursor.fetchall()
    conn.close()

    return [dict(row) for row in rows]


def get_certificates_count_by_date(target_date: date) -> tuple:
    """Возвращает (количество, сумма) сертификатов, выданных в указанную дату."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute(
        "SELECT COUNT(*), COALESCE(SUM(amount), 0) FROM gift_certificates WHERE issue_date = ?",
        (target_date.isoformat(),)
    )
    count, total = cursor.fetchone()
    conn.close()

    return count, total
