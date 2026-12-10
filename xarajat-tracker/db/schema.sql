-- PostgreSQL sxemasi (docker-compose uni birinchi ishga tushishda avtomatik bajaradi).
-- Eslatma: 1-qadamdagi ENUM turlari o'rniga VARCHAR + CHECK ishlatilgan: shunda
-- bir xil model PostgreSQL'da ham, testlardagi SQLite'da ham ishlaydi.

CREATE TABLE IF NOT EXISTS users (
    id            UUID PRIMARY KEY,
    telegram_id   BIGINT UNIQUE NOT NULL,
    full_name     TEXT,
    base_currency VARCHAR(3) NOT NULL DEFAULT 'UZS',
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS link_codes (
    code       VARCHAR(6) PRIMARY KEY,
    user_id    UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    expires_at TIMESTAMPTZ NOT NULL,
    used_at    TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS refresh_tokens (
    id          UUID PRIMARY KEY,
    user_id     UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    token_hash  TEXT NOT NULL UNIQUE,
    device_name TEXT,
    expires_at  TIMESTAMPTZ NOT NULL,
    revoked_at  TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS accounts (
    id              UUID PRIMARY KEY,
    user_id         UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    type            VARCHAR(10) NOT NULL CHECK (type IN ('naqd','karta')),
    name            TEXT NOT NULL,
    currency        VARCHAR(3) NOT NULL DEFAULT 'UZS',
    opening_balance NUMERIC(18,2) NOT NULL DEFAULT 0,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    deleted_at      TIMESTAMPTZ,
    UNIQUE (user_id, type, currency)
);

CREATE TABLE IF NOT EXISTS categories (
    id         UUID PRIMARY KEY,
    user_id    UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    slug       VARCHAR(40) NOT NULL,
    name       TEXT NOT NULL,
    kind       VARCHAR(10) NOT NULL CHECK (kind IN ('expense','income','both')),
    icon       TEXT,
    color      TEXT,
    is_default BOOLEAN NOT NULL DEFAULT false,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    deleted_at TIMESTAMPTZ,
    UNIQUE (user_id, slug)
);

CREATE TABLE IF NOT EXISTS transactions (
    id          UUID PRIMARY KEY,
    user_id     UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    account_id  UUID NOT NULL REFERENCES accounts(id),
    category_id UUID NOT NULL REFERENCES categories(id),
    type        VARCHAR(10) NOT NULL CHECK (type IN ('expense','income')),
    amount      NUMERIC(18,2) NOT NULL CHECK (amount > 0),
    currency    VARCHAR(3) NOT NULL DEFAULT 'UZS',
    note        TEXT,
    raw_text    TEXT,
    source      VARCHAR(3) NOT NULL DEFAULT 'app' CHECK (source IN ('app','bot')),
    occurred_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    deleted_at  TIMESTAMPTZ
);

CREATE INDEX IF NOT EXISTS idx_tx_user_date ON transactions (user_id, occurred_at DESC);
CREATE INDEX IF NOT EXISTS idx_tx_sync      ON transactions (user_id, updated_at);
CREATE INDEX IF NOT EXISTS idx_tx_user_cat  ON transactions (user_id, category_id) WHERE deleted_at IS NULL;
CREATE INDEX IF NOT EXISTS idx_tx_user_acc  ON transactions (user_id, account_id)  WHERE deleted_at IS NULL;
