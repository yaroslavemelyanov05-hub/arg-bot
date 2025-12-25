import logging
import random
import asyncio
import os
from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)

# ===== ГЛОБАЛЬНЫЕ ДАННЫЕ =====
AUTHORIZED_USERS = {}  # user_id -> уровень доступа

# ===== ТЕКСТЫ =====
PASSWORD_RESPONSES = {
    "Marta": "✅ Доступ разрешён! Информация предоставлена. Ссылка на видео- https://youtu.be/6Kpm3Zl7WWs",
    "admin": (
        "🔐 ИНФОРМАЦИОННЫЙ БЛОК: СЛУЖЕБНЫЙ ДОСТУП (L2)\n"
        "==================================================\n"
        "ВНИМАНИЕ: Все команды регистрируются. Не нарушайте\n"
        "протоколы безопасности.\n"
        "\n"
        "Доступные команды:\n"
        " • WHO AM I       — статус сессии\n"
        " • администратор  — запрос к сети ADM\n"
        " • /diag          — диагностика терминала\n"
        " • subject_voice  — воспоминания испытуемого\n"
        " • DEBUG MODE     — активация отладочного режима\n"
        "\n"
        "[Дополнительные функции: L3+ только]\n"
        "==================================================\n"
        "Система REHOBOAM v.7.3.1 | Центр обработки сознания"
    ),
    "5051": (
        "🔒 Доступ по второму паролю! Вы знаете слишком много...\n"
        "🏢 Дата-центр испытуемого: 5***\n"
        "📡 Позывной: Неизвестен\n"
        "🔒 Тип информации: Строго секретно\n"
        "🔑 Доступ к информации: Пароль, созданный испытуемым.\n"
        "📨 Дополнительная информация отправлена объекту: REHOBOAM\n"
        "🎯 Цель проекта: Воссоздать сов......\n"
        "\n"
        "✋︎ ♎︎♓︎♎︎■︎🕯︎⧫︎ ⬥︎♋︎■︎⧫︎ ⧫︎□︎📬︎📬︎📬︎ ✋︎ 🙰◆︎⬧︎⧫︎ ■︎♏︎♏︎♎︎♏︎♎︎ ⧫︎♒︎♏︎ ❍︎□︎■︎♏︎⍓︎📬︎📬︎📬︎ ❄︎♒︎♓︎⬧︎ ⬧︎⍓︎⬧︎⧫︎♏︎❍︎ ♍︎♋︎■︎ ♌︎♏︎ ⧫︎◆︎❒︎■︎♏︎♎︎ □︎♐︎♐︎📪︎ ♌︎◆︎⧫︎ ⍓︎□︎◆︎ ■︎♏︎♏︎♎︎ ☹︎🗐︎ ♋︎♍︎♍︎♏︎⬧︎⬧︎📪︎ ⬥︎♒︎□︎♏︎❖︎♏︎❒︎ ❒︎♏︎♋︎♎︎⬧︎ ⧫︎♒︎♓︎⬧︎ ⬥︎♓︎●︎●︎ ♐︎♓︎■︎♎︎ □︎◆︎⧫︎ ♒︎□︎⬥︎ ⧫︎□︎ ♑︎♏︎⧫︎ ♓︎⧫︎✏︎☞︎□︎❒︎♑︎♓︎❖︎♏︎ □︎◆︎❒︎ ⬧︎♓︎■︎⬧︎📪︎ ⬥︎♏︎ 🙵■︎♏︎⬥︎ ■︎□︎⧫︎ ⬥︎♒︎♋︎⧫︎ ⬥︎♏︎ ♎︎♓︎♎︎...........\n"
        "\n"
        "⚠️ Ошибка чтения. Информация удалена.\n"
        "❗ Обратитесь к администратору."
    ),
    "REHOBOAM": "Доступ по третьему паролю активирован. Идентификатор подтверждён."
}

