from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QFormLayout, QGroupBox,
    QComboBox, QDoubleSpinBox, QLineEdit, QPushButton,
    QListWidget, QMessageBox
)

from backend.service import TelecomService


class ManagerTab(QWidget):
    """Вкладка для работы менеджера"""

    def __init__(self, service: TelecomService, user: dict, refresh_callback):
        super().__init__()
        self.service = service
        self.user = user
        self.refresh_callback = refresh_callback
        self.build_ui()

    def build_ui(self):
        v = QVBoxLayout()

        # 1) Управление стоимостью рекламы
        pricing_box = QGroupBox("1) Управление стоимостью рекламы")
        pf = QFormLayout()
        self.m_program = QComboBox()
        self.m_price = QDoubleSpinBox()
        self.m_price.setMaximum(99999999)
        self.m_price.setSuffix(" руб.")
        self.m_note = QLineEdit()
        set_price_btn = QPushButton("Обновить стоимость")
        set_price_btn.clicked.connect(self.manager_set_price)
        pf.addRow("Передача:", self.m_program)
        pf.addRow("Цена за минуту:", self.m_price)
        pf.addRow("Комментарий:", self.m_note)
        pf.addRow(set_price_btn)
        pricing_box.setLayout(pf)
        v.addWidget(pricing_box)

        # 2) Подтверждение заявки
        req_box = QGroupBox("2) Подтверждение заявки")
        rl = QVBoxLayout()
        self.m_req_list = QListWidget()
        btn = QPushButton("Подтвердить (менеджер)")
        btn.clicked.connect(self.manager_confirm_request)
        rl.addWidget(self.m_req_list)
        rl.addWidget(btn)
        req_box.setLayout(rl)
        v.addWidget(req_box)

        # 3) Управление ставками агентов
        rate_box = QGroupBox("3) Управление ставками агентов")
        rf = QFormLayout()
        self.m_agent = QComboBox()
        self.m_commission = QDoubleSpinBox()
        self.m_commission.setRange(0, 100)
        self.m_commission.setSuffix(" %")
        save_comm_btn = QPushButton("Сохранить ставку")
        save_comm_btn.clicked.connect(self.manager_set_commission)
        rf.addRow("Агент:", self.m_agent)
        rf.addRow("Комиссия:", self.m_commission)
        rf.addRow(save_comm_btn)
        rate_box.setLayout(rf)
        v.addWidget(rate_box)

        # 4) Формирование счета
        inv_box = QGroupBox("4) Формирование счета")
        il = QVBoxLayout()
        self.m_invoice_list = QListWidget()
        inv_btn = QPushButton("Сформировать счет")
        inv_btn.clicked.connect(self.manager_create_invoice)
        il.addWidget(self.m_invoice_list)
        il.addWidget(inv_btn)
        inv_box.setLayout(il)
        v.addWidget(inv_box)

        self.setLayout(v)

    def refresh(self):
        """Обновление данных на вкладке"""
        self.refresh_programs()
        self.refresh_requests()
        self.refresh_agents()
        self.refresh_invoices()

    def refresh_programs(self):
        """Обновление списка программ"""
        programs = self.service.get_manager_programs()
        self.m_program.clear()
        for p in programs:
            self.m_program.addItem(
                f"{p['id']} | {p['title']} ({p['air_date']} {p['air_time']})",
                p["id"],
            )

    def refresh_requests(self):
        """Обновление списка заявок на подтверждение"""
        reqs = self.service.get_manager_pending_requests()
        self.m_req_list.clear()
        for r in reqs:
            self.m_req_list.addItem(
                f"#{r['id']} | {r['company_name']} | {r['title']} | {r['ad_dur']} сек"
            )

    def refresh_agents(self):
        """Обновление списка агентов"""
        agents = self.service.get_agents()
        self.m_agent.clear()
        for a in agents:
            self.m_agent.addItem(f"{a['id']} | {a['full_name']}", a["id"])

    def refresh_invoices(self):
        """Обновление списка заявок для выставления счетов"""
        inv = self.service.get_uninvoiced_requests()
        self.m_invoice_list.clear()
        for r in inv:
            self.m_invoice_list.addItem(
                f"#{r['id']} | {r['company_name']} | {r['title']} | {r['total_cost']:.2f} руб."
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

    def manager_set_price(self):
        """Установка цены на передачу"""
        pid = self.m_program.currentData()
        price = self.m_price.value()
        note = self.m_note.text().strip()
        self.service.set_program_price(pid, price, note)
        QMessageBox.information(self, "Успех", "Стоимость обновлена.")
        self.refresh()

    def manager_confirm_request(self):
        """Подтверждение заявки менеджером"""
        rid = self._selected_id_from_list(self.m_req_list)
        if not rid:
            QMessageBox.warning(self, "Ошибка", "Выберите заявку.")
            return
        cost = self.service.approve_request_by_manager(rid)
        if cost is None:
            QMessageBox.warning(self, "Ошибка", "Для передачи не задана стоимость.")
            return
        QMessageBox.information(self, "Успех", f"Заявка подтверждена. Стоимость: {cost:.2f} руб.")
        self.refresh()
        self.refresh_callback()

    def manager_set_commission(self):
        """Установка комиссии агенту"""
        aid = self.m_agent.currentData()
        pct = self.m_commission.value()
        self.service.set_agent_commission(aid, pct)
        QMessageBox.information(self, "Успех", "Ставка агента обновлена.")
        self.refresh()

    def manager_create_invoice(self):
        """Создание счёта по заявке"""
        rid = self._selected_id_from_list(self.m_invoice_list)
        if not rid:
            QMessageBox.warning(self, "Ошибка", "Выберите заявку.")
            return
        self.service.create_invoice(rid, self.user["id"])
        QMessageBox.information(self, "Успех", "Счет сформирован.")
        self.refresh()
        self.refresh_callback()