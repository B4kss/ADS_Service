from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTabWidget,
    QLabel, QPushButton, QMessageBox, QInputDialog
)

from backend.service import TelecomService
from backend.config import ROLE_MAP
from frontend.tabs.agent_tab import AgentTab
from frontend.tabs.manager_tab import ManagerTab
from frontend.tabs.director_tab import DirectorTab
from frontend.tabs.client_tab import ClientTab
from frontend.tabs.analytics_tab import AnalyticsTab
from frontend.tabs.data_io_tab import DataIoTab


class DashboardWidget(QWidget):
    """Главная панель после входа"""

    def __init__(self, service: TelecomService, user: dict, on_logout):
        super().__init__()
        self.service = service
        self.user = user
        self.on_logout = on_logout
        self.build_ui()
        self.refresh_all()

    def build_ui(self):
        layout = QVBoxLayout()

        # Верхняя панель
        header = QHBoxLayout()
        who = QLabel(f"{self.user['full_name']} ({ROLE_MAP.get(self.user['role'], self.user['role'])})")
        who.setObjectName("subtitle")

        logout_btn = QPushButton("Выйти")
        logout_btn.clicked.connect(self.on_logout)

        delete_btn = QPushButton("Удалить аккаунт")
        delete_btn.clicked.connect(self.delete_account)
        delete_btn.setStyleSheet("background-color: #8b0000; border: 1px solid #cc0000;")
        delete_btn.setToolTip("Удалить свой аккаунт без возможности восстановления")

        header.addWidget(who)
        header.addStretch()
        header.addWidget(logout_btn)
        header.addWidget(delete_btn)
        layout.addLayout(header)

        # Вкладки
        self.tabs = QTabWidget()
        role = self.user["role"]

        if role == "agent":
            self.agent_tab = AgentTab(self.service, self.user, self.refresh_all)
            self.tabs.addTab(self.agent_tab, "Операции агента")
        elif role == "manager":
            self.manager_tab = ManagerTab(self.service, self.user, self.refresh_all)
            self.tabs.addTab(self.manager_tab, "Операции менеджера")
        elif role == "director":
            self.director_tab = DirectorTab(self.service, self.user, self.refresh_all)
            self.tabs.addTab(self.director_tab, "Операции директора")
        elif role == "client":
            self.client_tab = ClientTab(self.service, self.user, self.refresh_all)
            self.tabs.addTab(self.client_tab, "Операции заказчика")

        # Аналитика (доступна всем)
        self.analytics_tab = AnalyticsTab(self.service, self.user, self.refresh_all)
        self.tabs.addTab(self.analytics_tab, "Аналитика")

        # Импорт/Экспорт (только для директора и менеджера)
        if role in ("director", "manager"):
            self.data_io_tab = DataIoTab(self.service, self.user, self.refresh_all)
            self.tabs.addTab(self.data_io_tab, "Импорт / Экспорт")

        layout.addWidget(self.tabs)
        self.setLayout(layout)

    def refresh_all(self):
        """Обновление всех вкладок"""
        self.analytics_tab.refresh()
        role = self.user["role"]
        if role == "agent":
            self.agent_tab.refresh()
        elif role == "manager":
            self.manager_tab.refresh()
        elif role == "director":
            self.director_tab.refresh()
        elif role == "client":
            self.client_tab.refresh()
        if hasattr(self, "data_io_tab"):
            pass  # data_io_tab не требует обновления

    def delete_account(self):
        """Удаление аккаунта с многоуровневым подтверждением"""
        confirm_dialog = QMessageBox(self)
        confirm_dialog.setWindowTitle("Удаление аккаунта")
        confirm_dialog.setIcon(QMessageBox.Warning)
        confirm_dialog.setText("Вы действительно хотите удалить свой аккаунт?")
        confirm_dialog.setInformativeText(
            "Все данные, связанные с аккаунтом, будут безвозвратно утеряны.\n"
            "Восстановление будет невозможно!\n\n"
            "Вы уверены?"
        )
        confirm_dialog.setStandardButtons(QMessageBox.Yes | QMessageBox.No)
        confirm_dialog.setDefaultButton(QMessageBox.No)
        confirm_dialog.button(QMessageBox.Yes).setText("Да, удалить")
        confirm_dialog.button(QMessageBox.No).setText("Нет, отмена")

        result = confirm_dialog.exec_()

        if result == QMessageBox.Yes:
            second_confirm = QMessageBox.question(
                self,
                "Последнее предупреждение",
                "Это действие НЕОБРАТИМО!\n\n"
                "Вы ТОЧНО хотите удалить аккаунт?",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No
            )

            if second_confirm == QMessageBox.Yes:
                text, ok = QInputDialog.getText(
                    self,
                    "Подтверждение удаления",
                    "Введите 'УДАЛИТЬ' для окончательного подтверждения:"
                )

                if ok and text == "УДАЛИТЬ":
                    success, message = self.service.delete_account(self.user["id"], self.user["role"])
                    if success:
                        QMessageBox.information(self, "Аккаунт удалён", message)
                        self.on_logout()
                    else:
                        QMessageBox.critical(self, "Ошибка", message)
                elif ok:
                    QMessageBox.warning(self, "Неверный ввод", "Введённый текст не совпадает с 'УДАЛИТЬ'")