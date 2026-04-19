import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardMarkup, KeyboardButton
import json
import random
import time
import sqlite3
from datetime import datetime, timedelta
import threading
import os

# ==================== CONFIGURATION ====================

BOT_TOKEN = "8450924080:AAEL3PeVcVcdK4LxcfLkDvdgwRqP48QtZMY"
ADMIN_IDS = [8478266638]

# ==================== LOAD COUNTRIES FROM JSON FILE ====================

def load_countries_db():
    try:
        with open('countries.json', 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        print("⚠️ countries.json not found! Creating default...")
        default = {
            "Pakistan": {"code": "+92", "iso": "PK", "flag": "🇵🇰"},
            "India": {"code": "+91", "iso": "IN", "flag": "🇮🇳"},
            "Venezuela": {"code": "+58", "iso": "VE", "flag": "🇻🇪"},
            "Nigeria": {"code": "+234", "iso": "NG", "flag": "🇳🇬"}
        }
        save_countries_db(default)
        return default

def save_countries_db(data):
    with open('countries.json', 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

COUNTRIES_DATA = load_countries_db()

def get_country_info(country_name):
    return COUNTRIES_DATA.get(country_name, {"flag": "🏁", "code": ""})

# ==================== JOIN CHECK CONFIGURATION ====================

REQUIRED_CHANNELS = ["@RgxNumberChanel", "@RgxOtp"]

GROUP_LINKS = {
    "number_channel": "https://t.me/RgxNumberChanel",
    "otp_group": "https://t.me/RgxOtp",
    "tech_channel": "https://t.me/+T7gjlfiPeKdmNzY9"
}

REFERRAL_POINTS_NEEDED = 50

# ==================== BOT INITIALIZATION ====================

bot = telebot.TeleBot(BOT_TOKEN)

try:
    bot.remove_webhook()
    time.sleep(1)
    print("✅ Webhook removed successfully")
except Exception as e:
    print(f"⚠️ Webhook removal error: {e}")

# ==================== DATABASE SETUP ====================

conn = sqlite3.connect('mrisbrand_master.db', check_same_thread=False)
c = conn.cursor()

c.execute('''CREATE TABLE IF NOT EXISTS users
             (user_id INTEGER PRIMARY KEY, username TEXT, first_name TEXT, 
              joined_date TEXT, invites INTEGER DEFAULT 0, free_accounts INTEGER DEFAULT 0,
              last_active TEXT, current_number TEXT, current_country TEXT,
              current_service TEXT, number_expiry TEXT, referred_by INTEGER,
              joined_check INTEGER DEFAULT 0)''')

c.execute('''CREATE TABLE IF NOT EXISTS numbers
             (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, number TEXT, 
              country TEXT, service TEXT, assigned_date TEXT, status TEXT DEFAULT 'active',
              expiry_time TEXT)''')

c.execute('''CREATE TABLE IF NOT EXISTS countries
             (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, service TEXT, 
              flag TEXT, active INTEGER DEFAULT 1, stock INTEGER DEFAULT 0)''')

c.execute('''CREATE TABLE IF NOT EXISTS available_numbers
             (id INTEGER PRIMARY KEY AUTOINCREMENT, country TEXT, service TEXT,
              number TEXT, used INTEGER DEFAULT 0)''')

c.execute('''CREATE TABLE IF NOT EXISTS referral_settings
             (id INTEGER PRIMARY KEY AUTOINCREMENT, points_needed INTEGER DEFAULT 50)''')

c.execute('''CREATE TABLE IF NOT EXISTS services
             (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT UNIQUE, 
              display_name TEXT, active INTEGER DEFAULT 1)''')

c.execute('''CREATE TABLE IF NOT EXISTS completed_referrals
             (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER,
              completed_date TEXT, reward_given INTEGER DEFAULT 0)''')

c.execute("INSERT OR IGNORE INTO referral_settings (id, points_needed) VALUES (1, 50)")

default_services = ["WhatsApp", "Telegram", "Facebook", "IMO", "Google", "Tinder", "Uber", "Instagram", "Twitter", "Snapchat"]
for service in default_services:
    c.execute("INSERT OR IGNORE INTO services (name, display_name, active) VALUES (?, ?, 1)", (service, service))

conn.commit()
print("✅ Database setup completed")

# ==================== ADMIN MODE TRACKING ====================

admin_mode = {}
admin_panel_state = {}
admin_temp_data = {}

# ==================== JOIN CHECK FUNCTIONS ====================

def check_joined_channels(user_id):
    """Returns (is_joined, failed_channel) tuple."""
    for channel in REQUIRED_CHANNELS:
        try:
            status = bot.get_chat_member(channel, user_id)
            if status.status not in ['member', 'administrator', 'creator']:
                return False, channel
        except Exception as e:
            print(f"Join check error for user {user_id} in {channel}: {e}")
            return False, channel
    return True, None

def verify_user_access(user_id):
    if user_id in ADMIN_IDS:
        return True
    is_joined, failed_channel = check_joined_channels(user_id)
    if is_joined:
        c.execute("UPDATE users SET joined_check = 1 WHERE user_id = ?", (user_id,))
        conn.commit()
        return True
    else:
        c.execute("UPDATE users SET joined_check = 0 WHERE user_id = ?", (user_id,))
        conn.commit()
        return False

def send_join_required(user_id, failed_channel=None):
    markup = InlineKeyboardMarkup(row_width=1)
    markup.add(
        InlineKeyboardButton("📢 Number Channel", url=GROUP_LINKS["number_channel"]),
        InlineKeyboardButton("👥 OTP Group", url=GROUP_LINKS["otp_group"]),
        InlineKeyboardButton("💻 Tech Channel (Optional)", url=GROUP_LINKS["tech_channel"]),
        InlineKeyboardButton("✅ I've Joined Required Channels", callback_data="check_joined")
    )
    msg = "**⚠️ Access Required**\n\nPlease join the following channels to use this bot:\n1️⃣ Number Channel\n2️⃣ OTP Group"
    if failed_channel:
        msg += f"\n\n❌ You haven't joined: {failed_channel}"
    msg += "\n\n✅ Click the button below after joining."
    bot.send_message(user_id, msg, reply_markup=markup, parse_mode='Markdown')

@bot.callback_query_handler(func=lambda call: call.data == "check_joined")
def verify_joined(call):
    user_id = call.from_user.id
    if verify_user_access(user_id):
        bot.answer_callback_query(call.id, "✅ Verified! You can now use the bot.")
        bot.delete_message(user_id, call.message.message_id)
        markup = ReplyKeyboardMarkup(resize_keyboard=True)
        markup.add("📱 Get Number", "📊 Live Stock")
        markup.add("👥 Invite & Earn", "🎧 Support")
        if user_id in ADMIN_IDS:
            markup.add("👑 Admin Panel")
        bot.send_message(user_id,
            f"✨ **Welcome to TEAM RGX-NUM-BOT!** ✨\n\n✅ You've successfully joined!\n🆔 Your ID: `{user_id}`",
            reply_markup=markup, parse_mode='Markdown')
    else:
        bot.answer_callback_query(call.id, "❌ You haven't joined the required channels yet!", show_alert=True)

# ==================== HELPER FUNCTIONS ====================

def get_referral_points_needed():
    c.execute("SELECT points_needed FROM referral_settings WHERE id = 1")
    return c.fetchone()[0]

def update_referral_points(points):
    c.execute("UPDATE referral_settings SET points_needed = ? WHERE id = 1", (points,))
    conn.commit()

def extract_country_from_filename(filename):
    name = filename.replace('.txt', '')
    for country_name in COUNTRIES_DATA.keys():
        if country_name.lower() in name.lower():
            return country_name
    return None

def extract_service_from_filename(filename):
    name = filename.replace('.txt', '')
    c.execute("SELECT name FROM services WHERE active = 1")
    services = [s[0] for s in c.fetchall()]
    for service in services:
        if service.lower() in name.lower():
            return service
    return "Unknown"

def load_numbers_from_file(file_path, filename):
    try:
        country = extract_country_from_filename(filename)
        service = extract_service_from_filename(filename)
        if not country:
            return 0, "❌ Country not found! Please add it via Country Manager first."
        country_info = get_country_info(country)
        flag = country_info["flag"]
        with open(file_path, 'r') as file:
            numbers = file.read().strip().split('\n')
        valid_numbers = []
        for num in numbers:
            num = num.strip()
            if num:
                if not num.startswith('+'):
                    num = '+' + num
                valid_numbers.append(num)
        if not valid_numbers:
            return 0, "❌ No valid numbers found in file!"
        for number in valid_numbers:
            c.execute('''INSERT INTO available_numbers (country, service, number)
                         VALUES (?, ?, ?)''', (country, service, number))
        c.execute('''INSERT OR IGNORE INTO countries (name, service, flag, stock)
                     VALUES (?, ?, ?, 0)''', (country, service, flag))
        c.execute("SELECT stock FROM countries WHERE name = ? AND service = ?", (country, service))
        current = c.fetchone()
        current_stock = current[0] if current else 0
        c.execute('''UPDATE countries SET stock = ?, active = 1
                     WHERE name = ? AND service = ?''', 
                  (current_stock + len(valid_numbers), country, service))
        conn.commit()
        return len(valid_numbers), f"✅ Added {len(valid_numbers)} {flag} {country} {service} numbers!"
    except Exception as e:
        print(f"Error loading file: {e}")
        return 0, f"❌ Error: {str(e)}"

def delete_country_stock(country, service):
    try:
        c.execute("DELETE FROM available_numbers WHERE country = ? AND service = ?", (country, service))
        c.execute("DELETE FROM countries WHERE name = ? AND service = ?", (country, service))
        conn.commit()
        return True
    except Exception as e:
        print(f"Error deleting stock: {e}")
        return False

def get_random_number_from_stock(country, service):
    try:
        c.execute('''SELECT COUNT(*) FROM available_numbers 
                     WHERE country = ? AND service = ? AND used = 0''', (country, service))
        if c.fetchone()[0] == 0:
            return None, None
        c.execute('''SELECT id, number FROM available_numbers 
                     WHERE country = ? AND service = ? AND used = 0 
                     ORDER BY RANDOM() LIMIT 1''', (country, service))
        result = c.fetchone()
        if result:
            number_id, number = result
            c.execute("UPDATE available_numbers SET used = 1 WHERE id = ?", (number_id,))
            c.execute("UPDATE countries SET stock = stock - 1 WHERE name = ? AND service = ?", (country, service))
            conn.commit()
            return number_id, number
        return None, None
    except Exception as e:
        print(f"Error getting number: {e}")
        return None, None

def get_user_current_number(user_id):
    c.execute('''SELECT current_number, current_country, current_service, number_expiry 
                 FROM users WHERE user_id = ?''', (user_id,))
    result = c.fetchone()
    if result and result[0]:
        number, country, service, expiry = result
        if expiry and datetime.now() < datetime.strptime(expiry, "%Y-%m-%d %H:%M:%S"):
            return number, country, service, expiry
    return None, None, None, None

# ==================== FORMAT NUMBER MESSAGE (WITH QUOTE STYLE) ====================

def format_number_message(user_id, country, service, number):
    c.execute("SELECT first_name FROM users WHERE user_id = ?", (user_id,))
    result = c.fetchone()
    first_name = result[0] if result else "User"
    country_info = get_country_info(country)
    flag = country_info["flag"]
    current_time = datetime.now().strftime('%I:%M %p')
    number = number if number.startswith('+') else '+' + number
    message = f"""
✨ **Hello, {first_name}!** ✨

🎯 *You have been assigned a unique number.*

━━━━━━━━━━━━━━━━━━━━

 ☎️ **Number:** `{number}`
 
 💡 **App:** `{service}`
 
 🌍 **Country:** `{flag} {country}`

━━━━━━━━━━━━━━━━━━━━
🕐 *{current_time}*
"""
    keyboard = InlineKeyboardMarkup(row_width=1)
    keyboard.add(
        InlineKeyboardButton("🔄 New Number", callback_data="next_number"),
        InlineKeyboardButton("🌍 Change Country", callback_data="back_to_countries"),
        InlineKeyboardButton("👥 Join OTP Group", url=GROUP_LINKS["otp_group"])
    )
    return message, keyboard

# ==================== USER SECTION ====================

@bot.message_handler(commands=['start'])
def start(message):
    user_id = message.from_user.id
    username = message.from_user.username
    first_name = message.from_user.first_name or "User"
    print(f"📩 /start from {user_id}")
    ref_id = None
    args = message.text.split()
    if len(args) > 1:
        try:
            ref_id = int(args[1])
        except:
            pass
    c.execute('''INSERT OR IGNORE INTO users 
                 (user_id, username, first_name, joined_date, last_active, referred_by) 
                 VALUES (?, ?, ?, ?, ?, ?)''',
              (user_id, username, first_name, 
               datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
               datetime.now().strftime("%Y-%m-%d %H:%M:%S"), ref_id))
    c.execute("UPDATE users SET last_active = ? WHERE user_id = ?",
              (datetime.now().strftime("%Y-%m-%d %H:%M:%S"), user_id))
    conn.commit()
    if ref_id and ref_id != user_id:
        c.execute("UPDATE users SET invites = invites + 1 WHERE user_id = ?", (ref_id,))
        c.execute("SELECT invites FROM users WHERE user_id = ?", (ref_id,))
        result = c.fetchone()
        if result:
            invites = result[0]
            points_needed = get_referral_points_needed()
            if invites % points_needed == 0:
                c.execute("UPDATE users SET free_accounts = free_accounts + 1 WHERE user_id = ?", (ref_id,))
                c.execute('''INSERT INTO completed_referrals (user_id, completed_date, reward_given)
                             VALUES (?, ?, ?)''',
                          (ref_id, datetime.now().strftime("%Y-%m-%d %H:%M:%S"), 1))
                try:
                    bot.send_message(ref_id, f"🎉 **Congratulations!**\n\nYou've completed {invites} invites and earned 1 free account!")
                except:
                    pass
        conn.commit()
    
    is_joined, failed_channel = check_joined_channels(user_id)
    if not is_joined and user_id not in ADMIN_IDS:
        send_join_required(user_id, failed_channel)
        return
    
    markup = ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    markup.add(KeyboardButton("📱 Get Number"), KeyboardButton("📊 Live Stock"))
    markup.add(KeyboardButton("👥 Invite & Earn"), KeyboardButton("🎧 Support"))
    if user_id in ADMIN_IDS:
        markup.add(KeyboardButton("👑 Admin Panel"))
    welcome_text = f"""
✨ **Welcome to `RGX ✆ NUMBER BOT` OFFICIAL, {first_name}!** ✨

🚀 *Your Premium Platform for Virtual Numbers.*

🆔 **Your ID:** `{user_id}`
✅ **You are a Verified Member!**

🎮 *Use the menu below to navigate.*
"""
    bot.send_message(user_id, welcome_text, reply_markup=markup, parse_mode='Markdown')

@bot.message_handler(func=lambda m: m.text == "📱 Get Number")
def get_number_menu(message):
    user_id = message.from_user.id
    if not verify_user_access(user_id):
        _, failed = check_joined_channels(user_id)
        send_join_required(user_id, failed)
        return
    c.execute("UPDATE users SET last_active = ? WHERE user_id = ?",
              (datetime.now().strftime("%Y-%m-%d %H:%M:%S"), user_id))
    conn.commit()
    # ALWAYS show country selection
    show_country_selection(user_id, message.chat.id)

def show_country_selection(user_id, chat_id, message_id=None):
    c.execute("SELECT COUNT(*) FROM countries WHERE active = 1 AND stock > 0")
    if c.fetchone()[0] == 0:
        bot.send_message(chat_id, "❌ **No numbers available at the moment.**\n\nPlease check back later or contact admin.", parse_mode='Markdown')
        return
    c.execute("SELECT name, service, stock FROM countries WHERE active = 1 AND stock > 0 ORDER BY name")
    countries = c.fetchall()
    markup = InlineKeyboardMarkup(row_width=1)
    for country in countries:
        country_info = get_country_info(country[0])
        flag = country_info["flag"]
        btn_text = f"{flag} {country[0]} {country[1]} ({country[2]})"
        markup.add(InlineKeyboardButton(btn_text, callback_data=f"sel_{country[0]}_{country[1]}"))
    markup.add(InlineKeyboardButton("🔙 Back to Main Menu", callback_data="back_to_main"))
    if message_id:
        bot.edit_message_text("📲 **Select a Country & Service:**", chat_id, message_id,
                             reply_markup=markup, parse_mode='Markdown')
    else:
        bot.send_message(chat_id, "📲 **Select a Country & Service:**", reply_markup=markup, parse_mode='Markdown')

@bot.callback_query_handler(func=lambda call: call.data == "back_to_main")
def back_to_main_menu(call):
    user_id = call.from_user.id
    bot.delete_message(user_id, call.message.message_id)
    bot.send_message(user_id, "Returned to main menu. Use the buttons below.", 
                     reply_markup=ReplyKeyboardMarkup(resize_keyboard=True).add("📱 Get Number", "📊 Live Stock").add("👥 Invite & Earn", "🎧 Support"))

@bot.callback_query_handler(func=lambda call: call.data.startswith('sel_'))
def select_country_service(call):
    user_id = call.from_user.id
    if not verify_user_access(user_id):
        bot.answer_callback_query(call.id, "❌ Access denied! Please join the required channels.", show_alert=True)
        return
    _, country, service = call.data.split('_', 2)
    c.execute("SELECT stock FROM countries WHERE name = ? AND service = ? AND active = 1", (country, service))
    stock_result = c.fetchone()
    if not stock_result or stock_result[0] <= 0:
        bot.answer_callback_query(call.id, "❌ No numbers left!", show_alert=True)
        show_country_selection(user_id, call.message.chat.id, call.message.message_id)
        return
    num_id, number = get_random_number_from_stock(country, service)
    if not number:
        bot.answer_callback_query(call.id, "❌ Failed to get number!", show_alert=True)
        return
    expiry = (datetime.now() + timedelta(hours=1)).strftime("%Y-%m-%d %H:%M:%S")
    c.execute('''INSERT INTO numbers (user_id, number, country, service, assigned_date, expiry_time)
                 VALUES (?, ?, ?, ?, ?, ?)''',
              (user_id, number, country, service, datetime.now().strftime("%Y-%m-%d %H:%M:%S"), expiry))
    c.execute('''UPDATE users SET current_number = ?, current_country = ?, current_service = ?, number_expiry = ?
                 WHERE user_id = ?''', (number, country, service, expiry, user_id))
    conn.commit()
    msg, kb = format_number_message(user_id, country, service, number)
    bot.edit_message_text(msg, user_id, call.message.message_id, reply_markup=kb, parse_mode='Markdown')

@bot.callback_query_handler(func=lambda call: call.data == "next_number")
def next_number(call):
    user_id = call.from_user.id
    if not verify_user_access(user_id):
        bot.answer_callback_query(call.id, "❌ Access denied! Please join the required channels.", show_alert=True)
        return
    c.execute("SELECT current_country, current_service FROM users WHERE user_id = ?", (user_id,))
    result = c.fetchone()
    if not result or not result[0]:
        bot.answer_callback_query(call.id, "❌ No active number. Please select a service.", show_alert=True)
        return
    country, service = result
    c.execute("SELECT stock FROM countries WHERE name = ? AND service = ? AND active = 1", (country, service))
    stock_result = c.fetchone()
    if not stock_result or stock_result[0] <= 0:
        bot.answer_callback_query(call.id, f"❌ No more {country} {service} numbers!", show_alert=True)
        show_country_selection(user_id, call.message.chat.id, call.message.message_id)
        return
    num_id, number = get_random_number_from_stock(country, service)
    if not number:
        bot.answer_callback_query(call.id, "❌ Failed to get number!", show_alert=True)
        return
    expiry = (datetime.now() + timedelta(hours=1)).strftime("%Y-%m-%d %H:%M:%S")
    c.execute('''INSERT INTO numbers (user_id, number, country, service, assigned_date, expiry_time)
                 VALUES (?, ?, ?, ?, ?, ?)''',
              (user_id, number, country, service, datetime.now().strftime("%Y-%m-%d %H:%M:%S"), expiry))
    c.execute('''UPDATE users SET current_number = ?, number_expiry = ? WHERE user_id = ?''',
              (number, expiry, user_id))
    conn.commit()
    msg, kb = format_number_message(user_id, country, service, number)
    bot.edit_message_text(msg, user_id, call.message.message_id, reply_markup=kb, parse_mode='Markdown')

@bot.callback_query_handler(func=lambda call: call.data == "back_to_countries")
def back_to_countries(call):
    user_id = call.from_user.id
    if not verify_user_access(user_id):
        bot.answer_callback_query(call.id, "❌ Access denied!", show_alert=True)
        return
    show_country_selection(user_id, call.message.chat.id, call.message.message_id)

@bot.message_handler(func=lambda m: m.text == "📊 Live Stock")
def live_stock(message):
    user_id = message.from_user.id
    if not verify_user_access(user_id):
        _, failed = check_joined_channels(user_id)
        send_join_required(user_id, failed)
        return
    c.execute("SELECT name, service, stock FROM countries WHERE active = 1 ORDER BY name")
    data = c.fetchall()
    if not data:
        bot.send_message(user_id, "📊 **CURRENT LIVE STOCK**\n━━━━━━━━━━━━━━━━━━━━\n\n❌ No stock available.", parse_mode='Markdown')
        return
    text = "📊 **CURRENT LIVE STOCK**\n━━━━━━━━━━━━━━━━━━━━\n"
    for item in data:
        country_info = get_country_info(item[0])
        flag = country_info["flag"]
        text += f"📦 {flag} {item[0]} {item[1]}: `{item[2]}`\n"
    text += f"\n🕒 **Updated:** `{datetime.now().strftime('%H:%M:%S | %d %B %Y')}`"
    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton("🔄 Refresh", callback_data="refresh_stock"))
    bot.send_message(user_id, text, reply_markup=markup, parse_mode='Markdown')

@bot.callback_query_handler(func=lambda call: call.data == "refresh_stock")
def refresh_stock(call):
    user_id = call.from_user.id
    c.execute("SELECT name, service, stock FROM countries WHERE active = 1 ORDER BY name")
    data = c.fetchall()
    text = "📊 **CURRENT LIVE STOCK**\n━━━━━━━━━━━━━━━━━━━━\n"
    for item in data:
        country_info = get_country_info(item[0])
        flag = country_info["flag"]
        text += f"📦 {flag} {item[0]} {item[1]}: `{item[2]}`\n"
    text += f"\n🕒 **Updated:** `{datetime.now().strftime('%H:%M:%S | %d %B %Y')}`"
    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton("🔄 Refresh", callback_data="refresh_stock"))
    bot.edit_message_text(text, user_id, call.message.message_id, reply_markup=markup, parse_mode='Markdown')

