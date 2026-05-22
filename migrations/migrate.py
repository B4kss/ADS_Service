import os
import re
import sqlite3
from datetime import datetime
from typing import Optional, List, Dict, Any

# Константы
MIGRATIONS_TABLE = "migrations"
MIGRATIONS_DIR = os.path.dirname(__file__)


class MigrationError(Exception):
    """Ошибка при выполнении миграции"""
    pass


class MigrationManager:
    """
    Менеджер миграций базы данных.
    
    Пример использования для SQLite:
        manager = MigrationManager("sqlite", db_path="telecom.db")
        manager.initialize()
        manager.migrate()
    
    Пример использования для PostgreSQL:
        manager = MigrationManager("postgres", dsn="postgresql://user:pass@localhost/db")
        manager.initialize()
        manager.migrate()
    """

    def __init__(self, db_type: str = "sqlite", db_path: str = None, dsn: str = None):
        """
        Инициализация менеджера миграций.
        
        Args:
            db_type: Тип БД ("sqlite" или "postgres")
            db_path: Путь к файлу SQLite (для sqlite)
            dsn: Строка подключения PostgreSQL (для postgres)
        """
        self.db_type = db_type
        self.connection = None
        
        if db_type == "sqlite":
            if not db_path:
                db_path = "telecom.db"
            self.connection = sqlite3.connect(db_path)
            self.connection.row_factory = sqlite3.Row
        elif db_type == "postgres":
            try:
                import psycopg  #type: ignore
                from psycopg.rows import dict_row  #type: ignore
                self.psycopg = psycopg
                self.connection = psycopg.connect(dsn, row_factory=dict_row)
            except ImportError:
                raise MigrationError("Для PostgreSQL установите psycopg: pip install psycopg[binary]")
        else:
            raise MigrationError(f"Неподдерживаемый тип БД: {db_type}")

    def _execute(self, query: str, params: tuple = ()):
        """Выполнение SQL-запроса"""
        if self.db_type == "sqlite":
            cur = self.connection.cursor()
            cur.execute(query, params)
            self.connection.commit()
            return cur
        else:  # postgres
            with self.connection.cursor() as cur:
                # Преобразуем ? в %s для PostgreSQL
                query = query.replace("?", "%s")
                cur.execute(query, params)
                self.connection.commit()
                return cur

    def _fetchall(self, query: str, params: tuple = ()) -> List[Dict]:
        """Получение всех записей"""
        if self.db_type == "sqlite":
            cur = self.connection.cursor()
            cur.execute(query, params)
            return [dict(row) for row in cur.fetchall()]
        else:
            with self.connection.cursor() as cur:
                query = query.replace("?", "%s")
                cur.execute(query, params)
                return [dict(row) for row in cur.fetchall()]

    def _fetchone(self, query: str, params: tuple = ()) -> Optional[Dict]:
        """Получение одной записи"""
        rows = self._fetchall(query, params)
        return rows[0] if rows else None

    def initialize(self):
        """Инициализация таблицы миграций"""
        self._execute(f"""
            CREATE TABLE IF NOT EXISTS {MIGRATIONS_TABLE} (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                version TEXT NOT NULL UNIQUE,
                name TEXT NOT NULL,
                applied_at TEXT NOT NULL,
                description TEXT
            )
        """)

    def get_applied_migrations(self) -> List[Dict]:
        """Получение списка применённых миграций"""
        return self._fetchall(f"SELECT * FROM {MIGRATIONS_TABLE} ORDER BY id")

    def get_current_version(self) -> Optional[str]:
        """Получение текущей версии БД"""
        row = self._fetchone(f"SELECT version FROM {MIGRATIONS_TABLE} ORDER BY id DESC LIMIT 1")
        return row["version"] if row else None

    def apply_migration(self, version: str, name: str, sql: str, description: str = ""):
        """
        Применение миграции.
        
        Args:
            version: Версия миграции (например, "001")
            name: Название миграции
            sql: SQL-код миграции
            description: Описание миграции
        """
        try:
            # Выполняем миграцию
            self._execute(sql)
            
            # Записываем в журнал
            self._execute(f"""
                INSERT INTO {MIGRATIONS_TABLE} (version, name, applied_at, description)
                VALUES (?, ?, ?, ?)
            """, (version, name, datetime.now().isoformat(), description))
            
            print(f"✅ Применена миграция {version}: {name}")
        except Exception as e:
            raise MigrationError(f"Ошибка при применении миграции {version}: {e}")

    def migrate(self, target_version: Optional[str] = None):
        """
        Запуск всех неприменённых миграций.
        
        Args:
            target_version: Целевая версия (если None, то последняя)
        """
        # Получаем список миграций
        migrations = self._get_available_migrations()
        
        # Получаем применённые версии
        applied = {m["version"] for m in self.get_applied_migrations()}
        
        # Сортируем миграции по версии
        sorted_migrations = sorted(migrations.items(), key=lambda x: x[0])
        
        applied_count = 0
        for version, info in sorted_migrations:
            if version in applied:
                continue
            
            if target_version and version > target_version:
                break
            
            self.apply_migration(version, info["name"], info["sql"], info.get("description", ""))
            applied_count += 1
        
        if applied_count == 0:
            print("Нет новых миграций для применения")
        else:
            print(f"Применено {applied_count} миграций")

    def rollback(self, steps: int = 1):
        """
        Откат последних миграций.
        
        Args:
            steps: Количество миграций для отката
        """
        applied = self.get_applied_migrations()
        
        if steps > len(applied):
            steps = len(applied)
        
        for i in range(steps):
            migration = applied[-1 - i]
            version = migration["version"]
            
            # Получаем SQL для отката
            rollback_sql = self._get_rollback_sql(version)
            if rollback_sql:
                self._execute(rollback_sql)
            
            # Удаляем запись о миграции
            self._execute(f"DELETE FROM {MIGRATIONS_TABLE} WHERE version=?", (version,))
            print(f"⏪ Откачена миграция {version}")

    def _get_available_migrations(self) -> Dict[str, Dict]:
        """
        Получение списка доступных миграций из файлов.
        
        Структура файлов миграций:
            migrations/001_initial_schema.sql
            migrations/002_add_email_to_users.sql
            migrations/002_add_email_to_users_down.sql (опционально)
        """
        migrations = {}
        
        if not os.path.exists(MIGRATIONS_DIR):
            return migrations
        
        for filename in os.listdir(MIGRATIONS_DIR):
            if not filename.endswith(".sql") or filename.endswith("_down.sql"):
                continue
            
            # Парсим имя файла: 001_initial_schema.sql
            match = re.match(r"^(\d+)_(.+?)\.sql$", filename)
            if not match:
                continue
            
            version = match.group(1)
            name = match.group(2)
            
            # Читаем SQL
            with open(os.path.join(MIGRATIONS_DIR, filename), "r", encoding="utf-8") as f:
                sql = f.read()
            
            # Проверяем наличие файла отката
            down_file = filename.replace(".sql", "_down.sql")
            has_rollback = os.path.exists(os.path.join(MIGRATIONS_DIR, down_file))
            
            migrations[version] = {
                "name": name,
                "sql": sql,
                "has_rollback": has_rollback,
                "filename": filename
            }
        
        return migrations

    def _get_rollback_sql(self, version: str) -> Optional[str]:
        """Получение SQL для отката миграции"""
        down_file = None
        
        for filename in os.listdir(MIGRATIONS_DIR):
            if filename.startswith(f"{version}_") and filename.endswith("_down.sql"):
                down_file = filename
                break
        
        if down_file:
            with open(os.path.join(MIGRATIONS_DIR, down_file), "r", encoding="utf-8") as f:
                return f.read()
        
        return None

    def close(self):
        """Закрытие соединения с БД"""
        if self.connection:
            self.connection.close()