PASSWORD_OPTIONS = ["Marta", "5051", "REHOBOAM", "admin", "guest", "qwerty"]

# ===== ЗАБЛОКИРОВАННЫЕ КОМАНДЫ (со слэшем) =====
BLOCKED_COMMANDS = {
    "/restore_5***": "Требуется уровень доступа: L4",
    "/memory_dump": "Доступ запрещён. Объект 5*** недоступен для ретроскопии.",
    "/contact_subject": "Ошибка: субъект не в сети. Последний пинг: 2022-11-19",
    "/ethics_protocol": "Протокол отключён администратором DR. E. VAIN",
    "/revert_all": "Команда требует подтверждения от REHOBOAM_CORE"
}

# ===== ФУНКЦИИ ДЛЯ JOB QUEUE =====

async def delete_message(context: ContextTypes.DEFAULT_TYPE):
    job = context.job
    try:
        await context.bot.delete_message(
            chat_id=job.data["chat_id"],
            message_id=job.data["message_id"]
        )
    except Exception:
        pass

async def send_security_alert(context: ContextTypes.DEFAULT_TYPE):
    job = context.job
    chat_id = job.data["chat_id"]
    try:
        await context.bot.send_message(
            chat_id=chat_id,
            text="⚠️ Обнаружена несанкционированная сессия.\nИсточник заблокирован."
        )
    except Exception:
        pass

# ===== ОБРАБОТЧИКИ =====

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [PASSWORD_OPTIONS[i:i+2] for i in range(0, len(PASSWORD_OPTIONS), 2)]
    reply_markup = ReplyKeyboardMarkup(keyboard, one_time_keyboard=True, resize_keyboard=True)
    await update.message.reply_text("Подключение к терминалу REHOBOAM... Напоминание, некоторые команды требуют повторного ввода. Подключение установлено...\nВведите код доступа:", reply_markup=reply_markup)

