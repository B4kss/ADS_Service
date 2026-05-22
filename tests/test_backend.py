import os
import sqlite3
import tempfile
import unittest
from datetime import datetime
from unittest.mock import Mock, patch
from backend.validators import validate_login
from backend.validators import validate_password as vp
print("validate_password импортирован:", vp)

# Добавляем путь к проекту для импорта
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.database import Database
from backend.service import TelecomService
from backend.models import (
    UserEntity, CompanyEntity, ProgramEntity,
    ProgramPriceEntity, AgentRateEntity,
    RequestEntity, InvoiceEntity,
    Role, ProgramStatus, RequestStatus
)
from backend.config import ROLE_MAP


class TestDatabase(unittest.TestCase):
    """Тесты для класса Database"""

    def setUp(self):
        """Создание временной БД перед каждым тестом"""
        self.temp_db = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
        self.temp_db.close()
        self.db = Database(self.temp_db.name)

    def tearDown(self):
        """Удаление временной БД после каждого теста"""
        self.db.conn.close()
        os.unlink(self.temp_db.name)

    def test_create_tables(self):
        """TC-DB-01: Проверка создания таблиц"""
        tables = ["users", "companies", "programs", "prices", "agent_rates", "requests", "invoices"]
        for table in tables:
            result = self.db.fetchone(f"SELECT name FROM sqlite_master WHERE type='table' AND name=?", (table,))
            self.assertIsNotNone(result, f"Таблица {table} не создана")

    def test_seed_data(self):
        """TC-DB-02: Проверка заполнения демо-данными"""
        # Проверяем пользователей
        users = self.db.fetchall("SELECT * FROM users")
        self.assertGreaterEqual(len(users), 4, "Должно быть минимум 4 демо-пользователя")

        # Проверяем программы
        programs = self.db.fetchall("SELECT * FROM programs")
        self.assertGreaterEqual(len(programs), 3, "Должно быть минимум 3 демо-программы")

        # Проверяем цены
        prices = self.db.fetchall("SELECT * FROM prices")
        self.assertEqual(len(prices), len(programs), "Для каждой программы должна быть цена")

    def test_register_user(self):
        """TC-DB-03: Регистрация нового пользователя"""
        user_id = self.db.register_user("testuser", "pass123", "Тестовый Пользователь", "client")
        self.assertIsNotNone(user_id, "ID пользователя не должен быть None")
        self.assertGreater(user_id, 0, "ID пользователя должен быть положительным")

        # Проверяем, что пользователь действительно сохранён
        user = self.db.fetchone("SELECT * FROM users WHERE id=?", (user_id,))
        self.assertEqual(user["username"], "testuser")
        self.assertEqual(user["full_name"], "Тестовый Пользователь")

    def test_register_user_duplicate(self):
        """TC-DB-04: Регистрация с дублирующимся логином"""
        self.db.register_user("uniqueuser", "pass123", "User", "client")
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.register_user("uniqueuser", "pass456", "Another", "client")

    def test_authenticate(self):
        """TC-DB-05: Аутентификация пользователя"""
        # Регистрируем тестового пользователя
        self.db.register_user("authuser", "authpass", "Auth User", "client")

        # Успешная аутентификация
        user = self.db.authenticate("authuser", "authpass")
        self.assertIsNotNone(user)
        self.assertEqual(user["username"], "authuser")

        # Неуспешная аутентификация (неверный пароль)
        user = self.db.authenticate("authuser", "wrongpass")
        self.assertIsNone(user)

        # Неуспешная аутентификация (несуществующий пользователь)
        user = self.db.authenticate("nonexistent", "pass")
        self.assertIsNone(user)

    def test_get_company_by_user(self):
        """TC-DB-07: Получение компании по ID пользователя"""
        import time
        unique_name = f"companyuser_{int(time.time())}"
    
        user_id = self.db.register_client_user(
            unique_name, "pass", "Company User",
            "ООО Тест", "Банковские реквизиты", "+7-900-123-45-67", "Иванов И.И."
        )

        company = self.db.get_company_by_user(user_id)
        self.assertIsNotNone(company)
        self.assertEqual(company["company_name"], "ООО Тест")

    def test_delete_user(self):
        """TC-DB-08: Удаление пользователя и связанных данных"""
        # Регистрируем пользователя
        user_id = self.db.register_user("todelete", "pass", "To Delete", "agent")

        # Добавляем ставку агента
        self.db.execute("INSERT INTO agent_rates(agent_id, comm_percent) VALUES(?,?)", (user_id, 10.0))

        # Удаляем пользователя
        result = self.db.delete_user(user_id)
        self.assertTrue(result, "Удаление должно быть успешным")

        # Проверяем, что пользователь удалён
        user = self.db.fetchone("SELECT * FROM users WHERE id=?", (user_id,))
        self.assertIsNone(user)

        # Проверяем, что ставка агента удалена
        rate = self.db.fetchone("SELECT * FROM agent_rates WHERE agent_id=?", (user_id,))
        self.assertIsNone(rate)