def run_migrations(db_type: str = "sqlite", db_path: str = None, dsn: str = None):
    """
    Утилита для запуска миграций из командной строки.
    """
    manager = MigrationManager(db_type, db_path, dsn)
    try:
        manager.initialize()
        manager.migrate()
    finally:
        manager.close()


def create_migration(name: str, description: str = ""):
    """
    Создание шаблона новой миграции.
    
    Args:
        name: Название миграции (например, "add_email_to_users")
        description: Описание миграции
    """
    # Определяем следующую версию
    existing = [f for f in os.listdir(MIGRATIONS_DIR) if f.endswith(".sql") and not f.endswith("_down.sql")]
    versions = [int(re.match(r"^(\d+)", f).group(1)) for f in existing if re.match(r"^(\d+)", f)]
    next_version = max(versions) + 1 if versions else 1
    version_str = f"{next_version:03d}"
    
    # Создаём файл миграции
    filename = f"{version_str}_{name}.sql"
    filepath = os.path.join(MIGRATIONS_DIR, filename)
    
    # Создаём файл отката
    down_filename = f"{version_str}_{name}_down.sql"
    down_filepath = os.path.join(MIGRATIONS_DIR, down_filename)
    
    # Шаблон миграции
    template = f"""-- =====================================================
-- Миграция: {version_str}_{name}
-- Описание: {description}
-- Дата создания: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
-- =====================================================

-- UP: Применение миграции
-- =====================================================

-- ВСТАВЬТЕ ВАШ SQL ЗДЕСЬ


-- =====================================================
-- Конец миграции
-- =====================================================
"""
    
    # Шаблон отката
    down_template = f"""-- =====================================================
-- Откат миграции: {version_str}_{name}
-- =====================================================

-- DOWN: Откат миграции
-- =====================================================

-- ВСТАВЬТЕ SQL ДЛЯ ОТКАТА ЗДЕСЬ


-- =====================================================
-- Конец отката
-- =====================================================
"""
    
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(template)
    
    with open(down_filepath, "w", encoding="utf-8") as f:
        f.write(down_template)
    
    print(f"✅ Создана миграция: {filename}")
    print(f"✅ Создан файл отката: {down_filename}")
    print(f"\n📝 Отредактируйте файлы и заполните SQL:")
    print(f"   - {filepath}")
    print(f"   - {down_filepath}")


