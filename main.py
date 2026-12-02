import os
import asyncio
from dotenv import load_dotenv
from fastapi import FastAPI, Request
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from database import init_db, save_budget, get_budget
import uvicorn

from mainkb import get_main_menu, get_budget_menu
load_dotenv()
BOT_TOKEN = os.environ.get("BOT_TOKEN")
MY_USER_ID = int(os.environ.get("MY_USER_ID", 0))
WEBHOOK_URL = os.environ.get("WEBHOOK_URL") # https://IP:8443/webhook

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()
app = FastAPI()

class BudgetStates(StatesGroup):
    waiting_for_month = State()
    waiting_for_amount = State()

@dp.message(Command("start"))
async def start(message: types.Message):
    print(f"Пришло сообщение от ID: {message.from_user.id}, в .env записано: {MY_USER_ID}")
    if message.from_user.id != MY_USER_ID:
        return
    await message.answer(
        "Привет! Я твой финансовый помощник.\nВыбери действие на клавиатуре ниже:",
        reply_markup=get_main_menu()
    )

@dp.message(lambda message: message.text == "💸 Трата")
async def menu_spend(message: types.Message):
    if message.from_user.id != MY_USER_ID:
        return
    await message.answer("Тут будет запись трат. (Скоро добавим)")

@dp.message(lambda message: message.text == "📊 Бюджеты")
async def menu_budgets(message: types.Message):
    if message.from_user.id != MY_USER_ID:
        return
    await message.answer("Управление бюджетами. Выбери действие: ", reply_markup=get_budget_menu())
@dp.callback_query(F.data == "budget_current")
async def budget_current(callback: types.CallbackQuery):
    # Отвечаем на нажатие кнопки (чтобы часики на кнопке перестали крутиться)
    await callback.answer() 
    await callback.message.answer("Тут скоро будет дашборд текущего месяца.")

# 3. Обработка нажатия на "Создать новый бюджет"
@dp.callback_query(F.data == "budget_create")
async def budget_create(callback: types.CallbackQuery, state: FSMContext):
    await callback.answer()
    await callback.message.answer("Напиши, на какой месяц создаем бюджет (например: Ноябрь 2026):")
    # Переводим бота в состояние "ожидание месяца"
    await state.set_state(BudgetStates.waiting_for_month)

# 4. Ловим текст, когда бот ждет месяц
@dp.message(BudgetStates.waiting_for_month)
async def process_month(message: types.Message, state: FSMContext):
    month = message.text
    # Сохраняем месяц в память FSM
    await state.update_data(month=month)
    
    await message.answer(f"Отлично, месяц: {month}.\nТеперь напиши общую сумму бюджета (например: 1000):")
    # Переводим бота в состояние "ожидание суммы"
    await state.set_state(BudgetStates.waiting_for_amount)

# 5. Ловим текст, когда бот ждет сумму
@dp.message(BudgetStates.waiting_for_amount)
async def process_amount(message: types.Message, state: FSMContext):
    amount = message.text
    # Достаем месяц из памяти FSM
    data = await state.get_data()
    month = data.get("month")
    
    await message.answer(f"✅ Бюджет на {month} в размере {amount} BYN успешно создан! (Пока что в памяти)")
    # Очищаем состояние (выходим из режима ввода)
    await state.clear()

# 6. Обработка кнопки "Назад"
@dp.callback_query(F.data == "back_to_main")
async def back_to_main(callback: types.CallbackQuery):
    await callback.answer()
    # Удаляем сообщение с Inline-кнопками
    await callback.message.delete()
    await callback.message.answer("Главное меню:", reply_markup=get_main_menu())

@dp.message(lambda message: message.text == "📈 Аналитика")
async def menu_analytics(message: types.Message):
    if message.from_user.id != MY_USER_ID:
        return
    await message.answer("Тут будет аналитика и графики. (Скоро добавим)")

@dp.message(BudgetStates.waiting_for_amount)
async def process_amount(message: types.Message, state: FSMContext):
    try:
        amount = float(message.text)
    except ValueError:
        await message.answer("Пожалуйста, введи число (например: 1000).")
        return

    data = await state.get_data()
    month = data.get("month")
    # Сохраняем в базу данных!
    if save_budget(month, amount):
        await message.answer(f"✅ Бюджет на {month} в размере {amount} BYN успешно сохранен в базу!")
    else:
        await message.answer("❌ Ошибка при сохранении бюджета. Попробуй еще раз.")
        
    await state.clear()

@app.post("/webhook")
async def webhook(request: Request):
    update = types.Update(**await request.json())
    await dp.feed_update(bot, update)
    return {"ok": True}

@app.get("/")
async def root():
    return {"status": "ok"}

@app.post("/webhook")
async def webhook(request: Request):
    update = types.Update(**await request.json())
    await dp.feed_update(bot, update)
    return {"ok": True}

@app.on_event("startup")
async def on_startup():
    init_db()
    # Читаем сертификаты
    with open("public.pem", "rb") as f:
        cert = f.read()
    with open("private.key", "rb") as f:
        key = f.read()
    
    # Устанавливаем вебхук с сертификатом
    await bot.set_webhook(
        url=WEBHOOK_URL,
        certificate=types.FSInputFile("public.pem")
    )
    print(f"Webhook установлен на {WEBHOOK_URL}")

@app.get("/")
async def root():
    return {"status": "ok"}

if __name__ == "__main__":
    # Запускаем на порту 8443 с SSL
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8443,
        ssl_keyfile="private.key",
        ssl_certfile="public.pem"
    )