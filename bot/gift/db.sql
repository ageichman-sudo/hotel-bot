-- bot/gift/db.sql
-- Таблица для подарочных сертификатов

CREATE TABLE IF NOT EXISTS gift_certificates (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT UNIQUE NOT NULL,        -- Уникальный код (6 символов)
    amount REAL NOT NULL,             -- Номинал в рублях
    recipient_name TEXT,              -- Имя получателя
    issuer_name TEXT,                 -- Кто выдал
    issue_date DATE DEFAULT CURRENT_DATE,
    expiry_date DATE,                 -- Срок действия
    status TEXT DEFAULT 'active',     -- active/used/expired/cancelled
    used_date DATE,                   -- Когда активирован
    booking_id TEXT,                  -- ID бронирования (если использован)
    client_phone TEXT,                -- Телефон клиента
    client_email TEXT,                -- Email клиента
    created_by INTEGER,               -- user_id создавшего сертификат
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Индекс для быстрого поиска по коду
CREATE INDEX IF NOT EXISTS idx_gift_certificates_code ON gift_certificates(code);

-- Индекс для поиска по статусу
CREATE INDEX IF NOT EXISTS idx_gift_certificates_status ON gift_certificates(status);