class TestTelecomService(unittest.TestCase):
    """Тесты для класса TelecomService"""

    def setUp(self):
        self.temp_db = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
        self.temp_db.close()
        self.db = Database(self.temp_db.name)
        self.service = TelecomService(self.db)

    def tearDown(self):
        self.db.conn.close()
        os.unlink(self.temp_db.name)

    def test_authenticate(self):
        """TC-SV-01: Аутентификация через сервис"""
        user = self.service.authenticate("director", "director123")
        self.assertIsNotNone(user)
        self.assertEqual(user["username"], "director")

    def test_register_user(self):
        """TC-SV-02: Регистрация пользователя через сервис"""
        result = self.service.register_user("newuser", "newpass123", "New User", "client")
        self.assertTrue(result)

        user = self.service.authenticate("newuser", "newpass123")
        self.assertIsNotNone(user)

    def test_register_client_user(self):
        """TC-SV-03: Регистрация клиента через агента"""
        user_id = self.service.register_client_user(
            "clientuser", "clientpass", "Client User",
            "ООО Рога и Копыта", "Р/с 123456", "+7-900-111-22-33", "Петров П.П."
        )
        self.assertIsNotNone(user_id)

        # Проверяем, что компания создана
        company = self.service.get_company_by_user(user_id)
        self.assertEqual(company["company_name"], "ООО Рога и Копыта")

    def test_get_analytics_snapshot(self):
        """TC-SV-05: Получение аналитики"""
        snapshot = self.service.get_analytics_snapshot()
        self.assertIn("total", snapshot)
        self.assertIn("approved", snapshot)
        self.assertIn("revenue", snapshot)
        self.assertIn("paid", snapshot)
        self.assertIn("program_rows", snapshot)

    def test_create_and_approve_request_flow(self):
        """TC-SV-06: Полный цикл создания и подтверждения заявки"""
        # Регистрируем клиента
        client_id = self.service.register_client_user(
            "flowclient", "flowpass", "Flow Client",
            "ООО Тест", "Банк", "+7-900-111-22-33", "Контакт"
        )

        # Получаем программу
        programs = self.service.get_programs()
        prog_id = programs[0]["id"]

        # Создаём заявку
        result = self.service.create_request(client_id, prog_id, 30, "2026-06-01", "Тестовая заявка")
        self.assertTrue(result)

        # Получаем заявки агента
        pending = self.service.get_pending_agent_requests()
        self.assertGreater(len(pending), 0)

        # Получаем ID заявки
        agent_req = pending[0]
        req_id = agent_req["id"]

        # Агент подтверждает
        agent_id = self.db.fetchone("SELECT id FROM users WHERE role=?", ("agent",))["id"]
        self.service.approve_request_by_agent(req_id, agent_id)

        # Менеджер подтверждает
        cost = self.service.approve_request_by_manager(req_id)
        self.assertIsNotNone(cost)
        self.assertGreater(cost, 0)

    def test_program_management(self):
        """TC-SV-07: Управление передачами"""
        # Создание программы
        self.service.create_program("Тестовая передача", "2026-12-01", "18:00", 60, 7.5)

        # Проверяем, что программа создана
        programs = self.service.get_programs()
        test_prog = None
        for p in programs:
            if p["title"] == "Тестовая передача":
                test_prog = p
                break
        self.assertIsNotNone(test_prog)

        # Обновление рейтинга
        self.service.update_program_rating(test_prog["id"], 9.0)
        updated = self.db.fetchone("SELECT rating FROM programs WHERE id=?", (test_prog["id"],))
        self.assertEqual(updated["rating"], 9.0)

        # Отмена передачи
        self.service.cancel_program(test_prog["id"])
        canceled = self.db.fetchone("SELECT status FROM programs WHERE id=?", (test_prog["id"],))
        self.assertEqual(canceled["status"], "canceled")

        # Восстановление
        self.service.restore_program(test_prog["id"])
        restored = self.db.fetchone("SELECT status FROM programs WHERE id=?", (test_prog["id"],))
        self.assertEqual(restored["status"], "planned")

    def test_delete_account(self):
        """TC-SV-08: Удаление аккаунта"""
        # Регистрируем пользователя
        self.service.register_user("deleteme", "pass123", "Delete Me", "agent")

        user = self.service.authenticate("deleteme", "pass123")
        user_id = user["id"]

        # Удаляем аккаунт
        success, message = self.service.delete_account(user_id, "agent")
        self.assertTrue(success)

        # Проверяем, что пользователь удалён
        user = self.service.authenticate("deleteme", "pass123")
        self.assertIsNone(user)


class TestValidators(unittest.TestCase):
    """Тесты для валидаторов (вынесены из test_backend, но можно оставить здесь)"""

    def test_validate_login(self):
        from backend.validators import validate_login
        # Правильные логины
        self.assertTrue(validate_login("Иван")[0])
        self.assertTrue(validate_login("Ivan Petrov")[0])
        self.assertTrue(validate_login("Анна Мария Сидорова")[0])

        # Неправильные логины
        self.assertFalse(validate_login("")[0])
        self.assertFalse(validate_login(" Иван")[0])
        self.assertFalse(validate_login("Иван ")[0])
        self.assertFalse(validate_login("Иван123")[0])
        self.assertFalse(validate_login("Иван!")[0])

    def test_validate_password(self):
        from backend.validators import validate_password
        # Валидные пароли (сложные)
        self.assertTrue(validate_password("MyP@ssw0rd123!")[0]) #type: ignore
        self.assertTrue(validate_password("K@koyToParol_2024")[0]) #type: ignore
        self.assertTrue(validate_password("СложныйПароль1!")[0]) #type: ignore
    
        # Невалидные пароли
        self.assertFalse(validate_password("")[0]) #type: ignore
        self.assertFalse(validate_password("123")[0]) #type: ignore
        self.assertFalse(validate_password("123456")[0]) #type: ignore
        self.assertFalse(validate_password("qwerty")[0]) #type: ignore
        self.assertFalse(validate_password("aaaaaa")[0]) #type: ignore


if __name__ == "__main__":
    unittest.main()