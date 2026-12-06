-- Автосервис ақпараттық жүйесінің ДҚ схемасы (қайталап орындауға болады)
CREATE TABLE IF NOT EXISTS clients (
    id         SERIAL PRIMARY KEY,
    full_name  TEXT NOT NULL CHECK (length(trim(full_name)) > 0),
    phone      TEXT NOT NULL UNIQUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS cars (
    id        SERIAL PRIMARY KEY,
    client_id INTEGER NOT NULL REFERENCES clients(id) ON DELETE CASCADE,
    plate     TEXT NOT NULL UNIQUE,
    make      TEXT NOT NULL,
    model     TEXT NOT NULL,
    year      INTEGER NOT NULL CHECK (year BETWEEN 1950 AND 2100)
);

CREATE TABLE IF NOT EXISTS mechanics (
    id          SERIAL PRIMARY KEY,
    full_name   TEXT NOT NULL,
    hourly_rate NUMERIC(10, 2) NOT NULL CHECK (hourly_rate > 0)
);

CREATE TABLE IF NOT EXISTS services (
    id         SERIAL PRIMARY KEY,
    name       TEXT NOT NULL UNIQUE,
    norm_hours NUMERIC(5, 2) NOT NULL CHECK (norm_hours > 0)
);

CREATE TABLE IF NOT EXISTS orders (
    id          SERIAL PRIMARY KEY,
    car_id      INTEGER NOT NULL REFERENCES cars(id) ON DELETE CASCADE,
    mechanic_id INTEGER REFERENCES mechanics(id) ON DELETE SET NULL,
    status      TEXT NOT NULL DEFAULT 'new'
                CHECK (status IN ('new', 'in_progress', 'done', 'cancelled')),
    urgent      BOOLEAN NOT NULL DEFAULT FALSE,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    closed_at   TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS order_items (
    id         SERIAL PRIMARY KEY,
    order_id   INTEGER NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
    service_id INTEGER NOT NULL REFERENCES services(id),
    qty        INTEGER NOT NULL DEFAULT 1 CHECK (qty >= 1),
    parts_cost NUMERIC(12, 2) NOT NULL DEFAULT 0 CHECK (parts_cost >= 0)
);

-- Қызметтер прайсы (бастапқы деректер)
INSERT INTO services (name, norm_hours) VALUES
    ('Мұнайды ауыстыру', 0.50),
    ('Компьютерлік диагностика', 1.00),
    ('Тежегіш қалыптарын ауыстыру', 1.50),
    ('ГРМ белдігін ауыстыру', 4.00),
    ('Дөңгелектерді түйістіру', 1.00),
    ('Шамдарды ауыстыру', 0.70),
    ('Шиномонтаж', 1.00)
ON CONFLICT (name) DO NOTHING;
