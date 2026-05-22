# Файл базы данных
DB_FILE = "telecom_ads.db"

# Роли пользователей
ROLE_DIRECTOR = "Программный директор"
ROLE_MANAGER = "Менеджер"
ROLE_AGENT = "Рекламный агент"
ROLE_CLIENT = "Заказчик"

ROLE_MAP = {
    "director": ROLE_DIRECTOR,
    "manager": ROLE_MANAGER,
    "agent": ROLE_AGENT,
    "client": ROLE_CLIENT,
}

# Формат для импорта/экспорта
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

TABLE_COLUMNS = {
    "users": ["id", "username", "password", "full_name", "role", "phone", "contact_person"],
    "companies": ["id", "user_id", "company_name", "bank_details", "phone", "contact_person"],
    "programs": ["id", "title", "air_date", "air_time", "dur_minutes", "rating", "status"],
    "prices": ["id", "prog_id", "price_per_min", "note", "updated_at"],
    "agent_rates": ["id", "agent_id", "comm_percent"],
    "requests": [
        "id", "company_id", "prog_id", "ad_dur", "req_date",
        "air_date", "status", "assigned_agent", "ag_approved",
        "man_approved", "total_cost", "notes"
    ],
    "invoices": ["id", "req_id", "manager_id", "amount", "created_at", "due_date", "paid", "paid_at"],
}