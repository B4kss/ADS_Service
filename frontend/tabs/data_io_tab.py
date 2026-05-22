from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QFileDialog, QTextEdit, QMessageBox
)

from backend.service import TelecomService
from data_io import DataIOError
from pdf_report import PdfReportError


class DataIoTab(QWidget):
    """Вкладка для импорта/экспорта данных"""

    def __init__(self, service: TelecomService, user: dict, refresh_callback):
        super().__init__()
        self.service = service
        self.user = user
        self.refresh_callback = refresh_callback
        self.build_ui()

    def build_ui(self):
        v = QVBoxLayout()

        info = QLabel(
            "JSON (telecom_ads_v1) — обмен и резервное копирование. "
            "PDF — читабельный отчёт по всем таблицам (разделы 4.1–4.7) для печати и просмотра."
        )
        info.setWordWrap(True)
        info.setObjectName("hint")
        v.addWidget(info)

        self.io_log = QTextEdit()
        self.io_log.setReadOnly(True)
        self.io_log.setMaximumHeight(140)
        v.addWidget(self.io_log)

        btn_row = QHBoxLayout()
        export_btn = QPushButton("Экспорт в JSON...")
        export_pdf_btn = QPushButton("Отчёт в PDF...")
        import_merge_btn = QPushButton("Импорт (добавить/обновить)...")
        import_replace_btn = QPushButton("Импорт (заменить всё)...")
        validate_btn = QPushButton("Проверить файл...")

        export_btn.clicked.connect(self.export_data_file)
        export_pdf_btn.clicked.connect(self.export_pdf_report)
        import_merge_btn.clicked.connect(lambda: self.import_data_file("merge"))
        import_replace_btn.clicked.connect(lambda: self.import_data_file("replace"))
        validate_btn.clicked.connect(self.validate_data_file)

        btn_row.addWidget(export_btn)
        btn_row.addWidget(export_pdf_btn)
        btn_row.addWidget(validate_btn)
        btn_row.addWidget(import_merge_btn)
        btn_row.addWidget(import_replace_btn)
        v.addLayout(btn_row)
        v.addStretch()

        self.setLayout(v)

    def _io_log(self, text: str):
        """Добавление сообщения в лог"""
        self.io_log.append(text)

    def export_data_file(self):
        """Экспорт данных в JSON"""
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Экспорт данных",
            "telecom_export.json",
            "JSON (*.json)",
        )
        if not path:
            return
        try:
            counts = self.service.export_data(path)
            summary = ", ".join(f"{k}: {v}" for k, v in counts.items())
            self._io_log(f"Экспорт выполнен: {path}")
            self._io_log(f"Записей — {summary}")
            QMessageBox.information(self, "Экспорт", f"Данные сохранены в:\n{path}\n\n{summary}")
        except Exception as exc:
            QMessageBox.warning(self, "Ошибка экспорта", str(exc))

    def export_pdf_report(self):
        """Экспорт отчёта в PDF"""
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Сохранить PDF-отчёт",
            "telecom_report.pdf",
            "PDF (*.pdf)",
        )
        if not path:
            return
        if not path.lower().endswith(".pdf"):
            path += ".pdf"
        try:
            counts = self.service.export_readable_pdf(path, self.user)
            summary = ", ".join(f"{k}: {v}" for k, v in counts.items())
            self._io_log(f"PDF-отчёт сохранён: {path}")
            self._io_log(f"Таблицы — {summary}")
            QMessageBox.information(
                self,
                "PDF-отчёт",
                f"Читабельный отчёт сохранён:\n{path}\n\n{summary}",
            )
        except PdfReportError as exc:
            self._io_log(f"Ошибка PDF: {exc}")
            QMessageBox.warning(self, "Ошибка", str(exc))
        except Exception as exc:
            self._io_log(f"Ошибка PDF: {exc}")
            QMessageBox.warning(self, "Ошибка", str(exc))

    def validate_data_file(self):
        """Проверка JSON файла перед импортом"""
        path, _ = QFileDialog.getOpenFileName(self, "Проверка файла", "", "JSON (*.json)")
        if not path:
            return
        try:
            info = self.service.validate_import_file(path)
            counts = ", ".join(f"{k}: {v}" for k, v in info["counts"].items())
            self._io_log(f"Файл корректен: {path}")
            self._io_log(f"Экспортирован: {info.get('exported_at', '—')}; записей — {counts}")
            QMessageBox.information(self, "Проверка", f"Файл соответствует формату.\n\n{counts}")
        except DataIOError as exc:
            self._io_log(f"Ошибка проверки: {exc}")
            QMessageBox.warning(self, "Ошибка", str(exc))

    def import_data_file(self, mode: str):
        """Импорт данных из JSON"""
        path, _ = QFileDialog.getOpenFileName(self, "Импорт данных", "", "JSON (*.json)")
        if not path:
            return
        if mode == "replace":
            answer = QMessageBox.question(
                self,
                "Подтверждение",
                "Все текущие данные в БД будут удалены и заменены содержимым файла. Продолжить?",
                QMessageBox.Yes | QMessageBox.No,
            )
            if answer != QMessageBox.Yes:
                return
        try:
            counts = self.service.import_data(path, mode)
            summary = ", ".join(f"{k}: {v}" for k, v in counts.items())
            self._io_log(f"Импорт ({mode}): {path}")
            self._io_log(f"Загружено — {summary}")
            QMessageBox.information(self, "Импорт", f"Импорт завершён.\n\n{summary}")
            self.refresh_callback()
        except DataIOError as exc:
            self._io_log(f"Ошибка импорта: {exc}")
            QMessageBox.warning(self, "Ошибка импорта", str(exc))