"""
Input validation utilities for the aviation bot.
All validators return (is_valid: bool, error_message: str | None).
"""

import re
from datetime import date, datetime
from typing import Optional


def validate_date(value: str) -> tuple[bool, Optional[str]]:
    """
    Validate date string in YYYY-MM-DD format.

    Args:
        value: Date string to validate.

    Returns:
        Tuple of (is_valid, error_message).
    """
    value = value.strip()
    try:
        parsed = datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError:
        return False, (
            "Неверный формат даты. Пожалуйста, введите дату в формате ГГГГ-ММ-ДД\n"
            "Например: 2024-06-15"
        )

    if parsed < date.today():
        return False, "Дата не может быть в прошлом. Введите актуальную дату."

    return True, None


def validate_phone(value: str) -> tuple[bool, Optional[str]]:
    """
    Validate international phone number.

    Accepts formats: +7XXXXXXXXXX, 8XXXXXXXXXX, +1XXXXXXXXXX, etc.

    Args:
        value: Phone string to validate.

    Returns:
        Tuple of (is_valid, error_message).
    """
    cleaned = re.sub(r"[\s\-\(\)]", "", value.strip())
    pattern = r"^\+?[1-9]\d{7,14}$"

    if not re.match(pattern, cleaned):
        return False, (
            "Неверный формат телефона.\n"
            "Примеры: +79001234567, +44207946000"
        )

    return True, None


def validate_city(value: str) -> tuple[bool, Optional[str]]:
    """
    Validate city name — must be non-empty and contain only letters/spaces/hyphens.

    Args:
        value: City name string to validate.

    Returns:
        Tuple of (is_valid, error_message).
    """
    value = value.strip()

    if not value:
        return False, "Название города не может быть пустым."

    # Allow letters from any language, spaces, hyphens, dots (e.g. "Санкт-Петербург", "New York")
    if not re.match(r"^[\w\s\-\.]+$", value, re.UNICODE):
        return False, (
            "Название города может содержать только буквы, пробелы и дефисы.\n"
            "Пример: Москва, Нью-Йорк, London"
        )

    if len(value) < 2:
        return False, "Название города слишком короткое."

    if len(value) > 100:
        return False, "Название города слишком длинное."

    return True, None


def validate_passengers(value: str) -> tuple[bool, Optional[int]]:
    """
    Validate passenger count — must be a positive integer.

    Args:
        value: Passenger count string to validate.

    Returns:
        Tuple of (is_valid, parsed_int_or_error_message).
        On success: (True, count). On failure: (False, None).
    """
    value = value.strip()

    try:
        count = int(value)
    except ValueError:
        return False, None

    if count < 0:
        return False, None

    if count > 500:
        return False, None

    return True, count


def validate_time(value: str) -> tuple[bool, Optional[str]]:
    """
    Validate time input — either HH:MM format or 'как можно скорее'.

    Args:
        value: Time string to validate.

    Returns:
        Tuple of (is_valid, error_message).
    """
    value = value.strip().lower()

    if value in ("как можно скорее", "asap"):
        return True, None

    try:
        datetime.strptime(value, "%H:%M")
        return True, None
    except ValueError:
        pass

    return False, (
        "Неверный формат времени.\n"
        "Введите время в формате ЧЧ:ММ (например: 14:30)\n"
        "или напишите «как можно скорее»"
    )