@bot.message_handler(func=lambda m: m.text == "👥 Invite & Earn")
def invite_earn(message):
    user_id = message.from_user.id
    if not verify_user_access(user_id):
        _, failed = check_joined_channels(user_id)
        send_join_required(user_id, failed)
        return
    c.execute("SELECT invites, free_accounts FROM users WHERE user_id = ?", (user_id,))
    result = c.fetchone()
    invites = result[0] if result else 0
    free_accounts = result[1] if result else 0
    points_needed = get_referral_points_needed()
    invite_link = f"https://t.me/{bot.get_me().username}?start={user_id}"
    text = f"""
👥 **INVITE & EARN SYSTEM**
━━━━━━━━━━━━━━━━━━━━

📊 **Your Invites:** `{invites}`
🎁 **Free Accounts:** `{free_accounts}`
🔗 **Your Link:** `{invite_link}`

🎯 **{points_needed} Invites = 1 Free Account!**

Share your link and earn!
"""
    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton("📤 Share Link", switch_inline_query=f"Join TEAM MRISBRAND for free virtual numbers! {invite_link}"))
    markup.add(InlineKeyboardButton("👤 Admin Support", url="t.me/BloodyV0id"))
    bot.send_message(user_id, text, reply_markup=markup, parse_mode='Markdown', disable_web_page_preview=True)

