import os
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes

# === НАСТРОЙКИ ===
TOKEN = os.getenv("TELEGRAM_TOKEN")  # токен берётся из переменной окружения
BASE_BET = 200
MAX_STEPS = 3
COMMISSION = 0.05  # 5% на Банкира
START_BANK = 10000

# Хранилище данных пользователей {user_id: {...}}
user_data = {}

# === ЛОГИКА ===

def get_user_state(user_id):
    if user_id not in user_data:
        user_data[user_id] = {
            "bank": START_BANK,
            "history": [],
            "in_trend": False,
            "loss_streak": 0,
            "current_bet": BASE_BET
        }
    return user_data[user_id]

def analyze_and_update(user_id, result):
    state = get_user_state(user_id)
    history = state["history"]
    bank = state["bank"]

    # Добавляем результат в историю
    history.append(result)

    # Проверяем вход в тренд
    if not state["in_trend"]:
        if len(history) >= 2 and history[-2] == "B" and history[-1] == "B":
            state["in_trend"] = True
            state["loss_streak"] = 0
            state["current_bet"] = BASE_BET
            return f"🎯 Найден тренд: 2 победы Банкира. Ставим {BASE_BET}₽ на Банкира"
        else:
            return "⌛ Ждём тренд (2 победы Банкира подряд)"

    # Если в тренде — обрабатываем ставку
    if result == "B":
        profit = state["current_bet"] * (1 - COMMISSION)
        state["bank"] += profit
        state["loss_streak"] = 0
        state["current_bet"] = BASE_BET
        return f"✅ Выигрыш {profit:.0f}₽. Банк: {state['bank']:.0f}₽. Ставим снова {BASE_BET}₽ на Банкира"

    elif result == "P":
        state["bank"] -= state["current_bet"]
        state["loss_streak"] += 1
        if state["loss_streak"] >= MAX_STEPS:
            state["in_trend"] = False
            state["loss_streak"] = 0
            state["current_bet"] = BASE_BET
            return f"❌ Проигрыш. Достигнут лимит догона. Банк: {state['bank']:.0f}₽. Ждём новый тренд"
        else:
            state["current_bet"] *= 2
            return f"❌ Проигрыш. Следующая ставка {state['current_bet']}₽ на Банкира"

    elif result == "T":
        return f"🤝 Ничья. Повторяем ставку {state['current_bet']}₽ на Банкира"

# === ОБРАБОТЧИКИ КОМАНД ===

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [[
        InlineKeyboardButton("B", callback_data="B"),
        InlineKeyboardButton("P", callback_data="P"),
        InlineKeyboardButton("T", callback_data="T"),
    ]]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text(
        "Привет! Вводи результаты раздач кнопками ниже:",
        reply_markup=reply_markup
    )

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    result = query.data
    msg = analyze_and_update(user_id, result)

    keyboard = [[
        InlineKeyboardButton("B", callback_data="B"),
        InlineKeyboardButton("P", callback_data="P"),
        InlineKeyboardButton("T", callback_data="T"),
    ]]
    reply_markup = InlineKeyboardMarkup(keyboard)

    await query.edit_message_text(
        text=msg,
        reply_markup=reply_markup
    )

# === ЗАПУСК ===

def main():
    if not TOKEN:
        raise ValueError("❌ Ошибка: переменная окружения TELEGRAM_TOKEN не установлена")
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(button_handler))
    app.run_polling()

if __name__ == "__main__":
    main()
