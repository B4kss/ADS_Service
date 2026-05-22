import sqlite3
from datetime import datetime
from typing import List, Dict, Any, Optional

from backend.config import DB_FILE
from backend.models import Role, ProgramStatus, RequestStatus

class Database:
    def __init__(self, path=DB_FILE):
        self.path = path
        self.conn = sqlite3.connect(self.path)
        self.conn.row_factory = sqlite3.Row
        self._migrate_legacy_schema()
        self.create_tables()
        self.seed_data()

    def delete_user(self, user_id: int) -> bool:
        try:
            # Сначала удаляем связанные данные (из-за внешних ключей)
            # 1. Удаляем счета
            self.execute("DELETE FROM invoices WHERE req_id IN (SELECT id FROM requests WHERE company_id IN (SELECT id FROM companies WHERE user_id=?))", (user_id,))
            # 2. Удаляем заявки
            self.execute("DELETE FROM requests WHERE company_id IN (SELECT id FROM companies WHERE user_id=?)", (user_id,))
            # 3. Удаляем компанию (для клиентов)
            self.execute("DELETE FROM companies WHERE user_id=?", (user_id,))
            # 4. Удаляем ставку агента (для агентов)
            self.execute("DELETE FROM agent_rates WHERE agent_id=?", (user_id,))
            # 5. Удаляем пользователя
            self.execute("DELETE FROM users WHERE id=?", (user_id,))
            return True
        except Exception as e:
            print(f"Ошибка удаления пользователя: {e}")
            return False    

    def execute(self, query, params=()):
        cur = self.conn.cursor()
        cur.execute(query, params)
        self.conn.commit()
        return cur

    def fetchall(self, query, params=()):
        return self.execute(query, params).fetchall()

    def fetchone(self, query, params=()):
        return self.execute(query, params).fetchone()

    def _migrate_legacy_schema(self):
        """Удаляет старые таблицы, если БД создана по прежней схеме."""
        info = self.conn.execute("PRAGMA table_info(programs)").fetchall()
        if not info:
            return
        col_names = {row[1] for row in info}
        if "dur_minutes" in col_names:
            return
        for table in (
            "invoices",
            "requests",
            "ad_requests",
            "prices",
            "pricing",
            "agent_rates",
            "programs",
            "companies",
            "users",
        ):
            self.conn.execute(f"DROP TABLE IF EXISTS {table}")
        self.conn.commit()

    def create_tables(self):
        self.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                full_name TEXT NOT NULL,
                role TEXT NOT NULL,
                phone TEXT DEFAULT '',
                contact_person TEXT DEFAULT ''
            )
            """
        )

        self.execute(
            """
            CREATE TABLE IF NOT EXISTS companies (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER UNIQUE NOT NULL,
                company_name TEXT NOT NULL,
                bank_details TEXT NOT NULL,
                phone TEXT DEFAULT '',
                contact_person TEXT DEFAULT '',
                FOREIGN KEY(user_id) REFERENCES users(id)
            )
            """
        )

        self.execute(
            """
            CREATE TABLE IF NOT EXISTS programs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                air_date TEXT NOT NULL,
                air_time TEXT NOT NULL,
                dur_minutes INTEGER NOT NULL,
                rating REAL NOT NULL DEFAULT 1.0,
                status TEXT NOT NULL DEFAULT 'planned'
            )
            """
        )

        self.execute(
            """
            CREATE TABLE IF NOT EXISTS prices (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                prog_id INTEGER UNIQUE NOT NULL,
                price_per_min REAL NOT NULL,
                note TEXT,
                updated_at TEXT NOT NULL,
                FOREIGN KEY(prog_id) REFERENCES programs(id)
            )
            """
        )

        self.execute(
            """
            CREATE TABLE IF NOT EXISTS agent_rates (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                agent_id INTEGER UNIQUE NOT NULL,
                comm_percent REAL NOT NULL DEFAULT 7.5,
                FOREIGN KEY(agent_id) REFERENCES users(id)
            )
            """
        )

        self.execute(
            """
            CREATE TABLE IF NOT EXISTS requests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                company_id INTEGER NOT NULL,
                prog_id INTEGER NOT NULL,
                ad_dur INTEGER NOT NULL,
                req_date TEXT NOT NULL,
                air_date TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'new',
                assigned_agent INTEGER,
                ag_approved INTEGER NOT NULL DEFAULT 0,
                man_approved INTEGER NOT NULL DEFAULT 0,
                total_cost REAL DEFAULT 0,
                notes TEXT DEFAULT '',
                FOREIGN KEY(company_id) REFERENCES companies(id),
                FOREIGN KEY(prog_id) REFERENCES programs(id),
                FOREIGN KEY(assigned_agent) REFERENCES users(id)
            )
            """
        )

        self.execute(
            """
            CREATE TABLE IF NOT EXISTS invoices (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                req_id INTEGER UNIQUE NOT NULL,
                manager_id INTEGER NOT NULL,
                amount REAL NOT NULL,
                created_at TEXT NOT NULL,
                due_date TEXT NOT NULL,
                paid INTEGER NOT NULL DEFAULT 0,
                paid_at TEXT,
                FOREIGN KEY(req_id) REFERENCES requests(id),
                FOREIGN KEY(manager_id) REFERENCES users(id)
            )
            """
        )

    def seed_data(self):
        existing = self.fetchone("SELECT COUNT(*) as c FROM users")
        if existing["c"] > 0:
            return

        users = [
            ("director", "director123", "Ирина Макарова", "director", "", ""),
            ("manager", "manager123", "Павел Миронов", "manager", "", ""),
            ("agent", "agent123", "Алексей Орлов", "agent", "+7-900-111-22-33", ""),
            ("client", "client123", "ООО Вектор", "client", "+7-900-555-66-77", "Смирнов Д.А."),
        ]
        for u in users:
            self.execute(
                "INSERT INTO users(username,password,full_name,role,phone,contact_person) VALUES(?,?,?,?,?,?)",
                u,
            )

        client_user = self.fetchone("SELECT id FROM users WHERE username='client'")
        self.execute(
            """
            INSERT INTO companies(user_id, company_name, bank_details, phone, contact_person)
            VALUES(?,?,?,?,?)
            """,
            (
                client_user["id"],
                "ООО Вектор",
                "Р/с 40702810..., БИК 044525225, ПАО Банк",
                "+7-900-555-66-77",
                "Смирнов Д.А.",
            ),
        )

        programs = [
            ("Новости 24", "2026-04-01", "19:00", 60, 8.4, "planned"),
            ("Спорт Сегодня", "2026-04-01", "21:00", 45, 7.1, "planned"),
            ("Вечернее Шоу", "2026-04-02", "20:30", 50, 9.0, "planned"),
        ]
        for p in programs:
            cur = self.execute(
                """
                INSERT INTO programs(title, air_date, air_time, dur_minutes, rating, status)
                VALUES(?,?,?,?,?,?)
                """,
                p,
            )
            prog_id = cur.lastrowid
            self.execute(
                """
                INSERT INTO prices(prog_id, price_per_min, note, updated_at)
                VALUES(?,?,?,?)
                """,
                (
                    prog_id,
                    13000 + p[4] * 2000,
                    "Базовый расчет по рейтингу",
                    datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                ),
            )

        agent = self.fetchone("SELECT id FROM users WHERE role='agent'")
        self.execute(
            "INSERT INTO agent_rates(agent_id, comm_percent) VALUES(?,?)",
            (agent["id"], 8.5),
        )

    def authenticate(self, username, password):
        return self.fetchone(
            "SELECT * FROM users WHERE username=? AND password=?",
            (username, password),
        )

    def register_user(self, username, password, full_name, role, phone=None, contact_person=None):
        cur = self.execute(
            """
            INSERT INTO users(username,password,full_name,role,phone,contact_person)
            VALUES(?,?,?,?,?,?)
            """,
            (username, password, full_name, role, phone or "", contact_person or ""),
        )
        return cur.lastrowid

    def register_client_user(self, username, password, full_name, company_name, bank_details, phone, contact_person):
        cur = self.execute(
            """
            INSERT INTO users(username,password,full_name,role,phone,contact_person)
            VALUES(?,?,?,?,?,?)
            """,
            (username, password, full_name, "client", phone, contact_person),
        )
        uid = cur.lastrowid
        self.execute(
            """
            INSERT INTO companies(user_id,company_name,bank_details,phone,contact_person)
            VALUES(?,?,?,?,?)
            """,
            (uid, company_name, bank_details, phone, contact_person),
        )
        return uid

    def get_company_by_user(self, user_id):
        return self.fetchone("SELECT * FROM companies WHERE user_id=?", (user_id,))

    def get_programs(self):
        """Получение списка программ с ценами"""
        return self.fetchall(
            """
            SELECT p.*, COALESCE(pr.price_per_min, 0) AS price_per_min
            FROM programs p
            LEFT JOIN prices pr ON pr.prog_id = p.id
            ORDER BY p.air_date, p.air_time
            """
        )