@bot.message_handler(func=lambda m: m.text == "🎧 Support")
def support(message):
    user_id = message.from_user.id
    if not verify_user_access(user_id):
        _, failed = check_joined_channels(user_id)
        send_join_required(user_id, failed)
        return
    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton("👤 Admin Support", url="t.me/BloodyV0id"))
    bot.send_message(user_id, "🎧 **Contact Admin for Support:**", reply_markup=markup, parse_mode='Markdown')

# ==================== ADMIN SECTION ====================

@bot.message_handler(func=lambda m: m.text == "👑 Admin Panel")
def admin_panel_button(message):
    user_id = message.from_user.id
    if user_id in ADMIN_IDS:
        admin_mode[user_id] = True
        admin_panel_state[user_id] = "main"
        show_admin_panel(user_id)
    else:
        bot.reply_to(message, "❌ Unauthorized access!")

@bot.message_handler(commands=['enteradmin'])
def enter_admin(message):
    user_id = message.from_user.id
    if user_id in ADMIN_IDS:
        admin_mode[user_id] = True
        admin_panel_state[user_id] = "main"
        show_admin_panel(user_id)
    else:
        bot.reply_to(message, "❌ Unauthorized access!")

@bot.message_handler(commands=['exitadmin'])
def exit_admin(message):
    user_id = message.from_user.id
    if user_id in admin_mode:
        admin_mode.pop(user_id, None)
        admin_panel_state.pop(user_id, None)
        markup = ReplyKeyboardMarkup(resize_keyboard=True)
        markup.add("📱 Get Number", "📊 Live Stock")
        markup.add("👥 Invite & Earn", "🎧 Support")
        if user_id in ADMIN_IDS:
            markup.add("👑 Admin Panel")
        bot.send_message(user_id, "✅ Admin mode deactivated!", reply_markup=markup)
    else:
        bot.reply_to(message, "❌ You're not in admin mode!")

