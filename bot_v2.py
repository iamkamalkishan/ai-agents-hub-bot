#!/usr/bin/env python3
"""AI Agents Hub - Telegram Support Bot v2"""

import telebot
import json
import os
import time
from datetime import datetime

# Bot Configuration
BOT_TOKEN = "8900119486:AAEw4tW9riVPLYBWzlUWKM3J3bMCxkiJ9l8"
bot = telebot.TeleBot(BOT_TOKEN, parse_mode="HTML")

# Data storage
DATA_DIR = os.path.expanduser("~/.hermes/data/aiagents")
os.makedirs(DATA_DIR, exist_ok=True)
LEADS_FILE = os.path.join(DATA_DIR, "leads.json")
ORDERS_FILE = os.path.join(DATA_DIR, "orders.json")

# Load/Save functions
def load_json(filepath, default=None):
    if default is None:
        default = {}
    try:
        with open(filepath, 'r') as f:
            return json.load(f)
    except:
        return default

def save_json(filepath, data):
    with open(filepath, 'w') as f:
        json.dump(data, f, indent=2)

# Product data
PRODUCTS = {
    "support": {
        "name": "💬 Customer Support Bot",
        "desc": "24/7 customer se baat kare, questions ka answer de, leads capture kare.",
        "features": ["WhatsApp/Telegram Support", "Auto Reply System", "Lead Capture", "FAQ Auto Answer"],
        "onetime": 1999,
        "monthly": 299,
        "emoji": "💬"
    },
    "leads": {
        "name": "📊 Lead Generation Bot",
        "desc": "Auto leads nikale, qualify kare, sales team ko bheje.",
        "features": ["Auto Lead Finding", "AI Lead Scoring", "Google Sheets Integration", "Telegram Alerts"],
        "onetime": 2499,
        "monthly": 399,
        "emoji": "📊"
    },
    "content": {
        "name": "✍️ Content Writer Bot",
        "desc": "Daily articles, blog posts, social media content auto likhe.",
        "features": ["SEO Optimized Articles", "Social Media Posts", "Product Descriptions", "Email Templates"],
        "onetime": 999,
        "monthly": 149,
        "emoji": "✍️"
    },
    "whatsapp": {
        "name": "📢 WhatsApp Marketing Bot",
        "desc": "Auto messages bheje, broadcast kare, follow-up kare.",
        "features": ["Broadcast Messages", "Auto Follow-up", "Message Templates", "Scheduled Messages"],
        "onetime": 1499,
        "monthly": 249,
        "emoji": "📢"
    },
    "deals": {
        "name": "🛒 Deals Bot",
        "desc": "Auto deals dhundhe, post kare, affiliate links lagaye.",
        "features": ["Auto Deal Finding", "Price Comparison", "Affiliate Links", "Scheduled Posts"],
        "onetime": 799,
        "monthly": 129,
        "emoji": "🛒"
    },
    "social": {
        "name": "🎯 Social Media Bot",
        "desc": "Instagram/Facebook/Twitter pe auto posts kare.",
        "features": ["Auto Content Creation", "Scheduled Posts", "Hashtag Research", "Engagement Tracking"],
        "onetime": 1299,
        "monthly": 199,
        "emoji": "🎯"
    }
}

# ===== KEYBOARD MARKUPS =====

def main_menu_keyboard():
    markup = telebot.types.ReplyKeyboardMarkup(row_width=2, resize_keyboard=True)
    markup.add(
        telebot.types.KeyboardButton("🤖 Products"),
        telebot.types.KeyboardButton("💰 Pricing"),
        telebot.types.KeyboardButton("🛒 Order Now"),
        telebot.types.KeyboardButton("📦 My Orders"),
        telebot.types.KeyboardButton("🎮 Live Demo"),
        telebot.types.KeyboardButton("📞 Support")
    )
    return markup

