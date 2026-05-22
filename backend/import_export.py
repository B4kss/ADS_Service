"""
Импорт и экспорт данных в JSON и PDF.
"""

import json
from datetime import datetime
from typing import Dict, Any

from backend.database import Database
from backend.config import FORMAT_VERSION, TABLES_ORDER, TABLE_COLUMNS


class DataIOError(Exception):
    """Ошибка импорта/экспорта данных"""
    pass


class DataExporter:
    """Класс для экспорта/импорта данных"""

    def __init__(self, db: Database):
        self.db = db

    def _export_all_tables(self) -> Dict[str, Any]:
        """Собирает все таблицы БД в структуру для JSON"""
        tables: Dict[str, list[Dict[str, Any]]] = {}
        for name in TABLES_ORDER:
            rows = self.db.fetchall(f"SELECT * FROM {name} ORDER BY id")
            tables[name] = [{col: row[col] for col in TABLE_COLUMNS[name] if col in row} for row in rows]
        return {
            "format": FORMAT_VERSION,
            "exported_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "tables": tables,
        }

    def to_json(self, path: str) -> Dict[str, int]:
        """Экспорт БД в JSON файл"""
        payload = self._export_all_tables()
        with open(path, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
        return {name: len(payload["tables"][name]) for name in TABLES_ORDER}

    def from_json(self, path: str, mode: str = "merge") -> Dict[str, int]:
        """Импорт данных из JSON файла"""
        if mode not in ("merge", "replace"):
            raise DataIOError("Режим импорта должен быть 'merge' или 'replace'")

        with open(path, "r", encoding="utf-8") as f:
            payload = json.load(f)

        # Проверка формата
        if payload.get("format") != FORMAT_VERSION:
            raise DataIOError(f"Неверный формат файла. Ожидается {FORMAT_VERSION}")

        tables = payload.get("tables", {})
    
        # Проверка наличия всех таблиц
        for name in TABLES_ORDER:
            if name not in tables:
                raise DataIOError(f"Отсутствует таблица '{name}' в файле")

        if mode == "replace":
            # Очищаем таблицы в обратном порядке (из-за внешних ключей)
            for table in reversed(TABLES_ORDER):
                self.db.execute(f"DELETE FROM {table}")

        imported = {name: 0 for name in TABLES_ORDER}
    
        # Импортируем в правильном порядке (сначала родительские таблицы)
        for table_name in TABLES_ORDER:
            if table_name not in tables:
                continue
            for record in tables[table_name]:
                # Пропускаем записи без обязательных полей
                if table_name == "users" and not record.get("username"):
                    continue
                if table_name == "companies" and not record.get("user_id"):
                    continue
                if table_name == "programs" and not record.get("title"):
                    continue
                
                columns = TABLE_COLUMNS[table_name]
                placeholders = ",".join("?" * len(columns))
                col_list = ",".join(columns)
                values = tuple(record.get(c) for c in columns)
            
                try:
                    if mode == "merge":
                        self.db.execute(
                            f"INSERT OR REPLACE INTO {table_name} ({col_list}) VALUES ({placeholders})",
                            values
                        )
                    else:
                        self.db.execute(
                            f"INSERT INTO {table_name} ({col_list}) VALUES ({placeholders})",
                            values
                        )
                    imported[table_name] += 1
                except Exception as e:
                    # Пропускаем ошибки дубликатов при merge
                    if mode == "merge" and ("UNIQUE" in str(e) or "NOT NULL" in str(e)):
                        continue
                    raise DataIOError(f"Ошибка импорта в таблицу {table_name}: {e}")
    
        return imported

    def validate_json(self, path: str) -> Dict[str, Any]:
        """Валидация JSON файла без импорта"""
        with open(path, "r", encoding="utf-8") as f:
            payload = json.load(f)
        
        if payload.get("format") != FORMAT_VERSION:
            raise DataIOError(f"Неверный формат файла. Ожидается {FORMAT_VERSION}")
        
        tables = payload.get("tables", {})
        for name in TABLES_ORDER:
            if name not in tables:
                raise DataIOError(f"Отсутствует таблица '{name}' в файле")
        
        # Проверка внешних ключей
        self._check_foreign_keys(tables)
        
        return {
            "format": payload["format"],
            "exported_at": payload.get("exported_at"),
            "counts": {name: len(tables.get(name, [])) for name in TABLES_ORDER},
        }

    def _check_foreign_keys(self, tables: Dict[str, list]) -> None:
        """Проверка внешних ключей"""
        # Получаем существующие ID с проверкой наличия ключа
        user_ids = set()
        for r in tables.get("users", []):
            if "id" in r:
                user_ids.add(r["id"])
    
        company_ids = set()
        for r in tables.get("companies", []):
            if "id" in r:
                company_ids.add(r["id"])
    
        prog_ids = set()
        for r in tables.get("programs", []):
            if "id" in r:
                prog_ids.add(r["id"])
    
        # Проверка companies.user_id
        for c in tables.get("companies", []):
            if "user_id" in c and c["user_id"] not in user_ids:
                raise DataIOError(f"companies.id={c.get('id')}: user_id={c['user_id']} не найден в users")
    
        # Проверка prices.prog_id
        for p in tables.get("prices", []):
            if "prog_id" in p and p["prog_id"] not in prog_ids:
                raise DataIOError(f"prices.id={p.get('id')}: prog_id={p['prog_id']} не найден в programs")
    
        # Проверка agent_rates.agent_id
        for a in tables.get("agent_rates", []):
            if "agent_id" in a and a["agent_id"] not in user_ids:
                raise DataIOError(f"agent_rates.id={a.get('id')}: agent_id={a['agent_id']} не найден в users")

    def to_pdf(self, path: str, user: Dict) -> Dict[str, int]:
        """Экспорт данных в PDF отчёт"""
        try:
            from pdf_report import export_readable_pdf
            return export_readable_pdf(
                self.db,
                path,
                role=user["role"],
                full_name=user["full_name"],
            )
        except ImportError:
            raise DataIOError("PDF отчёты недоступны. Установите reportlab: pip install reportlab")