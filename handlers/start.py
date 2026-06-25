"""
Start handler — /start command, main menu routing, and misc informational handlers.
"""

import logging

from aiogram import F, Router
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from db.database import get_or_create_user, get_session
from keyboards.main import main_menu_keyboard, popular_routes_keyboard

logger = logging.getLogger(__name__)
router = Router(name="start")

# ---------------------------------------------------------------------------
# /start
# ---------------------------------------------------------------------------

WELCOME_TEXT = (
    "✈️ <b>JetPartners — ваш личный помощник в деловой авиации</b>\n\n"
    "Мы организуем перелёты на бизнес-джетах, вертолётах и чартерах "
    "по всему миру — быстро, конфиденциально и с максимальным комфортом.\n\n"
    "Чем могу помочь?"
)


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext) -> None:
    """Handle /start command: greet user, create DB record, show main menu."""
    await state.clear()

    tg_user = message.from_user
    async with get_session() as session:
        await get_or_create_user(
            session,
            telegram_id=tg_user.id,
            username=tg_user.username,
            first_name=tg_user.first_name,
            last_name=tg_user.last_name,
        )

    logger.info("User %d started the bot", tg_user.id)

    await message.answer(
        WELCOME_TEXT,
        reply_markup=main_menu_keyboard(),
        parse_mode="HTML",
    )


# ---------------------------------------------------------------------------
# Main menu button routing
# ---------------------------------------------------------------------------

@router.message(F.text == "🌍 Популярные направления")
async def popular_directions(message: Message, state: FSMContext) -> None:
    """Show popular flight routes."""
    await state.clear()
    await message.answer(
        "🌍 <b>Популярные направления</b>\n\n"
        "Выберите маршрут, чтобы узнать детали и начать оформление:",
        reply_markup=popular_routes_keyboard(),
        parse_mode="HTML",
    )


@router.message(F.text == "👑 VIP-консьерж")
async def vip_concierge(message: Message, state: FSMContext) -> None:
    """Show VIP concierge information."""
    await state.clear()
    text = (
        "👑 <b>VIP-консьерж JetPartners</b>\n\n"
        "Персональный менеджер доступен 24/7 для организации:\n\n"
        "• Индивидуального маршрута\n"
        "• Эксклюзивного кейтеринга и сомелье на борту\n"
        "• Наземного трансфера на люксовых автомобилях\n"
        "• VIP-зала аэропорта и быстрого прохождения контроля\n"
        "• Размещения в отеле 5★ в пункте назначения\n"
        "• Организации мероприятий и деловых встреч\n\n"
        "📞 Для связи с консьержем нажмите «Связаться с менеджером» "
        "или оставьте заявку через «Подобрать перелёт»."
    )
    await message.answer(text, reply_markup=main_menu_keyboard(), parse_mode="HTML")


@router.message(F.text == "📞 Связаться с менеджером")
async def contact_manager(message: Message, state: FSMContext) -> None:
    """Show manager contact information."""
    await state.clear()
    text = (
        "📞 <b>Связаться с менеджером</b>\n\n"
        "Наши специалисты работают <b>24/7</b>:\n\n"
        "📱 WhatsApp / Telegram: <code>+7 (999) 000-00-00</code>\n"
        "📧 Email: <code>info@jetpartners.ru</code>\n"
        "🌐 Сайт: jetpartners.ru\n\n"
        "Или оставьте заявку прямо здесь — мы перезвоним в течение 15 минут."
    )
    await message.answer(text, reply_markup=main_menu_keyboard(), parse_mode="HTML")


# ---------------------------------------------------------------------------
# Popular routes callback
# ---------------------------------------------------------------------------

POPULAR_ROUTE_INFO: dict[str, dict] = {
    "moscow_dubai": {
        "label": "Москва → Дубай",
        "distance": "3 500 км",
        "time": "~4 ч 20 мин",
        "desc": "Бизнес-центр и курорт — идеально для сочетания дел и отдыха.",
    },
    "moscow_geneva": {
        "label": "Москва → Женева",
        "distance": "2 400 км",
        "time": "~3 ч",
        "desc": "Финансовый хаб Европы. Прямой доступ к горнолыжным курортам.",
    },
    "moscow_nice": {
        "label": "Москва → Ницца",
        "distance": "2 700 км",
        "time": "~3 ч 20 мин",
        "desc": "Лазурный берег — популярный маршрут для отдыха и яхтинга.",
    },
    "moscow_paris": {
        "label": "Москва → Париж",
        "distance": "2 850 км",
        "time": "~3 ч 35 мин",
        "desc": "Культурная столица Европы и крупный деловой центр.",
    },
    "moscow_rome": {
        "label": "Москва → Рим",
        "distance": "2 300 км",
        "time": "~2 ч 50 мин",
        "desc": "Вечный город — история, бизнес и гастрономия.",
    },
    "moscow_male": {
        "label": "Москва → Мале",
        "distance": "6 200 км",
        "time": "~7 ч 45 мин",
        "desc": "Мальдивы — эксклюзивный курорт для отдыха в тропиках.",
    },
}


@router.callback_query(F.data.startswith("popular:"))
async def popular_route_callback(callback: CallbackQuery, state: FSMContext) -> None:
    """Handle popular route selection or back button."""
    action = callback.data.split(":", 1)[1]

    if action == "back":
        await callback.message.delete()
        await callback.message.answer(
            "Главное меню:", reply_markup=main_menu_keyboard()
        )
        await callback.answer()
        return

    route = POPULAR_ROUTE_INFO.get(action)
    if not route:
        await callback.answer("Маршрут не найден.", show_alert=True)
        return

    text = (
        f"✈️ <b>{route['label']}</b>\n\n"
        f"📏 Расстояние: {route['distance']}\n"
        f"⏱ Время в пути: {route['time']}\n\n"
        f"ℹ️ {route['desc']}\n\n"
        "Хотите оформить перелёт по этому маршруту?\n"
        "Нажмите «✈️ Подобрать перелёт» в главном меню."
    )
    await callback.message.edit_text(text, parse_mode="HTML")
    await callback.answer()
