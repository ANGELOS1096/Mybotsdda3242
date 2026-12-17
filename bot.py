import asyncio
import logging
import aiohttp
from aiogram import Bot, Dispatcher, F, Router
from aiogram.filters import CommandStart
from aiogram.types import (
    Message,
    CallbackQuery,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    LabeledPrice,
    PreCheckoutQuery,
)

# ================= НАСТРОЙКИ =================
BOT_TOKEN = "9025669628:AAGrtk2opCjybTX5kDLe-AGnAaSenLOEQSk"
CRYPTO_BOT_TOKEN = "ВСТАВЬ_СЮДА_ТОКЕН_ОТ_CRYPTOBOT"
SUPPORT_URL = "https://t.me/Urosakyyy"  # Например: https://t.me

TARIFFS = {
    "lite": {
        "name": "🔹 Lite",
        "desc": "Базовый пак: 15 фотографий в стандартном качестве.",
        "stars": 50,
        "usdt": 1.0,
    },
    "standard": {
        "name": "🔸 Обычный",
        "desc": "Оптимальный пак: 40 фотографий в высоком разрешении.",
        "stars": 150,
        "usdt": 3.0,
    },
    "full": {
        "name": "💎 Полный",
        "desc": "Полный доступ: 100+ фотографий + бонусные кадры.",
        "stars": 300,
        "usdt": 6.0,
    },
    "premium": {
        "name": "👑 Премиум",
        "desc": "VIP-пакет: весь архив в RAW/оригиналах + эксклюзивы.",
        "stars": 500,
        "usdt": 10.0,
    },
}
# =============================================

logging.basicConfig(level=logging.INFO)
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()
router = Router()

used_trial_users = set()

# --- КЛАВИАТУРЫ ---
def main_menu_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🖼 Каталог тарифов", callback_data="catalog")],
        [InlineKeyboardButton(text="🎁 Бесплатный пробник", callback_data="trial")],
        [InlineKeyboardButton(text="🆘 Техподдержка", url=SUPPORT_URL)],
    ])

def catalog_kb() -> InlineKeyboardMarkup:
    buttons = []
    for key, item in TARIFFS.items():
        buttons.append([
            InlineKeyboardButton(
                text=f"{item['name']} — {item['stars']} ⭐️ / {item['usdt']}$",
                callback_data=f"tariff:{key}"
            )
        ])
    buttons.append([InlineKeyboardButton(text="⬅️ Назад в меню", callback_data="main_menu")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)

def payment_methods_kb(tariff_key: str) -> InlineKeyboardMarkup:
    item = TARIFFS[tariff_key]
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=f"⭐️ Оплатить Stars ({item['stars']} ⭐️)", callback_data=f"pay_stars:{tariff_key}")],
        [InlineKeyboardButton(text=f"💎 Оплатить криптой ({item['usdt']} USDT)", callback_data=f"pay_crypto:{tariff_key}")],
        [InlineKeyboardButton(text="⬅️ К тарифам", callback_data="catalog")],
    ])

def after_purchase_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="💬 Перейти в техподдержку за заказом", url=SUPPORT_URL)],
        [InlineKeyboardButton(text="🏠 В главное меню", callback_data="main_menu")],
    ])

# --- CRYPTOBOT API ---
async def create_crypto_invoice(amount: float, description: str) -> tuple[int, str] | None:
    url = "https://crypt.bot"
    headers = {"Crypto-Pay-API-Token": CRYPTO_BOT_TOKEN}
    payload = {
        "asset": "USDT",
        "amount": str(amount),
        "description": description,
    }
    async with aiohttp.ClientSession() as session:
        async with session.post(url, headers=headers, json=payload) as resp:
            data = await resp.json()
            if data.get("ok"):
                return data["result"]["invoice_id"], data["result"]["bot_invoice_url"]
            return None

async def check_crypto_invoice(invoice_id: int) -> bool:
    url = "https://crypt.bot"
    headers = {"Crypto-Pay-API-Token": CRYPTO_BOT_TOKEN}
    params = {"invoice_ids": str(invoice_id)}
    async with aiohttp.ClientSession() as session:
        async with session.get(url, headers=headers, params=params) as resp:
            data = await resp.json()
            if data.get("ok") and data["result"]["items"]:
                return data["result"]["items"][0]["status"] == "paid"
            return False

# --- ХЕНДЛЕРЫ ---
@router.message(CommandStart())
async def cmd_start(message: Message):
    text = (
        f"👋 Привет, <b>{message.from_user.first_name}</b>!\n\n"
        "Добро пожаловать в магазин эксклюзивных фотографий.\n"
        "Выбирай подходящий тариф в каталоге или протестируй качество бесплатно!"
    )
    await message.answer(text, reply_markup=main_menu_kb(), parse_mode="HTML")

@router.callback_query(F.data == "main_menu")
async def cb_main_menu(callback: CallbackQuery):
    text = "🏠 <b>Главное меню</b>\n\nВыбери действие ниже:"
    await callback.message.edit_text(text, reply_markup=main_menu_kb(), parse_mode="HTML")

