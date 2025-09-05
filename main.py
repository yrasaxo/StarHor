import json
import os
from aiogram import Bot, Dispatcher, types
from aiogram.utils import executor
from datetime import datetime

# === CONFIG ===
TOKEN = "8037805858:AAFSyAZPCv0qVkIUGKdqoEX5QcGxV44KO5c"
bot = Bot(token=TOKEN)
dp = Dispatcher(bot)

ADMINS_FILE = "admins.json"
MSGS_FILE = "messages.json"

welcome_text = (
    "👋 Приветствуем в «Подслушано Старший Хор»\n"
    "Все сообщения анонимны и проходят лёгкую цензуру\n\n"
    "❌ Не приветствуем нюдсы, прямые оскорбления людей, оскорбления чувств верующих, "
    "нацистские высказывания, расчленёнку\n\n"
    "✅ Пропускаем всё, что проходит цензуру\n\n"
    "Сплетни и слухи 🗣️\n\n"
    "Анонимные любовные признания 💌\n\n"
    "Комплименты ✨"
)


# === HELPERS ===
def load_json(file, default):
    if os.path.exists(file):
        with open(file, "r", encoding="utf-8") as f:
            return json.load(f)
    return default


def save_json(file, data):
    with open(file, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)


def get_admins():
    return load_json(ADMINS_FILE, {}).get("admins", {})


def get_messages():
    return load_json(MSGS_FILE, [])


def save_message(data):
    msgs = get_messages()
    msgs.append(data)
    save_json(MSGS_FILE, msgs)


# === HANDLERS ===
@dp.message_handler(commands=["start"])
async def start_cmd(message: types.Message):
    with open("helo.png", "rb") as photo:
        await bot.send_photo(message.chat.id, photo, caption=welcome_text)


@dp.message_handler(content_types=types.ContentTypes.ANY)
async def collect(message: types.Message):
    user = f"@{message.from_user.username}" if message.from_user.username else message.from_user.full_name
    timestamp = datetime.now().strftime("%H:%M %d.%m.%Y")

    # Берём текст из text или caption
    text = ""
    if message.text:
        text = message.text
    elif message.caption:
        text = message.caption

    data = {
        "user": user,
        "timestamp": timestamp,
        "text": text,
        "photo": None,
        "video": None,
        "sticker": None,
        "audio": None,
        "file": None,
        "doc": None,
        "circle": None,
        "read": False
    }

    # --- SAVE FILES ---
    if message.photo:
        file_id = message.photo[-1].file_id
        file = await bot.get_file(file_id)
        path = f"pictures/{file.file_unique_id}.jpg"
        await bot.download_file(file.file_path, path)
        data["photo"] = path

    if message.video:
        file_id = message.video.file_id
        file = await bot.get_file(file_id)
        path = f"videos/{file.file_unique_id}.mp4"
        await bot.download_file(file.file_path, path)
        data["video"] = path

    if message.video_note:
        file_id = message.video_note.file_id
        file = await bot.get_file(file_id)
        path = f"circles/{file.file_unique_id}.mp4"
        await bot.download_file(file.file_path, path)
        data["circle"] = path

    if message.sticker:
        file_id = message.sticker.file_id
        file = await bot.get_file(file_id)
        path = f"stickers/{file.file_unique_id}.webp"
        await bot.download_file(file.file_path, path)
        data["sticker"] = path

    if message.audio:
        file_id = message.audio.file_id
        file = await bot.get_file(file_id)
        path = f"audio/{file.file_unique_id}.mp3"
        await bot.download_file(file.file_path, path)
        data["audio"] = path

    if message.voice:
        file_id = message.voice.file_id
        file = await bot.get_file(file_id)
        path = f"audio/{file.file_unique_id}.ogg"
        await bot.download_file(file.file_path, path)
        data["audio"] = path

    if message.document:
        file_id = message.document.file_id
        file = await bot.get_file(file_id)
        path = f"docs/{file.file_unique_id}_{message.document.file_name}"
        await bot.download_file(file.file_path, path)
        data["doc"] = path

    save_message(data)

    # Отправляем админам
    admins = get_admins()
    for admin_id in admins.keys():
        msg_text = (
            f"Вам новое сообщение:\n\n"
            f"{text}\n\n"
            f"Автор: {user}\n"
            f"Дата: {timestamp}"
        )
        if data["photo"]:
            with open(data["photo"], "rb") as photo:
                await bot.send_photo(admin_id, photo, caption=msg_text)
        elif data["video"]:
            with open(data["video"], "rb") as video:
                await bot.send_video(admin_id, video, caption=msg_text)
        elif data["circle"]:
            with open(data["circle"], "rb") as circle:
                await bot.send_video_note(admin_id, circle)
                await bot.send_message(admin_id, msg_text)
        elif data["sticker"]:
            with open(data["sticker"], "rb") as sticker:
                await bot.send_sticker(admin_id, sticker)
                await bot.send_message(admin_id, msg_text)
        elif data["audio"]:
            with open(data["audio"], "rb") as audio:
                await bot.send_audio(admin_id, audio, caption=msg_text)
        elif data["doc"]:
            with open(data["doc"], "rb") as doc:
                await bot.send_document(admin_id, doc, caption=msg_text)
        else:
            await bot.send_message(admin_id, msg_text)

    await message.answer("Дружище, твое сообщение отправлено на проверку ✅")


if __name__ == "__main__":
    os.makedirs("pictures", exist_ok=True)
    os.makedirs("videos", exist_ok=True)
    os.makedirs("circles", exist_ok=True)
    os.makedirs("stickers", exist_ok=True)
    os.makedirs("audio", exist_ok=True)
    os.makedirs("docs", exist_ok=True)

    executor.start_polling(dp, skip_updates=True)
