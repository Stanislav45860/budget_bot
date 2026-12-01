from aiogram.types import ReplyKeyboardMarkup, KeyboardButton,InlineKeyboardMarkup,InlineKeyboardButton

def get_main_menu():
    keyboard = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="💸 Трата")],
            [KeyboardButton(text="📊 Бюджеты")],
            [KeyboardButton(text="📈 Аналитика")]
        ],
        resize_keyboard=True,
        input_field_placeholder="Выбери действие..."
    )
    return keyboard
def get_budget_menu():
    # Inline-клавиатура — это кнопки, которые крепятся прямо к сообщению
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="📅 Текущий месяц", callback_data="budget_current")],
            [InlineKeyboardButton(text="➕ Создать новый бюджет", callback_data="budget_create")],
            [InlineKeyboardButton(text="⬅️ Назад в меню", callback_data="back_to_main")]
        ]
    )
    return keyboard