import json
import os
import smtplib
from email.mime.text import MIMEText
import sys
sys.stdout.reconfigure(encoding='utf-8')

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, filters, CallbackQueryHandler, ContextTypes

# ================== تنظیمات ==================
TOKEN = "8700551252:AAGdQQAQxlliDDrWN2G6Ib7XOQu5kxXPAkc"
ADMIN_ID = 1712733195

DATA_FILE = "data.json"
SUB_FILE = "subscribers.json"

# ================== ذخیره سازی ==================
def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}

def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)

def load_subscribers():
    if os.path.exists(SUB_FILE):
        with open(SUB_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}

def save_subscribers(data):
    with open(SUB_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)

tracking_data = load_data()
subscribers = load_subscribers()

# ================== شروع ==================
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        [InlineKeyboardButton("📦 پیگیری وضعیت", callback_data="track")],
        [InlineKeyboardButton("📧 دریافت اطلاع‌رسانی", callback_data="subscribe")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    await update.message.reply_text("یکی از گزینه‌ها را انتخاب کنید:", reply_markup=reply_markup)

# ================== دریافت پیام ==================
async def handle_tracking(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    text = update.message.text

    # ایمیل مستقیم
    if context.user_data.get("awaiting_email"):
        email = text
        code = context.user_data.get("selected_code")
        status = tracking_data.get(code, "نامشخص")

        send_email(email, status)

        await update.message.reply_text("✅ ایمیل ارسال شد")
        context.user_data["awaiting_email"] = False
        return

    # ثبت ایمیل برای اطلاع رسانی
    if context.user_data.get("awaiting_email_for_code"):
        email = text
        code = context.user_data.get("selected_code")

        if code not in subscribers:
            subscribers[code] = []

        if email not in subscribers[code]:
            subscribers[code].append(email)

        save_subscribers(subscribers)

        await update.message.reply_text("✅ ایمیل برای این کد ثبت شد")
        context.user_data["awaiting_email_for_code"] = False
        return

    # ثبت ایمیل اولیه
    if context.user_data.get("awaiting_sub_email"):
        context.user_data["user_email"] = text
        await update.message.reply_text("✅ ایمیل ثبت شد، حالا کد پیگیری را وارد کنید")
        context.user_data["awaiting_sub_email"] = False
        context.user_data["awaiting_tracking"] = True
        return

    # دریافت کد
    if context.user_data.get("awaiting_tracking"):
        code = text
        status = tracking_data.get(code, "❌ شماره پیدا نشد")

        context.user_data["selected_code"] = code

        keyboard = [
            [InlineKeyboardButton("📧 اطلاع‌رسانی این کد", callback_data="subscribe_code")],
            [InlineKeyboardButton("📨 ارسال به ایمیل", callback_data="send_email")]
        ]

        reply_markup = InlineKeyboardMarkup(keyboard)

        await update.message.reply_text(f"📦 وضعیت:\n{status}", reply_markup=reply_markup)
        context.user_data["awaiting_tracking"] = False
        return

# ================== دکمه ==================
async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    if query.data == "track":
        context.user_data["awaiting_tracking"] = True
        await query.message.reply_text("شماره پیگیری را وارد کنید:")

    elif query.data == "subscribe":
        context.user_data["awaiting_sub_email"] = True
        await query.message.reply_text("📧 ایمیل خود را وارد کنید:")

    elif query.data == "subscribe_code":
        context.user_data["awaiting_email_for_code"] = True
        await query.message.reply_text("📧 ایمیل برای این کد را وارد کنید:")

    elif query.data == "send_email":
        context.user_data["awaiting_email"] = True
        await query.message.reply_text("📧 ایمیل خود را وارد کنید:")

# ================== اضافه کردن ==================
async def add_tracking(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return

    try:
        code = context.args[0]
        status = " ".join(context.args[1:])

        tracking_data[code] = status
        save_data(tracking_data)

        await update.message.reply_text(f"✅ اضافه شد:\n{code} → {status}")
    except:
        await update.message.reply_text("فرمت:\n/add 123 در حال بررسی")

# ================== آپدیت ==================
async def update_tracking(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return

    try:
        code = context.args[0]
        new_status = " ".join(context.args[1:])

        old_status = tracking_data.get(code)

        tracking_data[code] = new_status
        save_data(tracking_data)

        await update.message.reply_text(f"🔄 آپدیت شد:\n{code} → {new_status}")

        # 🔥 اصلاح شده (ارسال ایمیل همیشه)
        if code in subscribers:
            for email in subscribers[code]:
                send_email(
    email,
    new_status,
    f"🚛 وضعیت کد {code} تغییر کرد:"
)

    except:
        await update.message.reply_text("فرمت:\n/update 123 ترخیص شد")

# ================== ایمیل ==================
def send_email(to_email, status, title=""):
    html = f"""
<html>
<head>
    <style>
        body {{
            font-family: Arial, sans-serif;
            direction: rtl;
            background-color: #f4f6f9;
            margin: 0;
            padding: 0;
        }}
    </style>
</head>

<body>

<div style="max-width:600px;margin:auto;background:#ffffff;border-radius:12px;overflow:hidden;box-shadow:0 5px 20px rgba(0,0,0,0.1);">

    <!-- کاور بالا -->
    <div style="background:#b00000;padding:20px;text-align:center;">
        
        <img src="https://i.ibb.co/CXfSZrN/Untitled-1-06-03-2026-20-26-23.png" width="120" style="margin-bottom:10px;">
        
        <h2 style="color:white;margin:0;">سیستم پیگیری ترخیص</h2>
        
        <p style="color:#ddd;font-size:13px;margin-top:8px;">
            شرکت حمل و نقل بین المللی پرواترابر
        </p>

        <p style="color:#ddd;font-size:13px;">
            اطلاع از آخرین وضعیت کامیون شما
        </p>

    </div>

    <!-- محتوا -->
    <div style="padding:25px;">
        
        <!-- 👇 متن توضیح بیرون باکس -->
        <p style="font-size:16px;color:#333;text-align:center;">
            🚛 وضعیت کد شما تغییر کرد:
        </p>

        <!-- 👇 فقط وضعیت داخل باکس -->
        <div style="background:#27ae60;color:white;padding:15px;border-radius:8px;text-align:center;font-size:18px;font-weight:bold;">
            {status}
        </div>

        <br>

        <hr style="border:none;border-top:1px solid #eee;">

        <p style="font-size:12px;color:#888;text-align:center;">
            این ایمیل به صورت خودکار از سیستم ارسال شده است
        </p>

    </div>

</div>

</body>
</html>
"""

    msg = MIMEText(html, "html")
    msg["Subject"] = "وضعیت ترخیص"
    msg["From"] = "jangavaran265@gmail.com"
    msg["To"] = to_email

    server = smtplib.SMTP("smtp.gmail.com", 587)
    server.starttls()
    server.login("jangavaran265@gmail.com", "sknnqhwyjvavtnnz")
    server.send_message(msg)
    server.quit()

# ================== اجرا ==================
app = ApplicationBuilder().token(TOKEN).build()

app.add_handler(CommandHandler("start", start))
app.add_handler(CommandHandler("add", add_tracking))
app.add_handler(CommandHandler("update", update_tracking))
app.add_handler(CallbackQueryHandler(button_handler))
app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_tracking))

print("Bot started")
app.run_polling()