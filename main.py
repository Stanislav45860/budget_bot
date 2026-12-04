import os
import logging
from dotenv import load_dotenv
from fastapi import FastAPI, Request
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from database import init_db, save_budget, get_budget,save_category,get_categories
import uvicorn

from mainkb import get_main_menu, get_budget_menu

logging.basicConfig(level=logging.INFO)

load_dotenv()
BOT_TOKEN = os.environ.get("BOT_TOKEN")
MY_USER_ID = int(os.environ.get("MY_USER_ID", 0))
WEBHOOK_URL = os.environ.get("WEBHOOK_URL")

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher(storage=MemoryStorage())
app = FastAPI()

class BudgetStates(StatesGroup):
    waiting_for_month = State()
    waiting_for_amount = State()
    waiting_for_category_name = State() # <-- Новое
    waiting_for_category_limit = State()

@dp.message(Command("start"))
async def start(message: types.Message):
    if message.from_user.id != MY_USER_ID:
        return
    await message.answer(
        "Привет! Я твой финансовый помощник.\nВыбери действие на клавиатуре ниже:",
        reply_markup=get_main_menu()
    )

@dp.message(F.text == "💸 Трата")
async def menu_spend(message: types.Message):
    if message.from_user.id != MY_USER_ID:
        return
    await message.answer("Тут будет запись трат. (Скоро добавим)")

@dp.message(F.text == "📊 Бюджеты")
async def menu_budgets(message: types.Message):
    if message.from_user.id != MY_USER_ID:
        return
    await message.answer("Управление бюджетами. Выбери действие: ", reply_markup=get_budget_menu())

@dp.callback_query(F.data == "budget_current")
async def budget_current(callback: types.CallbackQuery):
    await callback.answer()
    await callback.message.answer("Тут скоро будет дашборд текущего месяца.")

@dp.callback_query(F.data == "budget_create")
async def budget_create(callback: types.CallbackQuery, state: FSMContext):
    await callback.answer()
    await callback.message.answer("Напиши, на какой месяц создаем бюджет (например: Ноябрь 2026):")
    await state.set_state(BudgetStates.waiting_for_month)

@dp.message(BudgetStates.waiting_for_month)
async def process_month(message: types.Message, state: FSMContext):
    month = message.text
    await state.update_data(month=month)
    await message.answer(f"Отлично, месяц: {month}.\nТеперь напиши общую сумму бюджета (например: 1000):")
    await state.set_state(BudgetStates.waiting_for_amount)

@dp.message(BudgetStates.waiting_for_amount)
async def process_amount(message: types.Message, state: FSMContext):
    try:
        amount = float(message.text)
    except ValueError:
        await message.answer("Пожалуйста, введи число (например: 1000).")
        return

    data = await state.get_data()
    month = data.get("month")
    
    # Сохраняем общий бюджет
    save_budget(month, amount)
    
    await message.answer(f"✅ Общий бюджет на {month} ({amount} BYN) сохранен.\nТеперь давай добавим категории.\n\nНапиши название первой категории (например: Маркетплейсы):")
    await state.set_state(BudgetStates.waiting_for_category_name)

@dp.message(BudgetStates.waiting_for_category_name)
async def process_category_name(message: types.Message, state: FSMContext):
    await state.update_data(current_category=message.text)
    await message.answer(f"Категория: {message.text}.\nТеперь напиши лимит для неё (например: 300):")
    await state.set_state(BudgetStates.waiting_for_category_limit)

@dp.message(BudgetStates.waiting_for_category_limit)
async def process_category_limit(message: types.Message, state: FSMContext):
    try:
        limit = float(message.text)
    except ValueError:
        await message.answer("Пожалуйста, введи число (например: 300).")
        return

    data = await state.get_data()
    month = data.get("month")
    category_name = data.get("current_category")
    
    # Сохраняем категорию
    save_category(month, category_name, limit)
    
    await message.answer(
        f"✅ Категория '{category_name}' с лимитом {limit} BYN добавлена!\n\n"
        f"Хочешь добавить еще одну категорию?\n"
        f"Напиши название следующей категории (или нажми /done, чтобы закончить):"
    )
    # Возвращаемся в режим ожидания названия категории (цикл)
    await state.set_state(BudgetStates.waiting_for_category_name)

@dp.message(Command("done"))
async def finish_budget(message: types.Message, state: FSMContext):
    data = await state.get_data()
    month = data.get("month")
    await message.answer(f"🎉 Бюджет на {month} полностью создан! Все категории сохранены.", reply_markup=get_main_menu())
    await state.clear()

@dp.callback_query(F.data == "back_to_main")
async def back_to_main(callback: types.CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.answer()
    await callback.message.delete()
    await callback.message.answer("Главное меню:", reply_markup=get_main_menu())

@dp.message(F.text == "📈 Аналитика")
async def menu_analytics(message: types.Message):
    if message.from_user.id != MY_USER_ID:
        return
    await message.answer("Тут будет аналитика и графики. (Скоро добавим)")

@app.post("/webhook")
async def webhook(request: Request):
    update = types.Update(**await request.json())
    await dp.feed_update(bot, update)
    return {"ok": True}

@app.get("/")
async def root():
    return {"status": "ok"}

@app.on_event("startup")
async def on_startup():
    init_db()
    await bot.set_webhook(
        url=WEBHOOK_URL,
        certificate=types.FSInputFile("public.pem"),
        allowed_updates=dp.resolve_used_update_types(),
        drop_pending_updates=True
    )
    print(f"Webhook установлен на {WEBHOOK_URL}")

if __name__ == "__main__":
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8443,
        ssl_keyfile="private.key",
        ssl_certfile="public.pem"
    )
