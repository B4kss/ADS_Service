from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QFormLayout,
    QGroupBox, QLabel, QLineEdit, QPushButton, QDialog,
    QMessageBox, QDialogButtonBox
)

from backend.service import TelecomService
from backend.config import ROLE_AGENT, ROLE_MANAGER, ROLE_DIRECTOR, ROLE_CLIENT, ROLE_MAP
from backend.validators import validate_login, validate_password, validate_login_interactive, validate_password_interactive


class LoginWidget(QWidget):
    """Виджет выбора действия (вход/регистрация) и роли"""

    def __init__(self, service: TelecomService, on_login_success):
        super().__init__()
        self.service = service
        self.on_login_success = on_login_success
        self.current_action = None  # 'login' | 'register'
        self.build_ui()

    def build_ui(self):
        root = QVBoxLayout()
        root.setSpacing(18)
        root.setContentsMargins(30, 30, 30, 30)

        title = QLabel("Телекомпания: учет рекламы")
        title.setObjectName("title")
        title.setAlignment(Qt.AlignCenter)
        root.addWidget(title)

        # Блок выбора действия
        action_box = QGroupBox("Действие")
        action_layout = QVBoxLayout()
        login_btn = QPushButton("Вход")
        register_btn = QPushButton("Регистрация")
        login_btn.clicked.connect(lambda: self.start_action("login"))
        register_btn.clicked.connect(lambda: self.start_action("register"))
        action_layout.addWidget(login_btn)
        action_layout.addWidget(register_btn)
        action_box.setLayout(action_layout)
        root.addWidget(action_box)

        # Блок выбора роли (появляется после выбора действия)
        self.role_box = QGroupBox("Выберите роль")
        role_layout = QGridLayout()
        role_buttons = [
            (ROLE_AGENT, "agent"),
            (ROLE_MANAGER, "manager"),
            (ROLE_DIRECTOR, "director"),
            (ROLE_CLIENT, "client"),
        ]
        for index, (title_text, role_code) in enumerate(role_buttons):
            btn = QPushButton(title_text)
            btn.setMinimumHeight(52)
            btn.clicked.connect(lambda _, r=role_code: self.open_for_role(r))
            role_layout.addWidget(btn, index // 2, index % 2)

        self.role_box.setLayout(role_layout)
        self.role_box.setVisible(False)
        root.addWidget(self.role_box)

        # Подсказка с демо-аккаунтами
        demo = QLabel(
            "Демо-аккаунты: director/director123, manager/manager123, agent/agent123, client/client123"
        )
        demo.setWordWrap(True)
        demo.setObjectName("hint")
        root.addWidget(demo)
        root.addStretch()

        self.setLayout(root)

    def start_action(self, action: str):
        self.current_action = action
        self.role_box.setVisible(True)

    def open_for_role(self, selected_role: str):
        if self.current_action not in ("login", "register"):
            return

        # ЛОГИН
        if self.current_action == "login":
            dlg = RoleLoginDialog(self, selected_role)
            if dlg.exec_() != QDialog.Accepted:
                return

            username, password = dlg.credentials()
            user = self.service.authenticate(username, password)
            if not user:
                QMessageBox.warning(self, "Ошибка", "Неверный логин или пароль.")
                return
            if user["role"] != selected_role:
                QMessageBox.warning(
                    self,
                    "Ошибка роли",
                    f"Этот аккаунт относится к роли: {ROLE_MAP.get(user['role'], user['role'])}.",
                )
                return
            self.on_login_success(user)
            return

        # РЕГИСТРАЦИЯ
        dlg = RoleRegisterDialog(self, selected_role)
        if dlg.exec_() != QDialog.Accepted:
            return

        username, password = dlg.credentials()
        try:
            self.service.register_user(
                username=username,
                password=password,
                full_name=username,
                role=selected_role,
            )
        except Exception:
            QMessageBox.warning(self, "Ошибка", "Логин уже существует или данные некорректны.")
            return

        user = self.service.authenticate(username, password)
        if user:
            QMessageBox.information(self, "Успех", "Вы успешно зарегистрировались.")
            self.on_login_success(user)


class RoleLoginDialog(QDialog):
    """Диалог входа с вводом логина и пароля"""

    def __init__(self, parent, role_code: str):
        super().__init__(parent)
        self.role_code = role_code
        self.setWindowTitle(f"Вход: {ROLE_MAP.get(role_code, role_code)}")
        self.setModal(True)
        self.setMinimumWidth(380)
        self.build_ui()

    def build_ui(self):
        root = QVBoxLayout()
        form = QFormLayout()

        self.username = QLineEdit()
        self.password = QLineEdit()
        self.password.setEchoMode(QLineEdit.Password)

        form.addRow("Логин:", self.username)
        form.addRow("Пароль:", self.password)
        root.addLayout(form)

        buttons = QHBoxLayout()
        cancel_btn = QPushButton("Отмена")
        login_btn = QPushButton("Войти")
        cancel_btn.clicked.connect(self.reject)
        login_btn.clicked.connect(self.accept)
        buttons.addStretch()
        buttons.addWidget(cancel_btn)
        buttons.addWidget(login_btn)
        root.addLayout(buttons)

        self.setLayout(root)

    def credentials(self):
        return self.username.text().strip(), self.password.text()


class RoleRegisterDialog(QDialog):
    """Диалог регистрации с вводом логина, пароля и подтверждением"""

    def __init__(self, parent, role_code: str):
        super().__init__(parent)
        self.role_code = role_code
        self.setWindowTitle(f"Регистрация: {ROLE_MAP.get(role_code, role_code)}")
        self.setModal(True)
        self.setMinimumWidth(600)
        self.build_ui()

    def build_ui(self):
        root = QVBoxLayout()
        form = QFormLayout()

        self.username = QLineEdit()
        self.username.setPlaceholderText("Только буквы и пробелы, до 4 слов")
        self.password = QLineEdit()
        self.password.setEchoMode(QLineEdit.Password)
        self.password.setPlaceholderText("≥6 символов, не более 4 одинаковых подряд")

        self.password_confirm = QLineEdit()
        self.password_confirm.setEchoMode(QLineEdit.Password)
        self.password_confirm.setPlaceholderText("Повторите пароль")

        form.addRow("Логин:", self.username)
        form.addRow("Пароль:", self.password)
        form.addRow("Подтверждение пароля:", self.password_confirm)
        root.addLayout(form)

        # Подсказка с требованиями
        hint = QLabel(
            "Требования к паролю:\n"
            "• Минимум 6 символов\n"
            "• Не более 4 одинаковых символов подряд\n"
            "• Не должен быть слишком простым (не последовательности, не qwerty и т.д.)"
        )
        hint.setWordWrap(True)
        hint.setObjectName("hint")
        hint.setStyleSheet("font-size: 10px; color: #9bb0d3;")
        root.addWidget(hint)

        buttons = QHBoxLayout()
        cancel_btn = QPushButton("Отмена")
        next_btn = QPushButton("Далее")
        cancel_btn.clicked.connect(self.reject)
        next_btn.clicked.connect(self.on_next)
        buttons.addStretch()
        buttons.addWidget(cancel_btn)
        buttons.addWidget(next_btn)
        root.addLayout(buttons)

        self.setLayout(root)

    def on_next(self):
        login = self.username.text()
        password = self.password.text()
        password_confirm = self.password_confirm.text()

        # Проверка логина
        if not login:
            QMessageBox.warning(self, "Ошибка", "Введите логин.")
            return

        is_valid, error_msg = validate_login(login)
        if not is_valid:
            QMessageBox.warning(self, "Некорректный логин", error_msg)
            return

        # Проверка пароля
        if not password:
            QMessageBox.warning(self, "Ошибка", "Введите пароль.")
            return

        if password != password_confirm:
            QMessageBox.warning(self, "Ошибка", "Пароли не совпадают.")
            return

        is_valid, error_msg = validate_password(password)
        if not is_valid:
            QMessageBox.warning(self, "Некорректный пароль", error_msg)
            return

        self.accept()

    def credentials(self):
        return self.username.text().strip(), self.password.text()