def products_keyboard():
    markup = telebot.types.InlineKeyboardMarkup(row_width=2)
    markup.add(
        telebot.types.InlineKeyboardButton("💬 Support Bot", callback_data="prod_support"),
        telebot.types.InlineKeyboardButton("📊 Lead Gen", callback_data="prod_leads"),
        telebot.types.InlineKeyboardButton("✍️ Content Writer", callback_data="prod_content"),
        telebot.types.InlineKeyboardButton("📢 WhatsApp", callback_data="prod_whatsapp"),
        telebot.types.InlineKeyboardButton("🛒 Deals Bot", callback_data="prod_deals"),
        telebot.types.InlineKeyboardButton("🎯 Social Media", callback_data="prod_social"),
    )
    markup.add(telebot.types.InlineKeyboardButton("🏠 Main Menu", callback_data="main_menu"))
    return markup

def product_detail_keyboard(product_id):
    markup = telebot.types.InlineKeyboardMarkup(row_width=2)
    markup.add(
        telebot.types.InlineKeyboardButton(f"💳 Buy ₹{PRODUCTS[product_id]['onetime']}", callback_data=f"buy_{product_id}_onetime"),
        telebot.types.InlineKeyboardButton(f"📅 Monthly ₹{PRODUCTS[product_id]['monthly']}/mo", callback_data=f"buy_{product_id}_monthly"),
    )
    markup.add(
        telebot.types.InlineKeyboardButton("🎮 Try Demo", callback_data=f"demo_{product_id}"),
        telebot.types.InlineKeyboardButton("◀️ Back", callback_data="products"),
    )
    return markup

def pricing_keyboard():
    markup = telebot.types.InlineKeyboardMarkup(row_width=2)
    markup.add(
        telebot.types.InlineKeyboardButton("💡 One-Time Plans", callback_data="pricing_onetime"),
        telebot.types.InlineKeyboardButton("📅 Monthly Plans", callback_data="pricing_monthly"),
    )
    markup.add(telebot.types.InlineKeyboardButton("🏠 Main Menu", callback_data="main_menu"))
    return markup

def back_to_menu_keyboard():
    markup = telebot.types.InlineKeyboardMarkup()
    markup.add(telebot.types.InlineKeyboardButton("🏠 Main Menu", callback_data="main_menu"))
    return markup

# ===== RESPONSE FUNCTIONS =====

def get_welcome_message(user_name=None):
    name = user_name or "there"
    return f"""👋 <b>Namaste {name}!</b>

Welcome to <b>AI Agents Hub</b> — your one-stop shop for AI automation bots.

🎯 <b>What we offer:</b>
• Customer Support Bots
• Lead Generation Bots
• Content Writer Bots
• WhatsApp Marketing Bots
• Deals & Social Media Bots

👇 <b>Neeche se kuch choose karo:</b>"""

def get_products_message():
    return """🤖 <b>AI AGENTS PRODUCTS</b>

Choose a product to see details:

💬 <b>Customer Support Bot</b> — ₹1,999
📊 <b>Lead Generation Bot</b> — ₹2,499
✍️ <b>Content Writer Bot</b> — ₹999
📢 <b>WhatsApp Marketing Bot</b> — ₹1,499
🛒 <b>Deals Bot</b> — ₹799
🎯 <b>Social Media Bot</b> — ₹1,299

👆 <b>Upar ke button pe click karo</b> ya product ka naam bhejo."""

def get_pricing_onetime():
    return """💰 <b>ONE-TIME PRICING</b>

💬 Customer Support Bot — <b>₹1,999</b>
📊 Lead Generation Bot — <b>₹2,499</b>
✍️ Content Writer Bot — <b>₹999</b>
📢 WhatsApp Marketing Bot — <b>₹1,499</b>
🛒 Deals Bot — <b>₹799</b>
🎯 Social Media Bot — <b>₹1,299</b>

💳 <b>Payment:</b> UPI / Google Pay / PhonePe
📦 <b>Delivery:</b> 24 hours mein bot ready!

🔄 <b>Monthly plans bhi hain!</b> Click karo 👇"""

