"""
Quick calculation FSM handler.

Simplified 4-step scenario:
    from_city → to_city → date → passengers → result
"""

import logging

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message

from keyboards.main import main_menu_keyboard, quick_passengers_keyboard
from services.flight_time import get_flight_estimate
from utils.validators import validate_city, validate_date, validate_passengers

logger = logging.getLogger(__name__)
router = Router(name="quick_calc")


# ---------------------------------------------------------------------------
# FSM States
# ---------------------------------------------------------------------------

class QuickCalcStates(StatesGroup):
    """States for the quick calculation scenario."""

    from_city = State()
    to_city = State()
    date = State()
    passengers = State()


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

@router.message(F.text == "⚡ Быстрый расчёт")
async def start_quick_calc(message: Message, state: FSMContext) -> None:
    """Begin the quick calculation FSM."""
    await state.clear()
    await state.set_state(QuickCalcStates.from_city)

    await message.answer(
        "⚡ <b>Быстрый расчёт стоимости перелёта</b>\n\n"
        "Укажите <b>город отправления</b>:",
        reply_markup=_back_only(),
        parse_mode="HTML",
    )


# ---------------------------------------------------------------------------
# Step 1: From city
# ---------------------------------------------------------------------------

@router.message(QuickCalcStates.from_city, F.text == "◀️ Назад")
async def qc_back_from_from_city(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer("Главное меню:", reply_markup=main_menu_keyboard())


@router.message(QuickCalcStates.from_city)
async def qc_step_from_city(message: Message, state: FSMContext) -> None:
    ok, err = validate_city(message.text)
    if not ok:
        await message.answer(f"⚠️ {err}")
        return

    await state.update_data(from_city=message.text.strip())
    await state.set_state(QuickCalcStates.to_city)

    await message.answer(
        "🛬 Укажите <b>город назначения</b>:",
        reply_markup=_back_only(),
        parse_mode="HTML",
    )


# ---------------------------------------------------------------------------
# Step 2: To city
# ---------------------------------------------------------------------------

@router.message(QuickCalcStates.to_city, F.text == "◀️ Назад")
async def qc_back_from_to_city(message: Message, state: FSMContext) -> None:
    await state.set_state(QuickCalcStates.from_city)
    await message.answer(
        "🛫 Укажите город отправления:",
        reply_markup=_back_only(),
        parse_mode="HTML",
    )


@router.message(QuickCalcStates.to_city)
async def qc_step_to_city(message: Message, state: FSMContext) -> None:
    ok, err = validate_city(message.text)
    if not ok:
        await message.answer(f"⚠️ {err}")
        return

    await state.update_data(to_city=message.text.strip())
    await state.set_state(QuickCalcStates.date)

    await message.answer(
        "📅 Укажите <b>дату вылета</b> в формате <code>ГГГГ-ММ-ДД</code>\n"
        "Например: <code>2024-09-20</code>",
        reply_markup=_back_only(),
        parse_mode="HTML",
    )


# ---------------------------------------------------------------------------
# Step 3: Date
# ---------------------------------------------------------------------------

@router.message(QuickCalcStates.date, F.text == "◀️ Назад")
async def qc_back_from_date(message: Message, state: FSMContext) -> None:
    await state.set_state(QuickCalcStates.to_city)
    await message.answer(
        "🛬 Укажите город назначения:",
        reply_markup=_back_only(),
        parse_mode="HTML",
    )


@router.message(QuickCalcStates.date)
async def qc_step_date(message: Message, state: FSMContext) -> None:
    ok, err = validate_date(message.text)
    if not ok:
        await message.answer(f"⚠️ {err}")
        return

    await state.update_data(date=message.text.strip())
    await state.set_state(QuickCalcStates.passengers)

    await message.answer(
        "👥 Сколько <b>пассажиров</b>?",
        reply_markup=quick_passengers_keyboard(),
        parse_mode="HTML",
    )


# ---------------------------------------------------------------------------
# Step 4: Passengers → Result
# ---------------------------------------------------------------------------

@router.message(QuickCalcStates.passengers, F.text == "◀️ Назад")
async def qc_back_from_passengers(message: Message, state: FSMContext) -> None:
    await state.set_state(QuickCalcStates.date)
    await message.answer(
        "📅 Укажите дату вылета (ГГГГ-ММ-ДД):",
        reply_markup=_back_only(),
        parse_mode="HTML",
    )


@router.message(QuickCalcStates.passengers)
async def qc_step_passengers(message: Message, state: FSMContext) -> None:
    # Handle "8+" as 8
    raw = message.text.strip().rstrip("+")
    ok, count = validate_passengers(raw)

    if not ok or (count is not None and count == 0):
        await message.answer("⚠️ Введите корректное число пассажиров (не менее 1).")
        return

    if count is None:
        count = 1

    await state.update_data(passengers=count)
    data = await state.get_data()

    await message.answer("⏳ Рассчитываю маршрут...")

    estimate = await get_flight_estimate(data["from_city"], data["to_city"])

    result = _build_result(data, estimate)
    await state.clear()

    await message.answer(result, reply_markup=main_menu_keyboard(), parse_mode="HTML")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _build_result(data: dict, estimate) -> str:
    """Build quick calc result message."""
    distance_text = estimate.formatted_distance()
    duration_text = estimate.formatted_duration()

    lines = [
        "⚡ <b>Результат быстрого расчёта</b>",
        "",
        f"🛫 <b>Откуда:</b> {data['from_city']}",
        f"🛬 <b>Куда:</b> {data['to_city']}",
        f"📅 <b>Дата:</b> {data['date']}",
        f"👥 <b>Пассажиры:</b> {data['passengers']}",
        "",
        "─────────────────────────",
        f"📏 <b>Расстояние:</b> {distance_text}",
        f"⏱ <b>Расчётное время в пути:</b> {duration_text}",
        "─────────────────────────",
        "",
        "💡 Точная стоимость зависит от типа воздушного судна,",
        "доступности борта и дополнительных услуг.",
        "",
        "Для оформления заявки нажмите «✈️ Подобрать перелёт»",
        "или обратитесь к менеджеру.",
    ]
    return "\n".join(lines)


def _back_only():
    """Keyboard with only the Back button."""
    from aiogram.types import KeyboardButton, ReplyKeyboardMarkup
    from aiogram.utils.keyboard import ReplyKeyboardBuilder

    builder = ReplyKeyboardBuilder()
    builder.row(KeyboardButton(text="◀️ Назад"))
    return builder.as_markup(resize_keyboard=True)
