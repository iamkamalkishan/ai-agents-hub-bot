#!/usr/bin/env python3
"""AI Agents Hub - Telegram Support Bot v3 (with Payment System)"""

import telebot
import json
import os
import time
import random
import string
from datetime import datetime

# Bot Configuration
BOT_TOKEN = "8900119486:AAEw4tW9riVPLYBWzlUWKM3J3bMCxkiJ9l8"
ADMIN_CHAT_ID = 928948673  # Your Telegram user ID
UPI_ID = "7004384886@kotakbank"
PAYMENT_IMAGES_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "payment_images")
bot = telebot.TeleBot(BOT_TOKEN, parse_mode="HTML")

# Data storage
DATA_DIR = os.path.expanduser("~/.hermes/data/aiagents")
os.makedirs(DATA_DIR, exist_ok=True)
LEADS_FILE = os.path.join(DATA_DIR, "leads.json")
ORDERS_FILE = os.path.join(DATA_DIR, "orders.json")

# User states for conversation flow
user_states = {}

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

def generate_order_id():
    """Generate unique order ID"""
    return "ORD-" + ''.join(random.choices(string.digits, k=6))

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
    },
    "salon": {
        "name": "💇‍♂️ Salon Booking Bot",
        "desc": "Salon/spa ke liye automated appointment booking system.",
        "features": ["Customer Self-Service Booking", "Service & Price Management", "Automatic Reminders", "Owner Dashboard"],
        "onetime": 999,
        "monthly": 149,
        "emoji": "💇‍♂️"
    },
    "shop": {
        "name": "🏪 Shop Order Bot",
        "desc": "Local shop ke liye order management system.",
        "features": ["Product Catalog", "Cart & Checkout", "Order Management", "Delivery Tracking"],
        "onetime": 799,
        "monthly": 129,
        "emoji": "🏪"
    },
    "restaurant": {
        "name": "🍽️ Restaurant Bot",
        "desc": "Restaurant ke liye food ordering bot.",
        "features": ["Menu Browsing", "Delivery & Pickup", "Order Status Updates", "Real-Time Notifications"],
        "onetime": 999,
        "monthly": 149,
        "emoji": "🍽️"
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
        telebot.types.InlineKeyboardButton("💇‍♂️ Salon Booking", callback_data="prod_salon"),
        telebot.types.InlineKeyboardButton("🏪 Shop Order", callback_data="prod_shop"),
        telebot.types.InlineKeyboardButton("🍽️ Restaurant", callback_data="prod_restaurant"),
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

def payment_keyboard(order_id):
    markup = telebot.types.InlineKeyboardMarkup(row_width=1)
    markup.add(
        telebot.types.InlineKeyboardButton("✅ I've Paid — Send Screenshot", callback_data=f"paid_{order_id}"),
        telebot.types.InlineKeyboardButton("❌ Cancel Order", callback_data=f"cancel_{order_id}"),
    )
    return markup

def admin_confirm_keyboard(order_id):
    markup = telebot.types.InlineKeyboardMarkup(row_width=2)
    markup.add(
        telebot.types.InlineKeyboardButton("✅ Confirm", callback_data=f"confirm_{order_id}"),
        telebot.types.InlineKeyboardButton("❌ Reject", callback_data=f"reject_{order_id}"),
    )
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
• Salon, Shop & Restaurant Bots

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

💇‍♂️ <b>Salon Booking Bot</b> — ₹999
🏪 <b>Shop Order Bot</b> — ₹799
🍽️ <b>Restaurant Bot</b> — ₹999

👆 <b>Upar ke button pe click karo</b> ya product ka naam bhejo."""

def get_pricing_onetime():
    return """💰 <b>ONE-TIME PRICING</b>

💬 Customer Support Bot — <b>₹1,999</b>
📊 Lead Generation Bot — <b>₹2,499</b>
✍️ Content Writer Bot — <b>₹999</b>
📢 WhatsApp Marketing Bot — <b>₹1,499</b>
🛒 Deals Bot — <b>₹799</b>
🎯 Social Media Bot — <b>₹1,299</b>

💇‍♂️ Salon Booking Bot — <b>₹999</b>
🏪 Shop Order Bot — <b>₹799</b>
🍽️ Restaurant Bot — <b>₹999</b>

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

💇‍♂️ Salon Booking Bot — <b>₹149/month</b>
🏪 Shop Order Bot — <b>₹129/month</b>
🍽️ Restaurant Bot — <b>₹149/month</b>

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

📱 <b>WhatsApp:</b> wa.me/917004384886
💬 <b>Telegram:</b> @awaaraladkaa
🌐 <b>Website:</b> aiagents.youthhosting.in

⏰ <b>Available:</b> 10 AM - 8 PM (Mon-Sat)

Koi sawal hai? Direct message karo!"""

def get_payment_instructions(order_id, product_id, plan_type):
    product = PRODUCTS[product_id]
    price = product['onetime'] if plan_type == 'onetime' else product['monthly']
    plan_label = "One-Time" if plan_type == 'onetime' else f"Monthly (₹{price}/mo)"
    
    return f"""💳 <b>PAYMENT INSTRUCTIONS</b>

📋 <b>Order ID:</b> <code>{order_id}</code>
🤖 <b>Product:</b> {product['name']}
💰 <b>Amount:</b> ₹{price}
📅 <b>Plan:</b> {plan_label}

<b>Step 1:</b> UPI pe pay karo:
<code>{UPI_ID}</code>

<b>Step 2:</b> Amount bhejo: <b>₹{price}</b>

<b>Step 3:</b> Ab <b>UTR Number</b> bhejo (12 digit)
UPI App → Transaction Details → UTR/Reference Number copy karo

<b>Step 4:</b> Screenshot bhejo

<b>Step 5:</b> Bot 24 hours mein deliver! ✅

⚠️ <b>Important:</b>
• UTR number sirf UPI app mein milta hai
• Screenshot ke baad UTR bhejna zaroori hai

📞 <b>Payment issue?</b> @awaaraladkaa se baat karo"""

def get_payment_image_path(product_id, plan_type):
    """Get payment image path for given product and plan"""
    filename = f"{product_id}_{plan_type}.png"
    path = os.path.join(PAYMENT_IMAGES_DIR, filename)
    return path if os.path.exists(path) else None

def send_payment_with_image(chat_id, order_id, product_id, plan_type):
    """Send payment instructions with image"""
    # Send payment image first
    img_path = get_payment_image_path(product_id, plan_type)
    if img_path:
        try:
            with open(img_path, 'rb') as photo:
                bot.send_photo(chat_id, photo, caption="💳 <b>Payment Reference</b>\n\nIs image mein UPI details hain — same way pe pay karo!", parse_mode="HTML")
        except Exception as e:
            print(f"Error sending payment image: {e}")
    
    # Send text instructions
    bot.send_message(
        chat_id,
        get_payment_instructions(order_id, product_id, plan_type),
        reply_markup=payment_keyboard(order_id)
    )

def get_order_status_prompt():
    return """📦 <b>ORDER STATUS</b>

Apna <b>Order ID</b> bhejo.

Example: <code>ORD-123456</code>"""

def get_default_response():
    return """🤔 <b>Samajh nahi aaya!</b>

Kuch bhi type karo ya <b>buttons use karo:</b>

🤖 Products — saare bots dekho
💰 Pricing — prices check karo
🛒 Order — bot kharido
🎮 Demo — live demo dekho
📞 Support — human se baat karo

Ya simply <b>/start</b> pe click karo!"""

# ===== LEAD & ORDER CAPTURE =====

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

def create_order(user, product_id, plan_type):
    order_id = generate_order_id()
    product = PRODUCTS[product_id]
    price = product['onetime'] if plan_type == 'onetime' else product['monthly']
    
    orders = load_json(ORDERS_FILE, {})
    orders[order_id] = {
        "user_id": user.id,
        "username": user.username or "",
        "first_name": user.first_name or "",
        "product_id": product_id,
        "plan_type": plan_type,
        "price": price,
        "status": "pending_payment",
        "created_at": datetime.now().isoformat()
    }
    save_json(ORDERS_FILE, orders)
    
    return order_id

def get_order_status(order_id):
    orders = load_json(ORDERS_FILE, {})
    return orders.get(order_id)

# ===== DEMO FUNCTIONS =====

def show_product_demo(chat_id, product_id):
    """Show live demo for specific product"""
    demos = {
        "support": {
            "title": "💬 Customer Support Bot Demo",
            "messages": [
                ("user", "Hello, I have a query about my order"),
                ("bot", "Namaste! 🙏 Main AI Support Bot hoon.\n\nAapka kya sawal hai? Main turant help karunga."),
                ("user", "Mera order nahi aa raha"),
                ("bot", "📋 Order status check karta hoon...\n\n✅ Aapka order #ORD-123456 dispatch ho gaya hai!\n📦 Expected delivery: 2 din mein\n\nKoi aur sawal? 😊"),
            ],
            "features": ["24/7 Auto Reply", "Order Tracking", "Multi-language Support"]
        },
        "leads": {
            "title": "📊 Lead Generation Bot Demo",
            "messages": [
                ("user", "Hi, I'm interested in your services"),
                ("bot", "Welcome! 🎯 Main Lead Gen Bot hoon.\n\nAapka naam kya hai?"),
                ("user", "Rahul from Delhi"),
                ("bot", "✅ Lead Captured!\n\n👤 Name: Rahul\n📍 Location: Delhi\n📊 Score: 85/100 (Hot Lead!)\n\nSales team ko alert bhej diya! 🚀"),
            ],
            "features": ["Auto Lead Capture", "Lead Scoring", "CRM Integration"]
        },
        "content": {
            "title": "✍️ Content Writer Bot Demo",
            "messages": [
                ("user", "Write a blog title for digital marketing"),
                ("bot", "✍️ Here are 5 SEO-optimized titles:\n\n1. Digital Marketing Secrets Nobody Told You\n2. How I Increased Sales 300% in 30 Days\n3. The Ultimate Guide to Digital Marketing 2026\n4. 7 Mistakes Killing Your Online Business\n5. Digital Marketing Made Simple (Beginner's Guide)\n\n📝 Full article bhi likh doon?"),
                ("user", "Yes, write article for #2"),
                ("bot", "✅ Article ready!\n\n📊 Word Count: 1,500\n🔍 SEO Score: 92/100\n🎯 Readability: Easy\n\nCopy ready hai — publish karo! 🚀"),
            ],
            "features": ["SEO Optimized", "Multi-format", "Bulk Generation"]
        },
        "whatsapp": {
            "title": "📢 WhatsApp Marketing Bot Demo",
            "messages": [
                ("user", "Send bulk messages to my customers"),
                ("bot", "📢 WhatsApp Marketing Bot\n\n✅ Campaign Setup:\n📱 Target: 500 contacts\n⏰ Schedule: Tomorrow 10 AM\n💬 Message: Ready!\n\n🚀 Campaign start kar doon?"),
                ("user", "Yes, start it!"),
                ("bot", "✅ Campaign Started!\n\n📊 Stats:\n📤 Sent: 487/500\n👀 Read: 312 (64%)\n💬 Replied: 45 (9%)\n\n📈 12 new leads mil gaye! 🎉"),
            ],
            "features": ["Bulk Messages", "Auto Follow-up", "Analytics"]
        },
        "deals": {
            "title": "🛒 Deals Bot Demo",
            "messages": [
                ("user", "Find best deals on electronics"),
                ("bot", "🛒 Top Deals Found!\n\n1️⃣ iPhone 15 - ₹54,999 (was ₹69,999) 🏷️ 21% OFF\n2️⃣ Samsung S24 - ₹49,999 (was ₹64,999) 🏷️ 23% OFF\n3️⃣ MacBook Air - ₹89,999 (was ₹99,999) 🏷️ 10% OFF\n\n⏰ Deals expire in 2 hours!\n\nKisi pe click karo toh direct buy page khulega! 🛍️"),
            ],
            "features": ["Auto Deal Finding", "Price Comparison", "Affiliate Links"]
        },
        "social": {
            "title": "🎯 Social Media Bot Demo",
            "messages": [
                ("user", "Create Instagram post for my business"),
                ("bot", "🎯 Social Media Post Ready!\n\n📸 Image: Designed ✅\n📝 Caption: Written ✅\n#️⃣ Hashtags: 15 optimized ✅\n⏰ Best Time: 7 PM today ✅\n\n📱 Platforms:\n✅ Instagram - Ready\n✅ Facebook - Ready\n✅ Twitter - Ready\n\n🚀 Post kar doon?"),
                ("user", "Yes, post it!"),
                ("bot", "✅ Posted Successfully!\n\n📊 Stats:\n👁️ Views: 1,234\n❤️ Likes: 89\n💬 Comments: 12\n🔄 Shares: 5\n\n📈 Engagement rate: 8.2% (Excellent!) 🎉"),
            ],
            "features": ["Auto Content", "Multi-platform", "Analytics"]
        },
        "salon": {
            "title": "💇‍♂️ Salon Booking Bot Demo",
            "messages": [
                ("user", "Book appointment for haircut"),
                ("bot", "💇‍♂️ Welcome to Salon Booking!\n\nAvailable slots:\n1️⃣ Today 2:00 PM\n2️⃣ Today 4:30 PM\n3️⃣ Tomorrow 11:00 AM\n\nKaunsa slot chahiye?"),
                ("user", "Today 2 PM"),
                ("bot", "✅ Booked!\n\n💇‍♂️ Service: Haircut\n⏰ Time: Today 2:00 PM\n💰 Price: ₹299\n\nConfirmation aapko 15 min pehle milega! 📱\n\nKoi aur sawal?"),
            ],
            "features": ["Instant Booking", "Slot Management", "Reminders"]
        },
        "shop": {
            "title": "🏪 Shop Order Bot Demo",
            "messages": [
                ("user", "Show me your products"),
                ("bot", "🏪 Welcome to Shop!\n\n🛍️ Products:\n1️⃣ T-Shirt — ₹499\n2️⃣ Jeans — ₹999\n3️⃣ Sneakers — ₹1,999\n\nKya lena hai?"),
                ("user", "1 T-Shirt"),
                ("bot", "✅ Added to cart!\n\n🛒 Cart:\n• T-Shirt × 1 = ₹499\n\n📦 Total: ₹499\n💳 Pay karein ya aur add karein?"),
                ("user", "Pay now"),
                ("bot", "✅ Order Placed!\n\n📦 Order #ORD-789\n🚚 Delivery: 3-5 days\n💰 Total: ₹499\n\nTracking link jaldi aayega! 📱"),
            ],
            "features": ["Product Catalog", "Cart System", "Order Tracking"]
        },
        "restaurant": {
            "title": "🍽️ Restaurant Bot Demo",
            "messages": [
                ("user", "I want to order food"),
                ("bot", "🍽️ Welcome to Restaurant!\n\n📋 Menu:\n1️⃣ Veg Biryani — ₹199\n2️⃣ Paneer Tikka — ₹249\n3️⃣ Butter Naan — ₹49\n4️⃣ Cold Drink — ₹40\n\nKya order karna hai?"),
                ("user", "1 Veg Biryani + 1 Cold Drink"),
                ("bot", "✅ Order Added!\n\n🍽️ Cart:\n• Veg Biryani × 1 = ₹199\n• Cold Drink × 1 = ₹40\n\n💰 Total: ₹239\n\n🏠 Delivery ya 🍴 Dine-in?"),
                ("user", "Delivery"),
                ("bot", "✅ Order Confirmed!\n\n📦 Order #FOOD-456\n⏰ ETA: 30-40 min\n💰 Total: ₹239\n\nLive tracking jaldi milega! 🛵"),
            ],
            "features": ["Menu Display", "Easy Ordering", "Live Tracking"]
        }
    }
    
    demo = demos.get(product_id)
    if not demo:
        bot.send_message(chat_id, "❌ Demo not found!")
        return
    
    # Send demo header
    bot.send_message(
        chat_id,
        f"🎮 <b>{demo['title']}</b>\n\n"
        f"<i>Ye live demo hai — real bot aise kaam karega:</i>\n\n"
        f"<b>Features:</b>\n" + "\n".join([f"✅ {f}" for f in demo['features']]),
        reply_markup=back_to_menu_keyboard()
    )
    
    # Send demo messages with delay
    import time
    for sender, text in demo["messages"]:
        time.sleep(1)
        if sender == "user":
            bot.send_message(chat_id, f"👤 <b>You:</b> {text}")
        else:
            bot.send_message(chat_id, f"🤖 <b>Bot:</b> {text}")
    
    # Send CTA
    time.sleep(1)
    markup = telebot.types.InlineKeyboardMarkup(row_width=1)
    markup.add(
        telebot.types.InlineKeyboardButton(f"🛒 Buy Now - ₹{PRODUCTS[product_id]['onetime']}", callback_data=f"buy_{product_id}_onetime"),
        telebot.types.InlineKeyboardButton(f"📅 Monthly - ₹{PRODUCTS[product_id]['monthly']}/mo", callback_data=f"buy_{product_id}_monthly"),
        telebot.types.InlineKeyboardButton("🏠 Main Menu", callback_data="main_menu"),
    )
    bot.send_message(
        chat_id,
        f"💡 <b>Impressed?</b> Ab apne business ke liye lagao!\n\n"
        f"💰 One-Time: ₹{PRODUCTS[product_id]['onetime']}\n"
        f"📅 Monthly: ₹{PRODUCTS[product_id]['monthly']}/month",
        reply_markup=markup
    )

# ===== HANDLERS =====

@bot.message_handler(commands=['start', 'help'])
def start_command(message):
    user = message.from_user
    capture_lead(user)
    
    # Check for deep link (demo or buy)
    text = message.text or ""
    parts = text.split()
    
    if len(parts) > 1:
        payload = parts[1]
        
        # Demo deep links: demo_support, demo_leads, etc.
        if payload.startswith("demo_"):
            product_id = payload.replace("demo_", "")
            if product_id in PRODUCTS:
                user_states[user.id] = {"state": "demo_mode", "product_id": product_id}
                show_product_demo(message.chat.id, product_id)
                return
        
        # Buy deep links: buy_support, buy_leads, buy_support_monthly, etc.
        if payload.startswith("buy_"):
            # Parse product_id and plan type
            buy_payload = payload.replace("buy_", "")
            if buy_payload.endswith("_monthly"):
                product_id = buy_payload.replace("_monthly", "")
                plan_type = "monthly"
            else:
                product_id = buy_payload
                plan_type = "onetime"
            if product_id in PRODUCTS:
                user_states[user.id] = {"state": "menu"}
                capture_lead(user, product_id)
                order_id = create_order(user, product_id, plan_type)
                user_states[user.id] = {
                    "state": "awaiting_payment",
                    "order_id": order_id,
                    "product_id": product_id
                }
                send_payment_with_image(message.chat.id, order_id, product_id, plan_type)
                return
    
    # Default: show main menu
    user_states[user.id] = {"state": "menu"}
    bot.send_message(
        message.chat.id,
        get_welcome_message(user.first_name),
        reply_markup=main_menu_keyboard()
    )

@bot.message_handler(func=lambda m: m.text == "🤖 Products")
def products_handler(message):
    user_states[message.from_user.id] = {"state": "menu"}
    bot.send_message(
        message.chat.id,
        get_products_message(),
        reply_markup=products_keyboard()
    )

@bot.message_handler(func=lambda m: m.text == "💰 Pricing")
def pricing_handler(message):
    user_states[message.from_user.id] = {"state": "menu"}
    markup = telebot.types.InlineKeyboardMarkup(row_width=2)
    markup.add(
        telebot.types.InlineKeyboardButton("💡 One-Time Plans", callback_data="pricing_onetime"),
        telebot.types.InlineKeyboardButton("📅 Monthly Plans", callback_data="pricing_monthly"),
    )
    markup.add(telebot.types.InlineKeyboardButton("🏠 Main Menu", callback_data="main_menu"))
    bot.send_message(
        message.chat.id,
        "💰 <b>Pricing Plan Choose Karo:</b>",
        reply_markup=markup
    )

@bot.message_handler(func=lambda m: m.text == "🛒 Order Now")
def order_handler(message):
    user_states[message.from_user.id] = {"state": "menu"}
    bot.send_message(
        message.chat.id,
        "🛒 <b>Konsa bot chahiye?</b>",
        reply_markup=products_keyboard()
    )

@bot.message_handler(func=lambda m: m.text == "📦 My Orders")
def orders_handler(message):
    user_id = message.from_user.id
    orders = load_json(ORDERS_FILE, {})
    user_orders = {k: v for k, v in orders.items() if v.get("user_id") == user_id}
    
    if not user_orders:
        bot.send_message(
            message.chat.id,
            "📦 <b>Koi order nahi mila!</b>\n\nOrder karne ke liye /start pe click karo.",
            reply_markup=back_to_menu_keyboard()
        )
        return
    
    text = "📦 <b>YOUR ORDERS:</b>\n\n"
    for oid, order in user_orders.items():
        status_emoji = {"pending_payment": "⏳", "pending_verification": "🔍", "confirmed": "✅", "delivered": "🚀", "rejected": "❌"}.get(order["status"], "❓")
        product = PRODUCTS.get(order["product_id"], {})
        text += f"<code>{oid}</code>\n"
        text += f"  🤖 {product.get('name', 'Unknown')}\n"
        text += f"  💰 ₹{order['price']}\n"
        text += f"  {status_emoji} {order['status'].replace('_', ' ').title()}\n\n"
    
    bot.send_message(message.chat.id, text, reply_markup=back_to_menu_keyboard())

@bot.message_handler(func=lambda m: m.text == "🎮 Live Demo")
def demo_handler(message):
    user_states[message.from_user.id] = {"state": "menu"}
    markup = telebot.types.InlineKeyboardMarkup(row_width=2)
    markup.add(
        telebot.types.InlineKeyboardButton("💬 Support Bot", callback_data="demo_support"),
        telebot.types.InlineKeyboardButton("📊 Lead Gen", callback_data="demo_leads"),
        telebot.types.InlineKeyboardButton("✍️ Content Writer", callback_data="demo_content"),
        telebot.types.InlineKeyboardButton("📢 WhatsApp", callback_data="demo_whatsapp"),
        telebot.types.InlineKeyboardButton("🛒 Deals Bot", callback_data="demo_deals"),
        telebot.types.InlineKeyboardButton("🎯 Social Media", callback_data="demo_social"),
        telebot.types.InlineKeyboardButton("💇‍♂️ Salon", callback_data="demo_salon"),
        telebot.types.InlineKeyboardButton("🏪 Shop", callback_data="demo_shop"),
        telebot.types.InlineKeyboardButton("🍽️ Restaurant", callback_data="demo_restaurant"),
    )
    markup.add(telebot.types.InlineKeyboardButton("🏠 Main Menu", callback_data="main_menu"))
    bot.send_message(
        message.chat.id,
        "🎮 <b>Kiska Demo Dekhna Hai?</b>\n\n"
        "Neeche kisi bhi product pe click karo — <b>live interactive demo</b> dikhega!\n\n"
        "Ye demo dikhayega ki bot kaise kaam karega. 👇",
        reply_markup=markup
    )

@bot.message_handler(func=lambda m: m.text == "📞 Support")
def support_handler(message):
    user_states[message.from_user.id] = {"state": "menu"}
    bot.send_message(
        message.chat.id,
        get_support_message(),
        reply_markup=back_to_menu_keyboard()
    )

# ===== CALLBACK HANDLERS =====

@bot.callback_query_handler(func=lambda call: call.data == "main_menu")
def callback_main_menu(call):
    user_states[call.from_user.id] = {"state": "menu"}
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
    order_id = create_order(call.from_user, product_id, plan_type)
    
    user_states[call.from_user.id] = {
        "state": "awaiting_payment",
        "order_id": order_id,
        "product_id": product_id
    }
    
    price = product['onetime'] if plan_type == 'onetime' else product['monthly']
    
    # Send payment image + instructions (new message instead of edit)
    send_payment_with_image(call.message.chat.id, order_id, product_id, plan_type)

@bot.callback_query_handler(func=lambda call: call.data.startswith("demo_"))
def callback_demo(call):
    product_id = call.data.replace("demo_", "")
    product = PRODUCTS.get(product_id)
    if not product:
        return
    
    # Delete the old message and show interactive demo
    bot.delete_message(call.message.chat.id, call.message.message_id)
    show_product_demo(call.message.chat.id, product_id)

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

# ===== PAYMENT HANDLERS =====

@bot.callback_query_handler(func=lambda call: call.data.startswith("paid_"))
def callback_paid(call):
    order_id = call.data.replace("paid_", "")
    order = get_order_status(order_id)
    
    if not order:
        bot.answer_callback_query(call.id, "❌ Order not found!")
        return
    
    user_states[call.from_user.id] = {
        "state": "awaiting_txn_id",
        "order_id": order_id
    }
    
    bot.edit_message_text(
        f"🔑 <b>UPI TRANSACTION ID BHEJO</b>\n\n"
        f"Order ID: <code>{order_id}</code>\n\n"
        f"Apne <b>UPI App</b> mein jao:\n"
        f"📱 Google Pay / PhonePe / Paytm\n"
        f"📋 Transaction details kholo\n"
        f"🔢 <b>UPI Transaction ID / Reference Number</b> copy karo\n\n"
        f"Ye <b>12-16 digit</b> ka number hota hai.\n"
        f"Example: <code>415812345678</code>\n\n"
        f"⚠️ Ye number screenshot mein nahi dikhta — sirf UPI app mein milta hai!",
        call.message.chat.id,
        call.message.message_id
    )

@bot.callback_query_handler(func=lambda call: call.data.startswith("cancel_"))
def callback_cancel(call):
    order_id = call.data.replace("cancel_", "")
    orders = load_json(ORDERS_FILE, {})
    
    if order_id in orders:
        orders[order_id]["status"] = "cancelled"
        save_json(ORDERS_FILE, orders)
    
    user_states[call.from_user.id] = {"state": "menu"}
    
    bot.edit_message_text(
        "❌ <b>Order cancelled!</b>\n\nKoi baat nahi. Jab ready ho toh wapas order karo.",
        call.message.chat.id,
        call.message.message_id,
        reply_markup=back_to_menu_keyboard()
    )

@bot.callback_query_handler(func=lambda call: call.data.startswith("confirm_"))
def callback_confirm(call):
    """Admin confirms payment"""
    if call.from_user.id != ADMIN_CHAT_ID:
        bot.answer_callback_query(call.id, "❌ Only admin can confirm!")
        return
    
    order_id = call.data.replace("confirm_", "")
    orders = load_json(ORDERS_FILE, {})
    
    if order_id not in orders:
        bot.answer_callback_query(call.id, "❌ Order not found!")
        return
    
    order = orders[order_id]
    order["status"] = "confirmed"
    order["confirmed_at"] = datetime.now().isoformat()
    save_json(ORDERS_FILE, orders)
    
    # Notify user
    product = PRODUCTS.get(order["product_id"], {})
    try:
        bot.send_message(
            order["user_id"],
            f"""✅ <b>PAYMENT CONFIRMED!</b>

📋 Order ID: <code>{order_id}</code>
🤖 Product: {product.get('name', 'Unknown')}
💰 Amount: ₹{order['price']}

<b>Next Steps:</b>
1️⃣ Bot setup karne ke liye @awaaraladkaa se baat karo
2️⃣ 24 hours mein bot deliver hoga
3️⃣ Delivery ke baath feedback dena! 🙏

Shukriya! 🎉""",
            reply_markup=back_to_menu_keyboard()
        )
    except:
        pass
    
    bot.edit_message_text(
        f"""✅ <b>ORDER CONFIRMED</b>

Order ID: <code>{order_id}</code>
User: @{order.get('username', 'N/A')}
Product: {product.get('name', 'Unknown')}
Amount: ₹{order['price']}

✅ User ko notification bhej diya!""",
        call.message.chat.id,
        call.message.message_id
    )

@bot.callback_query_handler(func=lambda call: call.data.startswith("reject_"))
def callback_reject(call):
    """Admin rejects payment"""
    if call.from_user.id != ADMIN_CHAT_ID:
        bot.answer_callback_query(call.id, "❌ Only admin can reject!")
        return
    
    order_id = call.data.replace("reject_", "")
    orders = load_json(ORDERS_FILE, {})
    
    if order_id not in orders:
        bot.answer_callback_query(call.id, "❌ Order not found!")
        return
    
    order = orders[order_id]
    order["status"] = "rejected"
    order["rejected_at"] = datetime.now().isoformat()
    save_json(ORDERS_FILE, orders)
    
    # Notify user
    try:
        bot.send_message(
            order["user_id"],
            f"""❌ <b>PAYMENT NOT VERIFIED</b>

Order ID: <code>{order_id}</code>

Aapka payment verify nahi ho paya. 

<b>Kya karein:</b>
1️⃣ Screenshot clear hai? Dobara bhejo
2️⃣ Amount sahi hai? ₹{order['price']} exact hona chahiye
3️⃣ Order ID mention kiya?

Ya @awaaraladkaa se baat karo.""",
            reply_markup=back_to_menu_keyboard()
        )
    except:
        pass
    
    bot.edit_message_text(
        f"""❌ <b>ORDER REJECTED</b>

Order ID: <code>{order_id}</code>
User: @{order.get('username', 'N/A')}

✅ User ko notification bhej diya!""",
        call.message.chat.id,
        call.message.message_id
    )

# ===== TRANSACTION ID HANDLER =====

@bot.message_handler(func=lambda m: user_states.get(m.from_user.id, {}).get("state") == "awaiting_txn_id")
def handle_txn_id(message):
    user_id = message.from_user.id
    state = user_states.get(user_id, {})
    order_id = state.get("order_id")
    
    txn_id = message.text.strip()
    
    # Validate transaction ID (should be 6-16 digits)
    if not txn_id.isdigit() or len(txn_id) < 6:
        bot.send_message(
            message.chat.id,
            "❌ <b>Galat Transaction ID!</b>\n\n"
            "Ye <b>6-16 digit</b> ka number hona chahiye.\n"
            "UPI App mein Transaction Details mein dikhta hai.\n\n"
            "Dobara bhejo:",
        )
        return
    
    # Save txn_id in user states
    user_states[user_id] = {
        "state": "awaiting_screenshot",
        "order_id": order_id,
        "txn_id": txn_id
    }
    
    # Also save in orders
    orders = load_json(ORDERS_FILE, {})
    if order_id in orders:
        orders[order_id]["txn_id"] = txn_id
        save_json(ORDERS_FILE, orders)
    
    bot.send_message(
        message.chat.id,
        f"✅ <b>Transaction ID received!</b>\n\n"
        f"🔑 TXN ID: <code>{txn_id}</code>\n\n"
        f"📸 Ab apna <b>payment screenshot</b> bhejo.\n\n"
        f"Screenshot mein dikhna chahiye:\n"
        f"✅ UPI ID (jisko pay kiya)\n"
        f"✅ Amount\n"
        f"✅ Date/Time",
    )

# ===== PHOTO HANDLER (Payment Screenshots) =====

@bot.message_handler(content_types=['photo'])
def handle_photo(message):
    user_id = message.from_user.id
    state = user_states.get(user_id, {})
    
    if state.get("state") != "awaiting_screenshot":
        bot.send_message(
            message.chat.id,
            "📸 Screenshot mila! But abhi koi order pending nahi hai.\n\nOrder karne ke liye /start pe click karo.",
            reply_markup=back_to_menu_keyboard()
        )
        return
    
    order_id = state.get("order_id")
    order = get_order_status(order_id)
    
    if not order:
        bot.send_message(message.chat.id, "❌ Order not found!")
        return
    
    # Update order status
    orders = load_json(ORDERS_FILE, {})
    if order_id in orders:
        orders[order_id]["status"] = "pending_verification"
        orders[order_id]["screenshot_sent_at"] = datetime.now().isoformat()
        save_json(ORDERS_FILE, orders)
    
    # Forward screenshot to admin
    product = PRODUCTS.get(order["product_id"], {})
    plan_label = "One-Time" if order['plan_type'] == 'onetime' else f"Monthly (₹{order['price']}/mo)"
    username = order.get('username', '')
    user_display = f"@{username}" if username else f"ID: {order['user_id']}"
    txn_id = order.get('txn_id', 'N/A')
    admin_text = f"""📸 <b>PAYMENT SCREENSHOT</b>

📋 Order ID: <code>{order_id}</code>
👤 User: {user_display}
🤖 Product: {product.get('name', 'Unknown')}
💰 Amount: ₹{order['price']}
📅 Plan: {plan_label}
🔑 TXN ID: <code>{txn_id}</code>

⏰ Screenshot received at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"""
    
    # Forward photo to admin
    try:
        bot.forward_message(ADMIN_CHAT_ID, message.chat.id, message.message_id)
        bot.send_message(
            ADMIN_CHAT_ID,
            admin_text,
            reply_markup=admin_confirm_keyboard(order_id)
        )
    except Exception as e:
        print(f"Error forwarding to admin: {e}")
    
    # Notify user
    user_states[user_id] = {"state": "menu"}
    bot.send_message(
        message.chat.id,
        f"""📸 <b>SCREENSHOT RECEIVED!</b>

📋 Order ID: <code>{order_id}</code>

✅ Screenshot admin ko bhej diya.
🔍 Verification 1-2 hours mein hoga.

⏳ <b>Status:</b> Pending Verification

Koi sawal? @awaaraladkaa se baat karo.""",
        reply_markup=back_to_menu_keyboard()
    )

# ===== TEXT MESSAGE HANDLER (for order ID input) =====

@bot.message_handler(func=lambda message: True)
def default_handler(message):
    text = message.text.lower().strip() if message.text else ""
    user_id = message.from_user.id
    state = user_states.get(user_id, {})
    
    # Check if user is entering order ID
    if state.get("state") == "awaiting_order_id" or text.startswith("ord-"):
        order_id = text.upper() if text.startswith("ord-") else text.upper()
        order = get_order_status(order_id)
        
        if order and order.get("user_id") == user_id:
            product = PRODUCTS.get(order["product_id"], {})
            status_emoji = {"pending_payment": "⏳", "pending_verification": "🔍", "confirmed": "✅", "delivered": "🚀", "rejected": "❌", "cancelled": "🚫"}.get(order["status"], "❓")
            
            text_msg = f"""📦 <b>ORDER DETAILS</b>

📋 Order ID: <code>{order_id}</code>
🤖 Product: {product.get('name', 'Unknown')}
💰 Amount: ₹{order['price']}
📅 Plan: {order['plan_type'].title()}
{status_emoji} Status: {order['status'].replace('_', ' ').title()}
📅 Ordered: {order.get('created_at', 'N/A')[:10]}"""
            
            if order["status"] == "pending_payment":
                text_msg += f"\n\n💳 <b>Pay karo:</b> {UPI_ID}"
            
            bot.send_message(message.chat.id, text_msg, reply_markup=back_to_menu_keyboard())
        else:
            bot.send_message(
                message.chat.id,
                "❌ <b>Order not found!</b>\n\nSahi Order ID dalo ya /start se naya order karo.",
                reply_markup=back_to_menu_keyboard()
            )
        return
    
    # Quick keyword matching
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
        markup = telebot.types.InlineKeyboardMarkup(row_width=2)
        markup.add(
            telebot.types.InlineKeyboardButton("💡 One-Time Plans", callback_data="pricing_onetime"),
            telebot.types.InlineKeyboardButton("📅 Monthly Plans", callback_data="pricing_monthly"),
        )
        markup.add(telebot.types.InlineKeyboardButton("🏠 Main Menu", callback_data="main_menu"))
        bot.send_message(
            message.chat.id,
            "💰 <b>Pricing Plan Choose Karo:</b>",
            reply_markup=markup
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
        user_states[user_id] = {"state": "awaiting_order_id"}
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
    print("🤖 AI Agents Hub Support Bot v3 starting...")
    print(f"Bot Token: {BOT_TOKEN[:10]}...")
    print(f"Admin ID: {ADMIN_CHAT_ID}")
    
    # Verify bot
    try:
        me = bot.get_me()
        print(f"✅ Bot verified: {me.first_name} (@{me.username})")
    except Exception as e:
        print(f"❌ Bot verification failed: {e}")
        exit(1)
    
    # Clear pending updates
    try:
        bot.infinity_polling(timeout=60, long_polling_timeout=60)
    except KeyboardInterrupt:
        print("\n🛑 Bot stopped by user")
    except Exception as e:
        print(f"❌ Error: {e}")
