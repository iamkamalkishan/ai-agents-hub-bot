#!/usr/bin/env python3
"""
=============================================================================
  Customer Support Bot for Telegram
=============================================================================
  Production-ready customer support bot with FAQ, lead capture, order tracking,
  ticket system, multi-language support, and admin panel.

  Features:
    - Auto-reply FAQ system (10+ entries for e-commerce)
    - Lead capture (name/email/phone) persisted to leads.json
    - Order tracking via order ID lookup from orders.json
    - Ticket system: user creates → gets ticket ID → admin notified → reply/close
    - Multi-language support (English / Hindi)
    - Admin panel: view tickets, reply, close, view leads
    - 24/7 auto-response with inline keyboard navigation
    - JSON-based data persistence (leads, orders, tickets, user states)
    - Proper error handling, logging, and graceful shutdown

  Requirements:
    pip install pyTelegramBotAPI

  Setup:
    1. Set BOT_TOKEN and ADMIN_ID in the CONFIG section below
    2. (Optional) Populate orders.json with sample order data
    3. Run: python support_bot.py
=============================================================================
"""

import os
import sys
import json
import logging
import signal
import threading
from datetime import datetime
from typing import Dict, Any, Optional

try:
    import telebot
    from telebot import types
except ImportError:
    print("ERROR: pyTelegramBotAPI not installed. Run: pip install pyTelegramBotAPI")
    sys.exit(1)

# =============================================================================
# CONFIGURATION
# =============================================================================

BOT_TOKEN = 'YOUR_BOT_TOKEN_HERE'       # <-- Replace with your Telegram Bot Token
ADMIN_ID = 123456789                     # <-- Replace with your Telegram User ID

# Data directory for JSON persistence
DATA_DIR = os.path.expanduser('~/.hermes/data/support_bot')
os.makedirs(DATA_DIR, exist_ok=True)

# =============================================================================
# LOGGING SETUP
# =============================================================================

LOG_FORMAT = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
LOG_FILE = os.path.join(DATA_DIR, 'support_bot.log')

