from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QFormLayout, QGroupBox,
    QLineEdit, QTextEdit, QPushButton, QListWidget,
    QTableWidget, QTableWidgetItem, QLabel, QMessageBox
)

from backend.service import TelecomService
from backend.validators import validate_login_interactive, validate_password_interactive


class AgentTab(QWidget):
    """Вкладка для работы агента"""

    def __init__(self, service: TelecomService, user: dict, refresh_callback):
        super().__init__()
        self.service = service
        self.user = user
        self.refresh_callback = refresh_callback
        self.build_ui()

    def build_ui(self):
        v = QVBoxLayout()

        # 1) Регистрация нового заказчика
        reg_box = QGroupBox("1) Регистрация нового заказчика")
        form = QFormLayout()
        self.a_username = QLineEdit()
        self.a_password = QLineEdit()
        self.a_company = QLineEdit()
        self.a_bank = QTextEdit()
        self.a_bank.setMaximumHeight(60)
        self.a_phone = QLineEdit()
        self.a_contact = QLineEdit()
        form.addRow("Логин:", self.a_username)
        form.addRow("Пароль:", self.a_password)
        form.addRow("Компания:", self.a_company)
        form.addRow("Реквизиты:", self.a_bank)
        form.addRow("Телефон:", self.a_phone)
        form.addRow("Контакт:", self.a_contact)
        btn = QPushButton("Зарегистрировать заказчика")
        btn.clicked.connect(self.agent_register_client)
        form.addRow(btn)
        reg_box.setLayout(form)
        v.addWidget(reg_box)

        # 2) Подтверждение заявки
        req_box = QGroupBox("2) Подтверждение заявки")
        req_layout = QVBoxLayout()
        self.agent_req_list = QListWidget()
        btn_confirm = QPushButton("Подтвердить выбранную заявку")
        btn_confirm.clicked.connect(self.agent_confirm_request)
        req_layout.addWidget(self.agent_req_list)
        req_layout.addWidget(btn_confirm)
        req_box.setLayout(req_layout)
        v.addWidget(req_box)

        # 3) Личный рейтинг продаж
        rating_box = QGroupBox("3) Личный рейтинг продаж")
        rb = QVBoxLayout()
        self.agent_rating_lbl = QLabel("-")
        self.agent_rating_lbl.setObjectName("kpi")
        rb.addWidget(self.agent_rating_lbl)
        rating_box.setLayout(rb)
        v.addWidget(rating_box)

        # 4) Сетка вещания и рейтинг
        grid_box = QGroupBox("4) Сетка вещания и рейтинг")
        gb = QVBoxLayout()
        self.agent_program_table = QTableWidget()
        self.agent_program_table.setColumnCount(6)
        self.agent_program_table.setHorizontalHeaderLabels(
            ["ID", "Передача", "Дата", "Время", "Рейтинг", "Цена/мин"]
        )
        gb.addWidget(self.agent_program_table)
        grid_box.setLayout(gb)
        v.addWidget(grid_box)

        self.setLayout(v)

    def refresh(self):
        """Обновление данных на вкладке"""
        self.refresh_requests()
        self.refresh_programs()
        self.refresh_rating()

    def refresh_requests(self):
        """Обновление списка заявок"""
        requests = self.service.get_pending_agent_requests()
        self.agent_req_list.clear()
        for r in requests:
            self.agent_req_list.addItem(
                f"#{r['id']} | {r['company_name']} | {r['title']} | {r['ad_dur']} сек | {r['status']}"
            )

    def refresh_programs(self):
        """Обновление таблицы передач"""
        programs = self.service.get_programs()
        self.agent_program_table.setRowCount(len(programs))
        for i, p in enumerate(programs):
            self.agent_program_table.setItem(i, 0, QTableWidgetItem(str(p["id"])))
            self.agent_program_table.setItem(i, 1, QTableWidgetItem(p["title"]))
            self.agent_program_table.setItem(i, 2, QTableWidgetItem(p["air_date"]))
            self.agent_program_table.setItem(i, 3, QTableWidgetItem(p["air_time"]))
            self.agent_program_table.setItem(i, 4, QTableWidgetItem(str(p["rating"])))
            self.agent_program_table.setItem(i, 5, QTableWidgetItem(f"{p['price_per_min']:.2f}"))

    def refresh_rating(self):
        """Обновление личного рейтинга продаж"""
        stats = self.service.get_agent_sales_summary(self.user["id"])
        self.agent_rating_lbl.setText(
            f"Продажи: {stats['sales']:.2f} руб. | Комиссия: {stats['pct']}% | Начисление: {stats['salary']:.2f} руб."
        )

    def agent_register_client(self):
        """Регистрация нового заказчика"""
        username = self.a_username.text()
        password = self.a_password.text()
        company = self.a_company.text().strip()
        bank = self.a_bank.toPlainText().strip()
        phone = self.a_phone.text().strip()
        contact = self.a_contact.text().strip()

        # Проверка логина
        if not validate_login_interactive(self, username):
            return

        if not username or not password:
            QMessageBox.warning(self, "Ошибка", "Заполните логин и пароль.")
            return

        if not validate_password_interactive(self, password):
            return

        if not company or not bank:
            QMessageBox.warning(self, "Ошибка", "Заполните компанию и реквизиты.")
            return

        try:
            self.service.register_client_user(
                username=username,
                password=password,
                full_name=contact or company,
                company_name=company,
                bank_details=bank,
                phone=phone,
                contact_person=contact,
            )
        except Exception:
            QMessageBox.warning(self, "Ошибка", "Логин уже существует или данные некорректны.")
            return

        QMessageBox.information(self, "Успех", "Заказчик зарегистрирован.")
        self.a_username.clear()
        self.a_password.clear()
        self.a_company.clear()
        self.a_bank.clear()
        self.a_phone.clear()
        self.a_contact.clear()
        self.refresh()

    def _selected_id_from_list(self, list_widget):
        """Извлечение ID из выбранного элемента списка"""
        item = list_widget.currentItem()
        if not item:
            return None
        txt = item.text()
        if not txt.startswith("#"):
            return None
        try:
            return int(txt.split("|")[0].strip().replace("#", ""))
        except ValueError:
            return None

    def agent_confirm_request(self):
        """Подтверждение выбранной заявки"""
        rid = self._selected_id_from_list(self.agent_req_list)
        if not rid:
            QMessageBox.warning(self, "Ошибка", "Выберите заявку.")
            return
        self.service.approve_request_by_agent(rid, self.user["id"])
        QMessageBox.information(self, "Успех", "Заявка подтверждена агентом.")
        self.refresh()
        self.refresh_callback()