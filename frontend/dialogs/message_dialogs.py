from PyQt5.QtWidgets import QMessageBox


def show_info(parent, title: str, message: str):
    """Показать информационное сообщение"""
    QMessageBox.information(parent, title, message)


def show_warning(parent, title: str, message: str):
    """Показать предупреждение"""
    QMessageBox.warning(parent, title, message)


def show_error(parent, title: str, message: str):
    """Показать сообщение об ошибке"""
    QMessageBox.critical(parent, title, message)


def show_question(
    parent,
    title: str,
    message: str,
    default_no: bool = True
) -> bool:
    """
    Показать вопрос с кнопками Да/Нет.
    Возвращает True, если пользователь нажал "Да".
    """
    buttons = QMessageBox.Yes | QMessageBox.No
    default_button = QMessageBox.No if default_no else QMessageBox.Yes
    reply = QMessageBox.question(parent, title, message, buttons, default_button)
    return reply == QMessageBox.Yes


def show_yes_no_cancel(
    parent,
    title: str,
    message: str
) -> int:
    """
    Показать вопрос с кнопками Да/Нет/Отмена.
    Возвращает:
        QMessageBox.Yes - пользователь нажал "Да"
        QMessageBox.No - пользователь нажал "Нет"
        QMessageBox.Cancel - пользователь нажал "Отмена"
    """
    return QMessageBox.question(
        parent,
        title,
        message,
        QMessageBox.Yes | QMessageBox.No | QMessageBox.Cancel,
        QMessageBox.Cancel
    )


class MessageHandler:
    """
    Класс-обёртка для удобного показа сообщений.
    Позволяет использовать цепочки вызовов.
    
    Пример использования:
        MessageHandler(parent).error("Ошибка", "Что-то пошло не так")
    """

    def __init__(self, parent):
        self.parent = parent

    def info(self, title: str, message: str):
        show_info(self.parent, title, message)
        return self

    def warning(self, title: str, message: str):
        show_warning(self.parent, title, message)
        return self

    def error(self, title: str, message: str):
        show_error(self.parent, title, message)
        return self

    def question(self, title: str, message: str, default_no: bool = True) -> bool:
        return show_question(self.parent, title, message, default_no)