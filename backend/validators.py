import re

def validate_login(login: str) -> tuple[bool, str]:
    # Проверка на пустую строку
    if not login or login.strip() == "":
        return False, "Логин не может быть пустым."

    # Проверка на пробел в начале или конце
    if login[0] == ' ':
        return False, "Логин не может начинаться с пробела."
    
    if login[-1] == ' ':
        return False, "Логин не может заканчиваться пробелом."

    # Проверка на то, что логин состоит только из букв и пробелов
    allowed_chars = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZабвгдеёжзийклмнопрстуфхцчшщъыьэюяАБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯ ")
    
    for char in login:
        if char not in allowed_chars:
            return False, "Недопустимый символ. Разрешены только буквы (русские/английские) и пробелы."

    # Разделяем логин на части (слова) по пробелам
    parts = login.split()
    
    # Проверка количества слов
    if len(parts) > 3:
        return False, "Логин не может содержать более 4 слов."

    # Проверка длины каждого слова
    for i, part in enumerate(parts, 1):
        if len(part) > 35:
            return False, f"Слово №{i} ('{part}') длиннее 35 символов (сейчас {len(part)})."

    return True, ""


def validate_password(password: str) -> tuple[bool, str]:
    # Проверка на пустоту
    if not password:
        return False, "Пароль не может быть пустым."
    
    # Проверка длины
    if len(password) < 6:
        return False, "Пароль должен содержать не менее 6 символов."
    
    # Проверка на 5 и более одинаковых символов подряд
    count = 1
    for i in range(1, len(password)):
        if password[i] == password[i-1]:
            count += 1
            if count >= 5:
                return False, "Пароль содержит более 4 одинаковых символов подряд."
        else:
            count = 1
    
    # Проверка на простоту
    if is_simple_password(password):
        return False, "Пароль слишком простой. Используйте более сложную комбинацию."
    
    return True, ""


def is_simple_password(password: str) -> bool:
    """
    Проверяет, не является ли пароль слишком простым.
    Возвращает True, если пароль простой (плохой), False если нормальный.
    """
    password_lower = password.lower()
    
    # Только совсем простые пароли считаем плохими (точное совпадение)
    trivial_passwords = ["123456", "qwerty", "admin", "111111", "password", "12345678"]
    
    if password_lower in trivial_passwords:
        return True
    
    # Проверка на 5 и более одинаковых символов подряд
    count = 1
    for i in range(1, len(password)):
        if password[i] == password[i-1]:
            count += 1
            if count >= 5:
                return True
        else:
            count = 1
    
    # ВСЕ ОСТАЛЬНЫЕ ПРОВЕРКИ ВРЕМЕННО ОТКЛЮЧАЕМ
    return False


def validate_login_interactive(parent, login: str) -> bool:
    """Показывает сообщение об ошибке и возвращает False, если логин невалидный."""
    is_valid, error_msg = validate_login(login)
    if not is_valid:
        from PyQt5.QtWidgets import QMessageBox
        QMessageBox.warning(parent, "Некорректный логин", error_msg)
        return False
    return True


def validate_password_interactive(parent, password: str) -> bool:
    """Показывает сообщение об ошибке и возвращает False, если пароль невалидный."""
    is_valid, error_msg = validate_password(password)
    if not is_valid:
        from PyQt5.QtWidgets import QMessageBox
        QMessageBox.warning(parent, "Некорректный пароль", error_msg)
        return False
    return True