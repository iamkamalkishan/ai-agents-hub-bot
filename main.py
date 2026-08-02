import telebot
import time
import threading
from bot import bot
from handlers import handle_start, handle_message

print("🤖 AI Agents Hub Support Bot starting...")
print(f"Bot Token: {bot.token[:10]}...")

@bot.message_handler(commands=['start'])
def start_command(message):
    response = handle_start(message)
    bot.reply_to(message, response)

@bot.message_handler(func=lambda message: True)
def handle_all_messages(message):
    response = handle_message(message)
    bot.reply_to(message, response)

# Error handler
@bot.message_handler(func=lambda message: True, content_types=['text'])
def text_handler(message):
    pass  # Handled by handle_all_messages

# Start polling
print("✅ Bot is running! Press Ctrl+C to stop.")
try:
    bot.infinity_polling(timeout=60, long_polling_timeout=60)
except KeyboardInterrupt:
    print("\n🛑 Bot stopped by user")
except Exception as e:
    print(f"❌ Error: {e}")