def get_pricing_monthly():
    return """📅 <b>MONTHLY PLANS (Save 40%!)</b>

💬 Customer Support Bot — <b>₹299/month</b>
📊 Lead Generation Bot — <b>₹399/month</b>
✍️ Content Writer Bot — <b>₹149/month</b>
📢 WhatsApp Marketing Bot — <b>₹249/month</b>
🛒 Deals Bot — <b>₹129/month</b>
🎯 Social Media Bot — <b>₹199/month</b>

✨ <b>Monthly mein milega:</b>
• Free updates
• Priority support
• No maintenance headache

💳 <b>Payment:</b> UPI / Google Pay / PhonePe"""

def get_demo_message():
    return """🎮 <b>LIVE DEMO</b>

Hamara AI bot abhi active hai! Turant test karo:

👉 <b>@aiagents_support_bot</b> pe jao aur baat karo

Ya neeche kisi product ka demo dekho:

💬 Support Bot demo — real customer support experience
📊 Lead Gen demo — auto lead capture dekho
✍️ Content Writer demo — AI content dekho

👆 <b>Button pe click karo!</b>"""

def get_support_message():
    return """📞 <b>HUMAN SUPPORT</b>

📱 <b>WhatsApp:</b> wa.me/919304486938
💬 <b>Telegram:</b> @awaaraladkaa
🌐 <b>Website:</b> aiagents.youthhosting.in

⏰ <b>Available:</b> 10 AM - 8 PM (Mon-Sat)

Koi sawal hai? Direct message karo!"""

def get_order_instructions(product_id, plan_type):
    product = PRODUCTS[product_id]
    price = product['onetime'] if plan_type == 'onetime' else product['monthly']
    plan_label = "One-Time" if plan_type == 'onetime' else f"Monthly (₹{price}/mo)"
    
    return f"""🛒 <b>ORDER: {product['name']}</b>

📋 <b>Plan:</b> {plan_label}
💰 <b>Price:</b> ₹{price}

<b>How to order:</b>
1️⃣ Screenshot lo is chat ka
2️⃣ WhatsApp pe bhejo: <b>wa.me/919304486938</b>
3️⃣ Payment karo UPI pe: <b>7004384886@ybl</b>
4️⃣ Payment screenshot bhejo
5️⃣ Bot 24 hours mein deliver! ✅

<b>Payment Options:</b>
💳 UPI: 7004384886@ybl
📱 Google Pay / PhonePe

📞 <b>Support:</b> @awaaraladkaa"""

def get_order_status_prompt():
    return """📦 <b>ORDER STATUS</b>

Apna <b>Order ID</b> ya <b>Phone Number</b> bhejo.

Example: <code>ORD-12345</code> ya <code>9304486938</code>"""

def get_default_response():
    return """🤔 <b>Samajh nahi aaya!</b>

Kuch bhi type karo ya <b>buttons use karo:</b>

🤖 Products — saare bots dekho
💰 Pricing — prices check karo
🛒 Order — bot kharido
🎮 Demo — live demo dekho
📞 Support — human se baat karo

Ya simply <b>/start</b> pe click karo!"""

# ===== LEAD CAPTURE =====

def capture_lead(user, product_id=None, plan_type=None):
    leads = load_json(LEADS_FILE, [])
    
    lead_entry = {
        "user_id": user.id,
        "username": user.username or "",
        "first_name": user.first_name or "",
        "last_name": user.last_name or "",
        "timestamp": datetime.now().isoformat(),
        "product_interest": product_id,
        "plan_type": plan_type
    }
    
    # Check if user already exists
    existing = next((l for l in leads if l["user_id"] == user.id), None)
    if existing:
        existing["timestamp"] = lead_entry["timestamp"]
        if product_id:
            existing["product_interest"] = product_id
        if plan_type:
            existing["plan_type"] = plan_type
    else:
        leads.append(lead_entry)
    
    save_json(LEADS_FILE, leads)

