from PyQt5.QtWidgets import QMainWindow, QStackedWidget

from backend.service import TelecomService
from frontend.login_widget import LoginWidget
from frontend.dashboard_widget import DashboardWidget


class MainWindow(QMainWindow):
    """Главное окно приложения"""

    def __init__(self, service: TelecomService):
        super().__init__()
        self.service = service
        self.setWindowTitle("Учет рекламы телекомпании")
        self.resize(1200, 840)

        # Стек для переключения между экранами
        self.stack = QStackedWidget()
        self.setCentralWidget(self.stack)

        # Экран входа
        self.login_widget = LoginWidget(self.service, self.handle_login)
        self.stack.addWidget(self.login_widget)

    def handle_login(self, user: dict):
        """Обработчик успешного входа"""
        dashboard = DashboardWidget(self.service, user, self.handle_logout)
        self.stack.addWidget(dashboard)
        self.stack.setCurrentWidget(dashboard)

    def handle_logout(self):
        """Обработчик выхода из системы"""
        # Очищаем все дашборды из стека
        while self.stack.count() > 1:
            widget = self.stack.widget(1)
            self.stack.removeWidget(widget)
            widget.deleteLater()
        self.stack.setCurrentWidget(self.login_widget)