"""
PostgreSQL backend с тем же публичным API, что и Database.
"""

from datetime import datetime

try:
    import psycopg  # type: ignore
    from psycopg.rows import dict_row  # type: ignore
except Exception:
    psycopg = None
    dict_row = None


class PostgresDatabase:
    def __init__(self, dsn: str):
        if psycopg is None:
            raise ImportError("Установи psycopg: pip install psycopg[binary]")
        self.conn = psycopg.connect(dsn, row_factory=dict_row)

    @staticmethod
    def _q(sql: str) -> str:
        return sql.replace("?", "%s")

    def execute(self, query, params=()):
        with self.conn.cursor() as cur:
            cur.execute(self._q(query), params)
            self.conn.commit()
            return cur

    def fetchall(self, query, params=()):
        with self.conn.cursor() as cur:
            cur.execute(self._q(query), params)
            return cur.fetchall()

    def fetchone(self, query, params=()):
        with self.conn.cursor() as cur:
            cur.execute(self._q(query), params)
            return cur.fetchone()

    def authenticate(self, username, password):
        return self.fetchone(
            "SELECT * FROM users WHERE username=? AND password=?",
            (username, password),
        )

    def register_user(self, username, password, full_name, role, phone=None, contact_person=None):
        row = self.fetchone(
            """
            INSERT INTO users(username, password, full_name, role, phone, contact_person)
            VALUES(%s, %s, %s, %s, %s, %s)
            RETURNING id
            """,
            (username, password, full_name, role, phone or "", contact_person or ""),
        )
        return row["id"]

    def register_client_user(self, username, password, full_name, company_name, bank_details, phone, contact_person):
        uid = self.register_user(username, password, full_name, "client", phone, contact_person)
        self.execute(
            """
            INSERT INTO companies(user_id, company_name, bank_details, phone, contact_person)
            VALUES(%s, %s, %s, %s, %s)
            """,
            (uid, company_name, bank_details, phone, contact_person),
        )
        return uid

    def get_company_by_user(self, user_id):
        return self.fetchone("SELECT * FROM companies WHERE user_id=?", (user_id,))

    def get_programs(self):
        return self.fetchall(
            """
            SELECT p.*, COALESCE(pr.price_per_min, 0) AS price_per_min
            FROM programs p
            LEFT JOIN prices pr ON pr.prog_id = p.id
            ORDER BY p.air_date, p.air_time
            """
        )

    def delete_user(self, user_id: int) -> bool:
        try:
            self.execute("DELETE FROM invoices WHERE req_id IN (SELECT id FROM requests WHERE company_id IN (SELECT id FROM companies WHERE user_id=?))", (user_id,))
            self.execute("DELETE FROM requests WHERE company_id IN (SELECT id FROM companies WHERE user_id=?)", (user_id,))
            self.execute("DELETE FROM companies WHERE user_id=?", (user_id,))
            self.execute("DELETE FROM agent_rates WHERE agent_id=?", (user_id,))
            self.execute("DELETE FROM users WHERE id=?", (user_id,))
            return True
        except Exception as e:
            print(f"Ошибка удаления пользователя: {e}")
            return False

    def seed_data(self):
        existing = self.fetchone("SELECT COUNT(*) as c FROM users")
        if existing and existing["c"] > 0:
            return
        self.register_user("director", "director123", "Ирина Макарова", "director")
        self.register_user("manager", "manager123", "Павел Миронов", "manager")
        agent_id = self.register_user("agent", "agent123", "Алексей Орлов", "agent", "+7-900-111-22-33", "")
        client_id = self.register_user("client", "client123", "ООО Вектор", "client", "+7-900-555-66-77", "Смирнов Д.А.")
        self.execute(
            """
            INSERT INTO companies(user_id, company_name, bank_details, phone, contact_person)
            VALUES(%s,%s,%s,%s,%s)
            """,
            (client_id, "ООО Вектор", "Р/с 40702810..., БИК 044525225, ПАО Банк", "+7-900-555-66-77", "Смирнов Д.А."),
        )
        for title, date_s, time_s, dur, rating, status in [
            ("Новости 24", "2026-04-01", "19:00", 60, 8.4, "planned"),
            ("Спорт Сегодня", "2026-04-01", "21:00", 45, 7.1, "planned"),
            ("Вечернее Шоу", "2026-04-02", "20:30", 50, 9.0, "planned"),
        ]:
            row = self.fetchone(
                """
                INSERT INTO programs(title, air_date, air_time, dur_minutes, rating, status)
                VALUES(%s,%s,%s,%s,%s,%s)
                RETURNING id
                """,
                (title, date_s, time_s, dur, rating, status),
            )
            self.execute(
                """
                INSERT INTO prices(prog_id, price_per_min, note, updated_at)
                VALUES(%s,%s,%s,%s)
                """,
                (row["id"], 13000 + rating * 2000, "Базовый расчет по рейтингу",
                 datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
            )
        self.execute("INSERT INTO agent_rates(agent_id, comm_percent) VALUES(%s,%s)", (agent_id, 8.5))