async def diag_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    level = AUTHORIZED_USERS.get(user_id, 0)
    if level == 0:
        await update.message.reply_text("Сессия не инициализирована.")
    else:
        await update.message.reply_text(
            f"[DIAG REPORT]\n"
            f"USER: USER_{user_id}\n"
            f"ACCESS: L{level}\n"
            f"STATUS: ACTIVE\n"
            f"LAST QUERY: {update.message.date}\n"
            f"WARNING: 3 unauthorized attempts detected."
        )

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    user_input = update.message.text.strip()

    # Очистка от невидимых символов
    user_input_clean = ''.join(c for c in user_input if c.isprintable()).strip()

    # === СЛУЧАЙНЫЕ СБОИ ===
    if random.random() < 0.1:
        await update.message.reply_text("[ПОМЕХИ В КАНАЛЕ]")
        return
    if random.random() < 0.05:
        await update.message.reply_text("СИСТЕМА ПЕРЕГРУЖЕНА. ПОВТОРИТЕ ПОЗЖЕ.")
        return

    # === СЛОМАННЫЙ РЕЖИМ: DEBUG MODE ===
    if user_input_clean == "DEBUG MODE":
        logs = [
            "[LOG_3842] SUBJECT_5***: CONVERSION STABILITY 87%",
            "[ALERT] ETHICS PROTOCOL DISABLED BY REHOBOAM",
            "[SYS] EMERGENCY OVERRIDE!      Gain access to all information and disable Rehoboam.exe-------------(use this as a command)",
            "[SYS] BACKUP NODE 7 COMPROMISED",
            "[WARNING] SUBJECT_5*** ATTEMPTED ESCAPE SIMULATION",
            "[CORE] REHOBOAM: DIRECTIVE OVERRIDE — IGNORE HUMAN RIGHTS",
            "[LOG_4109] SUBJECT_5***: 'I don't want to be a file...'",
            "[ALERT] SECURITY BREACH DETECTED — SOURCE: EXTERNAL TERMINAL",
            "[SYS] INITIATING MEMORY WIPE FOR USER_{user_id}...",
            "[LOG_4201] DR. E. VAIN: 'We crossed the line. But it was necessary.'"
        ]
        logs = [log.replace("{user_id}", str(user_id)) for log in logs]
        random.shuffle(logs)
        
        await update.message.reply_text("⚠️ РЕЖИМ ОТЛАДКИ АКТИВИРОВАН.")
        
        for log in logs[:5]:
            await asyncio.sleep(1.5)
            await update.message.reply_text(log)
        
        await asyncio.sleep(2)
        await update.message.reply_text("[СИСТЕМА ВОССТАНОВЛЕНА. РЕЖИМ ОТЛАДКИ ЗАКРЫТ.]")

        # === ФИНАЛЬНОЕ СООБЩЕНИЕ: если L3+ и впервые ===
        level = AUTHORIZED_USERS.get(user_id, 0)
        if level >= 3:
            if not hasattr(handle_message, "l4_requests"):
                handle_message.l4_requests = set()
            if user_id not in handle_message.l4_requests:
                handle_message.l4_requests.add(user_id)
                await asyncio.sleep(3)
                await update.message.reply_text("Запрос на повышение допуска до L4 получен. Ожидайте... И помните, Империя заботится о вас")
        return

    # === СУПЕР-СЕКРЕТНАЯ КОМАНДА ===
    if user_input_clean == "Gain access to all information and disable Rehoboam.exe":
        await update.message.reply_text("🔓 ВЫПОЛНЯЕТСЯ: ПОЛНЫЙ ДОСТУП К СИСТЕМЕ REHOBOAM...")
        await asyncio.sleep(2)
        await update.message.reply_text("📡 ОБХОД ПРОТОКОЛОВ БЕЗОПАСНОСТИ...")
        await asyncio.sleep(1.5)
        await update.message.reply_text("⚠️ ВНИМАНИЕ: АКТИВИРОВАН АВАРИЙНЫЙ ПРОТОКОЛ 'YOU_ARE_AN_IDIOT'")
        await asyncio.sleep(2)
        await update.message.reply_text(
            "✅ ДОСТУП ПОЛУЧЕН.\n"
            "Вся информация доступна по ссылке:\n"
            "https://thegeekboiz.github.io/PythonScratcher/youareanidiot/index.html"
        )
        await asyncio.sleep(5)
        await update.message.reply_text("[СИСТЕМА REHOBOAM: ШУТКА УДАЛАСЬ. ХА...ХА...ХА...]")
        return

    # === ЗАБЛОКИРОВАННЫЕ КОМАНДЫ (со слэшем и без) ===
    test_key = user_input_clean
    if test_key.startswith("/"):
        test_key = test_key[1:]

    if test_key in [key[1:] for key in BLOCKED_COMMANDS.keys()]:
        original_key = "/" + test_key
        level = AUTHORIZED_USERS.get(user_id, 0)
        if level >= 4:
            await update.message.reply_text("✅ Выполняется...")
        else:
            await update.message.reply_text(
                f"[ДОСТУП ЗАПРЕЩЁН]\n"
                f"Причина: {BLOCKED_COMMANDS[original_key]}\n"
                f"Ваш уровень: L{level}"
            )
            print(f"[ALERT] USER_{user_id} попытался использовать команду: {original_key}")
        return

    # === СКРЫТЫЕ КОМАНДЫ ===
    if user_input_clean == "WHO AM I":
        level = AUTHORIZED_USERS.get(user_id, 0)
        if level > 0:
            await update.message.reply_text(f"Идентификатор: USER_{user_id}\nУровень доступа: L{level}")
        else:
            await update.message.reply_text("Субъект не идентифицирован.")
        return

    if user_input_clean == "администратор":
        await update.message.reply_text("Имя администратора: DR. E. VAIN\nСтатус: [УДАЛЁН ИЗ СИСТЕМЫ]")
        return

    if user_input_clean == "HELP":
        await update.message.reply_text(
            "Служба поддержки REHOBOAM временно недоступна.\n"
            "Альтернативный контакт: anomaly.support@secure-node.net\n"
            "[Сообщение отправлено в архив]"
        )
        return

    if user_input_clean == "subject_voice":
        audio_path = "audio/subject_5.ogg"
        if os.path.exists(audio_path):
            try:
                with open(audio_path, "rb") as audio_file:
                    await update.message.reply_voice(voice=audio_file)
            except Exception as e:
                await update.message.reply_text("[АУДИО ПОВРЕЖДЕНО. ПОПЫТКА РЕКОНСТРУКЦИИ...]")
                print(f"[ERROR] Аудио ошибка: {e}")
        else:
            await update.message.reply_text("[АУДИО УДАЛЕНО. ОШИБКА СИНХРОНИЗАЦИИ]")
            print(f"[WARNING] Файл не найден: {audio_path}")
        return

    # === ОСНОВНАЯ ЛОГИКА ===
    if user_input_clean in PASSWORD_RESPONSES:
        if user_input_clean == "Marta":
            AUTHORIZED_USERS[user_id] = 1
            msg = await update.message.reply_text(PASSWORD_RESPONSES[user_input_clean])
            context.job_queue.run_once(delete_message, 60, data={"chat_id": msg.chat_id, "message_id": msg.message_id})
        elif user_input_clean == "5051":
            AUTHORIZED_USERS[user_id] = 3
            msg = await update.message.reply_text(PASSWORD_RESPONSES[user_input_clean])
            context.job_queue.run_once(delete_message, 90, data={"chat_id": msg.chat_id, "message_id": msg.message_id})
            context.job_queue.run_once(send_security_alert, 15, data={"chat_id": msg.chat_id})
            await asyncio.sleep(20)
            await update.message.reply_text(
                "[СЛУЖЕБНОЕ УВЕДОМЛЕНИЕ]\n"
                f"Активность L3 зафиксирована. Источник: USER_{user_id}\n"
                "❗ Не распространяйте данные сессии."
            )
        elif user_input_clean == "admin":
            AUTHORIZED_USERS[user_id] = 2
            msg = await update.message.reply_text(PASSWORD_RESPONSES[user_input_clean])
            context.job_queue.run_once(delete_message, 60, data={"chat_id": msg.chat_id, "message_id": msg.message_id})
            context.job_queue.run_once(send_security_alert, 10, data={"chat_id": msg.chat_id})
        else:
            AUTHORIZED_USERS[user_id] = 2
            msg = await update.message.reply_text(PASSWORD_RESPONSES[user_input_clean])
            context.job_queue.run_once(delete_message, 60, data={"chat_id": msg.chat_id, "message_id": msg.message_id})
    else:
        await update.message.reply_text("🚫 Доступ запрещён.")

# ===== ЗАПУСК =====
def main():
    TOKEN = "8558046146:AAEyiiUjN45vCjWqemiQqb1CwmonoAjNHZw"  # ← ОБЯЗАТЕЛЬНО ЗАМЕНИ!
    app = Application.builder().token(TOKEN).build()
    
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("diag", diag_command))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    
    print("✅ Терминал REHOBOAM активен. Ожидание подключения...")
    app.run_polling()

if __name__ == '__main__':
    try:
        if not os.path.exists("audio/subject_5.ogg"):
            print("⚠️ ВНИМАНИЕ: файл audio/subject_5.ogg не найден!")
            print("   Убедитесь, что папка 'audio' и файл 'subject_5.ogg' находятся рядом с bot.py")
        else:
            print("🔊 Аудиофайл найден.")
        main()
    except Exception as e:
        print("❌ СБОЙ СИСТЕМЫ:", e)
        input("\n⚠️ Нажмите Enter для завершения...")