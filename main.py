import sys
import os

# Добавляем текущую директорию в путь для импорта
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PyQt5.QtWidgets import QApplication
from PyQt5.QtGui import QFont

from backend.database import Database
from backend.service import TelecomService
from frontend.main_window import MainWindow
from frontend.styles import apply_styles


def main():
    """Запуск приложения"""
    app = QApplication(sys.argv)
    app.setFont(QFont("Segoe UI", 10))
    apply_styles(app)
    
    # Инициализация БД
    db = Database()
    service = TelecomService(db)
    
    # Запуск GUI
    window = MainWindow(service)
    window.show()
    
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()