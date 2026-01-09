import telebot
from telebot import types
import yt_dlp as youtube_dl
import os
import traceback
import time

# ==========================
# Настройки
TOKEN = "BOT_TOKEN"  # <- твой токен
CHANNELS = ["@mirshsao", "@gythughg"]  # <- твои публичные каналы
# ==========================

bot = telebot.TeleBot(TOKEN)

# Проверка подписки на все каналы
def check_subscriptions(user_id):
    not_subscribed = []
    for channel in CHANNELS:
        try:
            member = bot.get_chat_member(channel, user_id)
            if member.status == "left":
                not_subscribed.append(channel)
        except telebot.apihelper.ApiTelegramException:
            not_subscribed.append(channel)
    return not_subscribed

# Команда /start
@bot.message_handler(commands=["start"])
def start(message):
    user_id = message.from_user.id
    not_subscribed = check_subscriptions(user_id)

    if not_subscribed:
        keyboard = types.InlineKeyboardMarkup()
        for ch in not_subscribed:
            keyboard.add(
                types.InlineKeyboardButton(
                    f"Подписаться на {ch}", url=f"https://t.me/{ch[1:]}"
                )
            )
        # Кнопка "Я уже подписался"
        keyboard.add(
            types.InlineKeyboardButton(
                "Я уже подписался ✅", callback_data="already_subscribed"
            )
        )
        bot.send_message(
            message.chat.id,
            "Сначала подпишись на эти каналы, чтобы получить доступ:",
            reply_markup=keyboard
        )
        return

    bot.send_message(message.chat.id, "Привет! Напиши название песни, и я найду её для тебя.")

# Обработка нажатия кнопок
@bot.callback_query_handler(func=lambda call: True)
def callback_handler(call):
    user_id = call.from_user.id
    if call.data == "already_subscribed":
        not_subscribed = check_subscriptions(user_id)
        if not_subscribed:
            bot.answer_callback_query(call.id, "Ты ещё не подписан на все каналы 😕")
        else:
            bot.answer_callback_query(call.id, "Отлично! Теперь можешь искать песни 🎵")
            bot.send_message(call.message.chat.id, "Напиши название песни, и я найду её для тебя.")
    else:
        download_song(call)

# Обработка текстовых сообщений — поиск музыки
@bot.message_handler(func=lambda message: True)
def search_music(message):
    user_id = message.from_user.id
    not_subscribed = check_subscriptions(user_id)

    if not_subscribed:
        keyboard = types.InlineKeyboardMarkup()
        for ch in not_subscribed:
            keyboard.add(
                types.InlineKeyboardButton(
                    f"Подписаться на {ch}", url=f"https://t.me/{ch[1:]}"
                )
            )
        keyboard.add(
            types.InlineKeyboardButton(
                "Я уже подписался ✅", callback_data="already_subscribed"
            )
        )
        bot.send_message(
            message.chat.id,
            "Сначала подпишись на эти каналы, чтобы получить доступ:",
            reply_markup=keyboard
        )
        return

    song_name = message.text
    bot.send_message(message.chat.id, f"Ищу музыку: {song_name}...")

    ydl_opts = {
        'format': 'bestaudio/best',
        'noplaylist': True,
        'quiet': True,
        'extract_flat': 'in_playlist'
    }

    try:
        with youtube_dl.YoutubeDL(ydl_opts) as ydl:
            results = ydl.extract_info(f"ytsearch5:{song_name}", download=False)['entries']
            if not results:
                bot.send_message(message.chat.id, "Ничего не найдено 😕")
                return

            keyboard = types.InlineKeyboardMarkup()
            for i, song in enumerate(results):
                keyboard.add(
                    types.InlineKeyboardButton(
                        f"{i+1}. {song['title']}", callback_data=song['id']
                    )
                )
            bot.send_message(message.chat.id, "Выбери песню:", reply_markup=keyboard)
    except Exception as e:
        bot.send_message(message.chat.id, f"Произошла ошибка при поиске: {e}")
        traceback.print_exc()

# Скачивание и отправка MP3
def download_song(call):
    bot.answer_callback_query(call.id, "Скачиваю песню... Пожалуйста, подожди.")

    ydl_opts = {
        'format': 'bestaudio/best',
        'quiet': True,
        'outtmpl': '%(title)s.%(ext)s'
    }

    try:
        with youtube_dl.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(f"https://www.youtube.com/watch?v={call.data}", download=True)
            filename = ydl.prepare_filename(info)

            # Конвертируем в .mp3 если нужно
            if filename.endswith(".webm") or filename.endswith(".m4a"):
                new_filename = filename.rsplit(".", 1)[0] + ".mp3"
                os.rename(filename, new_filename)
                filename = new_filename

            with open(filename, "rb") as audio_file:
                bot.send_audio(call.message.chat.id, audio_file)

            os.remove(filename)
    except Exception as e:
        bot.send_message(call.message.chat.id, f"Ошибка при скачивании: {e}")
        traceback.print_exc()

# Запуск бота с автоперезапуском
while True:
    try:
        bot.polling(none_stop=True)
    except Exception as e:
        print("Ошибка подключения к Telegram, пробуем снова через 5 секунд:", e)
        time.sleep(5)