def show_admin_panel(user_id):
    markup = InlineKeyboardMarkup(row_width=1)
    markup.add(
        InlineKeyboardButton("📊 Statistics", callback_data="admin_stats"),
        InlineKeyboardButton("📤 Upload Stock", callback_data="admin_upload"),
        InlineKeyboardButton("🗑 Delete Stock", callback_data="admin_delete"),
        InlineKeyboardButton("🎁 Referrals", callback_data="admin_referrals"),
        InlineKeyboardButton("📢 Broadcast", callback_data="admin_broadcast"),
        InlineKeyboardButton("👥 Give Account", callback_data="admin_giveaway"),
        InlineKeyboardButton("🌍 Country Manager", callback_data="admin_country_manager"),
        InlineKeyboardButton("🔧 Service Manager", callback_data="admin_service_manager"),
        InlineKeyboardButton("⚙️ Settings", callback_data="admin_settings"),
        InlineKeyboardButton("❌ Exit", callback_data="admin_exit")
    )
    bot.send_message(user_id, "🛡 **ADMIN PANEL**", reply_markup=markup, parse_mode='Markdown')

# ==================== COUNTRY MANAGER ====================

@bot.callback_query_handler(func=lambda call: call.data == "admin_country_manager")
def country_manager(call):
    user_id = call.from_user.id
    if user_id not in admin_mode:
        bot.answer_callback_query(call.id, "❌ Admin mode required!")
        return
    admin_panel_state[user_id] = "country_manager"
    text = "🌍 **COUNTRY MANAGER**\n\nSelect an option:"
    markup = InlineKeyboardMarkup(row_width=1)
    markup.add(
        InlineKeyboardButton("➕ Add New Country", callback_data="country_add"),
        InlineKeyboardButton("📋 List All Countries", callback_data="country_list"),
        InlineKeyboardButton("✏️ Edit Country", callback_data="country_edit_select"),
        InlineKeyboardButton("🗑 Delete Country", callback_data="country_delete_select"),
        InlineKeyboardButton("🔙 Back to Admin Panel", callback_data="admin_back")
    )
    bot.edit_message_text(text, user_id, call.message.message_id, reply_markup=markup, parse_mode='Markdown')