def get_current_version(db_type: str = "sqlite", db_path: str = None, dsn: str = None) -> Optional[str]:
    """Получение текущей версии БД"""
    manager = MigrationManager(db_type, db_path, dsn)
    try:
        manager.initialize()
        return manager.get_current_version()
    finally:
        manager.close()


# =====================================================
# Командная строка
# =====================================================
if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Управление миграциями БД")
    parser.add_argument("command", choices=["migrate", "create", "version", "rollback"],
                        help="Команда: migrate (применить миграции), create (создать новую), version (текущая версия), rollback (откат)")
    parser.add_argument("--name", "-n", help="Название миграции (для create)")
    parser.add_argument("--description", "-d", default="", help="Описание миграции (для create)")
    parser.add_argument("--steps", "-s", type=int, default=1, help="Количество миграций для отката")
    parser.add_argument("--db-type", default="sqlite", choices=["sqlite", "postgres"], help="Тип БД")
    parser.add_argument("--db-path", default="telecom.db", help="Путь к SQLite БД")
    parser.add_argument("--dsn", help="DSN для PostgreSQL (postgresql://user:pass@localhost/db)")
    
    args = parser.parse_args()
    
    if args.command == "create":
        if not args.name:
            print("❌ Укажите --name для создания миграции")
        else:
            create_migration(args.name, args.description)
    
    elif args.command == "migrate":
        run_migrations(args.db_type, args.db_path, args.dsn)
    
    elif args.command == "version":
        version = get_current_version(args.db_type, args.db_path, args.dsn)
        print(f"Текущая версия БД: {version or 'не установлена'}")
    
    elif args.command == "rollback":
        manager = MigrationManager(args.db_type, args.db_path, args.dsn)
        try:
            manager.initialize()
            manager.rollback(args.steps)
        finally:
            manager.close()