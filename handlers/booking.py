"""
Full booking FSM handler.

Implements the multi-step «Подобрать перелёт» scenario:

    flight_type → geography → from_city → to_city → date → time →
    adults → children → animals → services → special_wishes →
    urgency → phone → confirm → (save to DB, notify admin)
"""

import logging
from typing import Any

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Contact, Message

from config import settings
from db.database import get_or_create_user, get_session, save_request
from keyboards.main import (
    SERVICES_LIST,
    confirm_keyboard,
    contact_keyboard,
    flight_type_keyboard,
    geography_keyboard,
    main_menu_keyboard,
    services_keyboard,
    time_keyboard,
    urgency_keyboard,
    yes_no_keyboard,
)
from services.flight_time import get_flight_estimate
from utils.validators import (
    validate_city,
    validate_date,
    validate_passengers,
    validate_phone,
    validate_time,
)

logger = logging.getLogger(__name__)
router = Router(name="booking")


# ---------------------------------------------------------------------------
# FSM States
# ---------------------------------------------------------------------------

class BookingStates(StatesGroup):
    """States for the full booking scenario."""

    flight_type = State()
    geography = State()
    from_city = State()
    to_city = State()
    date = State()
    flight_time = State()
    adults = State()
    children = State()
    animals = State()
    services = State()
    special_wishes = State()
    urgency = State()
    phone = State()
    confirm = State()


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

FLIGHT_TYPES = {
    "🛩 Бизнес-джет", "🥇 Первый класс", "🚁 Вертолёт",
    "🏥 Медицинский рейс", "📦 Грузовой чартер",
}

GEOGRAPHIES = {"🇪🇺 Европа", "🌏 Азия", "🌎 Америка", "🇷🇺 Россия", "🌐 Другое"}

URGENCIES = {"🔴 Срочно", "🟡 В течение недели", "🟢 Плановый"}


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

@router.message(F.text == "✈️ Подобрать перелёт")
async def start_booking(message: Message, state: FSMContext) -> None:
    """Begin the booking FSM from the main menu."""
    await state.clear()
    await state.set_state(BookingStates.flight_type)

    await message.answer(
        "✈️ <b>Шаг 1 из 13 — Тип перелёта</b>\n\n"
        "Выберите тип воздушного судна:",
        reply_markup=flight_type_keyboard(),
        parse_mode="HTML",
    )


# ---------------------------------------------------------------------------
# Step 1: Flight type
# ---------------------------------------------------------------------------

@router.message(BookingStates.flight_type, F.text.in_(FLIGHT_TYPES))
async def step_flight_type(message: Message, state: FSMContext) -> None:
    """Save flight type, ask for geography."""
    await state.update_data(flight_type=message.text)
    await state.set_state(BookingStates.geography)

    await message.answer(
        "🌍 <b>Шаг 2 из 13 — Регион полёта</b>\n\n"
        "Выберите географический регион:",
        reply_markup=geography_keyboard(),
        parse_mode="HTML",
    )