@bot.callback_query_handler(func=lambda call: call.data == "country_add")
def country_add_start(call):
    user_id = call.from_user.id
    admin_panel_state[user_id] = "waiting_country_name"
    admin_temp_data[user_id] = {}
    text = """
🌍 **ADD NEW COUNTRY**

Please enter the country details in this format:

`CountryName | Code | ISO | Flag`

**Example:**
`USA | +1 | US | 🇺🇸`

Or send just the country name for auto-detection.
"""
    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton("🔙 Cancel", callback_data="admin_country_manager"))
    bot.edit_message_text(text, user_id, call.message.message_id, reply_markup=markup, parse_mode='Markdown')

@bot.callback_query_handler(func=lambda call: call.data == "country_list")
def country_list(call):
    user_id = call.from_user.id
    text = "🌍 **ALL COUNTRIES**\n\n"
    for name, info in COUNTRIES_DATA.items():
        text += f"• {info['flag']} **{name}**\n  Code: {info['code']} | ISO: {info['iso']}\n\n"
    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton("🔙 Back", callback_data="admin_country_manager"))
    bot.edit_message_text(text, user_id, call.message.message_id, reply_markup=markup, parse_mode='Markdown')

@bot.callback_query_handler(func=lambda call: call.data == "country_edit_select")
def country_edit_select(call):
    user_id = call.from_user.id
    markup = InlineKeyboardMarkup(row_width=1)
    for name in COUNTRIES_DATA.keys():
        info = COUNTRIES_DATA[name]
        markup.add(InlineKeyboardButton(f"{info['flag']} {name}", callback_data=f"country_edit_{name}"))
    markup.add(InlineKeyboardButton("🔙 Back", callback_data="admin_country_manager"))
    bot.edit_message_text("✏️ **Select country to edit:**", user_id, call.message.message_id, reply_markup=markup, parse_mode='Markdown')

@bot.callback_query_handler(func=lambda call: call.data.startswith('country_edit_'))
def country_edit(call):
    user_id = call.from_user.id
    country_name = call.data.replace('country_edit_', '')
    admin_temp_data[user_id] = {"edit_country": country_name}
    admin_panel_state[user_id] = "waiting_country_edit"
    info = COUNTRIES_DATA[country_name]
    text = f"""
✏️ **EDIT COUNTRY: {info['flag']} {country_name}**

Current details:
• Code: {info['code']}
• ISO: {info['iso']}
• Flag: {info['flag']}

Send new details in format:
`Code | ISO | Flag`

**Example:**
`+1 | US | 🇺🇸`

Or send `/skip` to keep current values.
"""
    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton("🔙 Cancel", callback_data="admin_country_manager"))
    bot.edit_message_text(text, user_id, call.message.message_id, reply_markup=markup, parse_mode='Markdown')

@bot.callback_query_handler(func=lambda call: call.data == "country_delete_select")
def country_delete_select(call):
    user_id = call.from_user.id
    markup = InlineKeyboardMarkup(row_width=1)
    for name in COUNTRIES_DATA.keys():
        info = COUNTRIES_DATA[name]
        markup.add(InlineKeyboardButton(f"🗑 {info['flag']} {name}", callback_data=f"country_delete_{name}"))
    markup.add(InlineKeyboardButton("🔙 Back", callback_data="admin_country_manager"))
    bot.edit_message_text("🗑 **Select country to delete (no confirmation):**", user_id, call.message.message_id, reply_markup=markup, parse_mode='Markdown')

@bot.callback_query_handler(func=lambda call: call.data.startswith('country_delete_'))
def country_delete_direct(call):
    user_id = call.from_user.id
    country_name = call.data.replace('country_delete_', '')
    if user_id not in admin_mode:
        bot.answer_callback_query(call.id, "❌ Admin mode required!")
        return
    if country_name in COUNTRIES_DATA:
        del COUNTRIES_DATA[country_name]
        save_countries_db(COUNTRIES_DATA)
        c.execute("DELETE FROM available_numbers WHERE country = ?", (country_name,))
        c.execute("DELETE FROM countries WHERE name = ?", (country_name,))
        conn.commit()
        bot.answer_callback_query(call.id, f"✅ {country_name} deleted immediately!")
    else:
        bot.answer_callback_query(call.id, "❌ Country not found!")
    country_delete_select(call)

# ==================== SERVICE MANAGER ====================

@bot.callback_query_handler(func=lambda call: call.data == "admin_service_manager")
def service_manager(call):
    user_id = call.from_user.id
    if user_id not in admin_mode:
        bot.answer_callback_query(call.id, "❌ Admin mode required!")
        return
    admin_panel_state[user_id] = "service_manager"
    text = "🔧 **SERVICE MANAGER**\n\nSelect an option:"
    markup = InlineKeyboardMarkup(row_width=1)
    markup.add(
        InlineKeyboardButton("➕ Add New Service", callback_data="service_add"),
        InlineKeyboardButton("📋 List All Services", callback_data="service_list"),
        InlineKeyboardButton("✅ Toggle Service Active", callback_data="service_toggle"),
        InlineKeyboardButton("🔙 Back to Admin Panel", callback_data="admin_back")
    )
    bot.edit_message_text(text, user_id, call.message.message_id, reply_markup=markup, parse_mode='Markdown')

@bot.callback_query_handler(func=lambda call: call.data == "service_add")
def service_add_start(call):
    user_id = call.from_user.id
    admin_panel_state[user_id] = "waiting_service_name"
    text = """
🔧 **ADD NEW SERVICE**

Send the service name (e.g., WhatsApp, Telegram, Uber).

This service will be auto-detected from uploaded filenames.
"""
    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton("🔙 Cancel", callback_data="admin_service_manager"))
    bot.edit_message_text(text, user_id, call.message.message_id, reply_markup=markup, parse_mode='Markdown')