logging.basicConfig(
    level=logging.INFO,
    format=LOG_FORMAT,
    handlers=[
        logging.FileHandler(LOG_FILE, encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger('SupportBot')

# =============================================================================
# FAQ DATABASE (10+ entries for a generic e-commerce business)
# =============================================================================

FAQ_DATABASE = {
    "en": {
        "shipping_time": {
            "question": "📦 How long does shipping take?",
            "answer": (
                "Standard shipping takes 3-5 business days within India.\n"
                "Express shipping takes 1-2 business days.\n"
                "International orders take 7-14 business days.\n\n"
                "You'll receive a tracking number via email once your order ships."
            )
        },
        "return_policy": {
            "question": "🔄 What is your return policy?",
            "answer": (
                "We offer a 30-day return policy on most items.\n"
                "Items must be unused and in original packaging.\n"
                "To initiate a return, contact us with your order ID.\n\n"
                "Note: Perishable goods and personalized items are non-returnable."
            )
        },
        "payment_methods": {
            "question": "💳 What payment methods do you accept?",
            "answer": (
                "We accept the following payment methods:\n"
                "• UPI (Google Pay, PhonePe, Paytm)\n"
                "• Credit/Debit Cards (Visa, Mastercard, RuPay)\n"
                "• Net Banking\n"
                "• Wallets (Paytm, Amazon Pay)\n"
                "• Cash on Delivery (COD) for orders under ₹5000"
            )
        },
        "track_order": {
            "question": "📍 How can I track my order?",
            "answer": (
                "You can track your order using the Order Tracking feature in this bot.\n"
                "Just click '📦 Track Order' in the menu and enter your Order ID.\n\n"
                "You can also track via the tracking link sent to your email."
            )
        },
        "cancellation": {
            "question": "❌ How do I cancel my order?",
            "answer": (
                "You can cancel your order within 2 hours of placing it.\n"
                "After that, cancellation may not be possible if the item has shipped.\n\n"
                "To cancel:\n"
                "1. Use the Order Tracking feature with your Order ID\n"
                "2. Or contact our support with your Order ID\n\n"
                "Refund for cancelled orders is processed within 5-7 business days."
            )
        },
        "contact_support": {
            "question": "📞 How do I contact human support?",
            "answer": (
                "You can reach our support team through:\n"
                "• This Telegram Bot: Create a Ticket (option in menu)\n"
                "• Email: support@yourstore.com\n"
                "• Phone: +91-1800-123-4567 (Mon-Sat, 10AM-6PM IST)\n\n"
                "For urgent issues, we recommend creating a ticket through this bot "
                "for fastest response."
            )
        },
        "account_help": {
            "question": "👤 I need help with my account",
            "answer": (
                "For account-related issues:\n"
                "• Password Reset: Visit our website and click 'Forgot Password'\n"
                "• Profile Update: Go to My Account → Edit Profile\n"
                "• Delete Account: Email us at privacy@yourstore.com\n\n"
                "If you're locked out, create a ticket and we'll help you regain access."
            )
        },
        "discount_codes": {
            "question": "🎉 How do I use a discount code?",
            "answer": (
                "To apply a discount code:\n"
                "1. Add items to your cart\n"
                "2. Go to checkout\n"
                "3. Enter your code in the 'Discount Code' field\n"
                "4. Click 'Apply'\n\n"
                "Note: Only one code can be used per order.\n"
                "Codes cannot be combined with other offers unless specified."
            )
        },
        "bulk_orders": {
            "question": "📦 Do you offer bulk/corporate orders?",
            "answer": (
                "Yes! We offer special pricing for bulk and corporate orders.\n\n"
                "• Orders of 10+ units: 10% discount\n"
                "• Orders of 50+ units: 15% discount\n"
                "• Orders of 100+ units: Custom pricing\n\n"
                "For bulk inquiries, create a ticket or email orders@yourstore.com "
                "with your requirements."
            )
        },
        "warranty": {
            "question": "🛡️ What warranty do you offer?",
            "answer": (
                "Warranty varies by product category:\n\n"
                "• Electronics: 1 year manufacturer warranty\n"
                "• Accessories: 6 months warranty\n"
                "• Clothing: No warranty (30-day return)\n"
                "• Home & Kitchen: 1 year warranty\n\n"
                "To claim warranty, create a ticket with your order ID and issue details."
            )
        },
        "business_hours": {
            "question": "🕐 What are your business hours?",
            "answer": (
                "Our support team is available:\n"
                "• Monday - Saturday: 10:00 AM - 6:00 PM IST\n"
                "• Sunday: Closed\n\n"
                "This Telegram bot provides 24/7 automated support.\n"
                "Tickets created outside business hours will be addressed on the next working day."
            )
        }
    },
    "hi": {
        "shipping_time": {
            "question": "📦 शिपिंग में कितना समय लगता है?",
            "answer": (
                "भारत में मानक शिपिंग में 3-5 कार्य दिवस लगते हैं।\n"
                "एक्सप्रेस शिपिंग में 1-2 कार्य दिवस लगते हैं।\n"
                "अंतरराष्ट्रीय ऑर्डर में 7-14 कार्य दिवस लगते हैं।\n\n"
                "आपका ऑर्डर शिप होने के बाद आपको ईमेल पर ट्रैकिंग नंबर मिलेगा।"
            )
        },
        "return_policy": {
            "question": "🔄 आपकी रिटर्न पॉलिसी क्या है?",
            "answer": (
                "हम अधिकांश वस्तुओं पर 30 दिन की रिटर्न पॉलिसी प्रदान करते हैं।\n"
                "वस्तुएं अप्रयुक्त और मूल पैकेजिंग में होनी चाहिए।\n"
                "रिटर्न शुरू करने के लिए, अपने ऑर्डर ID के साथ हमसे संपर्क करें।\n\n"
                "नोट: खराब होने वाले सामान और व्यक्तिगत वस्तुएं वापस नहीं की जा सकतीं।"
            )
        },
        "payment_methods": {
            "question": "💳 आप कौन से भुगतान तरीके स्वीकार करते हैं?",
            "answer": (
                "हम निम्नलिखित भुगतान तरीके स्वीकार करते हैं:\n"
                "• UPI (Google Pay, PhonePe, Paytm)\n"
                "• क्रेडिट/डेबिट कार्ड (Visa, Mastercard, RuPay)\n"
                "• नेट बैंकिंग\n"
                "• वॉलेट (Paytm, Amazon Pay)\n"
                "• ₹5000 से कम के ऑर्डर के लिए कैश ऑन डिलीवरी (COD)"
            )
        },
        "track_order": {
            "question": "📍 मैं अपना ऑर्डर कैसे ट्रैक कर सकता हूँ?",
            "answer": (
                "आप इस बॉट में ऑर्डर ट्रैकिंग फीचर का उपयोग करके अपना ऑर्डर ट्रैक कर सकते हैं।\n"
                "मेनू में '📦 Track Order' पर क्लिक करें और अपना Order ID दर्ज करें।\n\n"
                "आप अपने ईमेल पर भेजे गए ट्रैकिंग लिंक के माध्यम से भी ट्रैक कर सकते हैं।"
            )
        },
        "cancellation": {
            "question": "❌ मैं अपना ऑर्डर कैसे रद्द करूँ?",
            "answer": (
                "आप ऑर्डर देने के 2 घंटे के भीतर रद्द कर सकते हैं।\n"
                "उसके बाद, अगर सामान शिप हो चुका है तो रद्द करना संभव नहीं हो सकता।\n\n"
                "रद्द करने के लिए:\n"
                "1. अपने Order ID से ऑर्डर ट्रैकिंग फीचर का उपयोग करें\n"
                "2. या अपने Order ID के साथ हमारे सपोर्ट से संपर्क करें\n\n"
                "रद्द किए गए ऑर्डर का रिफंड 5-7 कार्य दिवसों में प्रोसेस होता है।"
            )
        },
        "contact_support": {
            "question": "📞 मैं मानव सपोर्ट से कैसे संपर्क करूँ?",
            "answer": (
                "आप हमारी सपोर्ट टीम से इन तरीकों से संपर्क कर सकते हैं:\n"
                "• इस Telegram बॉट: टिकट बनाएं (मेनू में विकल्प)\n"
                "• ईमेल: support@yourstore.com\n"
                "• फ़ोन: +91-1800-123-4567 (Mon-Sat, 10AM-6PM IST)\n\n"
                "तत्काल समस्याओं के लिए, हम इस बॉट के माध्यम से टिकट बनाने की सलाह देते हैं।"
            )
        },
        "account_help": {
            "question": "👤 मुझे अपने खाते में मदद चाहिए",
            "answer": (
                "खाते से संबंधित समस्याओं के लिए:\n"
                "• पासवर्ड रीसेट: हमारी वेबसाइट पर जाएं और 'Forgot Password' पर क्लिक करें\n"
                "• प्रोफ़ाइल अपडेट: My Account → Edit Profile पर जाएं\n"
                "• खाता हटाना: हमें privacy@yourstore.com पर ईमेल करें\n\n"
                "अगर आप लॉक आउट हो गए हैं, तो एक टिकट बनाएं और हम आपकी मदद करेंगे।"
            )
        },
        "discount_codes": {
            "question": "🎉 मैं डिस्काउंट कोड का उपयोग कैसे करूँ?",
            "answer": (
                "डिस्काउंट कोड लागू करने के लिए:\n"
                "1. अपने कार्ट में आइटम जोड़ें\n"
                "2. चेकआउट पर जाएं\n"
                "3. 'Discount Code' फ़ील्ड में अपना कोड दर्ज करें\n"
                "4. 'Apply' पर क्लिक करें\n\n"
                "नोट: प्रति ऑर्डर केवल एक कोड का उपयोग किया जा सकता है।\n"
                "जब तक निर्दिष्ट न हो, कोड अन्य ऑफ़र के साथ संयोजित नहीं किए जा सकते।"
            )
        },
        "bulk_orders": {
            "question": "📦 क्या आप बल्क/कॉर्पोरेट ऑर्डर प्रदान करते हैं?",
            "answer": (
                "हाँ! हम बल्क और कॉर्पोरेट ऑर्डर के लिए विशेष मूल्य प्रदान करते हैं।\n\n"
                "• 10+ यूनिट के ऑर्डर: 10% छूट\n"
                "• 50+ यूनिट के ऑर्डर: 15% छूट\n"
                "• 100+ यूनिट के ऑर्डर: कस्टम मूल्य\n\n"
                "बल्क पूछताछ के लिए, एक टिकट बनाएं या orders@yourstore.com पर ईमेल करें।"
            )
        },
        "warranty": {
            "question": "🛡️ आप क्या वारंटी प्रदान करते हैं?",
            "answer": (
                "वारंटी उत्पाद श्रेणी के अनुसार भिन्न होती है:\n\n"
                "• इलेक्ट्रॉनिक्स: 1 साल निर्माता वारंटी\n"
                "• एक्सेसरीज: 6 महीने की वारंटी\n"
                "• कपड़े: कोई वारंटी नहीं (30-दिन रिटर्न)\n"
                "• होम और किचन: 1 साल वारंटी\n\n"
                "वारंटी का दावा करने के लिए, अपने Order ID और समस्या विवरण के साथ एक टिकट बनाएं।"
            )
        },
        "business_hours": {
            "question": "🕐 आपके व्यवसाय के घंटे क्या हैं?",
            "answer": (
                "हमारी सपोर्ट टीम उपलब्ध है:\n"
                "• सोमवार - शनिवार: सुबह 10:00 बजे - शाम 6:00 बजे IST\n"
                "• रविवार: बंद\n\n"
                "यह Telegram बॉट 24/7 स्वचालित सहायता प्रदान करता है।\n"
                "कार्य घंटों के बाहर बनाए गए टिकट अगले कार्य दिवस पर संबोधित किए जाएंगे।"
            )
        }
    }
}

# FAQ category keys for inline keyboard navigation
FAQ_CATEGORIES = [
    "shipping_time", "return_policy", "payment_methods", "track_order",
    "cancellation", "contact_support", "account_help", "discount_codes",
    "bulk_orders", "warranty", "business_hours"
]

# =============================================================================
# DATA PERSISTENCE - JSON file helpers
# =============================================================================

def _json_path(filename: str) -> str:
    return os.path.join(DATA_DIR, filename)


def load_json(filename: str, default=None):
    """Load data from a JSON file, returning default if file doesn't exist."""
    path = _json_path(filename)
    try:
        if os.path.exists(path):
            with open(path, 'r', encoding='utf-8') as f:
                return json.load(f)
    except (json.JSONDecodeError, IOError) as e:
        logger.error(f"Error loading {path}: {e}")
    return default if default is not None else {}


def save_json(filename: str, data):
    """Save data to a JSON file atomically (write temp + rename)."""
    path = _json_path(filename)
    tmp_path = path + '.tmp'
    try:
        with open(tmp_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        os.replace(tmp_path, path)
    except IOError as e:
        logger.error(f"Error saving {path}: {e}")


def load_leads() -> Dict[str, Any]:
    return load_json('leads.json', {})


def save_leads(leads: Dict[str, Any]):
    save_json('leads.json', leads)


def load_orders() -> Dict[str, Any]:
    return load_json('orders.json', {})


def load_tickets() -> Dict[str, Any]:
    return load_json('tickets.json', {})


def save_tickets(tickets: Dict[str, Any]):
    save_json('tickets.json', tickets)


def load_user_states() -> Dict[str, Any]:
    return load_json('user_states.json', {})


def save_user_states(states: Dict[str, Any]):
    save_json('user_states.json', states)


def load_user_lang() -> Dict[str, str]:
    return load_json('user_lang.json', {})


def save_user_lang(langs: Dict[str, str]):
    save_json('user_lang.json', langs)


# =============================================================================
# BOT INITIALIZATION
# =============================================================================

bot = telebot.TeleBot(BOT_TOKEN, parse_mode='HTML')

# In-memory caches (loaded from JSON on startup)
leads = load_leads()
orders = load_orders()
tickets = load_tickets()
user_states = load_user_states()
user_languages = load_user_lang()

# User states for lead capture flow
STATE_NONE = 'none'
STATE_WAITING_NAME = 'waiting_name'
STATE_WAITING_EMAIL = 'waiting_email'
STATE_WAITING_PHONE = 'waiting_phone'
STATE_WAITING_TICKET_DESC = 'waiting_ticket_desc'
STATE_WAITING_TICKET_REPLY = 'waiting_ticket_reply'  # admin replying
STATE_WAITING_ORDER_ID = 'waiting_order_id'

# Lock for thread-safe JSON writes
save_lock = threading.Lock()


def generate_ticket_id() -> str:
    """Generate a unique ticket ID like TKT-0001."""
    count = len(tickets) + 1
    return f"TKT-{count:04d}"


def get_user_state(user_id: int) -> str:
    return user_states.get(str(user_id), STATE_NONE)


def set_user_state(user_id: int, state: str):
    user_states[str(user_id)] = state
    with save_lock:
        save_user_states(user_states)


def get_user_lang(user_id: int) -> str:
    return user_languages.get(str(user_id), 'en')


def set_user_lang(user_id: int, lang: str):
    user_languages[str(user_id)] = lang
    with save_lock:
        save_user_lang(user_languages)


def t(user_id: int, key: str) -> str:
    """Translate a string for the given user's language."""
    lang = get_user_lang(user_id)
    translations = {
        'en': {
            'welcome': (
                "👋 <b>Welcome to Customer Support!</b>\n\n"
                "I'm here to help you with orders, returns, payments, and more.\n"
                "Choose an option below or just ask a question!"
            ),
            'select_language': "🌐 Please select your language / कृपया भाषा चुनें",
            'language_set_en': "✅ Language set to English.",
            'language_set_hi': "✅ भाषा हिंदी में सेट की गई।",
            'main_menu': "📋 <b>Main Menu</b>",
            'faq': "❓ Frequently Asked Questions",
            'track_order': "📦 Track Your Order",
            'create_ticket': "🎫 Create Support Ticket",
            'my_tickets': "📋 My Tickets",
            'contact_info': "📞 Contact Information",
            'ask_name': "👤 Please enter your <b>full name</b>:",
            'ask_email': "📧 Please enter your <b>email address</b>:",
            'ask_phone': "📱 Please enter your <b>phone number</b>:\n(e.g., +91 98765 43210)",
            'lead_saved': "✅ Thank you! Your information has been saved.\n\n📋 <b>Main Menu</b>",
            'ask_order_id': "📦 Please enter your <b>Order ID</b>\n(e.g., ORD-12345):",
            'order_found': "📦 <b>Order Details</b>",
            'order_not_found': "❌ Order not found. Please check your Order ID and try again.",
            'order_status': {
                'processing': '⏳ Processing',
                'shipped': '🚚 Shipped',
                'delivered': '✅ Delivered',
                'cancelled': '❌ Cancelled',
                'returned': '🔄 Returned'
            },
            'ask_ticket_desc': (
                "🎫 <b>Create a Support Ticket</b>\n\n"
                "Please describe your issue in detail:\n"
                "(Send /cancel to cancel)"
            ),
            'ticket_created': "✅ <b>Ticket Created!</b>\n\nTicket ID: <b>{ticket_id}</b>\n\nOur team will get back to you shortly.",
            'ticket_cancelled': "❌ Ticket creation cancelled.",
            'no_tickets': "📋 You don't have any open tickets.",
            'your_tickets': "📋 <b>Your Tickets</b>",
            'ticket_detail': "🎫 <b>Ticket {ticket_id}</b>",
            'ticket_status_open': '🟢 Open',
            'ticket_status_replied': '💬 Replied',
            'ticket_status_closed': '🔴 Closed',
            'admin_panel': "🔧 <b>Admin Panel</b>",
            'admin_view_tickets': "📋 View All Tickets",
            'admin_view_leads': "👥 View Leads",
            'admin_no_tickets': "📋 No open tickets at the moment.",
            'admin_all_tickets': "📋 <b>All Tickets</b>",
            'admin_ticket_detail': "🎫 <b>Ticket {ticket_id}</b>\n👤 User: {user_id}\n📝 {desc}\n⏰ {time}",
            'admin_reply_prompt': "💬 Enter your reply to ticket {ticket_id}:",
            'admin_reply_sent': "✅ Reply sent to user for ticket {ticket_id}.",
            'admin_close_ticket': "🔒 Ticket {ticket_id} has been closed.",
            'admin_leads_list': "👥 <b>Leads ({count})</b>",
            'admin_lead_entry': "👤 {name}\n📧 {email}\n📱 {phone}\n⏰ {time}\n---",
            'admin_reply_to_ticket': "💬 Reply",
            'admin_close': "🔒 Close",
            'admin_back': "🔙 Back",
            'admin_ticket_replied': "💬 Ticket has been replied to. Status updated.",
            'admin_ticket_closed': "🔒 Ticket has been closed.",
            'error': "⚠️ An error occurred. Please try again later.",
            'cancelled': "❌ Action cancelled.",
            'back_to_menu': "🔙 Back to Menu",
            'admin_mode': "🔧 <b>Admin Mode</b>\nSelect an option:",
            'admin_ticket_user_reply': "💬 <b>User replied to {ticket_id}:</b>\n\n{reply}",
            'admin_notify': "🔔 <b>Admin Notification:</b> New ticket {ticket_id} from user {user_id}"
        },
        'hi': {
            'welcome': (
                "👋 <b>ग्राहक सहायता में आपका स्वागत है!</b>\n\n"
                "मैं ऑर्डर, रिटर्न, भुगतान और अन्य में आपकी मदद करने के लिए यहां हूं।\n"
                "नीचे एक विकल्प चुनें या बस एक सवाल पूछें!"
            ),
            'select_language': "🌐 कृपया भाषा चुनें",
            'language_set_en': "✅ भाषा English में सेट की गई।",
            'language_set_hi': "✅ भाषा हिंदी में सेट की गई।",
            'main_menu': "📋 <b>मुख्य मेनू</b>",
            'faq': "❓ अक्सर पूछे जाने वाले सवाल",
            'track_order': "📦 अपना ऑर्डर ट्रैक करें",
            'create_ticket': "🎫 सपोर्ट टिकट बनाएं",
            'my_tickets': "📋 मेरे टिकट",
            'contact_info': "📞 संपर्क जानकारी",
            'ask_name': "👤 कृपया अपना <b>पूरा नाम</b> दर्ज करें:",
            'ask_email': "📧 कृपया अपना <b>ईमेल पता</b> दर्ज करें:",
            'ask_phone': "📱 कृपया अपना <b>फ़ोन नंबर</b> दर्ज करें:\n(जैसे, +91 98765 43210)",
            'lead_saved': "✅ धन्यवाद! आपकी जानकारी सहेज दी गई है।\n\n📋 <b>मुख्य मेनू</b>",
            'ask_order_id': "📦 कृपया अपना <b>Order ID</b> दर्ज करें\n(जैसे, ORD-12345):",
            'order_found': "📦 <b>ऑर्डर विवरण</b>",
            'order_not_found': "❌ ऑर्डर नहीं मिला। कृपया अपना Order ID जांचें और फिर से प्रयास करें।",
            'order_status': {
                'processing': '⏳ प्रोसेसिंग',
                'shipped': '🚚 शिप किया गया',
                'delivered': '✅ डिलीवर हो गया',
                'cancelled': '❌ रद्द किया गया',
                'returned': '🔄 वापस किया गया'
            },
            'ask_ticket_desc': (
                "🎫 <b>सपोर्ट टिकट बनाएं</b>\n\n"
                "कृपया अपनी समस्या विस्तार में बताएं:\n"
                "(/cancel भेजकर रद्द करें)"
            ),
            'ticket_created': "✅ <b>टिकट बनाया गया!</b>\n\nटिकट ID: <b>{ticket_id}</b>\n\nहमारी टीम जल्द ही आपसे संपर्क करेगी।",
            'ticket_cancelled': "❌ टिकट बनाना रद्द किया गया।",
            'no_tickets': "📋 आपके पास कोई खुला टिकट नहीं है।",
            'your_tickets': "📋 <b>आपके टिकट</b>",
            'ticket_detail': "🎫 <b>टिकट {ticket_id}</b>",
            'ticket_status_open': '🟢 खुला',
            'ticket_status_replied': '💬 जवाब दिया',
            'ticket_status_closed': '🔴 बंद',
            'admin_panel': "🔧 <b>एडमिन पैनल</b>",
            'admin_view_tickets': "📋 सभी टिकट देखें",
            'admin_view_leads': "👥 लीड देखें",
            'admin_no_tickets': "📋 अभी कोई खुला टिकट नहीं है।",
            'admin_all_tickets': "📋 <b>सभी टिकट</b>",
            'admin_ticket_detail': "🎫 <b>टिकट {ticket_id}</b>\n👤 उपयोगकर्ता: {user_id}\n📝 {desc}\n⏰ {time}",
            'admin_reply_prompt': "💬 टिकट {ticket_id} का जवाब दर्ज करें:",
            'admin_reply_sent': "✅ टिकट {ticket_id} के लिए उपयोगकर्ता को जवाब भेजा गया।",
            'admin_close_ticket': "🔒 टिकट {ticket_id} बंद कर दिया गया।",
            'admin_leads_list': "👥 <b>लीड ({count})</b>",
            'admin_lead_entry': "👤 {name}\n📧 {email}\n📱 {phone}\n⏰ {time}\n---",
            'admin_reply_to_ticket': "💬 जवाब दें",
            'admin_close': "🔒 बंद करें",
            'admin_back': "🔙 वापस",
            'admin_ticket_replied': "💬 टिकट का जवाब दिया गया। स्थिति अपडेट की गई।",
            'admin_ticket_closed': "🔒 टिकट बंद कर दिया गया।",
            'error': "⚠️ एक त्रुटि हुई। कृपया बाद में फिर से प्रयास करें।",
            'cancelled': "❌ क्रिया रद्द की गई।",
            'back_to_menu': "🔙 मेनू पर वापस",
            'admin_mode': "🔧 <b>एडमिन मोड</b>\nएक विकल्प चुनें:",
            'admin_ticket_user_reply': "💬 <b>उपयोगकर्ता ने {ticket_id} का जवाब दिया:</b>\n\n{reply}",
            'admin_notify': "🔔 <b>एडमिन सूचना:</b> उपयोगकर्ता {user_id} से नया टिकट {ticket_id}"
        }
    }
    lang = get_user_lang(user_id)
    return translations.get(lang, translations['en']).get(key, key)


# =============================================================================
# SEED SAMPLE ORDERS (for demonstration - user can populate orders.json)
# =============================================================================

def seed_sample_orders():
    """Create sample order data if orders.json is empty."""
    if not orders:
        sample_orders = {
            "ORD-12345": {
                "status": "shipped",
                "item": "Wireless Bluetooth Earbuds",
                "price": "₹1,299",
                "date": "2026-07-28",
                "tracking": "TRK-9876543210",
                "delivery_eta": "2026-08-04"
            },
            "ORD-12346": {
                "status": "processing",
                "item": "Smart Watch Pro",
                "price": "₹3,499",
                "date": "2026-07-30",
                "tracking": None,
                "delivery_eta": "2026-08-06"
            },
            "ORD-12347": {
                "status": "delivered",
                "item": "Cotton T-Shirt (Pack of 3)",
                "price": "₹899",
                "date": "2026-07-20",
                "tracking": "TRK-1234567890",
                "delivery_eta": "2026-07-24"
            },
            "ORD-12348": {
                "status": "cancelled",
                "item": "USB-C Hub Adapter",
                "price": "₹699",
                "date": "2026-07-25",
                "tracking": None,
                "delivery_eta": None
            }
        }
        save_json('orders.json', sample_orders)
        logger.info("Sample orders seeded into orders.json")
        return sample_orders
    return orders


# =============================================================================
# KEYBOARD BUILDERS
# =============================================================================

def build_main_menu_keyboard(user_id: int):
    """Build the main menu inline keyboard."""
    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.add(
        types.InlineKeyboardButton(t(user_id, 'faq'), callback_data='faq'),
        types.InlineKeyboardButton(t(user_id, 'track_order'), callback_data='track_order'),
        types.InlineKeyboardButton(t(user_id, 'create_ticket'), callback_data='create_ticket'),
        types.InlineKeyboardButton(t(user_id, 'my_tickets'), callback_data='my_tickets'),
        types.InlineKeyboardButton(t(user_id, 'contact_info'), callback_data='contact_info'),
        types.InlineKeyboardButton("🌐 Language", callback_data='change_language'),
    )
    if user_id == ADMIN_ID:
        markup.add(
            types.InlineKeyboardButton("🔧 Admin Panel", callback_data='admin_panel')
        )
    return markup


def build_faq_keyboard(user_id: int):
    """Build FAQ category selection keyboard."""
    lang = get_user_lang(user_id)
    faq_db = FAQ_DATABASE.get(lang, FAQ_DATABASE['en'])
    markup = types.InlineKeyboardMarkup(row_width=1)
    buttons = []
    for cat in FAQ_CATEGORIES:
        if cat in faq_db:
            buttons.append(
                types.InlineKeyboardButton(faq_db[cat]['question'], callback_data=f'faq_{cat}')
            )
    # Add buttons in rows of 1 for readability
    for btn in buttons:
        markup.add(btn)
    markup.add(types.InlineKeyboardButton(t(user_id, 'back_to_menu'), callback_data='main_menu'))
    return markup


def build_admin_keyboard(user_id: int):
    """Build admin panel keyboard."""
    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.add(
        types.InlineKeyboardButton(t(user_id, 'admin_view_tickets'), callback_data='admin_tickets'),
        types.InlineKeyboardButton(t(user_id, 'admin_view_leads'), callback_data='admin_leads'),
    )
    markup.add(
        types.InlineKeyboardButton(t(user_id, 'back_to_menu'), callback_data='main_menu')
    )
    return markup


def build_ticket_action_keyboard(user_id: int, ticket_id: str, for_admin=False):
    """Build keyboard for individual ticket actions."""
    markup = types.InlineKeyboardMarkup(row_width=2)
    if for_admin:
        markup.add(
            types.InlineKeyboardButton(t(user_id, 'admin_reply_to_ticket'), callback_data=f'admin_reply_{ticket_id}'),
            types.InlineKeyboardButton(t(user_id, 'admin_close'), callback_data=f'admin_close_{ticket_id}'),
        )
    markup.add(
        types.InlineKeyboardButton(t(user_id, 'back_to_menu'), callback_data='main_menu')
    )
    return markup


# =============================================================================
# BOT HANDLERS - /start and /help
# =============================================================================

@bot.message_handler(commands=['start'])
def cmd_start(message):
    """Handle /start command - welcome user and offer language selection."""
    user_id = message.from_user.id
    logger.info(f"/start from user {user_id} ({message.from_user.username})")
    set_user_state(user_id, STATE_NONE)

    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.add(
        types.InlineKeyboardButton("English 🇬🇧", callback_data='lang_en'),
        types.InlineKeyboardButton("हिंदी 🇮🇳", callback_data='lang_hi'),
    )
    bot.send_message(
        user_id,
        t(user_id, 'select_language'),
        reply_markup=markup
    )


@bot.message_handler(commands=['help'])
def cmd_help(message):
    """Handle /help command - show usage instructions."""
    user_id = message.from_user.id
    help_text = (
        "🤖 <b>Customer Support Bot - Help</b>\n\n"
        "Commands:\n"
        "/start - Start the bot & select language\n"
        "/menu - Show main menu\n"
        "/help - Show this help message\n"
        "/track - Quick order tracking\n"
        "/ticket - Create a support ticket\n"
        "/cancel - Cancel current action\n"
        "/lang - Change language\n\n"
        "Features:\n"
        "• 📋 FAQ - Get instant answers\n"
        "• 📦 Order Tracking - Check order status\n"
        "• 🎫 Support Tickets - Get human help\n"
        "• 🌐 Multi-language - English & Hindi\n\n"
        "This bot is available 24/7!"
    )
    bot.send_message(user_id, help_text)


@bot.message_handler(commands=['menu'])
def cmd_menu(message):
    """Handle /menu command - show main menu."""
    user_id = message.from_user.id
    set_user_state(user_id, STATE_NONE)
    bot.send_message(
        user_id,
        t(user_id, 'main_menu'),
        reply_markup=build_main_menu_keyboard(user_id)
    )


@bot.message_handler(commands=['cancel'])
def cmd_cancel(message):
    """Handle /cancel - cancel any ongoing action."""
    user_id = message.from_user.id
    set_user_state(user_id, STATE_NONE)
    bot.send_message(user_id, t(user_id, 'cancelled'))


@bot.message_handler(commands=['lang'])
def cmd_lang(message):
    """Handle /lang - change language."""
    user_id = message.from_user.id
    set_user_state(user_id, STATE_NONE)
    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.add(
        types.InlineKeyboardButton("English 🇬🇧", callback_data='lang_en'),
        types.InlineKeyboardButton("हिंदी 🇮🇳", callback_data='lang_hi'),
    )
    bot.send_message(user_id, t(user_id, 'select_language'), reply_markup=markup)


@bot.message_handler(commands=['track'])
def cmd_track(message):
    """Handle /track - quick order tracking."""
    user_id = message.from_user.id
    set_user_state(user_id, STATE_WAITING_ORDER_ID)
    bot.send_message(user_id, t(user_id, 'ask_order_id'))


@bot.message_handler(commands=['ticket'])
def cmd_ticket(message):
    """Handle /ticket - create a support ticket."""
    user_id = message.from_user.id
    set_user_state(user_id, STATE_WAITING_TICKET_DESC)
    bot.send_message(user_id, t(user_id, 'ask_ticket_desc'))


# =============================================================================
# CALLBACK QUERY HANDLERS
# =============================================================================

@bot.callback_query_handler(func=lambda call: True)
def handle_callback(call):
    """Route all callback queries to appropriate handlers."""
    data = call.data
    user_id = call.from_user.id

    # --- Language selection ---
    if data == 'lang_en':
        set_user_lang(user_id, 'en')
        bot.edit_message_text(
            t(user_id, 'language_set_en'),
            user_id, call.message.message_id
        )
        bot.send_message(
            user_id,
            t(user_id, 'welcome'),
            reply_markup=build_main_menu_keyboard(user_id)
        )
        return

    if data == 'lang_hi':
        set_user_lang(user_id, 'hi')
        bot.edit_message_text(
            t(user_id, 'language_set_hi'),
            user_id, call.message.message_id
        )
        bot.send_message(
            user_id,
            t(user_id, 'welcome'),
            reply_markup=build_main_menu_keyboard(user_id)
        )
        return

    # --- Main menu ---
    if data == 'main_menu':
        set_user_state(user_id, STATE_NONE)
        try:
            bot.edit_message_text(
                t(user_id, 'main_menu'),
                user_id, call.message.message_id,
                reply_markup=build_main_menu_keyboard(user_id)
            )
        except Exception:
            bot.send_message(
                user_id,
                t(user_id, 'main_menu'),
                reply_markup=build_main_menu_keyboard(user_id)
            )
        return

    # --- FAQ ---
    if data == 'faq':
        try:
            bot.edit_message_text(
                t(user_id, 'faq'),
                user_id, call.message.message_id,
                reply_markup=build_faq_keyboard(user_id)
            )
        except Exception:
            bot.send_message(
                user_id,
                t(user_id, 'faq'),
                reply_markup=build_faq_keyboard(user_id)
            )
        return

    if data.startswith('faq_'):
        cat = data[4:]  # Remove 'faq_' prefix
        lang = get_user_lang(user_id)
        faq_db = FAQ_DATABASE.get(lang, FAQ_DATABASE['en'])
        if cat in faq_db:
            entry = faq_db[cat]
            text = f"{entry['question']}\n\n{entry['answer']}"
        else:
            text = "❌ FAQ entry not found."
        try:
            bot.edit_message_text(
                text, user_id, call.message.message_id,
                reply_markup=build_faq_keyboard(user_id)
            )
        except Exception:
            bot.send_message(text, user_id, reply_markup=build_faq_keyboard(user_id))
        return

    # --- Order tracking ---
    if data == 'track_order':
        set_user_state(user_id, STATE_WAITING_ORDER_ID)
        try:
            bot.edit_message_text(
                t(user_id, 'ask_order_id'),
                user_id, call.message.message_id
            )
        except Exception:
            bot.send_message(user_id, t(user_id, 'ask_order_id'))
        return

    # --- Create ticket ---
    if data == 'create_ticket':
        set_user_state(user_id, STATE_WAITING_TICKET_DESC)
        try:
            bot.edit_message_text(
                t(user_id, 'ask_ticket_desc'),
                user_id, call.message.message_id
            )
        except Exception:
            bot.send_message(user_id, t(user_id, 'ask_ticket_desc'))
        return

    # --- My tickets ---
    if data == 'my_tickets':
        show_user_tickets(user_id, call.message.message_id)
        return

    # --- Contact info ---
    if data == 'contact_info':
        lang = get_user_lang(user_id)
        if lang == 'hi':
            contact_text = (
                "📞 <b>संपर्क जानकारी</b>\n\n"
                "📧 Email: support@yourstore.com\n"
                "📱 Phone: +91-1800-123-4567\n"
                "🕐 समय: Mon-Sat, 10AM-6PM IST\n\n"
                "🤖 यह बॉट 24/7 उपलब्ध है!\n"
                "टिकट बनाने के लिए मेनू का उपयोग करें।"
            )
        else:
            contact_text = (
                "📞 <b>Contact Information</b>\n\n"
                "📧 Email: support@yourstore.com\n"
                "📱 Phone: +91-1800-123-4567\n"
                "🕐 Hours: Mon-Sat, 10AM-6PM IST\n\n"
                "🤖 This bot is available 24/7!\n"
                "Use the menu to create a ticket."
            )
        try:
            bot.edit_message_text(
                contact_text, user_id, call.message.message_id,
                reply_markup=types.InlineKeyboardMarkup().add(
                    types.InlineKeyboardButton(t(user_id, 'back_to_menu'), callback_data='main_menu')
                )
            )
        except Exception:
            bot.send_message(user_id, contact_text, reply_markup=types.InlineKeyboardMarkup().add(
                types.InlineKeyboardButton(t(user_id, 'back_to_menu'), callback_data='main_menu')
            ))
        return

    # --- Change language ---
    if data == 'change_language':
        markup = types.InlineKeyboardMarkup(row_width=2)
        markup.add(
            types.InlineKeyboardButton("English 🇬🇧", callback_data='lang_en'),
            types.InlineKeyboardButton("हिंदी 🇮🇳", callback_data='lang_hi'),
        )
        try:
            bot.edit_message_text(
                t(user_id, 'select_language'),
                user_id, call.message.message_id,
                reply_markup=markup
            )
        except Exception:
            bot.send_message(user_id, t(user_id, 'select_language'), reply_markup=markup)
        return

    # --- Admin panel ---
    if data == 'admin_panel' and user_id == ADMIN_ID:
        set_user_state(user_id, STATE_NONE)
        try:
            bot.edit_message_text(
                t(user_id, 'admin_mode'),
                user_id, call.message.message_id,
                reply_markup=build_admin_keyboard(user_id)
            )
        except Exception:
            bot.send_message(
                user_id,
                t(user_id, 'admin_mode'),
                reply_markup=build_admin_keyboard(user_id)
            )
        return

    # --- Admin: View tickets ---
    if data == 'admin_tickets' and user_id == ADMIN_ID:
        show_admin_tickets(user_id, call.message.message_id)
        return

    # --- Admin: View leads ---
    if data == 'admin_leads' and user_id == ADMIN_ID:
        show_admin_leads(user_id, call.message.message_id)
        return

    # --- Admin: Reply to ticket ---
    if data.startswith('admin_reply_') and user_id == ADMIN_ID:
        ticket_id = data[len('admin_reply_'):]
        set_user_state(user_id, STATE_WAITING_TICKET_REPLY)
        # Store which ticket admin is replying to
        user_states[str(user_id) + '_reply_to'] = ticket_id
        bot.answer_callback_query(call.id)
        bot.send_message(user_id, t(user_id, 'admin_reply_prompt').format(ticket_id=ticket_id))
        return

    # --- Admin: Close ticket ---
    if data.startswith('admin_close_') and user_id == ADMIN_ID:
        ticket_id = data[len('admin_close_'):]
        if ticket_id in tickets:
            tickets[ticket_id]['status'] = 'closed'
            with save_lock:
                save_tickets(tickets)
            # Notify user
            try:
                bot.send_message(
                    int(tickets[ticket_id]['user_id']),
                    f"🔒 <b>Ticket {ticket_id} has been closed by our support team.</b>\n\n"
                    f"If you need further assistance, please create a new ticket."
                )
            except Exception as e:
                logger.error(f"Could not notify user about ticket closure: {e}")
            bot.answer_callback_query(call.id, f"Ticket {ticket_id} closed.")
            bot.send_message(
                user_id,
                t(user_id, 'admin_ticket_closed').format(ticket_id=ticket_id),
                reply_markup=build_admin_keyboard(user_id)
            )
        return

    # Fallback
    bot.answer_callback_query(call.id)


# =============================================================================
# ADMIN PANEL FUNCTIONS
# =============================================================================

def show_admin_tickets(user_id: int, message_id: int = None):
    """Show all tickets to admin."""
    open_tickets = {k: v for k, v in tickets.items() if v['status'] != 'closed'}
    if not open_tickets:
        bot.send_message(user_id, t(user_id, 'admin_no_tickets'), reply_markup=build_admin_keyboard(user_id))
        return

    text = t(user_id, 'admin_all_tickets') + "\n\n"
    for tid, tdata in open_tickets.items():
        status_key = f"ticket_status_{tdata['status']}"
        status_text = t(user_id, status_key) if status_key in t(user_id, 'ticket_status_open') else tdata['status']
        text += (
            f"🎫 <b>{tid}</b>\n"
            f"👤 User: <code>{tdata['user_id']}</code>\n"
            f"📝 {tdata['description'][:100]}{'...' if len(tdata['description']) > 100 else ''}\n"
            f"⏰ {tdata['created_at']}\n"
            f"---\n"
        )

    markup = types.InlineKeyboardMarkup(row_width=1)
    for tid in open_tickets:
        markup.add(
            types.InlineKeyboardButton(f"🎫 {tid}", callback_data=f'admin_ticket_detail_{tid}')
        )
    markup.add(
        types.InlineKeyboardButton(t(user_id, 'back_to_menu'), callback_data='admin_panel')
    )

    if message_id:
        try:
            bot.edit_message_text(text, user_id, message_id, reply_markup=markup, parse_mode='HTML')
        except Exception:
            bot.send_message(user_id, text, reply_markup=markup, parse_mode='HTML')
    else:
        bot.send_message(user_id, text, reply_markup=markup, parse_mode='HTML')


@bot.callback_query_handler(func=lambda call: call.data.startswith('admin_ticket_detail_'))
def handle_admin_ticket_detail(call):
    """Show individual ticket detail to admin."""
    user_id = call.from_user.id
    if user_id != ADMIN_ID:
        return
    ticket_id = call.data[len('admin_ticket_detail_'):]
    if ticket_id not in tickets:
        bot.answer_callback_query(call.id, "Ticket not found")
        return

    tdata = tickets[ticket_id]
    lang = get_user_lang(user_id)
    status_key = f"ticket_status_{tdata['status']}"

    text = (
        f"🎫 <b>Ticket {ticket_id}</b>\n\n"
        f"👤 User: <code>{tdata['user_id']}</code>\n"
        f"📝 <b>Description:</b>\n{tdata['description']}\n\n"
        f"⏰ Created: {tdata['created_at']}\n"
        f"📊 Status: {tdata['status'].upper()}\n"
    )
    if tdata.get('replies'):
        text += "\n💬 <b>Replies:</b>\n"
        for reply in tdata['replies']:
            text += f"  • {reply['text']} ({reply['time']})\n"

    markup = build_ticket_action_keyboard(user_id, ticket_id, for_admin=True)
    try:
        bot.edit_message_text(text, user_id, call.message.message_id, reply_markup=markup, parse_mode='HTML')
    except Exception:
        bot.send_message(user_id, text, reply_markup=markup, parse_mode='HTML')
    bot.answer_callback_query(call.id)


def show_admin_leads(user_id: int, message_id: int = None):
    """Show all captured leads to admin."""
    if not leads:
        bot.send_message(user_id, "👥 No leads captured yet.", reply_markup=build_admin_keyboard(user_id))
        return

    text = t(user_id, 'admin_leads_list').format(count=len(leads)) + "\n\n"
    for lid, ldata in leads.items():
        text += (
            f"👤 <b>{ldata.get('name', 'N/A')}</b>\n"
            f"📧 {ldata.get('email', 'N/A')}\n"
            f"📱 {ldata.get('phone', 'N/A')}\n"
            f"⏰ {ldata.get('captured_at', 'N/A')}\n"
            f"---\n"
        )

    markup = types.InlineKeyboardMarkup().add(
        types.InlineKeyboardButton(t(user_id, 'back_to_menu'), callback_data='admin_panel')
    )

    if message_id:
        try:
            bot.edit_message_text(text, user_id, message_id, reply_markup=markup, parse_mode='HTML')
        except Exception:
            bot.send_message(user_id, text, reply_markup=markup, parse_mode='HTML')
    else:
        bot.send_message(user_id, text, reply_markup=markup, parse_mode='HTML')


# =============================================================================
# USER TICKET VIEWING
# =============================================================================

def show_user_tickets(user_id: int, message_id: int = None):
    """Show tickets belonging to this user."""
    user_tickets = {k: v for k, v in tickets.items() if v['user_id'] == str(user_id)}
    if not user_tickets:
        bot.send_message(user_id, t(user_id, 'no_tickets'), reply_markup=build_main_menu_keyboard(user_id))
        return

    text = t(user_id, 'your_tickets') + "\n\n"
    for tid, tdata in user_tickets.items():
        status_key = f"ticket_status_{tdata['status']}"
        status_map = t(user_id, 'order_status')  # reuse
        if status_key.endswith('_open'):
            status = "🟢 Open"
        elif status_key.endswith('_replied'):
            status = "💬 Replied"
        else:
            status = "🔴 Closed"

        text += (
            f"🎫 <b>{tid}</b> - {status}\n"
            f"📝 {tdata['description'][:80]}{'...' if len(tdata['description']) > 80 else ''}\n"
            f"⏰ {tdata['created_at']}\n\n"
        )

    markup = types.InlineKeyboardMarkup().add(
        types.InlineKeyboardButton(t(user_id, 'back_to_menu'), callback_data='main_menu')
    )

    if message_id:
        try:
            bot.edit_message_text(text, user_id, message_id, reply_markup=markup, parse_mode='HTML')
        except Exception:
            bot.send_message(user_id, text, reply_markup=markup, parse_mode='HTML')
    else:
        bot.send_message(user_id, text, reply_markup=markup, parse_mode='HTML')


# =============================================================================
# TEXT MESSAGE HANDLER (State machine for lead capture, tickets, order tracking)
# =============================================================================

@bot.message_handler(func=lambda message: True)
def handle_text(message):
    """
    State machine for handling text input based on current user state.
    Handles: lead capture, ticket creation, order tracking, admin replies.
    """
    user_id = message.from_user.id
    text = message.text.strip()
    state = get_user_state(user_id)

    # --- Lead Capture Flow ---
    if state == STATE_WAITING_NAME:
        # Save name, ask for email
        if str(user_id) not in leads:
            leads[str(user_id)] = {}
        leads[str(user_id)]['name'] = text
        leads[str(user_id)]['user_id'] = user_id
        leads[str(user_id)]['username'] = message.from_user.username or ''
        set_user_state(user_id, STATE_WAITING_EMAIL)
        bot.send_message(user_id, t(user_id, 'ask_email'))
        return

    if state == STATE_WAITING_EMAIL:
        # Validate email (basic check)
        if '@' not in text or '.' not in text:
            bot.send_message(user_id, "❌ Invalid email. Please enter a valid email address:")
            return
        leads[str(user_id)]['email'] = text
        set_user_state(user_id, STATE_WAITING_PHONE)
        bot.send_message(user_id, t(user_id, 'ask_phone'))
        return

    if state == STATE_WAITING_PHONE:
        # Save phone and complete lead capture
        leads[str(user_id)]['phone'] = text
        leads[str(user_id)]['captured_at'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        with save_lock:
            save_leads(leads)
        set_user_state(user_id, STATE_NONE)
        bot.send_message(
            user_id,
            t(user_id, 'lead_saved'),
            reply_markup=build_main_menu_keyboard(user_id)
        )
        logger.info(f"New lead captured: {leads[str(user_id)]}")
        return

    # --- Order Tracking ---
    if state == STATE_WAITING_ORDER_ID:
        order_id = text.upper().strip()
        set_user_state(user_id, STATE_NONE)
        if order_id in orders:
            order = orders[order_id]
            lang = get_user_lang(user_id)
            status_map = t(user_id, 'order_status')
            status_display = status_map.get(order['status'], order['status'])

            text_response = (
                f"📦 <b>Order {order_id}</b>\n\n"
                f"📝 Item: {order['item']}\n"
                f"💰 Price: {order['price']}\n"
                f"📊 Status: {status_display}\n"
                f"📅 Ordered: {order['date']}\n"
            )
            if order.get('tracking'):
                text_response += f"🔢 Tracking: <code>{order['tracking']}</code>\n"
            if order.get('delivery_eta'):
                text_response += f"📅 Est. Delivery: {order['delivery_eta']}\n"

            bot.send_message(
                user_id, text_response,
                reply_markup=build_main_menu_keyboard(user_id)
            )
        else:
            bot.send_message(
                user_id,
                t(user_id, 'order_not_found'),
                reply_markup=build_main_menu_keyboard(user_id)
            )
        return

    # --- Ticket Creation ---
    if state == STATE_WAITING_TICKET_DESC:
        if len(text) < 5:
            bot.send_message(user_id, "❌ Please describe your issue in at least 5 characters.")
            return

        ticket_id = generate_ticket_id()
        tickets[ticket_id] = {
            'user_id': str(user_id),
            'username': message.from_user.username or '',
            'description': text,
            'status': 'open',
            'created_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'replies': []
        }
        with save_lock:
            save_tickets(tickets)

        set_user_state(user_id, STATE_NONE)

        # Notify user
        bot.send_message(
            user_id,
            t(user_id, 'ticket_created').format(ticket_id=ticket_id),
            reply_markup=build_main_menu_keyboard(user_id)
        )

        # Notify admin
        try:
            admin_text = (
                f"🔔 <b>New Support Ticket!</b>\n\n"
                f"🎫 Ticket: <b>{ticket_id}</b>\n"
                f"👤 User: <code>{user_id}</code>\n"
                f"💬 Username: @{message.from_user.username or 'N/A'}\n"
                f"📝 Description:\n{text}\n\n"
                f"⏰ {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
            )
            bot.send_message(ADMIN_ID, admin_text, parse_mode='HTML')
        except Exception as e:
            logger.error(f"Could not notify admin about new ticket: {e}")

        logger.info(f"New ticket {ticket_id} from user {user_id}")
        return

    # --- Admin Reply Flow ---
    if state == STATE_WAITING_TICKET_REPLY and user_id == ADMIN_ID:
        reply_to = user_states.get(str(user_id) + '_reply_to')
        if reply_to and reply_to in tickets:
            tickets[reply_to]['replies'].append({
                'text': text,
                'time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'by': 'admin'
            })
            tickets[reply_to]['status'] = 'replied'
            with save_lock:
                save_tickets(tickets)

            # Notify user
            try:
                user_text = (
                    f"💬 <b>Reply to Ticket {reply_to}</b>\n\n"
                    f"📝 Our support team says:\n{text}\n\n"
                    f"⏰ {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
                    f"You can reply to this ticket by creating a new message "
                    f"with /ticket or use the menu."
                )
                bot.send_message(int(tickets[reply_to]['user_id']), user_text, parse_mode='HTML')
            except Exception as e:
                logger.error(f"Could not notify user about ticket reply: {e}")

            set_user_state(user_id, STATE_NONE)
            user_states.pop(str(user_id) + '_reply_to', None)
            bot.send_message(
                user_id,
                t(user_id, 'admin_reply_sent').format(ticket_id=reply_to),
                reply_markup=build_admin_keyboard(user_id)
            )
            logger.info(f"Admin replied to ticket {reply_to}")
        else:
            bot.send_message(user_id, "❌ Ticket not found.")
            set_user_state(user_id, STATE_NONE)
        return

    # --- Default: If no state, try to help ---
    if state == STATE_NONE:
        # Show a helpful message with menu
        bot.send_message(
            user_id,
            t(user_id, 'welcome'),
            reply_markup=build_main_menu_keyboard(user_id)
        )


# =============================================================================
# ERROR HANDLING
# =============================================================================

@bot.message_handler(func=lambda message: True, content_types=['sticker', 'photo', 'video', 'voice', 'document', 'location', 'contact'])
def handle_non_text(message):
    """Handle non-text messages with a friendly response."""
    user_id = message.from_user.id
    bot.send_message(
        user_id,
        "I can only process text messages. Please use the menu buttons or type your question.",
        reply_markup=build_main_menu_keyboard(user_id)
    )


# =============================================================================
# GRACEFUL SHUTDOWN
# =============================================================================

def signal_handler(sig, frame):
    """Handle shutdown signals gracefully."""
    logger.info("Shutdown signal received. Saving data and exiting...")
    with save_lock:
        save_leads(leads)
        save_tickets(tickets)
        save_user_states(user_states)
        save_user_lang(user_languages)
    logger.info("Data saved. Bot shutting down.")
    sys.exit(0)


signal.signal(signal.SIGINT, signal_handler)
signal.signal(signal.SIGTERM, signal_handler)


# =============================================================================
# MAIN ENTRY POINT
# =============================================================================

def main():
    """Start the bot."""
    print("=" * 60)
    print("  Customer Support Bot for Telegram")
    print("=" * 60)
    print(f"  Data directory: {DATA_DIR}")
    print(f"  Log file: {LOG_FILE}")
    print(f"  Admin ID: {ADMIN_ID}")
    print(f"  Bot token: {'*' * 10 if BOT_TOKEN != 'YOUR_BOT_TOKEN_HERE' else 'NOT SET - Please configure!'}")
    print("=" * 60)

    if BOT_TOKEN == 'YOUR_BOT_TOKEN_HERE':
        print("\n⚠️  WARNING: BOT_TOKEN is not configured!")
        print("Please set BOT_TOKEN in the CONFIG section of this file.")
        print("Get your token from @BotFather on Telegram.\n")
        sys.exit(1)

    # Seed sample orders for demonstration
    seed_sample_orders()

    logger.info("Bot starting...")
    print("\n🤖 Bot is running! Press Ctrl+C to stop.\n")

    try:
        bot.infinity_polling(
            timeout=30,
            long_polling_timeout=30,
            allowed_updates=['message', 'callback_query']
        )
    except KeyboardInterrupt:
        logger.info("Bot stopped by user.")
        signal_handler(None, None)
    except Exception as e:
        logger.error(f"Bot crashed with error: {e}", exc_info=True)
        signal_handler(None, None)


if __name__ == '__main__':
    main()
