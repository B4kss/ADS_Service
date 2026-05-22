from __future__ import annotations

import json
import re
from datetime import datetime
from typing import Any

FORMAT_VERSION = "telecom_ads_v1"

TABLES_ORDER = [
    "users",
    "companies",
    "programs",
    "prices",
    "agent_rates",
    "requests",
    "invoices",
]

TABLE_COLUMNS: dict[str, list[str]] = {
    "users": ["id", "username", "password", "full_name", "role", "phone", "contact_person"],
    "companies": ["id", "user_id", "company_name", "bank_details", "phone", "contact_person"],
    "programs": ["id", "title", "air_date", "air_time", "dur_minutes", "rating", "status"],
    "prices": ["id", "prog_id", "price_per_min", "note", "updated_at"],
    "agent_rates": ["id", "agent_id", "comm_percent"],
    "requests": [
        "id",
        "company_id",
        "prog_id",
        "ad_dur",
        "req_date",
        "air_date",
        "status",
        "assigned_agent",
        "ag_approved",
        "man_approved",
        "total_cost",
        "notes",
    ],
    "invoices": ["id", "req_id", "manager_id", "amount", "created_at", "due_date", "paid", "paid_at"],
}

USER_ROLES = {"director", "manager", "agent", "client"}
PROGRAM_STATUSES = {"planned", "canceled", "replaced"}
REQUEST_STATUSES = {"new", "ag_approved", "man_approved", "invoiced", "canceled"}

DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
TIME_RE = re.compile(r"^\d{2}:\d{2}$")
DATETIME_RE = re.compile(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$")


class DataIOError(Exception):
    """Ошибка чтения, валидации или записи файла обмена данными."""
    pass


def _row_to_dict(row) -> dict[str, Any]:
    if row is None:
        return {}
    return {key: row[key] for key in row.keys()}


def _normalize_value(value: Any) -> Any:
    if value is None:
        return None
    if isinstance(value, bool):
        return int(value)
    return value


def export_all_tables(db) -> dict[str, Any]:
    """Собирает все таблицы БД в структуру для JSON."""
    tables: dict[str, list[dict[str, Any]]] = {}
    for name in TABLES_ORDER:
        rows = db.fetchall(f"SELECT * FROM {name} ORDER BY id")
        tables[name] = [{col: _normalize_value(r[col]) for col in TABLE_COLUMNS[name]} for r in rows]
    return {
        "format": FORMAT_VERSION,
        "exported_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "tables": tables,
    }


def export_to_json_file(db, path: str) -> dict[str, int]:
    """Экспорт БД в JSON-файл. Возвращает количество записей по таблицам."""
    payload = export_all_tables(db)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    return {name: len(payload["tables"][name]) for name in TABLES_ORDER}


def _validate_date(value: str, field: str) -> None:
    if not DATE_RE.match(value):
        raise DataIOError(f"Поле {field}: ожидается дата YYYY-MM-DD, получено '{value}'")


def _validate_datetime(value: str, field: str) -> None:
    if not DATETIME_RE.match(value):
        raise DataIOError(f"Поле {field}: ожидается YYYY-MM-DD HH:MM:SS, получено '{value}'")


def _validate_record(table: str, record: dict[str, Any]) -> None:
    columns = TABLE_COLUMNS[table]
    unknown = set(record.keys()) - set(columns)
    if unknown:
        raise DataIOError(f"Таблица {table}: лишние поля {sorted(unknown)}")

    for col in columns:
        if col not in record:
            raise DataIOError(f"Таблица {table}: отсутствует обязательное поле '{col}'")

    rid = record.get("id")
    if rid is None or not isinstance(rid, int) or rid <= 0:
        raise DataIOError(f"Таблица {table}: некорректный id={rid!r}")

    if table == "users":
        if not record["username"] or not record["password"] or not record["full_name"]:
            raise DataIOError("Таблица users: username, password и full_name обязательны")
        if record["role"] not in USER_ROLES:
            raise DataIOError(f"Таблица users: недопустимая роль '{record['role']}'")

    if table == "companies":
        if not record["company_name"] or not record["bank_details"]:
            raise DataIOError("Таблица companies: company_name и bank_details обязательны")

    if table == "programs":
        _validate_date(str(record["air_date"]), "air_date")
        if not TIME_RE.match(str(record["air_time"])):
            raise DataIOError(f"Таблица programs: air_time должен быть HH:MM, получено '{record['air_time']}'")
        if int(record["dur_minutes"]) <= 0:
            raise DataIOError("Таблица programs: dur_minutes должен быть > 0")
        if record["status"] not in PROGRAM_STATUSES:
            raise DataIOError(f"Таблица programs: недопустимый status '{record['status']}'")

    if table == "prices":
        _validate_datetime(str(record["updated_at"]), "updated_at")
        if float(record["price_per_min"]) < 0:
            raise DataIOError("Таблица prices: price_per_min не может быть отрицательным")

    if table == "requests":
        _validate_date(str(record["req_date"]), "req_date")
        _validate_date(str(record["air_date"]), "air_date")
        if record["status"] not in REQUEST_STATUSES:
            raise DataIOError(f"Таблица requests: недопустимый status '{record['status']}'")
        for flag in ("ag_approved", "man_approved"):
            if int(record[flag]) not in (0, 1):
                raise DataIOError(f"Таблица requests: {flag} должен быть 0 или 1")

    if table == "invoices":
        _validate_datetime(str(record["created_at"]), "created_at")
        _validate_date(str(record["due_date"]), "due_date")
        if int(record["paid"]) not in (0, 1):
            raise DataIOError("Таблица invoices: paid должен быть 0 или 1")
        if int(record["paid"]) == 1 and record["paid_at"] is not None:
            _validate_datetime(str(record["paid_at"]), "paid_at")


def _validate_payload(payload: dict[str, Any]) -> dict[str, list[dict[str, Any]]]:
    if not isinstance(payload, dict):
        raise DataIOError("Файл должен содержать JSON-объект верхнего уровня")
    if payload.get("format") != FORMAT_VERSION:
        raise DataIOError(
            f"Неподдерживаемый формат: {payload.get('format')!r}. Ожидается '{FORMAT_VERSION}'"
        )
    tables = payload.get("tables")
    if not isinstance(tables, dict):
        raise DataIOError("Отсутствует объект 'tables'")

    for name in TABLES_ORDER:
        if name not in tables:
            raise DataIOError(f"Отсутствует таблица '{name}' в файле")
        if not isinstance(tables[name], list):
            raise DataIOError(f"Таблица '{name}' должна быть массивом")

    for name in TABLES_ORDER:
        for record in tables[name]:
            if not isinstance(record, dict):
                raise DataIOError(f"Таблица {name}: каждая запись должна быть объектом")
            _validate_record(name, record)

    return tables


def _check_foreign_keys(tables: dict[str, list[dict[str, Any]]]) -> None:
    user_ids = {r["id"] for r in tables["users"]}
    company_ids = {r["id"] for r in tables["companies"]}
    prog_ids = {r["id"] for r in tables["programs"]}
    request_ids = {r["id"] for r in tables["requests"]}

    for c in tables["companies"]:
        if c["user_id"] not in user_ids:
            raise DataIOError(f"companies.id={c['id']}: user_id={c['user_id']} не найден в users")

    for p in tables["prices"]:
        if p["prog_id"] not in prog_ids:
            raise DataIOError(f"prices.id={p['id']}: prog_id={p['prog_id']} не найден в programs")

    for a in tables["agent_rates"]:
        if a["agent_id"] not in user_ids:
            raise DataIOError(f"agent_rates.id={a['id']}: agent_id={a['agent_id']} не найден в users")

    for r in tables["requests"]:
        if r["company_id"] not in company_ids:
            raise DataIOError(f"requests.id={r['id']}: company_id={r['company_id']} не найден")
        if r["prog_id"] not in prog_ids:
            raise DataIOError(f"requests.id={r['id']}: prog_id={r['prog_id']} не найден")
        agent = r.get("assigned_agent")
        if agent is not None and agent not in user_ids:
            raise DataIOError(f"requests.id={r['id']}: assigned_agent={agent} не найден")

    for i in tables["invoices"]:
        if i["req_id"] not in request_ids:
            raise DataIOError(f"invoices.id={i['id']}: req_id={i['req_id']} не найден в requests")
        if i["manager_id"] not in user_ids:
            raise DataIOError(f"invoices.id={i['id']}: manager_id={i['manager_id']} не найден")


def _clear_all_tables(db) -> None:
    for table in reversed(TABLES_ORDER):
        db.execute(f"DELETE FROM {table}")


def _upsert_row(db, table: str, record: dict[str, Any]) -> None:
    columns = TABLE_COLUMNS[table]
    placeholders = ",".join("?" * len(columns))
    col_list = ",".join(columns)
    updates = ",".join(f"{c}=excluded.{c}" for c in columns if c != "id")
    values = tuple(record[c] for c in columns)
    db.execute(
        f"""
        INSERT INTO {table} ({col_list}) VALUES ({placeholders})
        ON CONFLICT(id) DO UPDATE SET {updates}
        """,
        values,
    )


def import_from_json_file(db, path: str, mode: str = "merge") -> dict[str, int]:
    """
    Импорт данных из JSON.

    mode:
      - merge   — добавить/обновить записи по id (по умолчанию)
      - replace — очистить все таблицы и загрузить из файла
    """
    if mode not in ("merge", "replace"):
        raise DataIOError("Режим импорта должен быть 'merge' или 'replace'")

    with open(path, encoding="utf-8") as f:
        payload = json.load(f)

    tables = _validate_payload(payload)
    _check_foreign_keys(tables)

    if mode == "replace":
        _clear_all_tables(db)

    imported: dict[str, int] = {name: 0 for name in TABLES_ORDER}
    for table in TABLES_ORDER:
        for record in tables[table]:
            _upsert_row(db, table, record)
            imported[table] += 1

    return imported


def load_json_payload(path: str) -> dict[str, Any]:
    """Чтение и валидация файла без записи в БД (для предпросмотра)."""
    with open(path, encoding="utf-8") as f:
        payload = json.load(f)
    tables = _validate_payload(payload)
    _check_foreign_keys(tables)
    return {
        "format": payload["format"],
        "exported_at": payload.get("exported_at"),
        "counts": {name: len(tables[name]) for name in TABLES_ORDER},
    }