@bot.callback_query_handler(func=lambda call: call.data == "service_list")
def service_list(call):
    user_id = call.from_user.id
    c.execute("SELECT name, display_name, active FROM services ORDER BY name")
    services = c.fetchall()
    text = "🔧 **ALL SERVICES**\n\n"
    for service in services:
        status = "✅" if service[2] else "❌"
        text += f"• {status} **{service[1]}** (keyword: `{service[0]}`)\n"
    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton("🔙 Back", callback_data="admin_service_manager"))
    bot.edit_message_text(text, user_id, call.message.message_id, reply_markup=markup, parse_mode='Markdown')

@bot.callback_query_handler(func=lambda call: call.data == "service_toggle")
def service_toggle_select(call):
    user_id = call.from_user.id
    c.execute("SELECT name, display_name, active FROM services ORDER BY name")
    services = c.fetchall()
    markup = InlineKeyboardMarkup(row_width=1)
    for service in services:
        status = "✅" if service[2] else "❌"
        markup.add(InlineKeyboardButton(f"{status} {service[1]}", callback_data=f"service_toggle_{service[0]}"))
    markup.add(InlineKeyboardButton("🔙 Back", callback_data="admin_service_manager"))
    bot.edit_message_text("🔧 **Select service to toggle active status:**", user_id, call.message.message_id, reply_markup=markup, parse_mode='Markdown')

@bot.callback_query_handler(func=lambda call: call.data.startswith('service_toggle_'))
def service_toggle_execute(call):
    user_id = call.from_user.id
    service_name = call.data.replace('service_toggle_', '')
    c.execute("SELECT active FROM services WHERE name = ?", (service_name,))
    result = c.fetchone()
    if result:
        new_status = 0 if result[0] else 1
        c.execute("UPDATE services SET active = ? WHERE name = ?", (new_status, service_name))
        conn.commit()
        status_text = "activated" if new_status else "deactivated"
        bot.answer_callback_query(call.id, f"✅ Service {status_text}!")
    service_toggle_select(call)

# ==================== TEXT HANDLERS FOR ADMIN INPUT ====================

@bot.message_handler(func=lambda m: admin_panel_state.get(m.from_user.id) == "waiting_country_name")
def handle_country_name(message):
    user_id = message.from_user.id
    if user_id not in admin_mode:
        return
    try:
        parts = [p.strip() for p in message.text.split('|')]
        if len(parts) == 1:
            country_name = parts[0]
            flag_map = {
                "USA": "🇺🇸", "UK": "🇬🇧", "Canada": "🇨🇦", "Australia": "🇦🇺",
                "Germany": "🇩🇪", "France": "🇫🇷", "Spain": "🇪🇸", "Italy": "🇮🇹",
                "Japan": "🇯🇵", "Korea": "🇰🇷", "China": "🇨🇳", "Brazil": "🇧🇷",
                "Russia": "🇷🇺", "Mexico": "🇲🇽", "Indonesia": "🇮🇩", "Turkey": "🇹🇷",
                "Egypt": "🇪🇬", "Saudi Arabia": "🇸🇦", "UAE": "🇦🇪", "Bangladesh": "🇧🇩"
            }
            flag = flag_map.get(country_name, "🏁")
            code = "+" + str(hash(country_name) % 900 + 100)
            iso = country_name[:2].upper()
        elif len(parts) >= 4:
            country_name = parts[0]
            code = parts[1]
            iso = parts[2].upper()
            flag = parts[3]
        else:
            bot.reply_to(message, "❌ Invalid format! Use: `Country | Code | ISO | Flag`")
            return
        COUNTRIES_DATA[country_name] = {"code": code, "iso": iso, "flag": flag}
        save_countries_db(COUNTRIES_DATA)
        admin_panel_state[user_id] = "country_manager"
        bot.reply_to(message, f"✅ Country **{flag} {country_name}** added successfully!")
        markup = InlineKeyboardMarkup(row_width=1)
        markup.add(
            InlineKeyboardButton("➕ Add Another", callback_data="country_add"),
            InlineKeyboardButton("📋 List All", callback_data="country_list"),
            InlineKeyboardButton("🔙 Back", callback_data="admin_country_manager")
        )
        bot.send_message(user_id, "What would you like to do next?", reply_markup=markup)
    except Exception as e:
        bot.reply_to(message, f"❌ Error: {str(e)}")

@bot.message_handler(func=lambda m: admin_panel_state.get(m.from_user.id) == "waiting_country_edit")
def handle_country_edit(message):
    user_id = message.from_user.id
    if user_id not in admin_mode:
        return
    country_name = admin_temp_data.get(user_id, {}).get("edit_country")
    if not country_name:
        bot.reply_to(message, "❌ Session expired!")
        return
    try:
        if message.text != "/skip":
            parts = [p.strip() for p in message.text.split('|')]
            if len(parts) >= 3:
                code = parts[0]
                iso = parts[1].upper()
                flag = parts[2]
                COUNTRIES_DATA[country_name] = {"code": code, "iso": iso, "flag": flag}
                save_countries_db(COUNTRIES_DATA)
                bot.reply_to(message, f"✅ Country **{flag} {country_name}** updated!")
            else:
                bot.reply_to(message, "❌ Invalid format! Use: `Code | ISO | Flag`")
                return
        else:
            bot.reply_to(message, "✅ No changes made.")
        admin_panel_state[user_id] = "country_manager"
        markup = InlineKeyboardMarkup()
        markup.add(InlineKeyboardButton("🔙 Back to Country Manager", callback_data="admin_country_manager"))
        bot.send_message(user_id, "Return to Country Manager?", reply_markup=markup)
    except Exception as e:
        bot.reply_to(message, f"❌ Error: {str(e)}")

@bot.message_handler(func=lambda m: admin_panel_state.get(m.from_user.id) == "waiting_service_name")
def handle_service_name(message):
    user_id = message.from_user.id
    if user_id not in admin_mode:
        return
    service_name = message.text.strip()
    try:
        c.execute("INSERT INTO services (name, display_name, active) VALUES (?, ?, 1)", (service_name, service_name))
        conn.commit()
        admin_panel_state[user_id] = "service_manager"
        bot.reply_to(message, f"✅ Service **{service_name}** added successfully!")
        markup = InlineKeyboardMarkup(row_width=1)
        markup.add(
            InlineKeyboardButton("➕ Add Another", callback_data="service_add"),
            InlineKeyboardButton("📋 List All", callback_data="service_list"),
            InlineKeyboardButton("🔙 Back", callback_data="admin_service_manager")
        )
        bot.send_message(user_id, "What would you like to do next?", reply_markup=markup)
    except sqlite3.IntegrityError:
        bot.reply_to(message, f"❌ Service **{service_name}** already exists!")
    except Exception as e:
        bot.reply_to(message, f"❌ Error: {str(e)}")

# ==================== OTHER ADMIN CALLBACKS ====================