@router.callback_query(F.data == "catalog")
async def cb_catalog(callback: CallbackQuery):
    text = "🖼 <b>Каталог тарифов</b>\n\nНажми на интересующий пакет, чтобы узнать подробности и выбрать способ оплаты:"
    await callback.message.edit_text(text, reply_markup=catalog_kb(), parse_mode="HTML")

@router.callback_query(F.data.startswith("tariff:"))
async def cb_tariff_info(callback: CallbackQuery):
    tariff_key = callback.data.split(":")[1]
    item = TARIFFS[tariff_key]
    text = (
        f"<b>Тариф: {item['name']}</b>\n\n"
        f"📝 {item['desc']}\n\n"
        f"💰 Стоимость: <b>{item['stars']} ⭐️</b> или <b>{item['usdt']} USDT</b>\n"
        "Выберите удобный способ оплаты:"
    )
    await callback.message.edit_text(text, reply_markup=payment_methods_kb(tariff_key), parse_mode="HTML")

@router.callback_query(F.data == "trial")
async def cb_trial(callback: CallbackQuery):
    user_id = callback.from_user.id
    if user_id in used_trial_users:
        await callback.answer("❌ Вы уже забирали бесплатный пробник!", show_alert=True)
        return

    used_trial_users.add(user_id)
    await callback.answer("Отправляю пробник...")

    await callback.message.answer(
        "🎁 <b>Вот ваш бесплатный пробник!</b>\n\n"
        "<i>(Сюда бот прикрепит 1-2 демо-фотографии)</i>\n\n"
        "Понравилось качество? Переходи в каталог за полной версией!",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🖼 Открыть каталог", callback_data="catalog")],
            [InlineKeyboardButton(text="🏠 В меню", callback_data="main_menu")],
        ]),
        parse_mode="HTML"
    )

@router.callback_query(F.data.startswith("pay_stars:"))
async def cb_pay_stars(callback: CallbackQuery):
    tariff_key = callback.data.split(":")[1]
    item = TARIFFS[tariff_key]

    await callback.message.answer_invoice(
        title=f"Тариф {item['name']}",
        description=item["desc"],
        payload=f"stars_{tariff_key}",
        currency="XTR",
        prices=[LabeledPrice(label=item["name"], amount=item["stars"])],
    )
    await callback.answer()

@router.pre_checkout_query()
async def pre_checkout_handler(pre_checkout_query: PreCheckoutQuery):
    await pre_checkout_query.answer(ok=True)

@router.message(F.successful_payment)
async def successful_payment_handler(message: Message):
    payload = message.successful_payment.invoice_payload
    tariff_key = payload.split("_")[1]
    item = TARIFFS[tariff_key]

    await message.answer(
        f"✅ <b>Оплата прошла успешно!</b>\n\n"
        f"Вы приобрели тариф: <b>{item['name']}</b>\n"
        f"Чтобы получить материалы (или если возникли вопросы), нажмите на кнопку ниже для перехода в техподдержку 👇",
        reply_markup=after_purchase_kb(),
        parse_mode="HTML"
    )

@router.callback_query(F.data.startswith("pay_crypto:"))
async def cb_pay_crypto(callback: CallbackQuery):
    tariff_key = callback.data.split(":")[1]
    item = TARIFFS[tariff_key]

    invoice = await create_crypto_invoice(item["usdt"], f"Покупка тарифа {item['name']}")
    if not invoice:
        await callback.answer("⚠️ Ошибка создания счета в CryptoBot. Проверьте токен.", show_alert=True)
        return

    invoice_id, pay_url = invoice
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="💳 Оплатить через CryptoBot", url=pay_url)],
        [InlineKeyboardButton(text="🔄 Я оплатил (Проверить)", callback_data=f"check_crypto:{invoice_id}:{tariff_key}")],
        [InlineKeyboardButton(text="⬅️ Назад", callback_data=f"tariff:{tariff_key}")],
    ])

    await callback.message.edit_text(
        f"💎 <b>Оплата криптовалютой</b>\n\n"
        f"Тариф: <b>{item['name']}</b>\n"
        f"Сумма к оплате: <b>{item['usdt']} USDT</b>\n\n"
        "1. Нажмите «Оплатить через CryptoBot».\n"
        "2. После перевода вернитесь сюда и нажмите «Я оплатил».",
        reply_markup=kb,
        parse_mode="HTML"
    )

@router.callback_query(F.data.startswith("check_crypto:"))
async def cb_check_crypto(callback: CallbackQuery):
    _, invoice_id, tariff_key = callback.data.split(":")
    is_paid = await check_crypto_invoice(int(invoice_id))

    if is_paid:
        item = TARIFFS[tariff_key]
        await callback.message.edit_text(
            f"✅ <b>Крипто-платеж подтвержден!</b>\n\n"
            f"Вы приобрели тариф: <b>{item['name']}</b>\n"
            f"Нажмите на кнопку ниже, чтобы перейти в техподдержку 👇",
            reply_markup=after_purchase_kb(),
            parse_mode="HTML"
        )
    else:
        await callback.answer("⏳ Оплата пока не поступила. Попробуйте через пару секунд!", show_alert=True)

async def main():
    dp.include_router(router)
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
