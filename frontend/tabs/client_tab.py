from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QFormLayout, QGroupBox,
    QLineEdit, QTextEdit, QSpinBox, QDateEdit,
    QComboBox, QPushButton, QListWidget, QMessageBox
)

from backend.service import TelecomService


class ClientTab(QWidget):
    """Вкладка для работы клиента"""

    def __init__(self, service: TelecomService, user: dict, refresh_callback):
        super().__init__()
        self.service = service
        self.user = user
        self.refresh_callback = refresh_callback
        self.build_ui()

    def build_ui(self):
        v = QVBoxLayout()

        # 1) Регистрация компании / обновление данных
        reg_box = QGroupBox("1) Регистрация компании / обновление данных")
        rf = QFormLayout()
        self.c_company = QLineEdit()
        self.c_bank = QTextEdit()
        self.c_bank.setMaximumHeight(60)
        self.c_phone = QLineEdit()
        self.c_contact = QLineEdit()
        save_btn = QPushButton("Сохранить данные компании")
        save_btn.clicked.connect(self.client_save_company)
        rf.addRow("Компания:", self.c_company)
        rf.addRow("Реквизиты:", self.c_bank)
        rf.addRow("Телефон:", self.c_phone)
        rf.addRow("Контакт:", self.c_contact)
        rf.addRow(save_btn)
        reg_box.setLayout(rf)
        v.addWidget(reg_box)

        # 2) Бронирование эфирного времени
        book_box = QGroupBox("2) Бронирование эфирного времени")
        bf = QFormLayout()
        self.c_program = QComboBox()
        self.c_duration = QSpinBox()
        self.c_duration.setRange(5, 180)
        self.c_air_date = QDateEdit()
        self.c_air_date.setCalendarPopup(True)
        self.c_notes = QLineEdit()
        book_btn = QPushButton("Создать заявку")
        book_btn.clicked.connect(self.client_book)
        bf.addRow("Передача:", self.c_program)
        bf.addRow("Длительность ролика (сек):", self.c_duration)
        bf.addRow("Желаемая дата:", self.c_air_date)
        bf.addRow("Комментарий:", self.c_notes)
        bf.addRow(book_btn)
        book_box.setLayout(bf)
        v.addWidget(book_box)

        # 3) Оплата размещения
        pay_box = QGroupBox("3) Оплата размещения")
        pl = QVBoxLayout()
        self.c_invoices = QListWidget()
        pay_btn = QPushButton("Отметить как оплачено")
        pay_btn.clicked.connect(self.client_pay_invoice)
        pl.addWidget(self.c_invoices)
        pl.addWidget(pay_btn)
        pay_box.setLayout(pl)
        v.addWidget(pay_box)

        self.setLayout(v)

    def refresh(self):
        """Обновление данных на вкладке"""
        self.refresh_company()
        self.refresh_programs()
        self.refresh_invoices()

    def refresh_company(self):
        """Обновление данных компании"""
        company = self.service.get_company_by_user(self.user["id"])
        if company:
            self.c_company.setText(company["company_name"])
            self.c_bank.setPlainText(company["bank_details"])
            self.c_phone.setText(company["phone"] or "")
            self.c_contact.setText(company["contact_person"] or "")

    def refresh_programs(self):
        """Обновление списка доступных передач"""
        programs = self.service.get_programs()
        self.c_program.clear()
        for p in programs:
            if p["status"] == "canceled":
                continue
            text = (
                f"{p['id']} | {p['title']} | {p['air_date']} {p['air_time']} | "
                f"рейт. {p['rating']} | {p['price_per_min']:.2f} руб/мин"
            )
            self.c_program.addItem(text, p["id"])

    def refresh_invoices(self):
        """Обновление списка счетов"""
        invoices = self.service.get_client_invoices(self.user["id"])
        self.c_invoices.clear()
        for inv in invoices:
            status = "оплачен" if inv["paid"] else "не оплачен"
            self.c_invoices.addItem(
                f"#{inv['id']} | заявка #{inv['req_id']} | {inv['title']} | {inv['amount']:.2f} руб. | {status}"
            )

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

    def client_save_company(self):
        """Сохранение данных компании"""
        self.service.save_company(
            self.user["id"],
            self.c_company.text().strip(),
            self.c_bank.toPlainText().strip(),
            self.c_phone.text().strip(),
            self.c_contact.text().strip(),
        )
        QMessageBox.information(self, "Успех", "Данные компании сохранены.")

    def client_book(self):
        """Создание заявки на рекламу"""
        ok = self.service.create_request(
            self.user["id"],
            self.c_program.currentData(),
            self.c_duration.value(),
            self.c_air_date.date().toString("yyyy-MM-dd"),
            self.c_notes.text().strip(),
        )
        if not ok:
            QMessageBox.warning(self, "Ошибка", "Сначала заполните данные компании.")
            return
        QMessageBox.information(self, "Успех", "Заявка на рекламу создана.")
        self.c_notes.clear()
        self.refresh_callback()

    def client_pay_invoice(self):
        """Оплата счёта"""
        iid = self._selected_id_from_list(self.c_invoices)
        if not iid:
            QMessageBox.warning(self, "Ошибка", "Выберите счет.")
            return
        self.service.pay_invoice(iid)
        QMessageBox.information(self, "Успех", "Оплата зафиксирована.")
        self.refresh()
        self.refresh_callback()