import telebot
from telebot import types
import json
import os

# ================== НАСТРОЙКИ ==================
TOKEN = "8732524176:AAHoJIR3OxB-QPYJyD1Df2S6iIXrfb6eAA8"
OWNER_ID = 8054771641
GROUP_ID = -1003741372422
BANNED_FILE = "banned_users.json"
ADMINS_FILE = "admins.json"
# ===============================================

bot = telebot.TeleBot(TOKEN)

admins = {OWNER_ID: "#Зеттка"}
banned_users = set()
user_tickets = {}
topics_to_users = {}

# ================== РАБОТА С АДМИНАМИ ==================
def load_admins():
    global admins
    if os.path.exists(ADMINS_FILE):
        try:
            with open(ADMINS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                admins = {int(k): v for k, v in data.get("admins", {}).items()}
            print(f"✅ Загружено {len(admins)} администраторов")
        except Exception as e:
            print(f"⚠️ Ошибка загрузки админов: {e}")
            admins = {OWNER_ID: "#Зеттка"}
    else:
        admins = {OWNER_ID: "#Зеттка"}

    if OWNER_ID not in admins:
        admins[OWNER_ID] = "#Зеттка"
        save_admins()

def save_admins():
    try:
        with open(ADMINS_FILE, "w", encoding="utf-8") as f:
            json.dump({"admins": {str(k): v for k, v in admins.items()}},
                      f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"❌ Ошибка сохранения админов: {e}")

# ================== РАБОТА С БАНАМИ ==================
def load_banned_users():
    global banned_users
    if os.path.exists(BANNED_FILE):
        try:
            with open(BANNED_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                banned_users = set(data.get("banned", []))
            print(f"✅ Загружено {len(banned_users)} забаненных пользователей")
        except Exception as e:
            print(f"⚠️ Ошибка загрузки банов: {e}")
            banned_users = set()
    else:
        banned_users = set()

def save_banned_users():
    try:
        with open(BANNED_FILE, "w", encoding="utf-8") as f:
            json.dump({"banned": list(banned_users)}, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"❌ Ошибка сохранения банов: {e}")

def is_banned(user_id):
    return user_id in banned_users

# ================== ПОЛУЧЕНИЕ ИМЕНИ ПОЛЬЗОВАТЕЛЯ ==================
def get_user_name(user):
    if not user:
        return "Неизвестный пользователь"
    name = user.first_name or ""
    if user.last_name:
        name += f" {user.last_name}"
    return name.strip()

# ================== МЕНЮ ==================
def main_menu():
    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.add(
        types.InlineKeyboardButton("🗣 У меня проблемы в жизни", callback_data="menu_problem"),
        types.InlineKeyboardButton("🧠 Я хочу просто поговорить", callback_data="menu_talk")
    )
    markup.add(
        types.InlineKeyboardButton("💼 Сломался Бот", callback_data="menu_broken"),
        types.InlineKeyboardButton("⭐ Оставить отзыв", callback_data="menu_review")
    )
    # Кнопка реферальной системы удалена
    return markup

def get_admin_inline():
    markup = types.InlineKeyboardMarkup(row_width=1)
    for admin_id, tag in admins.items():
        markup.add(types.InlineKeyboardButton(text=tag, callback_data=f"select_admin_{admin_id}"))
    return markup

def conversation_menu():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=1)
    markup.add(
        types.KeyboardButton("❌ Закончить разговор"),
        types.KeyboardButton("♻️ Сменить администратора")
    )
    return markup

def remove_keyboard():
    return types.ReplyKeyboardRemove()

# ================== ЗАКРЫТИЕ ТИКЕТА ==================
def close_ticket(user_id):
    if user_id not in user_tickets:
        return
    thread_id = user_tickets[user_id]["thread_id"]
    try:
        bot.send_message(GROUP_ID, "❌ **Разговор завершён пользователем**", message_thread_id=thread_id)
        bot.close_forum_topic(GROUP_ID, thread_id)
    except Exception as e:
        print(f"[ERROR close_topic] {e}")
    topics_to_users.pop(thread_id, None)
    user_tickets.pop(user_id, None)

# ================== ОБРАБОТКА ГЛАВНОГО МЕНЮ ==================
@bot.callback_query_handler(func=lambda c: c.data and c.data.startswith("menu_"))
def handle_main_menu(call):
    if is_banned(call.from_user.id):
        bot.answer_callback_query(call.id, "🚫 Вы забанены")
        return
    bot.answer_callback_query(call.id)
    data = call.data

    if data in ["menu_problem", "menu_talk"]:
        bot.send_message(call.message.chat.id, "👥 Выберите администратора:", reply_markup=get_admin_inline())

    elif data == "menu_broken":
        bot.send_message(call.message.chat.id, "🙋 Обратитесь к разработчику: @Nuwte")
        bot.send_message(call.message.chat.id, "Выбери действие:", reply_markup=main_menu())

    elif data == "menu_review":
        markup = types.InlineKeyboardMarkup(row_width=1)
        markup.add(types.InlineKeyboardButton(text="👉 Перейти в канал и оставить отзыв", url="https://t.me/HikuaSupport"))
        bot.send_message(call.message.chat.id, "❤️ Большое спасибо, что пользуешься HikuaSupport!\n\nБудем очень рады твоему отзыву в нашем канале:", reply_markup=markup)
        bot.send_message(call.message.chat.id, "Возвращаемся в меню:", reply_markup=main_menu())

# ================== ВЫБОР АДМИНА ==================
@bot.callback_query_handler(func=lambda c: c.data.startswith("select_admin_"))
def select_admin(call):
    if is_banned(call.from_user.id):
        bot.answer_callback_query(call.id, "🚫 Вы забанены")
        return

    admin_id = int(call.data.split("_")[-1])
    tag = admins.get(admin_id, "Администратор")

    if call.from_user.id in user_tickets:
        close_ticket(call.from_user.id)

    topic = bot.create_forum_topic(GROUP_ID, name=f"💬 Тикет с {tag}")
    thread_id = topic.message_thread_id

    user_tickets[call.from_user.id] = {"thread_id": thread_id, "admin_tag": tag}
    topics_to_users[thread_id] = call.from_user.id

    bot.send_message(GROUP_ID, f"🆕 **Новый тикет**\nАдминистратор: {tag}", message_thread_id=thread_id)

    ban_markup = types.InlineKeyboardMarkup(row_width=1)
    ban_markup.add(types.InlineKeyboardButton(text="🚫 Забанить пользователя", callback_data=f"ban_{call.from_user.id}"))
    bot.send_message(GROUP_ID, "🔧 Управление тикетом (только для админов):", reply_markup=ban_markup, message_thread_id=thread_id)

    bot.send_message(
        call.message.chat.id,
        "💬 Теперь пиши сюда 👇\nЯ буду пересылать всё анонимно.",
        reply_markup=conversation_menu()
    )
    bot.answer_callback_query(call.id, "✅ Тикет создан!")

# ================== БАН ПОЛЬЗОВАТЕЛЯ ==================
@bot.callback_query_handler(func=lambda call: call.data.startswith("ban_"))
def ban_user(call):
    if call.from_user.id not in admins and call.from_user.id != OWNER_ID:
        bot.answer_callback_query(call.id, "❌ Только администраторы могут банить")
        return
    try:
        user_id = int(call.data.split("_")[1])
        banned_users.add(user_id)
        save_banned_users()
        bot.answer_callback_query(call.id, f"✅ Пользователь {user_id} забанен")
        bot.send_message(GROUP_ID, f"🚫 Пользователь {user_id} **заблокирован** в боте.", message_thread_id=call.message.message_thread_id)
        try:
            bot.send_message(user_id, "🚫 Вы были забанены в поддержке HikuaSupport.\n\nЕсли считаете, что это ошибка — напишите @Nuwte")
        except:
            pass
        if user_id in user_tickets:
            close_ticket(user_id)
    except Exception as e:
        print(f"[ERROR ban] {e}")

# ================== START ==================
@bot.message_handler(commands=['start'])
def start(message):
    if is_banned(message.from_user.id):
        bot.send_message(message.chat.id, "🚫 Вы забанены в поддержке HikuaSupport.")
        return

    # Реферальная часть полностью удалена

    bot.send_photo(
        message.chat.id,
        photo=open("menu.jpg", "rb"),
        caption="💋 Здравствуйте! Это HikuaSupport.\n\nКотик, выбери действие, и мы постараемся тебе помочь :3\n\nНаш тгк: https://t.me/HikuaSupport",
        reply_markup=main_menu()
    )

# ================== ОСТАЛЬНЫЕ ХЕНДЛЕРЫ ==================
@bot.message_handler(commands=['add_admin'])
def add_admin(message):
    if message.chat.id != OWNER_ID:
        return
    parts = message.text.split(maxsplit=2)
    if len(parts) < 3:
        bot.send_message(message.chat.id, "Формат: /add_admin id Тег")
        return
    try:
        admin_id = int(parts[1])
        tag = parts[2]
        admins[admin_id] = tag
        save_admins()
        bot.send_message(message.chat.id, f"✅ Добавлен админ: {tag} (сохранён)")
    except Exception as e:
        bot.send_message(message.chat.id, f"❌ Ошибка: {e}")

@bot.message_handler(commands=['unban'])
def unban_user(message):
    if message.chat.id != OWNER_ID and message.from_user.id not in admins:
        bot.send_message(message.chat.id, "❌ Только администраторы могут разбанивать пользователей.")
        return
    parts = message.text.split()
    if len(parts) < 2:
        bot.send_message(message.chat.id, "Формат команды:\n/unban <user_id>")
        return
    try:
        user_id = int(parts[1])
        if user_id in banned_users:
            banned_users.remove(user_id)
            save_banned_users()
            bot.send_message(message.chat.id, f"✅ Пользователь {user_id} успешно разбанен.")
            try:
                bot.send_message(user_id, "✅ Вы были разбанены в поддержке HikuaSupport.\nТеперь вы снова можете пользоваться ботом.")
            except:
                pass
        else:
            bot.send_message(message.chat.id, f"⚠️ Пользователь {user_id} не был в бане.")
    except Exception as e:
        bot.send_message(message.chat.id, f"❌ Ошибка: {e}")

@bot.message_handler(func=lambda m: m.text == "❌ Закончить разговор")
def end_conversation(message):
    if is_banned(message.from_user.id):
        bot.send_message(message.chat.id, "🚫 Вы забанены.")
        return
    user_id = message.from_user.id
    if user_id not in user_tickets:
        bot.send_message(user_id, "❌ У тебя нет активного разговора", reply_markup=main_menu())
        return
    close_ticket(user_id)
    bot.send_message(user_id, "✅ Разговор завершён", reply_markup=remove_keyboard())
    bot.send_message(user_id, "Выбери действие:", reply_markup=main_menu())

@bot.message_handler(func=lambda m: m.text == "♻️ Сменить администратора")
def change_admin(message):
    if is_banned(message.from_user.id):
        bot.send_message(message.chat.id, "🚫 Вы забанены.")
        return
    user_id = message.from_user.id
    if user_id not in user_tickets:
        bot.send_message(user_id, "⚠️ Сначала начни разговор", reply_markup=main_menu())
        return
    close_ticket(user_id)
    bot.send_message(user_id, "👥 Выбери нового администратора:", reply_markup=get_admin_inline())

@bot.message_handler(content_types=['text', 'photo', 'video', 'document', 'voice', 'sticker'], chat_types=['private'])
def user_to_group(message):
    if is_banned(message.from_user.id):
        bot.send_message(message.chat.id, "🚫 Вы забанены в поддержке.")
        return
    if message.text in ["❌ Закончить разговор", "♻️ Сменить администратора", "⭐ Оставить отзыв"]:
        return
    user_id = message.from_user.id
    if user_id not in user_tickets:
        bot.send_message(user_id, "⚠️ Сначала выбери администратора", reply_markup=main_menu())
        return
    thread_id = user_tickets[user_id]["thread_id"]
    user_name = get_user_name(message.from_user)
    prefix = "✨ Сообщение от пользователя:\n\n"
    suffix = f"\n\n👤 От: {user_name} (ID: {user_id})"
    try:
        if message.content_type == 'text':
            bot.send_message(GROUP_ID, prefix + message.text + suffix, message_thread_id=thread_id)
        elif message.content_type == 'photo':
            bot.send_photo(GROUP_ID, message.photo[-1].file_id, caption=prefix + (message.caption or "") + suffix, message_thread_id=thread_id)
        elif message.content_type == 'video':
            bot.send_video(GROUP_ID, message.video.file_id, caption=prefix + (message.caption or "") + suffix, message_thread_id=thread_id)
        elif message.content_type == 'document':
            bot.send_document(GROUP_ID, message.document.file_id, caption=prefix + (message.caption or "") + suffix, message_thread_id=thread_id)
        elif message.content_type == 'voice':
            bot.send_voice(GROUP_ID, message.voice.file_id, message_thread_id=thread_id)
            bot.send_message(GROUP_ID, f"🎤 Голосовое сообщение\n\n👤 От: {user_name} (ID: {user_id})", message_thread_id=thread_id)
        elif message.content_type == 'sticker':
            bot.send_sticker(GROUP_ID, message.sticker.file_id, message_thread_id=thread_id)
            bot.send_message(GROUP_ID, f"Стикер\n\n👤 От: {user_name} (ID: {user_id})", message_thread_id=thread_id)
        bot.send_message(user_id, "✅ Отправлено", reply_markup=conversation_menu())
    except Exception as e:
        bot.send_message(user_id, f"❌ Ошибка отправки: {e}", reply_markup=conversation_menu())

@bot.message_handler(content_types=['text', 'photo', 'video', 'document', 'voice', 'sticker'], chat_types=['group', 'supergroup'])
def group_to_user(message):
    if message.message_thread_id not in topics_to_users:
        return
    user_id = topics_to_users[message.message_thread_id]
    admin_id = message.from_user.id
    if admin_id not in admins and admin_id != OWNER_ID:
        return
    admin_tag = admins.get(admin_id, "#Зеттка")
    prefix = f"📨 Ответ от {admin_tag}:\n\n"
    try:
        if message.content_type == 'text':
            bot.send_message(user_id, prefix + message.text, reply_markup=conversation_menu())
        elif message.content_type == 'photo':
            bot.send_photo(user_id, message.photo[-1].file_id, caption=prefix + (message.caption or ""), reply_markup=conversation_menu())
        elif message.content_type == 'video':
            bot.send_video(user_id, message.video.file_id, caption=prefix + (message.caption or ""), reply_markup=conversation_menu())
        elif message.content_type == 'document':
            bot.send_document(user_id, message.document.file_id, caption=prefix + (message.caption or ""), reply_markup=conversation_menu())
        elif message.content_type == 'voice':
            bot.send_voice(user_id, message.voice.file_id, reply_markup=conversation_menu())
        elif message.content_type == 'sticker':
            bot.send_sticker(user_id, message.sticker.file_id, reply_markup=conversation_menu())

        bot.send_message(GROUP_ID, "✅ Отправлено пользователю", message_thread_id=message.message_thread_id)
    except Exception as e:
        print(f"[ERROR group_to_user] {e}")
        bot.send_message(GROUP_ID, "❌ Не удалось отправить пользователю", message_thread_id=message.message_thread_id)

# ================== ЗАПУСК ==================
if __name__ == "__main__":
    load_banned_users()
    load_admins()
    # load_referrals() — удалено

    try:
        me = bot.get_me()
        print(f"✅ Бот запущен как @{me.username}")
    except Exception as e:
        print(f"⚠️ Не удалось получить username бота: {e}")

    print("🚀 HikuaSupport бот запущен! (Владелец: @Nuwte)")
    bot.infinity_polling()