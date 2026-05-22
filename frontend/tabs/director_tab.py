from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QFormLayout, QGroupBox,
    QLineEdit, QDateEdit, QSpinBox, QDoubleSpinBox,
    QComboBox, QPushButton, QListWidget, QInputDialog,
    QMessageBox
)

from backend.service import TelecomService


class DirectorTab(QWidget):
    """Вкладка для работы директора"""

    def __init__(self, service: TelecomService, user: dict, refresh_callback):
        super().__init__()
        self.service = service
        self.user = user
        self.refresh_callback = refresh_callback
        self.build_ui()

    def build_ui(self):
        v = QVBoxLayout()

        # 1) Создание эфирной сетки
        create_box = QGroupBox("1) Создание эфирной сетки")
        cf = QFormLayout()
        self.d_title = QLineEdit()
        self.d_date = QDateEdit()
        self.d_date.setCalendarPopup(True)
        self.d_duration = QSpinBox()
        self.d_duration.setRange(5, 300)
        self.d_time = QLineEdit("20:00")
        self.d_rating = QDoubleSpinBox()
        self.d_rating.setRange(0, 10)
        self.d_rating.setSingleStep(0.1)
        self.d_rating.setValue(5.0)
        create_btn = QPushButton("Добавить передачу")
        create_btn.clicked.connect(self.director_create_program)
        cf.addRow("Название:", self.d_title)
        cf.addRow("Дата:", self.d_date)
        cf.addRow("Время (HH:MM):", self.d_time)
        cf.addRow("Длительность:", self.d_duration)
        cf.addRow("Рейтинг:", self.d_rating)
        cf.addRow(create_btn)
        create_box.setLayout(cf)
        v.addWidget(create_box)

        # 2) Обновление рейтинга
        upd_box = QGroupBox("2) Обновление рейтинга")
        uf = QFormLayout()
        self.d_program_rating = QComboBox()
        self.d_new_rating = QDoubleSpinBox()
        self.d_new_rating.setRange(0, 10)
        self.d_new_rating.setSingleStep(0.1)
        upd_btn = QPushButton("Обновить рейтинг")
        upd_btn.clicked.connect(self.director_update_rating)
        uf.addRow("Передача:", self.d_program_rating)
        uf.addRow("Новый рейтинг:", self.d_new_rating)
        uf.addRow(upd_btn)
        upd_box.setLayout(uf)
        v.addWidget(upd_box)

        # 3) Отмена или замена передачи
        cancel_box = QGroupBox("3) Отмена или замена передачи")
        cl = QVBoxLayout()
        self.d_programs_list = QListWidget()
        cancel_btn = QPushButton("Отменить выбранную")
        cancel_btn.clicked.connect(self.director_cancel_program)
        replace_btn = QPushButton("Заменить названием...")
        replace_btn.clicked.connect(self.director_replace_program)
        restore_btn = QPushButton("Восстановить передачу")
        restore_btn.clicked.connect(self.director_restore_program)
        cl.addWidget(self.d_programs_list)
        cl.addWidget(cancel_btn)
        cl.addWidget(replace_btn)
        cl.addWidget(restore_btn)
        cancel_box.setLayout(cl)
        v.addWidget(cancel_box)

        self.setLayout(v)

    def refresh(self):
        """Обновление данных на вкладке"""
        programs = self.service.get_director_programs()
        self.d_program_rating.clear()
        self.d_programs_list.clear()
        for p in programs:
            label = f"#{p['id']} | {p['title']} | {p['air_date']} {p['air_time']} | rating={p['rating']} | {p['status']}"
            self.d_program_rating.addItem(label, p["id"])
            self.d_programs_list.addItem(label)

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

    def director_create_program(self):
        """Создание новой передачи"""
        title = self.d_title.text().strip()
        if not title:
            QMessageBox.warning(self, "Ошибка", "Введите название передачи.")
            return
        date_str = self.d_date.date().toString("yyyy-MM-dd")
        time_str = self.d_time.text().strip()
        duration = self.d_duration.value()
        rating = self.d_rating.value()

        self.service.create_program(title, date_str, time_str, duration, rating)
        QMessageBox.information(self, "Успех", "Передача добавлена в сетку вещания.")
        self.d_title.clear()
        self.refresh()
        self.refresh_callback()

    def director_update_rating(self):
        """Обновление рейтинга передачи"""
        pid = self.d_program_rating.currentData()
        new_rating = self.d_new_rating.value()
        self.service.update_program_rating(pid, new_rating)
        QMessageBox.information(self, "Успех", "Рейтинг передачи обновлен.")
        self.refresh()
        self.refresh_callback()

    def director_cancel_program(self):
        """Отмена передачи"""
        pid = self._selected_id_from_list(self.d_programs_list)
        if not pid:
            QMessageBox.warning(self, "Ошибка", "Выберите передачу.")
            return
        self.service.cancel_program(pid)
        QMessageBox.information(self, "Успех", "Передача отменена.")
        self.refresh()

    def director_replace_program(self):
        """Замена названия передачи"""
        pid = self._selected_id_from_list(self.d_programs_list)
        if not pid:
            QMessageBox.warning(self, "Ошибка", "Выберите передачу.")
            return
        new_title, ok = QInputDialog.getText(self, "Замена передачи", "Новое название:")
        if not ok or not new_title.strip():
            return
        self.service.replace_program(pid, new_title.strip())
        QMessageBox.information(self, "Успех", "Передача заменена.")
        self.refresh()

    def director_restore_program(self):
        """Восстановление отменённой передачи"""
        pid = self._selected_id_from_list(self.d_programs_list)
        if not pid:
            QMessageBox.warning(self, "Ошибка", "Выберите передачу.")
            return
        self.service.restore_program(pid)
        QMessageBox.information(self, "Успех", "Передача восстановлена.")
        self.refresh()