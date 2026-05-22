-- =====================================================
-- Схема базы данных для системы учёта рекламы телекомпании
-- Версия: 1.0
-- Дата: 2026-05-22
-- =====================================================

-- =====================================================
-- 1. Таблица пользователей (users)
-- =====================================================
CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    username TEXT UNIQUE NOT NULL,
    password TEXT NOT NULL,
    full_name TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('director', 'manager', 'agent', 'client')),
    phone TEXT DEFAULT '',
    contact_person TEXT DEFAULT ''
);

-- =====================================================
-- 2. Таблица компаний заказчиков (companies)
-- =====================================================
CREATE TABLE IF NOT EXISTS companies (
    id SERIAL PRIMARY KEY,
    user_id INTEGER UNIQUE NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    company_name TEXT NOT NULL,
    bank_details TEXT NOT NULL,
    phone TEXT DEFAULT '',
    contact_person TEXT DEFAULT ''
);

-- =====================================================
-- 3. Таблица передач (programs)
-- =====================================================
CREATE TABLE IF NOT EXISTS programs (
    id SERIAL PRIMARY KEY,
    title TEXT NOT NULL,
    air_date TEXT NOT NULL,
    air_time TEXT NOT NULL,
    dur_minutes INTEGER NOT NULL,
    rating NUMERIC(4,2) NOT NULL DEFAULT 1.0,
    status TEXT NOT NULL DEFAULT 'planned' CHECK (status IN ('planned', 'canceled', 'replaced'))
);

-- =====================================================
-- 4. Таблица цен на рекламу (prices)
-- =====================================================
CREATE TABLE IF NOT EXISTS prices (
    id SERIAL PRIMARY KEY,
    prog_id INTEGER UNIQUE NOT NULL REFERENCES programs(id) ON DELETE CASCADE,
    price_per_min NUMERIC(12,2) NOT NULL,
    note TEXT,
    updated_at TEXT NOT NULL
);

-- =====================================================
-- 5. Таблица ставок агентов (agent_rates)
-- =====================================================
CREATE TABLE IF NOT EXISTS agent_rates (
    id SERIAL PRIMARY KEY,
    agent_id INTEGER UNIQUE NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    comm_percent NUMERIC(5,2) NOT NULL DEFAULT 7.5
);

-- =====================================================
-- 6. Таблица заявок на рекламу (requests)
-- =====================================================
CREATE TABLE IF NOT EXISTS requests (
    id SERIAL PRIMARY KEY,
    company_id INTEGER NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
    prog_id INTEGER NOT NULL REFERENCES programs(id) ON DELETE CASCADE,
    ad_dur INTEGER NOT NULL,
    req_date TEXT NOT NULL,
    air_date TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'new' CHECK (
        status IN ('new', 'ag_approved', 'man_approved', 'invoiced', 'canceled')
    ),
    assigned_agent INTEGER REFERENCES users(id) ON DELETE SET NULL,
    ag_approved INTEGER NOT NULL DEFAULT 0 CHECK (ag_approved IN (0, 1)),
    man_approved INTEGER NOT NULL DEFAULT 0 CHECK (man_approved IN (0, 1)),
    total_cost NUMERIC(14,2) DEFAULT 0,
    notes TEXT DEFAULT ''
);

-- =====================================================
-- 7. Таблица счетов (invoices)
-- =====================================================
CREATE TABLE IF NOT EXISTS invoices (
    id SERIAL PRIMARY KEY,
    req_id INTEGER UNIQUE NOT NULL REFERENCES requests(id) ON DELETE CASCADE,
    manager_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    amount NUMERIC(14,2) NOT NULL,
    created_at TEXT NOT NULL,
    due_date TEXT NOT NULL,
    paid INTEGER NOT NULL DEFAULT 0 CHECK (paid IN (0, 1)),
    paid_at TEXT
);

-- =====================================================
-- Индексы для оптимизации запросов
-- =====================================================
CREATE INDEX IF NOT EXISTS idx_users_role ON users(role);
CREATE INDEX IF NOT EXISTS idx_users_username ON users(username);
CREATE INDEX IF NOT EXISTS idx_companies_user_id ON companies(user_id);
CREATE INDEX IF NOT EXISTS idx_programs_status ON programs(status);
CREATE INDEX IF NOT EXISTS idx_programs_air_date ON programs(air_date);
CREATE INDEX IF NOT EXISTS idx_requests_status ON requests(status);
CREATE INDEX IF NOT EXISTS idx_requests_prog_id ON requests(prog_id);
CREATE INDEX IF NOT EXISTS idx_requests_company_id ON requests(company_id);
CREATE INDEX IF NOT EXISTS idx_invoices_req_id ON invoices(req_id);
CREATE INDEX IF NOT EXISTS idx_invoices_paid ON invoices(paid);

-- =====================================================
-- Демо-данные (для SQLite)
-- =====================================================
-- Для PostgreSQL демо-данные добавляются через seed_data()