@router.message(BookingStates.flight_type, F.text == "◀️ Назад")
async def back_from_flight_type(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer("Главное меню:", reply_markup=main_menu_keyboard())


@router.message(BookingStates.flight_type)
async def invalid_flight_type(message: Message) -> None:
    await message.answer("Пожалуйста, выберите тип перелёта из предложенных вариантов.")


# ---------------------------------------------------------------------------
# Step 2: Geography
# ---------------------------------------------------------------------------

@router.message(BookingStates.geography, F.text.in_(GEOGRAPHIES))
async def step_geography(message: Message, state: FSMContext) -> None:
    await state.update_data(geography=message.text)
    await state.set_state(BookingStates.from_city)

    await message.answer(
        "🛫 <b>Шаг 3 из 13 — Город отправления</b>\n\n"
        "Введите название города или аэропорта, откуда будет вылет:",
        reply_markup=_back_keyboard(),
        parse_mode="HTML",
    )


@router.message(BookingStates.geography, F.text == "◀️ Назад")
async def back_from_geography(message: Message, state: FSMContext) -> None:
    await state.set_state(BookingStates.flight_type)
    await message.answer(
        "✈️ <b>Шаг 1 из 13 — Тип перелёта</b>\n\nВыберите тип воздушного судна:",
        reply_markup=flight_type_keyboard(),
        parse_mode="HTML",
    )


@router.message(BookingStates.geography)
async def invalid_geography(message: Message) -> None:
    await message.answer("Пожалуйста, выберите регион из предложенных вариантов.")


# ---------------------------------------------------------------------------
# Step 3: From city
# ---------------------------------------------------------------------------

@router.message(BookingStates.from_city, F.text == "◀️ Назад")
async def back_from_from_city(message: Message, state: FSMContext) -> None:
    await state.set_state(BookingStates.geography)
    await message.answer(
        "🌍 <b>Шаг 2 из 13 — Регион полёта</b>\n\nВыберите регион:",
        reply_markup=geography_keyboard(),
        parse_mode="HTML",
    )


@router.message(BookingStates.from_city)
async def step_from_city(message: Message, state: FSMContext) -> None:
    ok, err = validate_city(message.text)
    if not ok:
        await message.answer(f"⚠️ {err}")
        return

    await state.update_data(from_city=message.text.strip())
    await state.set_state(BookingStates.to_city)

    await message.answer(
        "🛬 <b>Шаг 4 из 13 — Город назначения</b>\n\n"
        "Введите название города или аэропорта назначения:",
        reply_markup=_back_keyboard(),
        parse_mode="HTML",
    )


# ---------------------------------------------------------------------------
# Step 4: To city
# ---------------------------------------------------------------------------

@router.message(BookingStates.to_city, F.text == "◀️ Назад")
async def back_from_to_city(message: Message, state: FSMContext) -> None:
    await state.set_state(BookingStates.from_city)
    await message.answer(
        "🛫 <b>Шаг 3 из 13 — Город отправления</b>\n\nВведите город отправления:",
        reply_markup=_back_keyboard(),
        parse_mode="HTML",
    )


@router.message(BookingStates.to_city)
async def step_to_city(message: Message, state: FSMContext) -> None:
    ok, err = validate_city(message.text)
    if not ok:
        await message.answer(f"⚠️ {err}")
        return

    to_city = message.text.strip()
    await state.update_data(to_city=to_city)
    await state.set_state(BookingStates.date)

    await message.answer(
        "📅 <b>Шаг 5 из 13 — Дата вылета</b>\n\n"
        "Введите дату в формате <code>ГГГГ-ММ-ДД</code>\n"
        "Например: <code>2024-09-15</code>",
        reply_markup=_back_keyboard(),
        parse_mode="HTML",
    )


# ---------------------------------------------------------------------------
# Step 5: Date
# ---------------------------------------------------------------------------

@router.message(BookingStates.date, F.text == "◀️ Назад")
async def back_from_date(message: Message, state: FSMContext) -> None:
    await state.set_state(BookingStates.to_city)
    await message.answer(
        "🛬 <b>Шаг 4 из 13 — Город назначения</b>\n\nВведите город назначения:",
        reply_markup=_back_keyboard(),
        parse_mode="HTML",
    )


@router.message(BookingStates.date)
async def step_date(message: Message, state: FSMContext) -> None:
    ok, err = validate_date(message.text)
    if not ok:
        await message.answer(f"⚠️ {err}")
        return

    await state.update_data(date=message.text.strip())
    await state.set_state(BookingStates.flight_time)

    await message.answer(
        "🕐 <b>Шаг 6 из 13 — Время вылета</b>\n\n"
        "Введите желаемое время в формате <code>ЧЧ:ММ</code>\n"
        "Или нажмите кнопку ниже, если время не принципиально:",
        reply_markup=time_keyboard(),
        parse_mode="HTML",
    )


# ---------------------------------------------------------------------------
# Step 6: Time
# ---------------------------------------------------------------------------

@router.message(BookingStates.flight_time, F.text == "◀️ Назад")
async def back_from_time(message: Message, state: FSMContext) -> None:
    await state.set_state(BookingStates.date)
    await message.answer(
        "📅 <b>Шаг 5 из 13 — Дата вылета</b>\n\nВведите дату (ГГГГ-ММ-ДД):",
        reply_markup=_back_keyboard(),
        parse_mode="HTML",
    )


@router.message(BookingStates.flight_time)
async def step_time(message: Message, state: FSMContext) -> None:
    text = message.text.strip()
    # "Как можно скорее" button maps to the canonical value
    if text.lower() in ("как можно скорее", "asap"):
        text = "как можно скорее"
    else:
        ok, err = validate_time(text)
        if not ok:
            await message.answer(f"⚠️ {err}")
            return

    await state.update_data(flight_time=text)
    await state.set_state(BookingStates.adults)

    await message.answer(
        "👤 <b>Шаг 7 из 13 — Взрослые пассажиры</b>\n\n"
        "Сколько взрослых пассажиров? (от 1 до 500)",
        reply_markup=_back_keyboard(),
        parse_mode="HTML",
    )


# ---------------------------------------------------------------------------
# Step 7: Adults
# ---------------------------------------------------------------------------

@router.message(BookingStates.adults, F.text == "◀️ Назад")
async def back_from_adults(message: Message, state: FSMContext) -> None:
    await state.set_state(BookingStates.flight_time)
    await message.answer(
        "🕐 <b>Шаг 6 из 13 — Время вылета</b>\n\nВведите время или выберите вариант:",
        reply_markup=time_keyboard(),
        parse_mode="HTML",
    )


@router.message(BookingStates.adults)
async def step_adults(message: Message, state: FSMContext) -> None:
    ok, count = validate_passengers(message.text)
    if not ok or count == 0:
        await message.answer(
            "⚠️ Пожалуйста, введите корректное число взрослых пассажиров (минимум 1)."
        )
        return

    await state.update_data(adults=count)
    await state.set_state(BookingStates.children)

    await message.answer(
        "👶 <b>Шаг 8 из 13 — Дети</b>\n\n"
        "Сколько детей летит? (введите 0, если детей нет)",
        reply_markup=_back_keyboard(),
        parse_mode="HTML",
    )


# ---------------------------------------------------------------------------
# Step 8: Children
# ---------------------------------------------------------------------------

@router.message(BookingStates.children, F.text == "◀️ Назад")
async def back_from_children(message: Message, state: FSMContext) -> None:
    await state.set_state(BookingStates.adults)
    await message.answer(
        "👤 <b>Шаг 7 из 13 — Взрослые пассажиры</b>\n\nСколько взрослых пассажиров?",
        reply_markup=_back_keyboard(),
        parse_mode="HTML",
    )


@router.message(BookingStates.children)
async def step_children(message: Message, state: FSMContext) -> None:
    ok, count = validate_passengers(message.text)
    if not ok:
        await message.answer(
            "⚠️ Введите число детей (0, если детей нет)."
        )
        return

    await state.update_data(children=count)
    await state.set_state(BookingStates.animals)

    await message.answer(
        "🐾 <b>Шаг 9 из 13 — Животные</b>\n\n"
        "Будут ли животные на борту?",
        reply_markup=yes_no_keyboard(),
        parse_mode="HTML",
    )


# ---------------------------------------------------------------------------
# Step 9: Animals
# ---------------------------------------------------------------------------

@router.message(BookingStates.animals, F.text == "◀️ Назад")
async def back_from_animals(message: Message, state: FSMContext) -> None:
    await state.set_state(BookingStates.children)
    await message.answer(
        "👶 <b>Шаг 8 из 13 — Дети</b>\n\nСколько детей летит?",
        reply_markup=_back_keyboard(),
        parse_mode="HTML",
    )


@router.message(BookingStates.animals, F.text.in_({"✅ Да", "❌ Нет"}))
async def step_animals(message: Message, state: FSMContext) -> None:
    has_animals = message.text == "✅ Да"
    await state.update_data(has_animals=has_animals, services=[])

    await state.set_state(BookingStates.services)

    data = await state.get_data()
    selected: list[str] = data.get("services", [])

    await message.answer(
        "🛎 <b>Шаг 10 из 13 — Дополнительные услуги</b>\n\n"
        "Отметьте необходимые услуги (можно выбрать несколько).\n"
        "Нажмите «➡️ Продолжить» когда закончите:",
        reply_markup=services_keyboard(selected),
        parse_mode="HTML",
    )


@router.message(BookingStates.animals)
async def invalid_animals(message: Message) -> None:
    await message.answer("Пожалуйста, выберите «✅ Да» или «❌ Нет».")


# ---------------------------------------------------------------------------
# Step 10: Services (inline multi-select)
# ---------------------------------------------------------------------------

@router.callback_query(BookingStates.services, F.data.startswith("service:"))
async def step_services_callback(callback: CallbackQuery, state: FSMContext) -> None:
    action = callback.data.split(":", 1)[1]

    if action == "done":
        data = await state.get_data()
        selected: list[str] = data.get("services", [])

        # If "special" was chosen, ask for wishes text; otherwise skip to urgency
        if "special" in selected:
            await state.set_state(BookingStates.special_wishes)
            await callback.message.answer(
                "📝 <b>Шаг 11 из 13 — Особые пожелания</b>\n\n"
                "Опишите ваши пожелания в свободной форме:",
                reply_markup=_back_keyboard(),
                parse_mode="HTML",
            )
        else:
            await state.update_data(special_wishes=None)
            await state.set_state(BookingStates.urgency)
            await callback.message.answer(
                "⚡ <b>Шаг 12 из 13 — Срочность</b>\n\n"
                "Когда планируете вылет?",
                reply_markup=urgency_keyboard(),
                parse_mode="HTML",
            )
        await callback.answer()
        return

    # Toggle service in the selected list
    data = await state.get_data()
    selected = list(data.get("services", []))

    if action in selected:
        selected.remove(action)
    else:
        selected.append(action)

    await state.update_data(services=selected)

    # Update keyboard in-place
    await callback.message.edit_reply_markup(reply_markup=services_keyboard(selected))
    await callback.answer()


# ---------------------------------------------------------------------------
# Step 11: Special wishes (optional, only if "special" was selected)
# ---------------------------------------------------------------------------

@router.message(BookingStates.special_wishes, F.text == "◀️ Назад")
async def back_from_special_wishes(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    selected: list[str] = data.get("services", [])
    await state.set_state(BookingStates.services)
    await message.answer(
        "🛎 <b>Шаг 10 из 13 — Дополнительные услуги</b>\n\n"
        "Отметьте необходимые услуги:",
        reply_markup=services_keyboard(selected),
        parse_mode="HTML",
    )


@router.message(BookingStates.special_wishes)
async def step_special_wishes(message: Message, state: FSMContext) -> None:
    await state.update_data(special_wishes=message.text.strip())
    await state.set_state(BookingStates.urgency)

    await message.answer(
        "⚡ <b>Шаг 12 из 13 — Срочность</b>\n\n"
        "Когда планируете вылет?",
        reply_markup=urgency_keyboard(),
        parse_mode="HTML",
    )


# ---------------------------------------------------------------------------
# Step 12: Urgency
# ---------------------------------------------------------------------------

@router.message(BookingStates.urgency, F.text == "◀️ Назад")
async def back_from_urgency(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    selected: list[str] = data.get("services", [])
    if "special" in selected:
        await state.set_state(BookingStates.special_wishes)
        await message.answer(
            "📝 Особые пожелания:",
            reply_markup=_back_keyboard(),
            parse_mode="HTML",
        )
    else:
        await state.set_state(BookingStates.services)
        await message.answer(
            "🛎 Дополнительные услуги:",
            reply_markup=services_keyboard(selected),
            parse_mode="HTML",
        )


@router.message(BookingStates.urgency, F.text.in_(URGENCIES))
async def step_urgency(message: Message, state: FSMContext) -> None:
    await state.update_data(urgency=message.text)
    await state.set_state(BookingStates.phone)

    await message.answer(
        "📱 <b>Шаг 13 из 13 — Контакты</b>\n\n"
        "Введите ваш номер телефона для связи\n"
        "Или нажмите кнопку, чтобы поделиться номером автоматически:",
        reply_markup=contact_keyboard(),
        parse_mode="HTML",
    )


@router.message(BookingStates.urgency)
async def invalid_urgency(message: Message) -> None:
    await message.answer("Пожалуйста, выберите срочность из предложенных вариантов.")


# ---------------------------------------------------------------------------
# Step 13: Phone
# ---------------------------------------------------------------------------

@router.message(BookingStates.phone, F.text == "◀️ Назад")
async def back_from_phone(message: Message, state: FSMContext) -> None:
    await state.set_state(BookingStates.urgency)
    await message.answer(
        "⚡ Срочность вылета:",
        reply_markup=urgency_keyboard(),
    )


@router.message(BookingStates.phone, F.contact)
async def step_phone_contact(message: Message, state: FSMContext) -> None:
    """Handle shared contact."""
    contact: Contact = message.contact
    phone = contact.phone_number
    await _save_phone_and_proceed(message, state, phone)


@router.message(BookingStates.phone)
async def step_phone_text(message: Message, state: FSMContext) -> None:
    """Handle manually entered phone number."""
    ok, err = validate_phone(message.text)
    if not ok:
        await message.answer(f"⚠️ {err}")
        return
    await _save_phone_and_proceed(message, state, message.text.strip())


async def _save_phone_and_proceed(
    message: Message, state: FSMContext, phone: str
) -> None:
    """Common logic after phone is collected."""
    tg_user = message.from_user
    contact_username = f"@{tg_user.username}" if tg_user.username else "не указан"

    await state.update_data(phone=phone, contact_username=contact_username)

    # Fetch flight estimate
    data = await state.get_data()
    await message.answer("⏳ Рассчитываю маршрут...", reply_markup=_back_keyboard())

    estimate = await get_flight_estimate(data["from_city"], data["to_city"])

    # Store estimate in state for DB
    if estimate.distance_km:
        await state.update_data(
            distance_km=int(estimate.distance_km),
            estimated_flight_hours=estimate.formatted_duration(),
        )
    else:
        await state.update_data(distance_km=None, estimated_flight_hours=None)

    await state.set_state(BookingStates.confirm)

    summary = _build_summary(data, estimate)
    await message.answer(
        summary,
        reply_markup=confirm_keyboard(),
        parse_mode="HTML",
    )


# ---------------------------------------------------------------------------
# Step 14: Confirm
# ---------------------------------------------------------------------------

@router.callback_query(BookingStates.confirm, F.data.startswith("confirm:"))
async def step_confirm(callback: CallbackQuery, state: FSMContext) -> None:
    action = callback.data.split(":", 1)[1]

    if action == "cancel":
        await state.clear()
        await callback.message.answer(
            "Заявка отменена. Возвращаемся в главное меню.",
            reply_markup=main_menu_keyboard(),
        )
        await callback.answer()
        return

    if action == "edit":
        # Restart from flight type, preserving data would be nice but keep it simple
        await state.set_state(BookingStates.flight_type)
        await callback.message.answer(
            "✈️ Начнём сначала. Выберите тип перелёта:",
            reply_markup=flight_type_keyboard(),
            parse_mode="HTML",
        )
        await callback.answer()
        return

    # action == "yes" — save and notify
    data = await state.get_data()
    tg_user = callback.from_user

    async with get_session() as session:
        user = await get_or_create_user(
            session,
            telegram_id=tg_user.id,
            username=tg_user.username,
            first_name=tg_user.first_name,
        )
        # Update phone
        if data.get("phone"):
            user.phone = data["phone"]
            await session.commit()

        request = await save_request(session, user, data)

    await state.clear()

    await callback.message.answer(
        f"✅ <b>Заявка №{request.id} принята!</b>\n\n"
        "Наш менеджер свяжется с вами в течение <b>15 минут</b>.\n\n"
        "Если вопрос срочный — позвоните напрямую:\n"
        "📞 <code>+7 (999) 000-00-00</code>",
        reply_markup=main_menu_keyboard(),
        parse_mode="HTML",
    )

    # Notify admin
    await _notify_admin(callback, data, request.id)

    await callback.answer("Заявка отправлена!")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _build_summary(data: dict[str, Any], estimate: Any) -> str:
    """Build a human-readable booking summary."""
    services_labels = {d: label for label, d in SERVICES_LIST}
    selected_services = [
        services_labels.get(s, s)
        for s in data.get("services", [])
        if s != "special"
    ]

    animals_text = "Да 🐾" if data.get("has_animals") else "Нет"
    services_text = ", ".join(selected_services) if selected_services else "Не выбраны"
    wishes_text = data.get("special_wishes") or "—"

    distance_text = estimate.formatted_distance()
    duration_text = estimate.formatted_duration()

    lines = [
        "📋 <b>Ваша заявка — проверьте данные:</b>",
        "",
        f"✈️ <b>Тип перелёта:</b> {data.get('flight_type', '—')}",
        f"🌍 <b>Регион:</b> {data.get('geography', '—')}",
        f"🛫 <b>Откуда:</b> {data.get('from_city', '—')}",
        f"🛬 <b>Куда:</b> {data.get('to_city', '—')}",
        f"📅 <b>Дата:</b> {data.get('date', '—')}",
        f"🕐 <b>Время:</b> {data.get('flight_time', '—')}",
        "",
        f"👤 <b>Взрослых:</b> {data.get('adults', 1)}",
        f"👶 <b>Детей:</b> {data.get('children', 0)}",
        f"🐾 <b>Животные:</b> {animals_text}",
        "",
        f"🛎 <b>Доп. услуги:</b> {services_text}",
        f"📝 <b>Пожелания:</b> {wishes_text}",
        f"⚡ <b>Срочность:</b> {data.get('urgency', '—')}",
        "",
        "─────────────────────────",
        f"📏 <b>Расстояние:</b> {distance_text}",
        f"⏱ <b>Расчётное время в пути:</b> {duration_text}",
        "─────────────────────────",
        "",
        f"📱 <b>Телефон:</b> {data.get('phone', '—')}",
        f"💬 <b>Telegram:</b> {data.get('contact_username', '—')}",
    ]
    return "\n".join(lines)


async def _notify_admin(
    callback: CallbackQuery, data: dict[str, Any], request_id: int
) -> None:
    """Send booking notification to admin chat if configured."""
    if not settings.admin_chat_id:
        return

    tg_user = callback.from_user
    text = (
        f"🆕 <b>Новая заявка #{request_id}</b>\n\n"
        f"👤 Пользователь: {tg_user.full_name} "
        f"(<code>{tg_user.id}</code>)\n"
        f"🛫 {data.get('from_city')} → {data.get('to_city')}\n"
        f"✈️ {data.get('flight_type')} | {data.get('geography')}\n"
        f"📅 {data.get('date')} {data.get('flight_time')}\n"
        f"👥 Взрослых: {data.get('adults')}, Детей: {data.get('children')}\n"
        f"⚡ {data.get('urgency')}\n"
        f"📱 {data.get('phone')}\n"
        f"💬 {data.get('contact_username')}"
    )
    try:
        await callback.bot.send_message(
            settings.admin_chat_id, text, parse_mode="HTML"
        )
    except Exception as exc:
        logger.warning("Failed to notify admin: %s", exc)


def _back_keyboard():
    """Minimal reply keyboard with only a Back button."""
    from aiogram.types import KeyboardButton, ReplyKeyboardMarkup
    from aiogram.utils.keyboard import ReplyKeyboardBuilder

    builder = ReplyKeyboardBuilder()
    builder.row(KeyboardButton(text="◀️ Назад"))
    return builder.as_markup(resize_keyboard=True)
