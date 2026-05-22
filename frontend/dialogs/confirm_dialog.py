from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QLineEdit, QMessageBox
)
from PyQt5.QtCore import Qt


class ConfirmDialog(QDialog):
    """
    Универсальный диалог подтверждения действия.
    
    Пример использования:
        dlg = ConfirmDialog(self, "Подтверждение", "Вы уверены?", "Да, продолжить", "Нет, отмена")
        if dlg.exec_() == QDialog.Accepted:
            # действие подтверждено
    """

    def __init__(
        self,
        parent,
        title: str = "Подтверждение",
        message: str = "Вы уверены?",
        confirm_text: str = "Да",
        cancel_text: str = "Нет",
        warning: bool = False
    ):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setModal(True)
        self.setMinimumWidth(400)

        root = QVBoxLayout()
        root.setSpacing(15)
        root.setContentsMargins(20, 20, 20, 20)

        # Иконка предупреждения (опционально)
        if warning:
            warning_label = QLabel("⚠️")
            warning_label.setStyleSheet("font-size: 24px;")
            warning_label.setAlignment(Qt.AlignCenter)
            root.addWidget(warning_label)

        # Сообщение
        msg_label = QLabel(message)
        msg_label.setWordWrap(True)
        msg_label.setAlignment(Qt.AlignCenter)
        root.addWidget(msg_label)

        # Кнопки
        buttons = QHBoxLayout()
        cancel_btn = QPushButton(cancel_text)
        confirm_btn = QPushButton(confirm_text)
        cancel_btn.clicked.connect(self.reject)
        confirm_btn.clicked.connect(self.accept)

        # Для опасных действий делаем кнопку подтверждения красной
        if warning:
            confirm_btn.setStyleSheet("background-color: #8b0000; border: 1px solid #cc0000;")

        buttons.addStretch()
        buttons.addWidget(cancel_btn)
        buttons.addWidget(confirm_btn)
        root.addLayout(buttons)

        self.setLayout(root)


class DeleteAccountDialog(QDialog):
    """
    Специальный диалог для удаления аккаунта с многоуровневым подтверждением.
    Требует ввода слова "УДАЛИТЬ" для подтверждения.
    """

    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle("Удаление аккаунта")
        self.setModal(True)
        self.setMinimumWidth(450)
        self.confirmed = False
        self.build_ui()

    def build_ui(self):
        root = QVBoxLayout()
        root.setSpacing(15)
        root.setContentsMargins(20, 20, 20, 20)

        # Заголовок с предупреждением
        warning_title = QLabel("⚠️ ВНИМАНИЕ! ⚠️")
        warning_title.setStyleSheet("font-size: 16px; font-weight: bold; color: #ff6b6b;")
        warning_title.setAlignment(Qt.AlignCenter)
        root.addWidget(warning_title)

        # Основное предупреждение
        message = QLabel(
            "Вы собираетесь удалить свой аккаунт.\n\n"
            "Все данные, связанные с аккаунтом, будут безвозвратно утеряны.\n"
            "Восстановление будет невозможно!"
        )
        message.setWordWrap(True)
        message.setAlignment(Qt.AlignCenter)
        root.addWidget(message)

        # Разделитель
        line = QLabel("─" * 40)
        line.setAlignment(Qt.AlignCenter)
        root.addWidget(line)

        # Инструкция по подтверждению
        instruction = QLabel(
            "Для подтверждения удаления введите слово ниже:"
        )
        instruction.setWordWrap(True)
        root.addWidget(instruction)

        # Поле для ввода подтверждения
        self.confirm_input = QLineEdit()
        self.confirm_input.setPlaceholderText("Введите 'УДАЛИТЬ'")
        self.confirm_input.setMaxLength(20)
        root.addWidget(self.confirm_input)

        # Подсказка
        hint = QLabel("(регистр имеет значение, необходимо ввести заглавными буквами)")
        hint.setObjectName("hint")
        hint.setStyleSheet("font-size: 9px; color: #9bb0d3;")
        root.addWidget(hint)

        # Кнопки
        buttons = QHBoxLayout()
        cancel_btn = QPushButton("Отмена")
        confirm_btn = QPushButton("Удалить аккаунт")
        cancel_btn.clicked.connect(self.reject)
        confirm_btn.clicked.connect(self.try_confirm)
        confirm_btn.setStyleSheet("background-color: #8b0000; border: 1px solid #cc0000;")
        buttons.addStretch()
        buttons.addWidget(cancel_btn)
        buttons.addWidget(confirm_btn)
        root.addLayout(buttons)

        self.setLayout(root)

    def try_confirm(self):
        """Проверка введённого текста"""
        text = self.confirm_input.text().strip()
        if text == "УДАЛИТЬ":
            # Второй уровень подтверждения
            reply = QMessageBox.question(
                self,
                "Последнее предупреждение",
                "Это действие НЕОБРАТИМО!\n\n"
                "Вы ТОЧНО хотите удалить аккаунт?",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No
            )
            if reply == QMessageBox.Yes:
                self.confirmed = True
                self.accept()
        else:
            QMessageBox.warning(
                self,
                "Неверный ввод",
                f"Введённый текст '{text}' не совпадает с 'УДАЛИТЬ'.\nУдаление отменено."
            )

    def is_confirmed(self) -> bool:
        """Возвращает True, если пользователь подтвердил удаление"""
        return self.confirmed


class InputDialog(QDialog):
    """
    Диалог для ввода текста с подтверждением.
    
    Пример использования:
        dlg = InputDialog(self, "Введите название", "Новое название:")
        if dlg.exec_() == QDialog.Accepted:
            value = dlg.get_value()
    """

    def __init__(
        self,
        parent,
        title: str = "Ввод данных",
        label: str = "Введите значение:",
        placeholder: str = "",
        password_mode: bool = False
    ):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setModal(True)
        self.setMinimumWidth(400)
        self.password_mode = password_mode
        self.build_ui(label, placeholder)

    def build_ui(self, label: str, placeholder: str):
        root = QVBoxLayout()
        root.setSpacing(15)
        root.setContentsMargins(20, 20, 20, 20)

        lbl = QLabel(label)
        root.addWidget(lbl)

        self.input_field = QLineEdit()
        self.input_field.setPlaceholderText(placeholder)
        if self.password_mode:
            self.input_field.setEchoMode(QLineEdit.Password)
        root.addWidget(self.input_field)

        buttons = QHBoxLayout()
        cancel_btn = QPushButton("Отмена")
        ok_btn = QPushButton("OK")
        cancel_btn.clicked.connect(self.reject)
        ok_btn.clicked.connect(self.accept)
        buttons.addStretch()
        buttons.addWidget(cancel_btn)
        buttons.addWidget(ok_btn)
        root.addLayout(buttons)

        self.setLayout(root)

    def get_value(self) -> str:
        """Возвращает введённое значение"""
        return self.input_field.text().strip()