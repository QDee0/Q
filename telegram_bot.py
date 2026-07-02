import threading
import time
import asyncio
from telebot.async_telebot import AsyncTeleBot
from app_config import load_config, save_config

class TelegramBotManager:
    def __init__(self, core):
        self.core = core
        self.bot = None
        self.loop = None
        self.thread = None
        self.is_running = False

    def start(self):
        if self.is_running:
            return
        self.is_running = True
        self.thread = threading.Thread(target=self.run_bot_thread, daemon=True)
        self.thread.start()
        print("[Telegram] Потік асинхронного бота запущено.")

    def stop(self):
        if not self.is_running:
            return
        self.is_running = False
        if self.bot and self.loop:
            future = asyncio.run_coroutine_threadsafe(self.bot.stop_polling(), self.loop)
            try:
                future.result(timeout=3.0)
            except Exception as e:
                print(f"[Telegram] Помилка зупинки polling: {e}")
            self.loop.call_soon_threadsafe(self.loop.stop)
            
        if self.thread and self.thread.is_alive():
            try:
                self.thread.join(timeout=3.0)
            except Exception as e:
                print(f"[Telegram] Помилка очікування потоку: {e}")
        self.bot = None
        self.loop = None
        print("[Telegram] Асинхронного бота зупинено.")

    def broadcast(self, message):
        """Send a message to all paired/authorized chats."""
        if not self.is_running or not self.bot or not self.loop:
            return
        config = load_config()
        chats = config.get("telegram_authorized_chats", [])
        for chat_id in chats:
            asyncio.run_coroutine_threadsafe(self.send_async_msg(chat_id, message), self.loop)

    async def send_async_msg(self, chat_id, message):
        try:
            await self.bot.send_message(chat_id, message)
        except Exception as e:
            print(f"[Telegram] Не вдалося надіслати повідомлення до {chat_id}: {e}")

    def run_bot_thread(self):
        self.loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self.loop)
        
        while self.is_running:
            config = load_config()
            token = config.get("telegram_token", "").strip()
            if not token:
                print("[Telegram] Помилка: Токен порожній. Введіть його у вкладці Telegram в GUI.")
                time.sleep(5)
                continue

            try:
                self.bot = AsyncTeleBot(token)
                self.setup_handlers()
                
                print("[Telegram] Асинхронний Bot polling розпочато...")
                self.loop.run_until_complete(self.bot.infinity_polling(timeout=10))
            except Exception as e:
                if not self.is_running:
                    break
                print(f"[Telegram] Помилка роботи бота: {e}. Перезапуск через 5 секунд...")
                self.loop.run_until_complete(asyncio.sleep(5))

    def setup_handlers(self):
        bot = self.bot
        core = self.core

        @bot.message_handler(commands=['start'])
        async def handle_start(message):
            welcome = (
                "👋 Вітаю! Я приватний ШІ-асистент **К'ю (Q)**.\n\n"
                "🔒 Доступ до мене обмежено з міркувань безпеки.\n"
                "Будь ласка, введіть команду `/auth <ключ>`, щоб зв'язати свій акаунт із цим комп'ютером.\n"
                "_(Ключ можна знайти в головному вікні програми на ПК)_"
            )
            await bot.reply_to(message, welcome, parse_mode="Markdown")

        @bot.message_handler(commands=['auth'])
        async def handle_auth(message):
            args = message.text.split()
            if len(args) < 2:
                await bot.reply_to(message, "❌ Будь ласка, вкажіть ключ. Формат: `/auth Q-XXXXXX`", parse_mode="Markdown")
                return
            
            user_key = args[1].strip()
            config = load_config()
            correct_key = config.get("telegram_auth_key", "").strip()

            if user_key == correct_key:
                chat_id = message.chat.id
                authorized_chats = config.get("telegram_authorized_chats", [])
                if chat_id not in authorized_chats:
                    authorized_chats.append(chat_id)
                    config["telegram_authorized_chats"] = authorized_chats
                    save_config(config)
                
                await bot.reply_to(
                    message, 
                    "✅ **Авторизація успішна!**\n"
                    "Тепер ви можете керувати цим комп'ютером за допомогою текстових команд.\n"
                    "Просто напишіть мені команду, наприклад: *'відкрий калькулятор'* або *'яка погода?'*.",
                    parse_mode="Markdown"
                )
                print(f"[Telegram] Новий акаунт успішно авторизовано! Chat ID: {chat_id}")
            else:
                await bot.reply_to(message, "❌ **Неправильний ключ авторизації.** Перевірте ключ у вікні програми на ПК та спробуйте ще раз.")

        @bot.message_handler(commands=['status'])
        async def handle_status(message):
            config = load_config()
            if message.chat.id not in config.get("telegram_authorized_chats", []):
                await bot.reply_to(message, "🔒 Доступ обмежено. Спочатку авторизуйтесь за допомогою `/auth <ключ>`.")
                return
            await bot.reply_to(message, "🖥️ **Хост-ПК онлайн.**\nК'ю запущений і готовий виконувати ваші команди!")

        @bot.message_handler(commands=['stop'])
        async def handle_stop(message):
            config = load_config()
            if message.chat.id not in config.get("telegram_authorized_chats", []):
                await bot.reply_to(message, "🔒 Доступ обмежено. Спочатку авторизуйтесь за допомогою `/auth <ключ>`.")
                return
            core.stop_current_task()
            await bot.reply_to(message, "🛑 **Всі активні дії та процеси зупинено.**")

        @bot.message_handler(func=lambda msg: True)
        async def handle_text(message):
            config = load_config()
            chat_id = message.chat.id
            if chat_id not in config.get("telegram_authorized_chats", []):
                await bot.reply_to(message, "🔒 **Доступ обмежено.**\nБудь ласка, спочатку авторизуйтесь за допомогою команди `/auth <ключ>`.")
                return

            text = message.text.strip()
            print(f"[Telegram] Отримано команду: '{text}'")

            def send_back(content):
                if not self.bot or not self.loop:
                    return
                asyncio.run_coroutine_threadsafe(self.bot.send_message(chat_id, content), self.loop)

            threading.Thread(
                target=core.process_text_input,
                args=(text,),
                kwargs={"reply_callback": send_back},
                daemon=True
            ).start()
