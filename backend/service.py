from datetime import datetime
from typing import Optional, Dict, List, Tuple

from backend.database import Database
from backend.models import (
    UserEntity, CompanyEntity, ProgramEntity,
    ProgramPriceEntity, AgentRateEntity,
    RequestEntity, InvoiceEntity,
    Role, ProgramStatus, RequestStatus
)

class TelecomService:
    def __init__(self, db: Database):
        self.db = db

    def delete_account(self, user_id: int, user_role: str) -> Tuple[bool, str]:
        """Удаление аккаунта пользователя"""
        try:
            success = self.db.delete_user(user_id)
            if success:
                return True, "Аккаунт успешно удалён."
            return False, "Ошибка при удалении аккаунта."
        except Exception as e:
            return False, f"Ошибка: {str(e)}"

    def authenticate(self, username: str, password: str) -> Optional[Dict]:
        """Аутентификация пользователя"""
        user = self.db.authenticate(username, password)
        if not user:
            return None
        return user

    def register_user(self, username: str, password: str, full_name: str, role: str) -> bool:
        """Регистрация нового пользователя"""
        try:
            self.db.register_user(username, password, full_name, role)
            return True
        except Exception:
            return False

    def register_client_user(
        self,
        username: str,
        password: str,
        full_name: str,
        company_name: str,
        bank_details: str,
        phone: str,
        contact_person: str
    ) -> int:
        """Регистрация нового заказчика (агентом)"""
        company = CompanyEntity(
            id=0, user_id=0, company_name=company_name,
            bank_details=bank_details, phone=phone or "",
            contact_person=contact_person or ""
        )
        if not company.validate_bank_details():
            raise ValueError("bank_details_required")
        return self.db.register_client_user(
            username, password, full_name,
            company_name, bank_details, phone, contact_person
        )

    def get_programs(self) -> List[Dict]:
        """Получение списка всех передач"""
        return self.db.get_programs()

    def get_company_by_user(self, user_id: int) -> Optional[Dict]:
        """Получение компании по ID пользователя"""
        return self.db.get_company_by_user(user_id)

    def get_analytics_snapshot(self) -> Dict:
        """Получение аналитических данных (KPI)"""
        total = self.db.fetchone("SELECT COUNT(*) c FROM requests")["c"]
        approved = self.db.fetchone(
            "SELECT COUNT(*) c FROM requests WHERE ag_approved=1 AND man_approved=1"
        )["c"]
        revenue = self.db.fetchone("SELECT COALESCE(SUM(amount),0) s FROM invoices")["s"]
        paid = self.db.fetchone("SELECT COUNT(*) c FROM invoices WHERE paid=1")["c"]
        rows = self.db.fetchall(
            """
            SELECT p.title, ROUND(AVG(p.rating),2) as avg_rating, COUNT(r.id) as req_count
            FROM programs p
            LEFT JOIN requests r ON r.prog_id = p.id
            GROUP BY p.id
            ORDER BY req_count DESC, avg_rating DESC
            """
        )
        return {
            "total": total,
            "approved": approved,
            "revenue": revenue,
            "paid": paid,
            "program_rows": rows
        }

    def get_pending_agent_requests(self) -> List[Dict]:
        """Заявки, ожидающие подтверждения агентом"""
        return self.db.fetchall(
            """
            SELECT r.id, c.company_name, p.title, r.ad_dur, r.status
            FROM requests r
            JOIN companies c ON c.id = r.company_id
            JOIN programs p ON p.id = r.prog_id
            WHERE r.ag_approved = 0
            ORDER BY r.id DESC
            """
        )

    def get_agent_sales_summary(self, agent_id: int) -> Dict:
        """Сводка продаж агента"""
        stats = self.db.fetchone(
            """
            SELECT COALESCE(SUM(i.amount),0) as sales,
                   COALESCE((SELECT comm_percent FROM agent_rates WHERE agent_id=?),0) as pct
            FROM invoices i
            JOIN requests r ON r.id=i.req_id
            WHERE r.assigned_agent=?
            """,
            (agent_id, agent_id),
        )
        rate = AgentRateEntity(id=0, agent_id=agent_id, comm_percent=stats["pct"])
        salary = rate.calculate_commission(stats["sales"])
        return {"sales": stats["sales"], "pct": stats["pct"], "salary": salary}

    def approve_request_by_agent(self, request_id: int, agent_id: int) -> None:
        """Подтверждение заявки агентом"""
        self.db.execute(
            """
            UPDATE requests
            SET ag_approved=1, assigned_agent=?, status=?
            WHERE id=?
            """,
            (agent_id, RequestStatus.AG_APPROVED.value, request_id),
        )

    def get_manager_programs(self) -> List[Dict]:
        """Список передач для менеджера"""
        return self.db.get_programs()

    def get_manager_pending_requests(self) -> List[Dict]:
        """Заявки, ожидающие подтверждения менеджером"""
        return self.db.fetchall(
            """
            SELECT r.id, c.company_name, p.title, r.ad_dur, r.total_cost
            FROM requests r
            JOIN companies c ON c.id=r.company_id
            JOIN programs p ON p.id=r.prog_id
            WHERE r.ag_approved=1 AND r.man_approved=0
            ORDER BY r.id DESC
            """
        )

    def get_agents(self) -> List[Dict]:
        """Список всех агентов"""
        return self.db.fetchall("SELECT id, full_name FROM users WHERE role=?", (Role.AGENT.value,))

    def get_uninvoiced_requests(self) -> List[Dict]:
        """Заявки, по которым ещё не выставлен счёт"""
        return self.db.fetchall(
            """
            SELECT r.id, c.company_name, p.title, r.total_cost
            FROM requests r
            JOIN companies c ON c.id=r.company_id
            JOIN programs p ON p.id=r.prog_id
            LEFT JOIN invoices i ON i.req_id=r.id
            WHERE r.ag_approved=1 AND r.man_approved=1 AND i.id IS NULL
            ORDER BY r.id DESC
            """
        )

    def set_program_price(self, program_id: int, price: float, note: str) -> None:
        """Установка цены на программу"""
        self.db.execute(
            """
            INSERT INTO prices(prog_id, price_per_min, note, updated_at)
            VALUES(?,?,?,?)
            ON CONFLICT(prog_id) DO UPDATE SET
                price_per_min=excluded.price_per_min,
                note=excluded.note,
                updated_at=excluded.updated_at
            """,
            (program_id, price, note, datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
        )

    def approve_request_by_manager(self, request_id: int) -> Optional[float]:
        """Подтверждение заявки менеджером с расчётом стоимости"""
        row = self.db.fetchone(
            """
            SELECT r.id, r.ad_dur, pr.price_per_min
            FROM requests r
            JOIN prices pr ON pr.prog_id=r.prog_id
            WHERE r.id=?
            """,
            (request_id,),
        )
        if not row:
            return None
        request = RequestEntity(
            id=row["id"], company_id=0, prog_id=0, ad_dur=row["ad_dur"],
            req_date="", air_date="", status=RequestStatus.NEW,
            assigned_agent=None, ag_approved=0, man_approved=0,
            total_cost=0.0, notes=""
        )
        price = ProgramPriceEntity(0, 0, row["price_per_min"], "", "")
        cost = price.calculate_cost(request.ad_dur / 60.0)
        request.approve_by_manager(cost)
        self.db.execute(
            """
            UPDATE requests
            SET man_approved=1, status=?, total_cost=?
            WHERE id=?
            """,
            (RequestStatus.MAN_APPROVED.value, request.total_cost, request_id),
        )
        return request.total_cost

    def set_agent_commission(self, agent_id: int, commission_percent: float) -> None:
        """Установка комиссии агента"""
        self.db.execute(
            """
            INSERT INTO agent_rates(agent_id, comm_percent)
            VALUES(?,?)
            ON CONFLICT(agent_id) DO UPDATE SET comm_percent=excluded.comm_percent
            """,
            (agent_id, commission_percent),
        )

    def create_invoice(self, request_id: int, manager_id: int) -> None:
        """Создание счёта по заявке"""
        req = self.db.fetchone("SELECT total_cost FROM requests WHERE id=?", (request_id,))
        amount = req["total_cost"] if req else 0.0
        invoice = InvoiceEntity(
            id=0, req_id=request_id, manager_id=manager_id, amount=amount,
            created_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            due_date=datetime.now().date().isoformat(),
            paid=0, paid_at=None
        )
        self.db.execute(
            """
            INSERT INTO invoices(req_id, manager_id, amount, created_at, due_date, paid)
            VALUES(?,?,?,?,?,0)
            """,
            (invoice.req_id, invoice.manager_id, invoice.calculate_amount(),
             invoice.created_at, invoice.due_date),
        )
        self.db.execute(
            "UPDATE requests SET status=? WHERE id=?",
            (RequestStatus.INVOICED.value, request_id)
        )

    def get_director_programs(self) -> List[Dict]:
        """Список передач для директора"""
        return self.db.get_programs()

    def create_program(
        self,
        title: str,
        date_str: str,
        time_str: str,
        duration: int,
        rating: float
    ) -> None:
        """Создание новой передачи"""
        cur = self.db.execute(
            """
            INSERT INTO programs(title, air_date, air_time, dur_minutes, rating, status)
            VALUES(?,?,?,?,?,?)
            """,
            (title, date_str, time_str, duration, rating, ProgramStatus.PLANNED.value),
        )
        pid = cur.lastrowid
        default_price = 10000 + rating * 1800
        self.db.execute(
            """
            INSERT INTO prices(prog_id, price_per_min, note, updated_at)
            VALUES(?,?,?,?)
            """,
            (pid, default_price, "Автоустановка после добавления передачи",
             datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
        )

    def update_program_rating(self, program_id: int, new_rating: float) -> None:
        """Обновление рейтинга передачи"""
        self.db.execute("UPDATE programs SET rating=? WHERE id=?", (new_rating, program_id))

    def cancel_program(self, program_id: int) -> None:
        """Отмена передачи"""
        self.db.execute(
            "UPDATE programs SET status=? WHERE id=?",
            (ProgramStatus.CANCELED.value, program_id)
        )
        self.db.execute(
            """
            UPDATE requests SET status=?
            WHERE prog_id=? AND man_approved=0
            """,
            (RequestStatus.CANCELED.value, program_id),
        )

    def replace_program(self, program_id: int, new_title: str) -> None:
        """Замена названия передачи"""
        self.db.execute(
            "UPDATE programs SET title=?, status=? WHERE id=?",
            (new_title, ProgramStatus.REPLACED.value, program_id),
        )

    def restore_program(self, program_id: int) -> None:
        """Восстановление отменённой передачи"""
        self.db.execute(
            "UPDATE programs SET status=? WHERE id=?",
            (ProgramStatus.PLANNED.value, program_id),
        )

    def get_client_invoices(self, user_id: int) -> List[Dict]:
        """Счета для клиента"""
        return self.db.fetchall(
            """
            SELECT i.id, i.amount, i.paid, r.id AS req_id, p.title
            FROM invoices i
            JOIN requests r ON r.id=i.req_id
            JOIN programs p ON p.id=r.prog_id
            JOIN companies c ON c.id=r.company_id
            WHERE c.user_id=?
            ORDER BY i.id DESC
            """,
            (user_id,),
        )

    def save_company(
        self,
        user_id: int,
        company_name: str,
        bank_details: str,
        phone: str,
        contact_person: str
    ) -> None:
        """Сохранение данных компании клиента"""
        company = self.get_company_by_user(user_id)
        if company:
            self.db.execute(
                """
                UPDATE companies
                SET company_name=?, bank_details=?, phone=?, contact_person=?
                WHERE user_id=?
                """,
                (company_name, bank_details, phone, contact_person, user_id),
            )
        else:
            self.db.execute(
                """
                INSERT INTO companies(user_id, company_name, bank_details, phone, contact_person)
                VALUES(?,?,?,?,?)
                """,
                (user_id, company_name, bank_details, phone, contact_person),
            )

    def create_request(
        self,
        user_id: int,
        program_id: int,
        duration_sec: int,
        desired_air_date: str,
        notes: str
    ) -> bool:
        """Создание заявки на рекламу"""
        company = self.get_company_by_user(user_id)
        if not company:
            return False
        self.db.execute(
            """
            INSERT INTO requests(
                company_id, prog_id, ad_dur, req_date, air_date, status, notes
            ) VALUES(?,?,?,?,?,?,?)
            """,
            (
                company["id"], program_id, duration_sec,
                datetime.now().date().isoformat(),
                desired_air_date, RequestStatus.NEW.value, notes,
            ),
        )
        return True

    def pay_invoice(self, invoice_id: int) -> None:
        """Оплата счёта"""
        invoice = InvoiceEntity(
            id=invoice_id, req_id=0, manager_id=0, amount=0.0,
            created_at="", due_date="", paid=0, paid_at=None
        )
        invoice.mark_as_paid()
        self.db.execute(
            "UPDATE invoices SET paid=1, paid_at=? WHERE id=?",
            (invoice.paid_at, invoice_id),
        )

    def export_data(self, path: str) -> Dict[str, int]:
        """Экспорт данных в JSON"""
        from backend.import_export import DataExporter
        return DataExporter(self.db).to_json(path)

    def import_data(self, path: str, mode: str = "merge") -> Dict[str, int]:
        """Импорт данных из JSON"""
        from backend.import_export import DataExporter
        return DataExporter(self.db).from_json(path, mode)

    def validate_import_file(self, path: str) -> Dict:
        """Валидация JSON файла перед импортом"""
        from backend.import_export import DataExporter
        return DataExporter(self.db).validate_json(path)

    def export_readable_pdf(self, path: str, user: Dict) -> Dict[str, int]:
        """Экспорт PDF отчёта"""
        from backend.import_export import DataExporter
        return DataExporter(self.db).to_pdf(path, user)