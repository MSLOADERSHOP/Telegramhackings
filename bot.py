from flask import Flask, request, jsonify
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes
import os
import re
import logging
from dotenv import load_dotenv
import requests

load_dotenv()
app = Flask(__name__)

# YOUR BOT TOKEN (already set)
BOT_TOKEN = "8686863153:AAENCZq6kpl65W8Sk9A6afyTwRUnERVLdK0"
PORT = int(os.environ.get('PORT', 5000))

# Storage
fake_numbers = {}
otps = {}

logging.basicConfig(level=logging.INFO)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        [InlineKeyboardButton("🔢 NEW FAKE NUMBER", callback_data='number')],
        [InlineKeyboardButton("📱 GET OTPs", callback_data='otps')],
        [InlineKeyboardButton("🧹 CLEAR", callback_data='clear')]
    ]
    markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text(
        "🔥 **OTP HUNTER READY**\n\n"
        "👆 Click 'NEW FAKE NUMBER' to start", 
        reply_markup=markup, parse_mode='Markdown'
    )

async def button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    
    if query.data == 'number':
        # Generate fake US number
        number = f"+1{random.randint(2010000000, 9999999999)}"
        fake_numbers[user_id] = number
        
        await query.edit_message_text(
            f"📱 **USE THIS NUMBER:**\n\n"
            f"`{number}`\n\n"
            f"✅ Send to target site\n"
            f"📨 OTPs auto-captured here",
            parse_mode='Markdown'
        )
    
    elif query.data == 'otps':
        user_otps = otps.get(user_id, {})
        if user_otps:
            msg = "📱 **YOUR OTPs:**\n\n"
            for service, code in user_otps.items():
                msg += f"🔑 `{code}` - {service}\n"
            await query.edit_message_text(msg, parse_mode='Markdown')
        else:
            await query.edit_message_text("❌ No OTPs yet")
    
    elif query.data == 'clear':
        fake_numbers[user_id] = None
        otps[user_id] = {}
        await query.edit_message_text("🧹 Cleared!")

# SMS Webhook (receives from SMS API)
@app.route('/sms/<user_id>', methods=['POST'])
def sms_hook(user_id):
    body = request.form.get('text', '').upper()
    from_num = request.form.get('from', 'Unknown')
    
    # Extract OTP
    otp_match = re.search(r'\b\d{4,6}\b', body)
    if otp_match:
        otp = otp_match.group()
        service = from_num[:10] if from_num.startswith('+') else from_num
        
        otps[int(user_id)] = otps.get(int(user_id), {})
        otps[int(user_id)][service] = otp
        
        # Send instant notification
        requests.post(f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage",
            data={'chat_id': user_id, 'text': f"🚨 **OTP CAUGHT!**\n🔑 `{otp}`\n📱 {service}", 'parse_mode': 'Markdown'})
    
    return jsonify({'ok': True})

# Telegram Webhook
@app.route(f'/{BOT_TOKEN}', methods=['POST'])
async def telegram_webhook():
    update = Update.de_json(request.get_json(), app.bot)
    await app.application.process_update(update)
    return jsonify({'ok': True})

def main():
    global app
    app.application = Application.builder().token(BOT_TOKEN).build()
    app.application.add_handler(CommandHandler("start", start))
    app.application.add_handler(CallbackQueryHandler(button))
    app.run(host='0.0.0.0', port=PORT)

if __name__ == '__main__':
    import random
    main()