# ===== HANDLERS =====

@bot.message_handler(commands=['start', 'help'])
def start_command(message):
    user = message.from_user
    capture_lead(user)
    bot.send_message(
        message.chat.id,
        get_welcome_message(user.first_name),
        reply_markup=main_menu_keyboard()
    )

@bot.message_handler(func=lambda m: m.text == "🤖 Products")
def products_handler(message):
    bot.send_message(
        message.chat.id,
        get_products_message(),
        reply_markup=products_keyboard()
    )

@bot.message_handler(func=lambda m: m.text == "💰 Pricing")
def pricing_handler(message):
    bot.send_message(
        message.chat.id,
        "💰 <b>Pricing Plan Choose Karo:</b>",
        reply_markup=pricing_keyboard()
    )

@bot.message_handler(func=lambda m: m.text == "🛒 Order Now")
def order_handler(message):
    bot.send_message(
        message.chat.id,
        "🛒 <b>Konsa bot chahiye?</b>",
        reply_markup=products_keyboard()
    )

@bot.message_handler(func=lambda m: m.text == "📦 My Orders")
def orders_handler(message):
    bot.send_message(
        message.chat.id,
        get_order_status_prompt(),
        reply_markup=back_to_menu_keyboard()
    )

@bot.message_handler(func=lambda m: m.text == "🎮 Live Demo")
def demo_handler(message):
    bot.send_message(
        message.chat.id,
        get_demo_message(),
        reply_markup=products_keyboard()
    )

@bot.message_handler(func=lambda m: m.text == "📞 Support")
def support_handler(message):
    bot.send_message(
        message.chat.id,
        get_support_message(),
        reply_markup=back_to_menu_keyboard()
    )

# ===== CALLBACK HANDLERS =====

@bot.callback_query_handler(func=lambda call: call.data == "main_menu")
def callback_main_menu(call):
    bot.edit_message_text(
        get_welcome_message(call.from_user.first_name),
        call.message.chat.id,
        call.message.message_id,
        reply_markup=main_menu_keyboard()
    )

@bot.callback_query_handler(func=lambda call: call.data == "products")
def callback_products(call):
    bot.edit_message_text(
        get_products_message(),
        call.message.chat.id,
        call.message.message_id,
        reply_markup=products_keyboard()
    )

@bot.callback_query_handler(func=lambda call: call.data.startswith("prod_"))
def callback_product_detail(call):
    product_id = call.data.replace("prod_", "")
    product = PRODUCTS.get(product_id)
    if not product:
        return
    
    capture_lead(call.from_user, product_id)
    
    features_text = "\n".join([f"✅ {f}" for f in product['features']])
    text = f"""{product['emoji']} <b>{product['name']}</b>

{product['desc']}

<b>Features:</b>
{features_text}

<b>Pricing:</b>
💰 One-Time: ₹{product['onetime']}
📅 Monthly: ₹{product['monthly']}/month (Save 40%!)"""
    
    bot.edit_message_text(
        text,
        call.message.chat.id,
        call.message.message_id,
        reply_markup=product_detail_keyboard(product_id)
    )

@bot.callback_query_handler(func=lambda call: call.data.startswith("buy_"))
def callback_buy(call):
    parts = call.data.replace("buy_", "").split("_")
    product_id = parts[0]
    plan_type = parts[1]
    
    product = PRODUCTS.get(product_id)
    if not product:
        return
    
    capture_lead(call.from_user, product_id, plan_type)
    
    bot.edit_message_text(
        get_order_instructions(product_id, plan_type),
        call.message.chat.id,
        call.message.message_id,
        reply_markup=back_to_menu_keyboard()
    )

