import json
import os
import tempfile
import unittest
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.database import Database
from backend.service import TelecomService
from backend.import_export import DataExporter, DataIOError


class TestImportExport(unittest.TestCase):
    """Тесты для импорта/экспорта данных"""

    def setUp(self):
        """Создание временной БД перед каждым тестом"""
        self.temp_db = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
        self.temp_db.close()
        self.db = Database(self.temp_db.name)
        self.service = TelecomService(self.db)
        self.exporter = DataExporter(self.db)

        # Создаём временную директорию для файлов
        self.temp_dir = tempfile.mkdtemp()

    def tearDown(self):
        """Удаление временных файлов после каждого теста"""
        self.db.conn.close()
        os.unlink(self.temp_db.name)

        # Удаляем временные файлы
        for f in os.listdir(self.temp_dir):
            os.unlink(os.path.join(self.temp_dir, f))
        os.rmdir(self.temp_dir)

    def test_export_to_json(self):
        """TC-IE-01: Экспорт данных в JSON"""
        export_path = os.path.join(self.temp_dir, "export.json")
        counts = self.exporter.to_json(export_path)

        self.assertTrue(os.path.isfile(export_path), "Файл не создан")

        with open(export_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        self.assertEqual(data["format"], "telecom_ads_v1")
        self.assertIn("exported_at", data)
        self.assertIn("tables", data)
        self.assertIn("users", data["tables"])
        self.assertIn("programs", data["tables"])

    def test_validate_correct_file(self):
        """TC-IE-02: Валидация корректного JSON файла"""
        export_path = os.path.join(self.temp_dir, "valid.json")
        self.exporter.to_json(export_path)

        info = self.exporter.validate_json(export_path)
        self.assertIn("counts", info)
        self.assertIn("format", info)
        self.assertEqual(info["format"], "telecom_ads_v1")

    def test_validate_incorrect_file(self):
        """TC-IE-03: Отклонение некорректного файла"""
        # Создаём файл с неправильным форматом (не telecom_ads_v1)
        bad_path = os.path.join(self.temp_dir, "bad.json")
        with open(bad_path, "w", encoding="utf-8") as f:
            json.dump({"format": "wrong_format", "tables": {}}, f)

        # Должна быть ошибка DataIOError
        with self.assertRaises(DataIOError):
            self.exporter.validate_json(bad_path)

    def test_import_merge_mode(self):
        """TC-IE-04: Импорт в режиме merge (добавление)"""
        # Создаём экспорт
        export_path = os.path.join(self.temp_dir, "merge_test.json")
        self.exporter.to_json(export_path)

        # Добавляем новую программу в JSON
        with open(export_path, "r", encoding="utf-8") as f:
            payload = json.load(f)

        new_program = {
            "id": 999,
            "title": "Тестовая программа",
            "air_date": "2026-12-25",
            "air_time": "19:00",
            "dur_minutes": 45,
            "rating": 8.0,
            "status": "planned"
        }
        payload["tables"]["programs"].append(new_program)

        new_price = {
            "id": 999,
            "prog_id": 999,
            "price_per_min": 15000.0,
            "note": "Тестовая цена",
            "updated_at": "2026-05-22 10:00:00"
        }
        payload["tables"]["prices"].append(new_price)

        with open(export_path, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)

        # Импортируем в режиме merge
        counts = self.exporter.from_json(export_path, "merge")

        # Проверяем, что программа добавилась
        program = self.db.fetchone("SELECT * FROM programs WHERE id=999")
        self.assertIsNotNone(program)
        self.assertEqual(program["title"], "Тестовая программа")

    def test_import_replace_mode(self):
        """TC-IE-05: Импорт в режиме replace (замена)"""
        # Создаём минимальный JSON
        mini_json = os.path.join(self.temp_dir, "mini.json")
        mini_data = {
            "format": "telecom_ads_v1",
            "exported_at": "2026-05-22 10:00:00",
            "tables": {
                "users": [
                    {
                        "id": 1,
                        "username": "director",
                        "password": "director123",
                        "full_name": "Ирина Макарова",
                        "role": "director",
                        "phone": "",
                        "contact_person": ""
                    }
                ],
                "companies": [],
                "programs": [],
                "prices": [],
                "agent_rates": [],
                "requests": [],
                "invoices": []
            }
        }
        with open(mini_json, "w", encoding="utf-8") as f:
            json.dump(mini_data, f, ensure_ascii=False, indent=2)

        # Импортируем в режиме replace
        counts = self.exporter.from_json(mini_json, "replace")

        # Проверяем, что остался только один пользователь
        users = self.db.fetchall("SELECT * FROM users")
        self.assertEqual(len(users), 1)
        self.assertEqual(users[0]["username"], "director")

    def test_export_pdf(self):
        """TC-IE-06: Экспорт PDF отчёта"""
        pdf_path = os.path.join(self.temp_dir, "report.pdf")
        user = {"role": "director", "full_name": "Тестовый Директор"}

        try:
            counts = self.exporter.to_pdf(pdf_path, user)
            self.assertTrue(os.path.isfile(pdf_path), "PDF файл не создан")
            self.assertGreater(os.path.getsize(pdf_path), 0, "PDF файл пустой")
            self.assertIn("users", counts)
        except DataIOError as e:
            self.skipTest(f"PDF не доступен: {e}")

    def test_export_pdf_unauthorized(self):
        """TC-IE-07: Доступ к PDF отчёту для неавторизованной роли"""
        pdf_path = os.path.join(self.temp_dir, "unauth.pdf")
        user = {"role": "agent", "full_name": "Тестовый Агент"}

        try:
            from pdf_report import PdfReportError
            with self.assertRaises(PdfReportError):
                self.exporter.to_pdf(pdf_path, user)
        except ImportError:
            self.skipTest("pdf_report модуль не найден")

    def test_foreign_key_violation(self):
        """TC-IE-08: Отклонение файла с нарушением внешних ключей"""
        # Создаём JSON с некорректной ссылкой
        bad_fk = os.path.join(self.temp_dir, "bad_fk.json")
        data = {
            "format": "telecom_ads_v1",
            "exported_at": "2026-05-22 10:00:00",
            "tables": {
                "users": [
                    {
                        "id": 1,
                        "username": "director",
                        "password": "director123",
                        "full_name": "Ирина Макарова",
                        "role": "director",
                        "phone": "",
                        "contact_person": ""
                    }
                ],
                "companies": [
                    {
                        "id": 1,
                        "user_id": 999,  # Несуществующий user_id
                        "company_name": "Несуществующая компания",
                        "bank_details": "Реквизиты",
                        "phone": "",
                        "contact_person": ""
                    }
                ],
                "programs": [],
                "prices": [],
                "agent_rates": [],
                "requests": [],
                "invoices": []
            }
        }
        with open(bad_fk, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

        # Ожидаем ошибку DataIOError при валидации
        with self.assertRaises(DataIOError):
            self.exporter.validate_json(bad_fk)


if __name__ == "__main__":
    unittest.main()