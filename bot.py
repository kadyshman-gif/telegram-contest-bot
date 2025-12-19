import asyncio
import sqlite3
from aiogram import Bot, Dispatcher, F
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import Command

# === ВАЖНО ===
# Вставьте сюда токен вашего бота от BotFather
TOKEN = "ВАШ_ТОКЕН_ОТ_BOTFATHER"

# Ваш канал
CHANNEL = "@fan_contest"

# Ваш Telegram ID (админ)
ADMIN_ID = ВАШ_ADMIN_ID_ЦИФРАМИ

bot = Bot(TOKEN)
dp = Dispatcher()

# Подключение к базе данных SQLite
db = sqlite3.connect("contest.db")
cursor = db.cursor()

# Создание таблицы участников
cursor.execute("""
CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY,
    username TEXT,
    number INTEGER,
    is_winner INTEGER DEFAULT 0
)
""")
db.commit()

# Функция для выдачи следующего уникального номера
def get_next_number():
    cursor.execute("SELECT MAX(number) FROM users")
    result = cursor.fetchone()[0]
    return 1 if result is None else result + 1

# Команда /start
@dp.message(Command("start"))
async def start(message: Message):
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🎟 Участвовать", callback_data="join")],
        [InlineKeyboardButton(text="🔍 Проверить результаты", callback_data="check")]
    ])
    await message.answer(
        "Здравствуйте!\n\nВы можете принять участие в конкурсе или проверить результаты.",
        reply_markup=kb
    )

# Кнопка «Участвовать»
@dp.callback_query(F.data == "join")
async def join(callback):
    user = callback.from_user
    try:
        member = await bot.get_chat_member(CHANNEL, user.id)
        if member.status not in ["member", "administrator", "creator"]:
            raise Exception
    except:
        await callback.message.answer(
            "❌ Чтобы участвовать, подпишитесь на канал и попробуйте снова."
        )
        return

    cursor.execute("SELECT number FROM users WHERE user_id=?", (user.id,))
    existing = cursor.fetchone()

    if existing:
        await callback.message.answer(
            f"ℹ️ Вы уже участвуете.\nВаш номер: {existing[0]}"
        )
        return

    number = get_next_number()
    cursor.execute(
        "INSERT INTO users (user_id, username, number) VALUES (?, ?, ?)",
        (user.id, user.username, number)
    )
    db.commit()

    await callback.message.answer(
        f"✅ Вы успешно зарегистрированы!\nВаш порядковый номер: {number}"
    )

# Кнопка «Проверить результаты»
@dp.callback_query(F.data == "check")
async def check(callback):
    cursor.execute(
        "SELECT is_winner FROM users WHERE user_id=?",
        (callback.from_user.id,)
    )
    user = cursor.fetchone()

    if not user:
        await callback.message.answer(
            "❗ Вы не участвовали в этом конкурсе."
        )
    elif user[0] == 1:
        await callback.message.answer(
            "🎉 Поздравляем!\nВы стали одним из победителей конкурса."
        )
    else:
        await callback.message.answer(
            "Спасибо за участие 🙏\nК сожалению, в этот раз вам не повезло."
        )

# Команда для назначения победителя (только админ)
@dp.message(Command("set_winner"))
async def set_winner(message: Message):
    if message.from_user.id != ADMIN_ID:
        return

    try:
        number = int(message.text.split()[1])
    except:
        await message.answer("Используйте: /set_winner 123")
        return

    cursor.execute(
        "UPDATE users SET is_winner=1 WHERE number=?",
        (number,)
    )
    db.commit()

    cursor.execute(
        "SELECT user_id FROM users WHERE number=?",
        (number,)
    )
    user = cursor.fetchone()

    if user:
        try:
            await bot.send_message(
                user[0],
                "🎉 Поздравляем!\nВаш номер оказался выигрышным."
            )
        except:
            pass

    await message.answer(f"Победитель с номером {number} сохранён.")

# Команда для выгрузки участников
@dp.message(Command("export"))
async def export(message: Message):
    if message.from_user.id != ADMIN_ID:
        return

    import csv
    with open("users.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["user_id", "username", "number"])
        for row in cursor.execute("SELECT user_id, username, number FROM users"):
            writer.writerow(row)

    await message.answer_document(open("users.csv", "rb"))

# Запуск бота
async def main():
    await dp.start_polling(bot)

asyncio.run(main())
