"""
Keyboard factory module.

All ReplyKeyboardMarkup and InlineKeyboardMarkup definitions live here.
Import the ready-made keyboard builders from this module in handlers.
"""

from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
    ReplyKeyboardRemove,
)
from aiogram.utils.keyboard import InlineKeyboardBuilder, ReplyKeyboardBuilder

# ---------------------------------------------------------------------------
# Shared helper
# ---------------------------------------------------------------------------

BACK_BTN = KeyboardButton(text="◀️ Назад")
CANCEL_BTN = KeyboardButton(text="❌ Отмена")


def _reply(
    buttons: list[list[str]],
    *,
    resize: bool = True,
    back: bool = True,
    cancel: bool = False,
) -> ReplyKeyboardMarkup:
    """
    Build a ReplyKeyboardMarkup from a 2-D list of button labels.

    Args:
        buttons: Rows of button label strings.
        resize: Whether to resize keyboard to fit buttons.
        back: Append a «Назад» row.
        cancel: Append a «Отмена» row.

    Returns:
        ReplyKeyboardMarkup instance.
    """
    builder = ReplyKeyboardBuilder()

    for row in buttons:
        builder.row(*[KeyboardButton(text=label) for label in row])

    if back:
        builder.row(BACK_BTN)
    if cancel:
        builder.row(CANCEL_BTN)

    return builder.as_markup(resize_keyboard=resize)


# ---------------------------------------------------------------------------
# Main menu
# ---------------------------------------------------------------------------

def main_menu_keyboard() -> ReplyKeyboardMarkup:
    """Return the main menu keyboard."""
    return _reply(
        [
            ["✈️ Подобрать перелёт"],
            ["🌍 Популярные направления", "⚡ Быстрый расчёт"],
            ["👑 VIP-консьерж", "📞 Связаться с менеджером"],
        ],
        back=False,
    )


# ---------------------------------------------------------------------------
# Flight type
# ---------------------------------------------------------------------------

def flight_type_keyboard() -> ReplyKeyboardMarkup:
    """Step 1 — flight type selection."""
    return _reply(
        [
            ["🛩 Бизнес-джет", "🥇 Первый класс"],
            ["🚁 Вертолёт", "🏥 Медицинский рейс"],
            ["📦 Грузовой чартер"],
        ],
    )


# ---------------------------------------------------------------------------
# Geography
# ---------------------------------------------------------------------------

def geography_keyboard() -> ReplyKeyboardMarkup:
    """Step 2 — geography selection."""
    return _reply(
        [
            ["🇪🇺 Европа", "🌏 Азия"],
            ["🌎 Америка", "🇷🇺 Россия"],
            ["🌐 Другое"],
        ],
    )


# ---------------------------------------------------------------------------
# Date / time
# ---------------------------------------------------------------------------

def time_keyboard() -> ReplyKeyboardMarkup:
    """Step for time input — offers 'ASAP' shortcut."""
    return _reply(
        [["Как можно скорее"]],
    )


# ---------------------------------------------------------------------------
# Yes / No
# ---------------------------------------------------------------------------

def yes_no_keyboard() -> ReplyKeyboardMarkup:
    """Generic Yes / No keyboard."""
    return _reply(
        [["✅ Да", "❌ Нет"]],
    )


# ---------------------------------------------------------------------------
# Services (multi-select via inline keyboard)
# ---------------------------------------------------------------------------

SERVICES_LIST: list[tuple[str, str]] = [
    ("🍽 Кейтеринг", "catering"),
    ("🚗 Трансфер", "transfer"),
    ("👑 VIP-зал", "vip_lounge"),
    ("📝 Особые пожелания", "special"),
]


def services_keyboard(selected: list[str]) -> InlineKeyboardMarkup:
    """
    Multi-select inline keyboard for additional services.

    Args:
        selected: List of currently selected service callback data strings.

    Returns:
        InlineKeyboardMarkup with tick marks on selected items.
    """
    builder = InlineKeyboardBuilder()
    for label, data in SERVICES_LIST:
        tick = "✅ " if data in selected else ""
        builder.button(text=f"{tick}{label}", callback_data=f"service:{data}")

    builder.button(text="➡️ Продолжить", callback_data="service:done")
    builder.adjust(2, 2, 1)
    return builder.as_markup()


# ---------------------------------------------------------------------------
# Urgency
# ---------------------------------------------------------------------------

def urgency_keyboard() -> ReplyKeyboardMarkup:
    """Urgency level selection."""
    return _reply(
        [
            ["🔴 Срочно"],
            ["🟡 В течение недели"],
            ["🟢 Плановый"],
        ],
    )


# ---------------------------------------------------------------------------
# Confirmation
# ---------------------------------------------------------------------------

def confirm_keyboard() -> InlineKeyboardMarkup:
    """Final confirmation keyboard."""
    builder = InlineKeyboardBuilder()
    builder.button(text="✅ Подтвердить заявку", callback_data="confirm:yes")
    builder.button(text="✏️ Изменить", callback_data="confirm:edit")
    builder.button(text="❌ Отменить", callback_data="confirm:cancel")
    builder.adjust(1)
    return builder.as_markup()


# ---------------------------------------------------------------------------
# Quick calc
# ---------------------------------------------------------------------------

def quick_passengers_keyboard() -> ReplyKeyboardMarkup:
    """Passenger count quick-select for the fast scenario."""
    return _reply(
        [["1", "2", "3", "4"], ["5", "6", "7", "8+"]],
    )


# ---------------------------------------------------------------------------
# Popular directions
# ---------------------------------------------------------------------------

POPULAR_ROUTES: list[tuple[str, str]] = [
    ("🏖 Москва → Дубай", "moscow_dubai"),
    ("🏔 Москва → Женева", "moscow_geneva"),
    ("🌊 Москва → Ницца", "moscow_nice"),
    ("🗼 Москва → Париж", "moscow_paris"),
    ("🏛 Москва → Рим", "moscow_rome"),
    ("🌴 Москва → Мале", "moscow_male"),
]


def popular_routes_keyboard() -> InlineKeyboardMarkup:
    """Inline keyboard listing popular flight routes."""
    builder = InlineKeyboardBuilder()
    for label, data in POPULAR_ROUTES:
        builder.button(text=label, callback_data=f"popular:{data}")
    builder.button(text="◀️ Назад", callback_data="popular:back")
    builder.adjust(1)
    return builder.as_markup()


# ---------------------------------------------------------------------------
# Misc
# ---------------------------------------------------------------------------

def remove_keyboard() -> ReplyKeyboardRemove:
    """Remove the reply keyboard."""
    return ReplyKeyboardRemove()


def contact_keyboard() -> ReplyKeyboardMarkup:
    """Request phone contact button."""
    builder = ReplyKeyboardBuilder()
    builder.button(text="📱 Поделиться контактом", request_contact=True)
    builder.row(BACK_BTN)
    return builder.as_markup(resize_keyboard=True)