@bot.callback_query_handler(func=lambda call: call.data.startswith("demo_"))
def callback_demo(call):
    product_id = call.data.replace("demo_", "")
    product = PRODUCTS.get(product_id)
    if not product:
        return
    
    text = f"""🎮 <b>DEMO: {product['name']}</b>

Ye bot abhi active hai! Test karo:

👉 <b>@aiagents_support_bot</b> pe jao aur:
• "Hi" bhejo — welcome message dekho
• "products" type karo — products list dekho
• "help" type karo — full menu dekho

Ye real working bot hai — try karo! 🚀"""
    
    bot.edit_message_text(
        text,
        call.message.chat.id,
        call.message.message_id,
        reply_markup=back_to_menu_keyboard()
    )

@bot.callback_query_handler(func=lambda call: call.data == "pricing_onetime")
def callback_pricing_onetime(call):
    bot.edit_message_text(
        get_pricing_onetime(),
        call.message.chat.id,
        call.message.message_id,
        reply_markup=back_to_menu_keyboard()
    )

@bot.callback_query_handler(func=lambda call: call.data == "pricing_monthly")
def callback_pricing_monthly(call):
    bot.edit_message_text(
        get_pricing_monthly(),
        call.message.chat.id,
        call.message.message_id,
        reply_markup=back_to_menu_keyboard()
    )

# ===== DEFAULT MESSAGE HANDLER =====

@bot.message_handler(func=lambda message: True)
def default_handler(message):
    text = message.text.lower().strip() if message.text else ""
    
    # Quick keyword matching for common queries
    if any(w in text for w in ["hi", "hello", "hey", "hii", "hlo", "namaste"]):
        bot.send_message(
            message.chat.id,
            get_welcome_message(message.from_user.first_name),
            reply_markup=main_menu_keyboard()
        )
    elif "product" in text:
        bot.send_message(
            message.chat.id,
            get_products_message(),
            reply_markup=products_keyboard()
        )
    elif any(w in text for w in ["pric", "price", "cost", "rate"]):
        bot.send_message(
            message.chat.id,
            "💰 <b>Pricing Plan Choose Karo:</b>",
            reply_markup=pricing_keyboard()
        )
    elif any(w in text for w in ["order", "buy", "purchase"]):
        bot.send_message(
            message.chat.id,
            "🛒 <b>Konsa bot chahiye?</b>",
            reply_markup=products_keyboard()
        )
    elif any(w in text for w in ["demo", "test", "try"]):
        bot.send_message(
            message.chat.id,
            get_demo_message(),
            reply_markup=products_keyboard()
        )
    elif any(w in text for w in ["support", "help", "human", "contact"]):
        bot.send_message(
            message.chat.id,
            get_support_message(),
            reply_markup=back_to_menu_keyboard()
        )
    elif "status" in text:
        bot.send_message(
            message.chat.id,
            get_order_status_prompt(),
            reply_markup=back_to_menu_keyboard()
        )
    elif "refund" in text or "money back" in text:
        bot.send_message(
            message.chat.id,
            "💰 <b>7-day money back guarantee!</b>\n\nAgar bot kaam na kare toh pura paisa wapas. Koi sawal? @awaaraladkaa se baat karo.",
            reply_markup=back_to_menu_keyboard()
        )
    else:
        bot.send_message(
            message.chat.id,
            get_default_response(),
            reply_markup=main_menu_keyboard()
        )

# ===== START BOT =====

if __name__ == "__main__":
    print("🤖 AI Agents Hub Support Bot v2 starting...")
    print(f"Bot Token: {BOT_TOKEN[:10]}...")
    
    # Verify bot
    try:
        me = bot.get_me()
        print(f"✅ Bot verified: {me.first_name} (@{me.username})")
    except Exception as e:
        print(f"❌ Bot verification failed: {e}")
        exit(1)
    
    # Clear pending updates
    bot.infinity_polling(timeout=60, long_polling_timeout=60)