@bot.callback_query_handler(func=lambda call: call.data.startswith('admin_'))
def admin_callback(call):
    user_id = call.from_user.id
    if user_id not in admin_mode:
        bot.answer_callback_query(call.id, "❌ Admin mode required!")
        return
    action = call.data.replace('admin_', '')
    if action == "stats":
        show_admin_stats(call)
    elif action == "upload":
        request_upload(call)
    elif action == "delete":
        show_delete_options(call)
    elif action == "referrals":
        show_referrals_admin(call)
    elif action == "broadcast":
        request_broadcast(call)
    elif action == "giveaway":
        request_giveaway(call)
    elif action == "settings":
        show_settings(call)
    elif action == "exit":
        exit_admin_callback(call)
    elif action == "back":
        admin_back(call)
    elif action.startswith("del_"):
        process_delete(call)
    elif action.startswith("set_referral_"):
        set_referral_points(call)

def show_admin_stats(call):
    user_id = call.from_user.id
    c.execute("SELECT COUNT(*) FROM users")
    total_users = c.fetchone()[0]
    yesterday = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d %H:%M:%S")
    c.execute("SELECT COUNT(*) FROM users WHERE last_active > ?", (yesterday,))
    active_users = c.fetchone()[0]
    c.execute("SELECT COUNT(*) FROM numbers WHERE status = 'active'")
    active_numbers = c.fetchone()[0]
    c.execute("SELECT SUM(stock) FROM countries")
    total_stock = c.fetchone()[0] or 0
    c.execute("SELECT COUNT(*) FROM available_numbers WHERE used = 0")
    available_numbers = c.fetchone()[0]
    c.execute("SELECT SUM(invites) FROM users")
    total_invites = c.fetchone()[0] or 0
    c.execute("SELECT COUNT(*) FROM countries WHERE active = 1")
    active_countries = c.fetchone()[0]
    points_needed = get_referral_points_needed()
    text = f"""
╔══════════════════════╗
    📊 **BOT STATISTICS**  
╚══════════════════════╝

**👥 USERS**
• Total Users: {total_users}
• Active (24h): {active_users}
• Inactive: {total_users - active_users}

**📱 NUMBERS**
• Active: {active_numbers}
• Stock: {total_stock}
• Available: {available_numbers}

**🤝 REFERRALS**
• Total Invites: {total_invites}
• Points Needed: {points_needed}

**🌍 COUNTRIES**
• Active Services: {active_countries}

🕐 {datetime.now().strftime('%I:%M %p | %d %b %Y')}
"""
    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton("🔙 Back", callback_data="admin_back"))
    bot.edit_message_text(text, user_id, call.message.message_id, reply_markup=markup, parse_mode='Markdown')

def request_upload(call):
    user_id = call.from_user.id
    admin_panel_state[user_id] = "waiting_file"
    text = """
**📤 UPLOAD STOCK**

Send a `.txt` file with numbers.

**File Format:**
• `[country]_[service].txt`
• One number per line

**Examples:**
• `pakistan_whatsapp.txt`
• `india_telegram.txt`

**Important:** Country must exist in database.
"""
    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton("🔙 Cancel", callback_data="admin_back"))
    bot.edit_message_text(text, user_id, call.message.message_id, reply_markup=markup, parse_mode='Markdown')

@bot.message_handler(content_types=['document'])
def handle_file_upload(message):
    user_id = message.from_user.id
    if user_id not in admin_mode or admin_panel_state.get(user_id) != "waiting_file":
        return
    try:
        file_info = bot.get_file(message.document.file_id)
        file_name = message.document.file_name
        if not file_name.endswith('.txt'):
            bot.reply_to(message, "❌ Please upload a .txt file!")
            return
        downloaded_file = bot.download_file(file_info.file_path)
        file_path = f"uploads/{file_name}"
        os.makedirs("uploads", exist_ok=True)
        with open(file_path, 'wb') as f:
            f.write(downloaded_file)
        count, result_msg = load_numbers_from_file(file_path, file_name)
        if count > 0:
            country = extract_country_from_filename(file_name)
            service = extract_service_from_filename(file_name)
            if country:
                country_info = get_country_info(country)
                flag = country_info["flag"]
                notify_users_about_new_numbers(country, service, flag, count)
        admin_panel_state[user_id] = "main"
        markup = InlineKeyboardMarkup()
        markup.add(InlineKeyboardButton("🔙 Back to Panel", callback_data="admin_back"))
        bot.reply_to(message, result_msg, reply_markup=markup, parse_mode='Markdown')
    except Exception as e:
        bot.reply_to(message, f"❌ Error: {str(e)}")
        admin_panel_state[user_id] = "main"

def notify_users_about_new_numbers(country, service, flag, count):
    c.execute("SELECT user_id FROM users WHERE joined_check = 1")
    users = c.fetchall()
    notification = f"✨ **{flag} {country} {service}** ✨\n\nFresh Numbers Added 🔥 Speed Up!!! ⚡️"
    for user in users:
        try:
            bot.send_message(user[0], notification, parse_mode='Markdown')
            time.sleep(0.05)
        except:
            continue

def show_delete_options(call):
    user_id = call.from_user.id
    c.execute("SELECT name, service, stock FROM countries WHERE active = 1 ORDER BY name")
    countries = c.fetchall()
    if not countries:
        bot.edit_message_text("❌ No countries to delete!", user_id, call.message.message_id)
        return
    text = "**🗑 DELETE STOCK**\n\nSelect country to delete:"
    markup = InlineKeyboardMarkup()
    for country in countries:
        country_info = get_country_info(country[0])
        flag = country_info["flag"]
        btn_text = f"🗑 {flag} {country[0]} {country[1]} (Stock: {country[2]})"
        markup.add(InlineKeyboardButton(btn_text, callback_data=f"admin_del_{country[0]}_{country[1]}"))
    markup.add(InlineKeyboardButton("🔙 Back", callback_data="admin_back"))
    bot.edit_message_text(text, user_id, call.message.message_id, reply_markup=markup, parse_mode='Markdown')

def process_delete(call):
    user_id = call.from_user.id
    data = call.data.replace('admin_del_', '').split('_', 1)
    country = data[0]
    service = data[1]
    if delete_country_stock(country, service):
        bot.answer_callback_query(call.id, f"✅ {country} {service} deleted!")
    else:
        bot.answer_callback_query(call.id, f"❌ Error deleting {country} {service}!")
    show_delete_options(call)

def show_referrals_admin(call):
    user_id = call.from_user.id
    c.execute('''SELECT user_id, username, first_name, invites, free_accounts 
                 FROM users WHERE invites > 0 ORDER BY invites DESC LIMIT 20''')
    qualified_users = c.fetchall()
    text = "**🎁 REFERRALS**\n\n"
    if qualified_users:
        for idx, user in enumerate(qualified_users, 1):
            username = user[1] or f"User_{user[0]}"
            text += f"{idx}. `{user[0]}` | {username}\n   Invites: {user[3]} | Free: {user[4]}\n\n"
    else:
        text += "No users with invites yet."
    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton("🔙 Back", callback_data="admin_back"))
    bot.edit_message_text(text, user_id, call.message.message_id, reply_markup=markup, parse_mode='Markdown')

