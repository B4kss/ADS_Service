from PyQt5.QtWidgets import (
    QWidget, QGridLayout, QGroupBox, QVBoxLayout,
    QLabel, QTableWidget, QTableWidgetItem
)
from PyQt5.QtCore import Qt

from backend.service import TelecomService


class AnalyticsTab(QWidget):
    """Вкладка с аналитикой"""

    def __init__(self, service: TelecomService, user: dict, refresh_callback):
        super().__init__()
        self.service = service
        self.user = user
        self.refresh_callback = refresh_callback
        self.build_ui()

    def build_ui(self):
        g = QGridLayout()

        # KPI метрики
        self.kpi_total_requests = QLabel("-")
        self.kpi_approved = QLabel("-")
        self.kpi_revenue = QLabel("-")
        self.kpi_paid = QLabel("-")

        items = [
            ("Всего заявок", self.kpi_total_requests),
            ("Подтверждено", self.kpi_approved),
            ("Выручка (начислено)", self.kpi_revenue),
            ("Оплачено счетов", self.kpi_paid),
        ]
        for i, (name, lbl) in enumerate(items):
            box = QGroupBox(name)
            v = QVBoxLayout()
            lbl.setObjectName("kpi")
            lbl.setAlignment(Qt.AlignCenter)
            v.addWidget(lbl)
            box.setLayout(v)
            g.addWidget(box, i // 2, i % 2)

        # Таблица с рейтингом передач
        self.analytics_programs = QTableWidget()
        self.analytics_programs.setColumnCount(3)
        self.analytics_programs.setHorizontalHeaderLabels(["Передача", "Средний рейтинг", "Заявки"])
        g.addWidget(self.analytics_programs, 2, 0, 1, 2)

        self.setLayout(g)

    def refresh(self):
        """Обновление аналитических данных"""
        snapshot = self.service.get_analytics_snapshot()
        self.kpi_total_requests.setText(str(snapshot["total"]))
        self.kpi_approved.setText(str(snapshot["approved"]))
        self.kpi_revenue.setText(f"{snapshot['revenue']:,.2f} руб.".replace(",", " "))
        self.kpi_paid.setText(str(snapshot["paid"]))

        rows = snapshot["program_rows"]
        self.analytics_programs.setRowCount(len(rows))
        for r, row in enumerate(rows):
            self.analytics_programs.setItem(r, 0, QTableWidgetItem(row["title"]))
            self.analytics_programs.setItem(r, 1, QTableWidgetItem(str(row["avg_rating"])))
            self.analytics_programs.setItem(r, 2, QTableWidgetItem(str(row["req_count"])))