def show_settings(call):
    user_id = call.from_user.id
    points_needed = get_referral_points_needed()
    text = f"""
⚙️ **SETTINGS**

**Referral System:**
• Current: {points_needed} invites = 1 free account

**Options:**
• 25 invites
• 50 invites
• 100 invites
• Custom value
"""
    markup = InlineKeyboardMarkup()
    markup.add(
        InlineKeyboardButton("25", callback_data="admin_set_referral_25"),
        InlineKeyboardButton("50", callback_data="admin_set_referral_50"),
        InlineKeyboardButton("100", callback_data="admin_set_referral_100")
    )
    markup.add(InlineKeyboardButton("Custom", callback_data="admin_set_referral_custom"))
    markup.add(InlineKeyboardButton("🔙 Back", callback_data="admin_back"))
    bot.edit_message_text(text, user_id, call.message.message_id, reply_markup=markup, parse_mode='Markdown')

def set_referral_points(call):
    user_id = call.from_user.id
    value = call.data.replace('admin_set_referral_', '')
    if value == "custom":
        admin_panel_state[user_id] = "waiting_referral_value"
        text = "Enter custom value (number of invites needed for free account):"
        markup = InlineKeyboardMarkup()
        markup.add(InlineKeyboardButton("🔙 Cancel", callback_data="admin_back"))
        bot.edit_message_text(text, user_id, call.message.message_id, reply_markup=markup, parse_mode='Markdown')
    else:
        points = int(value)
        update_referral_points(points)
        bot.answer_callback_query(call.id, f"✅ Referral points set to {points}")
        show_settings(call)

@bot.message_handler(func=lambda m: admin_panel_state.get(m.from_user.id) == "waiting_referral_value")
def handle_referral_value(message):
    user_id = message.from_user.id
    if user_id not in admin_mode:
        return
    try:
        points = int(message.text.strip())
        if points < 1:
            bot.reply_to(message, "❌ Value must be at least 1!")
            return
        update_referral_points(points)
        admin_panel_state[user_id] = "main"
        bot.reply_to(message, f"✅ Referral points set to {points}")
        show_admin_panel(user_id)
    except:
        bot.reply_to(message, "❌ Please enter a valid number!")

def request_broadcast(call):
    user_id = call.from_user.id
    admin_panel_state[user_id] = "waiting_broadcast"
    text = "**📢 BROADCAST**\n\nSend the message to broadcast to all users:"
    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton("🔙 Cancel", callback_data="admin_back"))
    bot.edit_message_text(text, user_id, call.message.message_id, reply_markup=markup, parse_mode='Markdown')

@bot.message_handler(func=lambda m: admin_panel_state.get(m.from_user.id) == "waiting_broadcast")
def handle_broadcast(message):
    user_id = message.from_user.id
    if user_id not in admin_mode:
        return
    c.execute("SELECT user_id FROM users")
    users = c.fetchall()
    sent_count = 0
    for user in users:
        try:
            bot.send_message(user[0], message.text, parse_mode='Markdown')
            sent_count += 1
            time.sleep(0.05)
        except:
            continue
    admin_panel_state[user_id] = "main"
    bot.reply_to(message, f"✅ Broadcast sent to {sent_count} users!")
    show_admin_panel(user_id)

def request_giveaway(call):
    user_id = call.from_user.id
    admin_panel_state[user_id] = "waiting_giveaway"
    text = "**👥 GIVE FREE ACCOUNT**\n\nSend: `user_id count`\nExample: `123456789 5`"
    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton("🔙 Cancel", callback_data="admin_back"))
    bot.edit_message_text(text, user_id, call.message.message_id, reply_markup=markup, parse_mode='Markdown')

@bot.message_handler(func=lambda m: admin_panel_state.get(m.from_user.id) == "waiting_giveaway")
def handle_giveaway(message):
    user_id = message.from_user.id
    if user_id not in admin_mode:
        return
    try:
        parts = message.text.split()
        target_id = int(parts[0])
        count = int(parts[1]) if len(parts) > 1 else 1
        c.execute("SELECT * FROM users WHERE user_id = ?", (target_id,))
        if not c.fetchone():
            bot.reply_to(message, "❌ User not found!")
            return
        c.execute("UPDATE users SET free_accounts = free_accounts + ? WHERE user_id = ?", (count, target_id))
        conn.commit()
        try:
            notification = f"🎁 You received {count} free account(s) from admin!"
            bot.send_message(target_id, notification, parse_mode='Markdown')
        except:
            pass
        admin_panel_state[user_id] = "main"
        bot.reply_to(message, f"✅ Given {count} free account(s) to user {target_id}")
        show_admin_panel(user_id)
    except Exception as e:
        bot.reply_to(message, f"❌ Error: {str(e)}")

def exit_admin_callback(call):
    user_id = call.from_user.id
    if user_id in admin_mode:
        admin_mode.pop(user_id, None)
        admin_panel_state.pop(user_id, None)
    markup = ReplyKeyboardMarkup(resize_keyboard=True)
    markup.add("📱 Get Number", "📊 Live Stock")
    markup.add("👥 Invite & Earn", "🎧 Support")
    if user_id in ADMIN_IDS:
        markup.add("👑 Admin Panel")
    bot.edit_message_text("✅ Admin mode deactivated!", user_id, call.message.message_id)
    bot.send_message(user_id, "Use /start to return to main menu.", reply_markup=markup)

def admin_back(call):
    user_id = call.from_user.id
    admin_panel_state[user_id] = "main"
    show_admin_panel(user_id)

# ==================== BACKGROUND THREADS ====================

def cleanup_expired():
    while True:
        try:
            now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            c.execute("UPDATE numbers SET status = 'expired' WHERE expiry_time < ? AND status = 'active'", (now,))
            c.execute('''UPDATE users SET current_number = NULL, current_country = NULL, 
                         current_service = NULL, number_expiry = NULL WHERE number_expiry < ?''', (now,))
            conn.commit()
        except Exception as e:
            print(f"Cleanup Error: {e}")
        time.sleep(60)

threading.Thread(target=cleanup_expired, daemon=True).start()

# ==================== START BOT ====================

if __name__ == "__main__":
    print("🔥 TEAM MRISBRAND BOT STARTING...")
    print(f"Bot Username: @{bot.get_me().username}")
    print(f"Admin IDs: {ADMIN_IDS}")
    print("✅ Join Check Active")
    print(f"✅ Loaded {len(COUNTRIES_DATA)} countries from JSON file")
    print("🔄 Starting polling...")
    while True:
        try:
            bot.polling(none_stop=True, interval=0, timeout=40)
        except Exception as e:
            print(f"Polling error: {e}")
            time.sleep(5)