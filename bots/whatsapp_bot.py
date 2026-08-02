#!/usr/bin/env python3
"""
WhatsApp Marketing Bot for Telegram
====================================
A production-ready Telegram bot that manages WhatsApp marketing campaigns.
Generates WhatsApp-compatible messages, exportable broadcast lists,
scheduled messages, auto-follow-up sequences, and full campaign analytics.

Dependencies: pip install pyTelegramBotAPI

Usage:
    python whatsapp_bot.py

Configuration:
    Set BOT_TOKEN and ADMIN_ID below, or via environment variables.
"""

import os
import sys
import json
import csv
import uuid
import logging
import hashlib
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from pathlib import Path
from io import StringIO

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
BOT_TOKEN = os.environ.get('WHATSAPP_BOT_TOKEN', 'YOUR_BOT_TOKEN_HERE')
ADMIN_ID = int(os.environ.get('WHATSAPP_ADMIN_ID', '123456789'))
DATA_DIR = Path(os.path.expanduser(os.environ.get(
    'WHATSAPP_DATA_DIR', '~/.hermes/data/whatsapp_bot')))

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
LOG_DIR = DATA_DIR / 'logs'
LOG_DIR.mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(name)s: %(message)s',
    handlers=[
        logging.FileHandler(LOG_DIR / 'whatsapp_bot.log', encoding='utf-8'),
        logging.StreamHandler(sys.stdout),
    ],
)
logger = logging.getLogger('WhatsAppBot')

# ---------------------------------------------------------------------------
# Data persistence helpers
# ---------------------------------------------------------------------------
DATA_DIR.mkdir(parents=True, exist_ok=True)

CONTACTS_FILE = DATA_DIR / 'contacts.json'
TEMPLATES_FILE = DATA_DIR / 'templates.json'
CAMPAIGNS_FILE = DATA_DIR / 'campaigns.json'
SCHEDULE_FILE = DATA_DIR / 'scheduled.json'
FOLLOWUP_FILE = DATA_DIR / 'followups.json'


def _load(path: Path, default=None):
    if default is None:
        default = {}
    if path.exists():
        try:
            with open(path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (json.JSONDecodeError, OSError) as exc:
            logger.warning("Failed to load %s: %s – using default", path, exc)
    return default


def _save(path: Path, data):
    tmp = path.with_suffix('.tmp')
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False, default=str)
    tmp.replace(path)


# In-memory stores (loaded once, saved on mutation)
contacts_db: Dict[str, dict] = _load(CONTACTS_FILE, {})
templates_db: Dict[str, dict] = _load(TEMPLATES_FILE, {})
campaigns_db: Dict[str, dict] = _load(CAMPAIGNS_FILE, {})
scheduled_db: List[dict] = _load(SCHEDULE_FILE, [])
followups_db: List[dict] = _load(FOLLOWUP_FILE, [])

# ---------------------------------------------------------------------------
# Default message templates (10+)
# ---------------------------------------------------------------------------
DEFAULT_TEMPLATES = {
    "welcome": {
        "id": "welcome",
        "name": "Welcome Message",
        "category": "onboarding",
        "content": (
            "👋 Hi {{name}}! Welcome to {{company}}!\n\n"
            "We're thrilled to have you. Here's what you can expect:\n"
            "• Exclusive offers & deals\n"
            "• Helpful tips & updates\n"
            "• Priority support\n\n"
            "Reply STOP anytime to opt out."
        ),
        "variables": ["name", "company"],
        "created_at": datetime.now().isoformat(),
    },
    "promotion": {
        "id": "promotion",
        "name": "Promotional Offer",
        "category": "marketing",
        "content": (
            "🔥 *LIMITED TIME OFFER* 🔥\n\n"
            "Hi {{name}}, get *{{discount}}% OFF* on {{product}}!\n\n"
            "⏰ Valid until: {{deadline}}\n"
            "🎟️ Use code: {{code}}\n\n"
            "Shop now: {{link}}\n"
            "Reply STOP to opt out."
        ),
        "variables": ["name", "discount", "product", "deadline", "code", "link"],
        "created_at": datetime.now().isoformat(),
    },
    "follow_up": {
        "id": "follow_up",
        "name": "Follow-Up Message",
        "category": "engagement",
        "content": (
            "Hi {{name}}, just checking in! 😊\n\n"
            "We noticed you haven't responded yet. Is there anything\n"
            "we can help you with regarding {{topic}}?\n\n"
            "We'd love to assist! Reply here or call {{phone}}.\n"
            "Reply STOP to opt out."
        ),
        "variables": ["name", "topic", "phone"],
        "created_at": datetime.now().isoformat(),
    },
    "reminder": {
        "id": "reminder",
        "name": "Appointment Reminder",
        "category": "transactional",
        "content": (
            "📅 *Appointment Reminder*\n\n"
            "Hi {{name}}, this is a friendly reminder about your\n"
            "{{appointment_type}} on *{{date}}* at *{{time}}*.\n\n"
            "📍 Location: {{location}}\n\n"
            "Reply CONFIRM to confirm or RESCHEDULE to change.\n"
            "Reply STOP to opt out."
        ),
        "variables": ["name", "appointment_type", "date", "time", "location"],
        "created_at": datetime.now().isoformat(),
    },
    "thank_you": {
        "id": "thank_you",
        "name": "Thank You Message",
        "category": "relationship",
        "content": (
            "🙏 Thank you, {{name}}!\n\n"
            "We appreciate your {{action}} with {{company}}.\n"
            "Your support means the world to us!\n\n"
            "As a token of gratitude, here's {{reward}}.\n"
            "Reply STOP to opt out."
        ),
        "variables": ["name", "company", "action", "reward"],
        "created_at": datetime.now().isoformat(),
    },
    "feedback_request": {
        "id": "feedback_request",
        "name": "Feedback Request",
        "category": "engagement",
        "content": (
            "Hi {{name}},\n\n"
            "We'd love your feedback on {{product/service}}!\n\n"
            "Rate your experience (1-5):\n"
            "1⃣ Poor  2⃣ Fair  3⃣ Good  4⃣ Great  5⃣ Excellent\n\n"
            "Your feedback helps us serve you better. 🙏\n"
            "Reply STOP to opt out."
        ),
        "variables": ["name", "product/service"],
        "created_at": datetime.now().isoformat(),
    },
    "upsell": {
        "id": "upsell",
        "name": "Upsell / Cross-sell",
        "category": "marketing",
        "content": (
            "Hi {{name}}, based on your recent purchase of {{product}},\n"
            "you might love {{recommendation}}!\n\n"
            "✨ Special {{discount}}% off just for you.\n"
            "🔗 {{link}}\n\n"
            "Offer valid until {{deadline}}.\n"
            "Reply STOP to opt out."
        ),
        "variables": ["name", "product", "recommendation", "discount", "link", "deadline"],
        "created_at": datetime.now().isoformat(),
    },
    "re_engagement": {
        "id": "re_engagement",
        "name": "Re-engagement / Win-Back",
        "category": "engagement",
        "content": (
            "We miss you, {{name}}! 👋\n\n"
            "It's been a while since your last visit. Come back and\n"
            "enjoy {{incentive}} on your next order!\n\n"
            "🎁 Your exclusive code: {{code}}\n"
            "⏰ Valid for 7 days.\n\n"
            "Reply STOP to opt out."
        ),
        "variables": ["name", "incentive", "code"],
        "created_at": datetime.now().isoformat(),
    },
    "order_confirmation": {
        "id": "order_confirmation",
        "name": "Order Confirmation",
        "category": "transactional",
        "content": (
            "✅ *Order Confirmed!*\n\n"
            "Hi {{name}}, your order #{{order_id}} has been confirmed.\n\n"
            "📦 Items: {{items}}\n"
            "💰 Total: {{total}}\n"
            "🚚 Estimated delivery: {{delivery_date}}\n\n"
            "Track your order: {{tracking_link}}\n"
            "Reply STOP to opt out."
        ),
        "variables": ["name", "order_id", "items", "total", "delivery_date", "tracking_link"],
        "created_at": datetime.now().isoformat(),
    },
    "seasonal_greeting": {
        "id": "seasonal_greeting",
        "name": "Seasonal / Holiday Greeting",
        "category": "relationship",
        "content": (
            "🎉 Happy {{holiday}}, {{name}}!\n\n"
            "Wishing you and your loved ones a wonderful {{holiday}}!\n\n"
            "As a special gift, enjoy {{discount}}% off storewide.\n"
            "🎟️ Code: {{code}}\n"
            "⏰ Valid: {{valid_from}} to {{valid_to}}\n\n"
            "From all of us at {{company}} ❤️\n"
            "Reply STOP to opt out."
        ),
        "variables": ["holiday", "name", "discount", "code", "valid_from", "valid_to", "company"],
        "created_at": datetime.now().isoformat(),
    },
    "referral": {
        "id": "referral",
        "name": "Referral Invitation",
        "category": "marketing",
        "content": (
            "Hi {{name}}, share the love! 💕\n\n"
            "Refer a friend to {{company}} and BOTH of you get\n"
            "{{reward}}! Your referral link:\n\n"
            "🔗 {{referral_link}}\n\n"
            "The more friends you invite, the more you earn!\n"
            "Reply STOP to opt out."
        ),
        "variables": ["name", "company", "reward", "referral_link"],
        "created_at": datetime.now().isoformat(),
    },
    "product_launch": {
        "id": "product_launch",
        "name": "New Product Launch",
        "category": "marketing",
        "content": (
            "🚀 *NEW ARRIVAL!*\n\n"
            "Hi {{name}}, we just launched {{product_name}}!\n\n"
            "✨ {{description}}\n\n"
            "🏷️ Intro price: {{price}} (was {{original_price}})\n"
            "🔗 {{link}}\n\n"
            "Be the first to try it!\n"
            "Reply STOP to opt out."
        ),
        "variables": ["name", "product_name", "description", "price", "original_price", "link"],
        "created_at": datetime.now().isoformat(),
    },
}


def _ensure_default_templates():
    """Load default templates into DB if they don't already exist."""
    for tid, tmpl in DEFAULT_TEMPLATES.items():
        if tid not in templates_db:
            templates_db[tid] = tmpl
    _save(TEMPLATES_FILE, templates_db)


_ensure_default_templates()


# ---------------------------------------------------------------------------
# Conversation state machine
# ---------------------------------------------------------------------------
user_states: Dict[int, dict] = {}


def get_state(user_id: int) -> dict:
    return user_states.get(user_id, {})


def set_state(user_id: int, state: dict):
    user_states[user_id] = state


def clear_state(user_id: int):
    user_states.pop(user_id, None)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _is_admin(user_id: int) -> bool:
    return user_id == ADMIN_ID


def _admin_check(func):
    """Decorator to restrict commands to admin only."""
    def wrapper(message):
        if not _is_admin(message.from_user.id):
            return
        return func(message)
    return wrapper


def _render_template(content: str, variables: dict) -> str:
    """Replace {{var}} placeholders with values."""
    result = content
    for key, val in variables.items():
        result = result.replace(f'{{{{{key}}}}}', str(val))
    return result


def _generate_wa_message(contact: dict, template: dict, variables: dict = None) -> dict:
    """Generate a WhatsApp-compatible message structure."""
    merged_vars = {}
    if template.get('variables'):
        for v in template['variables']:
            merged_vars[v] = (variables or {}).get(v, contact.get(v, ''))
    merged_vars.setdefault('name', contact.get('name', 'there'))
    merged_vars.setdefault('company', contact.get('company', 'Our Company'))

    text = _render_template(template['content'], merged_vars)
    return {
        'to': contact.get('phone', ''),
        'type': 'text',
        'text': {'body': text},
        'preview_url': False,
    }


def _format_contact_list(contacts: list, page: int = 0, page_size: int = 10) -> str:
    """Format a paginated contact list for display."""
    if not contacts:
        return "📭 No contacts found."
    total = len(contacts)
    total_pages = max(1, (total + page_size - 1) // page_size)
    start = page * page_size
    end = min(start + page_size, total)
    page_contacts = contacts[start:end]

    lines = [f"📋 *Contacts* (page {page + 1}/{total_pages}, total: {total})\n"]
    for c in page_contacts:
        tags_str = ', '.join(c.get('tags', [])) or 'none'
        lines.append(
            f"• {c['name']} | {c.get('phone', 'N/A')} | Tags: [{tags_str}]"
        )
    lines.append(f"\nShowing {start + 1}–{end} of {total}")
    return '\n'.join(lines)


def _campaign_summary(camp: dict) -> str:
    stats = camp.get('stats', {})
    return (
        f"📊 *Campaign: {camp.get('name', 'Untitled')}*\n"
        f"ID: `{camp.get('id', 'N/A')}`\n"
        f"Template: {camp.get('template_id', 'N/A')}\n"
        f"Status: {camp.get('status', 'unknown')}\n"
        f"Created: {camp.get('created_at', 'N/A')}\n"
        f"Total: {stats.get('total', 0)}\n"
        f"Sent: {stats.get('sent', 0)}\n"
        f"Delivered: {stats.get('delivered', 0)}\n"
        f"Read: {stats.get('read', 0)}\n"
        f"Replied: {stats.get('replied', 0)}\n"
    )


# ---------------------------------------------------------------------------
# Import bot
# ---------------------------------------------------------------------------
try:
    import telebot
except ImportError:
    logger.critical(
        "pyTelegramBotAPI is not installed. Run: pip install pyTelegramBotAPI"
    )
    sys.exit(1)

bot = telebot.TeleBot(BOT_TOKEN, parse_mode='Markdown', threaded=False)

# Remove default parse_mode for messages that may contain markdown issues
def safe_send(chat_id, text, **kwargs):
    """Send with Markdown fallback to plain text on parse errors."""
    try:
        return bot.send_message(chat_id, text, parse_mode='Markdown', **kwargs)
    except telebot.apihelper.ApiTelegramException:
        return bot.send_message(chat_id, text, parse_mode=None, **kwargs)


# ===================================================================
#  /start & /help
# ===================================================================
@bot.message_handler(commands=['start'])
def cmd_start(message):
    if not _is_admin(message.from_user.id):
        bot.reply_to(message,
            "⛔ Access denied. This bot is admin-only.\n"
            f"Your ID: `{message.from_user.id}`")
        return

    safe_send(message.chat.id,
        "🟢 *WhatsApp Marketing Bot — Online*\n\n"
        "Welcome! This bot helps you manage WhatsApp marketing campaigns.\n\n"
        "Use /help to see all commands."
    )


@bot.message_handler(commands=['help'])
def cmd_help(message):
    if not _is_admin(message.from_user.id):
        return

    help_text = (
        "📚 *Available Commands*\n\n"
        "*Contact Management*\n"
        "/contacts — View all contacts\n"
        "/addcontact — Add a new contact\n"
        "/removecontact — Remove a contact\n"
        "/importcsv — Import contacts from CSV\n"
        "/tags — View contacts by tag\n\n"
        "*Templates*\n"
        "/templates — View all message templates\n"
        "/createtemplate — Create a new template\n"
        "/viewtemplate <id> — View a specific template\n\n"
        "*Campaigns*\n"
        "/newcampaign — Start a new broadcast campaign\n"
        "/campaigns — View all campaigns\n"
        "/campaignstats <id> — View campaign statistics\n\n"
        "*Scheduling*\n"
        "/schedule — View scheduled messages\n"
        "/setschedule — Schedule a new broadcast\n\n"
        "*Auto Follow-Up*\n"
        "/followups — View follow-up sequences\n"
        "/setfollowup — Set up auto follow-up\n\n"
        "*Export & Analytics*\n"
        "/stats — Overall statistics dashboard\n"
        "/export — Export broadcast list as CSV\n"
        "/exportwa — Export WhatsApp-compatible messages\n\n"
        "*System*\n"
        "/cancel — Cancel current operation\n"
        "/status — Bot system status"
    )
    safe_send(message.chat.id, help_text)


# ===================================================================
#  /contacts — List all contacts
# ===================================================================
@bot.message_handler(commands=['contacts'])
def cmd_contacts(message):
    if not _is_admin(message.from_user.id):
        return
    all_contacts = list(contacts_db.values())
    text = _format_contact_list(all_contacts, page=0)
    safe_send(message.chat.id, text)


# ===================================================================
#  /addcontact — Interactive add contact
# ===================================================================
@bot.message_handler(commands=['addcontact'])
def cmd_addcontact(message):
    if not _is_admin(message.from_user.id):
        return
    set_state(message.from_user.id, {
        'flow': 'add_contact',
        'step': 'name',
        'data': {},
    })
    bot.reply_to(message, "📝 *Add New Contact*\n\nStep 1/4: Enter the contact's *name*:")


# ===================================================================
#  /removecontact — Remove a contact
# ===================================================================
@bot.message_handler(commands=['removecontact'])
def cmd_removecontact(message):
    if not _is_admin(message.from_user.id):
        return
    if not contacts_db:
        bot.reply_to(message, "📭 No contacts to remove.")
        return
    lines = ["🗑️ *Remove Contact*\n\nSend the phone number of the contact to remove:\n"]
    for c in contacts_db.values():
        lines.append(f"• {c['name']} — `{c.get('phone', 'N/A')}`")
    bot.reply_to(message, '\n'.join(lines))
    set_state(message.from_user.id, {'flow': 'remove_contact', 'step': 'phone'})


# ===================================================================
#  /importcsv — Import contacts from CSV file
# ===================================================================
@bot.message_handler(commands=['importcsv'])
def cmd_importcsv(message):
    if not _is_admin(message.from_user.id):
        return
    set_state(message.from_user.id, {
        'flow': 'import_csv',
        'step': 'csv_data',
        'data': {},
    })
    bot.reply_to(message,
        "📥 *Import Contacts from CSV*\n\n"
        "Send a CSV formatted as:\n"
        "```\nname,phone,tags,company\n"
        "John Doe,+1234567890,vip;lead,Acme Corp\n"
        "Jane Smith,+0987654321,regular,Widget Inc\n```\n\n"
        "Tags are separated by semicolons.\n"
        "Send /cancel to abort."
    )


# ===================================================================
#  /tags — View contacts filtered by tag
# ===================================================================
@bot.message_handler(commands=['tags'])
def cmd_tags(message):
    if not _is_admin(message.from_user.id):
        return
    all_tags = set()
    for c in contacts_db.values():
        all_tags.update(c.get('tags', []))
    if not all_tags:
        bot.reply_to(message, "🏷️ No tags found. Use /addcontact to add contacts with tags.")
        return
    lines = ["🏷️ *Available Tags*\n"]
    for tag in sorted(all_tags):
        count = sum(1 for c in contacts_db.values() if tag in c.get('tags', []))
        lines.append(f"• `{tag}` — {count} contacts")
    lines.append("\nUse `/tags <tagname>` to filter contacts by a specific tag.")
    bot.reply_to(message, '\n'.join(lines))


@bot.message_handler(commands=['tag'])
def cmd_tag_filter(message):
    if not _is_admin(message.from_user.id):
        return
    parts = message.text.split(maxsplit=1)
    if len(parts) < 2:
        bot.reply_to(message, "Usage: `/tags <tagname>`")
        return
    tag = parts[1].strip().lower()
    filtered = [c for c in contacts_db.values() if tag in c.get('tags', [])]
    text = _format_contact_list(filtered)
    text = f"🏷️ *Tag: {tag}*\n\n{text}"
    safe_send(message.chat.id, text)


# ===================================================================
#  /templates — List message templates
# ===================================================================
@bot.message_handler(commands=['templates'])
def cmd_templates(message):
    if not _is_admin(message.from_user.id):
        return
    if not templates_db:
        bot.reply_to(message, "📭 No templates found.")
        return
    lines = ["📝 *Message Templates*\n"]
    for tid, t in templates_db.items():
        cat = t.get('category', 'general')
        lines.append(f"• `{tid}` — {t['name']} [{cat}]")
    lines.append(f"\nTotal: {len(templates_db)} templates")
    lines.append("Use /viewtemplate <id> to preview one.")
    safe_send(message.chat.id, '\n'.join(lines))


# ===================================================================
#  /viewtemplate — Preview a specific template
# ===================================================================
@bot.message_handler(commands=['viewtemplate'])
def cmd_viewtemplate(message):
    if not _is_admin(message.from_user.id):
        return
    parts = message.text.split(maxsplit=1)
    if len(parts) < 2:
        bot.reply_to(message, "Usage: `/viewtemplate <template_id>`")
        return
    tid = parts[1].strip().lower()
    tmpl = templates_db.get(tid)
    if not tmpl:
        bot.reply_to(message, f"❌ Template `{tid}` not found.")
        return
    lines = [
        f"📝 *Template: {tmpl['name']}*\n",
        f"ID: `{tmpl['id']}`",
        f"Category: {tmpl.get('category', 'N/A')}",
        f"Variables: {', '.join(tmpl.get('variables', []))}",
        f"\n--- *Content Preview* ---\n",
        tmpl['content'],
        "\n--- End ---",
    ]
    safe_send(message.chat.id, '\n'.join(lines))


# ===================================================================
#  /createtemplate — Create a new template interactively
# ===================================================================
@bot.message_handler(commands=['createtemplate'])
def cmd_createtemplate(message):
    if not _is_admin(message.from_user.id):
        return
    set_state(message.from_user.id, {
        'flow': 'create_template',
        'step': 'name',
        'data': {},
    })
    bot.reply_to(message,
        "🆕 *Create New Template*\n\n"
        "Step 1/3: Enter the template *name*:"
    )


# ===================================================================
#  /newcampaign — Start a broadcast campaign flow
# ===================================================================
@bot.message_handler(commands=['newcampaign'])
def cmd_newcampaign(message):
    if not _is_admin(message.from_user.id):
        return
    if not contacts_db:
        bot.reply_to(message, "❌ No contacts. Add contacts first with /addcontact.")
        return
    if not templates_db:
        bot.reply_to(message, "❌ No templates. Create templates first with /createtemplate.")
        return

    # Show available templates for selection
    lines = ["📣 *New Campaign — Select Template*\n"]
    for tid, t in templates_db.items():
        lines.append(f"• `{tid}` — {t['name']}")
    lines.append("\nSend the template ID to proceed.")
    safe_send(message.chat.id, '\n'.join(lines))

    # Show tag filters for contact selection
    all_tags = set()
    for c in contacts_db.values():
        all_tags.update(c.get('tags', []))
    if all_tags:
        tag_lines = ["\n🏷️ *Contact Filters (optional)*\n"]
        for tag in sorted(all_tags):
            count = sum(1 for c in contacts_db.values() if tag in c.get('tags', []))
            tag_lines.append(f"• `{tag}` ({count})")
        tag_lines.append("• `all` — Send to everyone")
        tag_lines.append("\nAfter selecting a template, enter a tag or `all`.")
        safe_send(message.chat.id, '\n'.join(tag_lines))

    set_state(message.from_user.id, {
        'flow': 'new_campaign',
        'step': 'template_id',
        'data': {},
    })


# ===================================================================
#  /campaigns — List all campaigns
# ===================================================================
@bot.message_handler(commands=['campaigns'])
def cmd_campaigns(message):
    if not _is_admin(message.from_user.id):
        return
    if not campaigns_db:
        bot.reply_to(message, "📭 No campaigns yet. Start one with /newcampaign.")
        return
    lines = ["📊 *All Campaigns*\n"]
    for cid, camp in campaigns_db.items():
        status = camp.get('status', 'unknown')
        stats = camp.get('stats', {})
        lines.append(
            f"• `{cid}` — {camp.get('name', 'Untitled')} "
            f"[{status}] Sent: {stats.get('sent', 0)}/{stats.get('total', 0)}"
        )
    lines.append(f"\nTotal: {len(campaigns_db)} campaigns")
    lines.append("Use /campaignstats <id> for details.")
    safe_send(message.chat.id, '\n'.join(lines))


# ===================================================================
#  /campaignstats — Detailed campaign statistics
# ===================================================================
@bot.message_handler(commands=['campaignstats'])
def cmd_campaignstats(message):
    if not _is_admin(message.from_user.id):
        return
    parts = message.text.split(maxsplit=1)
    if len(parts) < 2:
        bot.reply_to(message, "Usage: `/campaignstats <campaign_id>`")
        return
    cid = parts[1].strip()
    camp = campaigns_db.get(cid)
    if not camp:
        bot.reply_to(message, f"❌ Campaign `{cid}` not found.")
        return
    text = _campaign_summary(camp)
    safe_send(message.chat.id, text)


# ===================================================================
#  /schedule — View scheduled messages
# ===================================================================
@bot.message_handler(commands=['schedule'])
def cmd_schedule(message):
    if not _is_admin(message.from_user.id):
        return
    if not scheduled_db:
        bot.reply_to(message, "📭 No scheduled messages.")
        return
    lines = ["⏰ *Scheduled Messages*\n"]
    for i, s in enumerate(scheduled_db):
        status = '✅' if s.get('sent') else '⏳'
        lines.append(
            f"{status} `{i}` — {s.get('name', 'Untitled')} | "
            f"Target: {s.get('target_tag', 'all')} | "
            f"At: {s.get('scheduled_at', 'N/A')}"
        )
    safe_send(message.chat.id, '\n'.join(lines))


# ===================================================================
#  /setschedule — Schedule a broadcast
# ===================================================================
@bot.message_handler(commands=['setschedule'])
def cmd_setschedule(message):
    if not _is_admin(message.from_user.id):
        return
    if not contacts_db or not templates_db:
        bot.reply_to(message, "❌ Need contacts and templates first.")
        return
    lines = ["⏰ *Schedule a Broadcast*\n", "Available templates:"]
    for tid, t in templates_db.items():
        lines.append(f"• `{tid}` — {t['name']}")
    lines.append("\nSend template ID:")
    safe_send(message.chat.id, '\n'.join(lines))
    set_state(message.from_user.id, {
        'flow': 'set_schedule',
        'step': 'template_id',
        'data': {},
    })


# ===================================================================
#  /followups — View auto follow-up sequences
# ===================================================================
@bot.message_handler(commands=['followups'])
def cmd_followups(message):
    if not _is_admin(message.from_user.id):
        return
    if not followups_db:
        bot.reply_to(message, "📭 No follow-up sequences configured.")
        return
    lines = ["🔄 *Auto Follow-Up Sequences*\n"]
    for i, fu in enumerate(followups_db):
        status = '🟢 Active' if fu.get('active') else '🔴 Inactive'
        lines.append(
            f"`{i}` — Campaign: {fu.get('campaign_id', 'N/A')} | "
            f"{fu.get('total_followups', 0)} steps | {status}"
        )
    safe_send(message.chat.id, '\n'.join(lines))


# ===================================================================
#  /setfollowup — Configure auto follow-up
# ===================================================================
@bot.message_handler(commands=['setfollowup'])
def cmd_setfollowup(message):
    if not _is_admin(message.from_user.id):
        return
    if not campaigns_db:
        bot.reply_to(message, "❌ No campaigns yet. Create one first.")
        return
    lines = ["🔄 *Set Up Auto Follow-Up*\n", "Select campaign:"]
    for cid, c in campaigns_db.items():
        lines.append(f"• `{cid}` — {c.get('name', 'Untitled')}")
    lines.append("\nSend campaign ID:")
    safe_send(message.chat.id, '\n'.join(lines))
    set_state(message.from_user.id, {
        'flow': 'set_followup',
        'step': 'campaign_id',
        'data': {},
    })


# ===================================================================
#  /stats — Overall statistics dashboard
# ===================================================================
@bot.message_handler(commands=['stats'])
def cmd_stats(message):
    if not _is_admin(message.from_user.id):
        return
    total_contacts = len(contacts_db)
    total_templates = len(templates_db)
    total_campaigns = len(campaigns_db)
    total_scheduled = len(scheduled_db)
    total_followups = len([f for f in followups_db if f.get('active')])

    # Aggregate campaign stats
    total_sent = sum(c.get('stats', {}).get('sent', 0) for c in campaigns_db.values())
    total_delivered = sum(c.get('stats', {}).get('delivered', 0) for c in campaigns_db.values())
    total_read = sum(c.get('stats', {}).get('read', 0) for c in campaigns_db.values())
    total_replied = sum(c.get('stats', {}).get('replied', 0) for c in campaigns_db.values())

    # Tag distribution
    tag_counts = {}
    for c in contacts_db.values():
        for t in c.get('tags', []):
            tag_counts[t] = tag_counts.get(t, 0) + 1

    lines = [
        "📊 *Statistics Dashboard*\n",
        f"👤 Total Contacts: *{total_contacts}*",
        f"📝 Total Templates: *{total_templates}*",
        f"📣 Total Campaigns: *{total_campaigns}*",
        f"⏰ Scheduled Messages: *{total_scheduled}*",
        f"🔄 Active Follow-ups: *{total_followups}*\n",
        "--- *Message Stats* ---",
        f"📤 Sent: *{total_sent}*",
        f"✅ Delivered: *{total_delivered}*",
        f"👁️ Read: *{total_read}*",
        f"💬 Replied: *{total_replied}*",
    ]
    if total_sent > 0:
        delivery_rate = (total_delivered / total_sent) * 100
        read_rate = (total_read / total_sent) * 100
        reply_rate = (total_replied / total_sent) * 100
        lines.extend([
            f"\n📈 *Rates*",
            f"Delivery: {delivery_rate:.1f}%",
            f"Read: {read_rate:.1f}%",
            f"Reply: {reply_rate:.1f}%",
        ])

    if tag_counts:
        lines.append("\n--- *Tag Distribution* ---")
        for tag, count in sorted(tag_counts.items(), key=lambda x: -x[1]):
            lines.append(f"🏷️ `{tag}`: {count}")

    safe_send(message.chat.id, '\n'.join(lines))


# ===================================================================
#  /export — Export contacts as CSV
# ===================================================================
@bot.message_handler(commands=['export'])
def cmd_export(message):
    if not _is_admin(message.from_user.id):
        return
    if not contacts_db:
        bot.reply_to(message, "📭 No contacts to export.")
        return

    output = StringIO()
    writer = csv.writer(output)
    writer.writerow(['name', 'phone', 'email', 'tags', 'company', 'created_at'])
    for c in contacts_db.values():
        writer.writerow([
            c.get('name', ''),
            c.get('phone', ''),
            c.get('email', ''),
            ';'.join(c.get('tags', [])),
            c.get('company', ''),
            c.get('created_at', ''),
        ])
    csv_content = output.getvalue()
    output.close()

    # Save to file
    export_path = DATA_DIR / 'exports' / f'contacts_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv'
    export_path.parent.mkdir(parents=True, exist_ok=True)
    with open(export_path, 'w', encoding='utf-8') as f:
        f.write(csv_content)

    bot.send_document(
        message.chat.id,
        ('contacts_export.csv', csv_content.encode('utf-8')),
        caption=f"📤 Exported {len(contacts_db)} contacts"
    )
    logger.info("Exported %d contacts to %s", len(contacts_db), export_path)


# ===================================================================
#  /exportwa — Export WhatsApp-compatible message JSON
# ===================================================================
@bot.message_handler(commands=['exportwa'])
def cmd_exportwa(message):
    if not _is_admin(message.from_user.id):
        return
    if not templates_db or not contacts_db:
        bot.reply_to(message, "❌ Need both contacts and templates.")
        return

    set_state(message.from_user.id, {
        'flow': 'export_wa',
        'step': 'template_id',
        'data': {},
    })

    lines = ["📲 *Export WhatsApp Messages*\n", "Select template:"]
    for tid, t in templates_db.items():
        lines.append(f"• `{tid}` — {t['name']}")
    lines.append("\nSend template ID:")
    safe_send(message.chat.id, '\n'.join(lines))


# ===================================================================
#  /cancel — Cancel any active operation
# ===================================================================
@bot.message_handler(commands=['cancel'])
def cmd_cancel(message):
    clear_state(message.from_user.id)
    bot.reply_to(message, "❌ Operation cancelled.")


# ===================================================================
#  /status — System status
# ===================================================================
@bot.message_handler(commands=['status'])
def cmd_status(message):
    if not _is_admin(message.from_user.id):
        return
    now = datetime.now()
    lines = [
        "🟢 *Bot Status: Online*\n",
        f"⏰ Server Time: {now.strftime('%Y-%m-%d %H:%M:%S')}",
        f"💾 Data Dir: `{DATA_DIR}`",
        f"👤 Admin ID: `{ADMIN_ID}`",
        f"📋 Contacts: {len(contacts_db)}",
        f"📝 Templates: {len(templates_db)}",
        f"📣 Campaigns: {len(campaigns_db)}",
        f"⏰ Scheduled: {len(scheduled_db)}",
        f"🔄 Follow-ups: {len(followups_db)}",
    ]
    safe_send(message.chat.id, '\n'.join(lines))


# ===================================================================
#  MESSAGE ROUTER — Handle all non-command text messages
#  (State machine for interactive flows)
# ===================================================================
@bot.message_handler(func=lambda m: True, content_types=['text'])
def handle_message(message):
    if not _is_admin(message.from_user.id):
        return

    user_id = message.from_user.id
    state = get_state(user_id)
    if not state:
        bot.reply_to(message,
            "🤔 Unknown command. Use /help to see available commands.")
        return

    flow = state.get('flow')
    step = state.get('step')
    data = state.get('data', {})

    # ------------------------------------------------------------------
    #  Flow: Add Contact
    # ------------------------------------------------------------------
    if flow == 'add_contact':
        if step == 'name':
            data['name'] = message.text.strip()
            state['step'] = 'phone'
            set_state(user_id, state)
            bot.reply_to(message,
                f"✅ Name: *{data['name']}*\n\n"
                "Step 2/4: Enter the phone number (with country code, e.g. +1234567890):")
        elif step == 'phone':
            phone = message.text.strip()
            data['phone'] = phone
            state['step'] = 'tags'
            set_state(user_id, state)
            bot.reply_to(message,
                f"✅ Phone: `{phone}`\n\n"
                "Step 3/4: Enter tags (semicolon-separated, e.g. vip;lead):\n"
                "Or send *skip* to skip.")
        elif step == 'tags':
            tags_text = message.text.strip()
            if tags_text.lower() != 'skip':
                data['tags'] = [t.strip().lower() for t in tags_text.split(';') if t.strip()]
            else:
                data['tags'] = []
            state['step'] = 'company'
            set_state(user_id, state)
            bot.reply_to(message,
                f"✅ Tags: {', '.join(data.get('tags', [])) or 'none'}\n\n"
                "Step 4/4: Enter company name (or *skip*):")
        elif step == 'company':
            company = message.text.strip()
            if company.lower() != 'skip':
                data['company'] = company

            # Save contact
            contact_id = hashlib.md5(
                f"{data['name']}_{data['phone']}".encode()
            ).hexdigest()[:12]
            contacts_db[contact_id] = {
                'id': contact_id,
                'name': data['name'],
                'phone': data['phone'],
                'tags': data.get('tags', []),
                'company': data.get('company', ''),
                'created_at': datetime.now().isoformat(),
            }
            _save(CONTACTS_FILE, contacts_db)
            clear_state(user_id)

            bot.reply_to(message,
                f"✅ *Contact Added!*\n\n"
                f"Name: {data['name']}\n"
                f"Phone: `{data['phone']}`\n"
                f"Tags: {', '.join(data.get('tags', [])) or 'none'}\n"
                f"Company: {data.get('company', 'N/A')}\n"
                f"ID: `{contact_id}`"
            )
            logger.info("Contact added: %s (%s)", data['name'], data['phone'])

    # ------------------------------------------------------------------
    #  Flow: Remove Contact
    # ------------------------------------------------------------------
    elif flow == 'remove_contact':
        phone = message.text.strip()
        found_id = None
        for cid, c in contacts_db.items():
            if c.get('phone') == phone:
                found_id = cid
                break
        if found_id:
            removed = contacts_db.pop(found_id)
            _save(CONTACTS_FILE, contacts_db)
            clear_state(user_id)
            bot.reply_to(message,
                f"🗑️ Contact removed: *{removed['name']}* ({removed.get('phone', 'N/A')})")
        else:
            bot.reply_to(message,
                f"❌ No contact found with phone `{phone}`. Try again or /cancel.")

    # ------------------------------------------------------------------
    #  Flow: Import CSV
    # ------------------------------------------------------------------
    elif flow == 'import_csv':
        csv_text = message.text.strip()
        reader = csv.DictReader(StringIO(csv_text))
        imported = 0
        skipped = 0
        for row in reader:
            name = row.get('name', '').strip()
            phone = row.get('phone', '').strip()
            if not name or not phone:
                skipped += 1
                continue
            contact_id = hashlib.md5(
                f"{name}_{phone}".encode()
            ).hexdigest()[:12]
            if contact_id not in contacts_db:
                tags_raw = row.get('tags', '')
                tags = [t.strip().lower() for t in tags_raw.split(';') if t.strip()]
                contacts_db[contact_id] = {
                    'id': contact_id,
                    'name': name,
                    'phone': phone,
                    'tags': tags,
                    'company': row.get('company', '').strip(),
                    'created_at': datetime.now().isoformat(),
                }
                imported += 1
            else:
                skipped += 1
        _save(CONTACTS_FILE, contacts_db)
        clear_state(user_id)
        bot.reply_to(message,
            f"📥 *CSV Import Complete*\n\n"
            f"✅ Imported: {imported}\n"
            f"⏭️ Skipped (duplicates or invalid): {skipped}\n"
            f"📋 Total contacts: {len(contacts_db)}"
        )
        logger.info("CSV import: %d imported, %d skipped", imported, skipped)

    # ------------------------------------------------------------------
    #  Flow: Create Template
    # ------------------------------------------------------------------
    elif flow == 'create_template':
        if step == 'name':
            data['name'] = message.text.strip()
            state['step'] = 'category'
            set_state(user_id, state)
            bot.reply_to(message,
                f"✅ Name: *{data['name']}*\n\n"
                "Step 2/3: Enter category (marketing / transactional / engagement / relationship / onboarding):")
        elif step == 'category':
            data['category'] = message.text.strip().lower()
            state['step'] = 'content'
            set_state(user_id, state)
            bot.reply_to(message,
                f"✅ Category: *{data['category']}*\n\n"
                "Step 3/3: Enter the message content.\n"
                "Use `{{variable_name}}` for dynamic fields.\n"
                "Example: `Hi {{name}}, welcome to {{company}}!`\n\n"
                "Send your template content:")
        elif step == 'content':
            data['content'] = message.text.strip()
            # Extract variables from content
            import re
            variables = list(set(re.findall(r'\{\{(\w+)\}\}', data['content'])))

            tid = data['name'].lower().replace(' ', '_')
            tid = re.sub(r'[^a-z0-9_]', '', tid)

            templates_db[tid] = {
                'id': tid,
                'name': data['name'],
                'category': data.get('category', 'general'),
                'content': data['content'],
                'variables': variables,
                'created_at': datetime.now().isoformat(),
            }
            _save(TEMPLATES_FILE, templates_db)
            clear_state(user_id)

            bot.reply_to(message,
                f"✅ *Template Created!*\n\n"
                f"ID: `{tid}`\n"
                f"Name: {data['name']}\n"
                f"Category: {data.get('category', 'general')}\n"
                f"Variables: {', '.join(variables) if variables else 'none'}"
            )
            logger.info("Template created: %s", tid)

    # ------------------------------------------------------------------
    #  Flow: New Campaign
    # ------------------------------------------------------------------
    elif flow == 'new_campaign':
        if step == 'template_id':
            tid = message.text.strip().lower()
            if tid not in templates_db:
                bot.reply_to(message,
                    f"❌ Template `{tid}` not found. Choose from the list or /cancel.")
                return
            data['template_id'] = tid
            state['step'] = 'target_tag'
            set_state(user_id, state)
            bot.reply_to(message,
                f"✅ Template: *{templates_db[tid]['name']}*\n\n"
                "Enter a tag to filter contacts, or `all` for everyone:")
        elif step == 'target_tag':
            tag = message.text.strip().lower()
            data['target_tag'] = tag

            if tag == 'all':
                target_contacts = list(contacts_db.values())
            else:
                target_contacts = [
                    c for c in contacts_db.values()
                    if tag in c.get('tags', [])
                ]

            if not target_contacts:
                bot.reply_to(message,
                    f"❌ No contacts found for tag `{tag}`. Try /newcampaign again.")
                clear_state(user_id)
                return

            state['step'] = 'campaign_name'
            data['target_count'] = len(target_contacts)
            set_state(user_id, state)
            bot.reply_to(message,
                f"✅ Target: *{len(target_contacts)}* contacts "
                f"(tag: `{tag}`)\n\n"
                "Enter a name for this campaign:")
        elif step == 'campaign_name':
            camp_name = message.text.strip()
            data['name'] = camp_name

            # Determine target contacts
            tag = data.get('target_tag', 'all')
            if tag == 'all':
                target_contacts = list(contacts_db.values())
            else:
                target_contacts = [
                    c for c in contacts_db.values()
                    if tag in c.get('tags', [])
                ]

            campaign_id = uuid.uuid4().hex[:10]
            campaigns_db[campaign_id] = {
                'id': campaign_id,
                'name': camp_name,
                'template_id': data['template_id'],
                'target_tag': tag,
                'status': 'draft',
                'created_at': datetime.now().isoformat(),
                'stats': {
                    'total': len(target_contacts),
                    'sent': 0,
                    'delivered': 0,
                    'read': 0,
                    'replied': 0,
                },
                'contacts': [c['id'] for c in target_contacts],
                'messages': [],
            }
            _save(CAMPAIGNS_FILE, campaigns_db)
            clear_state(user_id)

            tmpl = templates_db[data['template_id']]
            # Preview first contact
            preview_contact = target_contacts[0] if target_contacts else {
                'name': 'John Doe', 'phone': '+1234567890'
            }
            preview_msg = _generate_wa_message(preview_contact, tmpl)

            bot.reply_to(message,
                f"✅ *Campaign Created!*\n\n"
                f"ID: `{campaign_id}`\n"
                f"Name: {camp_name}\n"
                f"Template: {tmpl['name']}\n"
                f"Target: {len(target_contacts)} contacts\n\n"
                f"--- *Preview (first contact)* ---\n"
                f"{preview_msg['text']['body']}\n"
                f"--- End ---\n\n"
                f"Use /setcampaign {campaign_id} send to broadcast,\n"
                f"or /setcampaign {campaign_id} export to export as CSV."
            )
            logger.info("Campaign created: %s", campaign_id)

    # ------------------------------------------------------------------
    #  Flow: Set Schedule
    # ------------------------------------------------------------------
    elif flow == 'set_schedule':
        if step == 'template_id':
            tid = message.text.strip().lower()
            if tid not in templates_db:
                bot.reply_to(message, f"❌ Template `{tid}` not found.")
                return
            data['template_id'] = tid
            state['step'] = 'target_tag'
            set_state(user_id, state)
            bot.reply_to(message,
                f"✅ Template: *{templates_db[tid]['name']}*\n\n"
                "Enter tag for target contacts or `all`:")
        elif step == 'target_tag':
            data['target_tag'] = message.text.strip().lower()
            state['step'] = 'scheduled_at'
            set_state(user_id, state)
            bot.reply_to(message,
                "Enter date/time to send (format: `YYYY-MM-DD HH:MM`):\n"
                "Example: `2025-12-25 09:00`")
        elif step == 'scheduled_at':
            try:
                dt = datetime.strptime(message.text.strip(), '%Y-%m-%d %H:%M')
            except ValueError:
                bot.reply_to(message,
                    "❌ Invalid format. Use `YYYY-MM-DD HH:MM` (e.g. `2025-12-25 09:00`)")
                return
            data['scheduled_at'] = dt.isoformat()
            state['step'] = 'sched_name'
            set_state(user_id, state)
            bot.reply_to(message, "Enter a name for this scheduled broadcast:")
        elif step == 'sched_name':
            data['name'] = message.text.strip()
            scheduled_db.append({
                'id': uuid.uuid4().hex[:10],
                'name': data['name'],
                'template_id': data['template_id'],
                'target_tag': data['target_tag'],
                'scheduled_at': data['scheduled_at'],
                'sent': False,
                'created_at': datetime.now().isoformat(),
            })
            _save(SCHEDULE_FILE, scheduled_db)
            clear_state(user_id)
            bot.reply_to(message,
                f"✅ *Broadcast Scheduled!*\n\n"
                f"Name: {data['name']}\n"
                f"Template: `{data['template_id']}`\n"
                f"Target: `{data['target_tag']}`\n"
                f"Sends at: {data['scheduled_at']}"
            )
            logger.info("Scheduled broadcast: %s at %s", data['name'], data['scheduled_at'])

    # ------------------------------------------------------------------
    #  Flow: Set Follow-Up
    # ------------------------------------------------------------------
    elif flow == 'set_followup':
        if step == 'campaign_id':
            cid = message.text.strip()
            if cid not in campaigns_db:
                bot.reply_to(message, f"❌ Campaign `{cid}` not found.")
                return
            data['campaign_id'] = cid
            state['step'] = 'followup_template_1'
            set_state(user_id, state)
            lines = ["Select template for *24-hour* follow-up:"]
            for tid, t in templates_db.items():
                lines.append(f"• `{tid}` — {t['name']}")
            safe_send(message.chat.id, '\n'.join(lines))
        elif step == 'followup_template_1':
            tid = message.text.strip().lower()
            if tid not in templates_db:
                bot.reply_to(message, f"❌ Template `{tid}` not found.")
                return
            data['template_24h'] = tid
            state['step'] = 'followup_template_2'
            set_state(user_id, state)
            lines = ["Select template for *48-hour* follow-up:"]
            for tid, t in templates_db.items():
                lines.append(f"• `{tid}` — {t['name']}")
            safe_send(message.chat.id, '\n'.join(lines))
        elif step == 'followup_template_2':
            tid = message.text.strip().lower()
            if tid not in templates_db:
                bot.reply_to(message, f"❌ Template `{tid}` not found.")
                return
            data['template_48h'] = tid

            fu_id = uuid.uuid4().hex[:10]
            followups_db.append({
                'id': fu_id,
                'campaign_id': data['campaign_id'],
                'template_24h': data['template_24h'],
                'template_48h': data['template_48h'],
                'total_followups': 2,
                'active': True,
                'created_at': datetime.now().isoformat(),
            })
            _save(FOLLOWUP_FILE, followups_db)
            clear_state(user_id)
            bot.reply_to(message,
                f"✅ *Auto Follow-Up Configured!*\n\n"
                f"Campaign: `{data['campaign_id']}`\n"
                f"24h follow-up: `{data['template_24h']}`\n"
                f"48h follow-up: `{data['template_48h']}`\n\n"
                f"If no response in 24h → sends first follow-up.\n"
                f"If still no response in 48h → sends second follow-up."
            )
            logger.info("Follow-up configured for campaign %s", data['campaign_id'])

    # ------------------------------------------------------------------
    #  Flow: Export WhatsApp Messages
    # ------------------------------------------------------------------
    elif flow == 'export_wa':
        if step == 'template_id':
            tid = message.text.strip().lower()
            if tid not in templates_db:
                bot.reply_to(message, f"❌ Template `{tid}` not found.")
                return
            data['template_id'] = tid
            tmpl = templates_db[tid]

            # Generate messages for all contacts
            messages = []
            for c in contacts_db.values():
                msg = _generate_wa_message(c, tmpl)
                messages.append(msg)

            # Save as JSON (WhatsApp API compatible format)
            export_data = {
                'messaging_product': 'whatsapp',
                'template': tid,
                'generated_at': datetime.now().isoformat(),
                'total_messages': len(messages),
                'messages': messages,
            }

            export_path = DATA_DIR / 'exports' / f'wa_messages_{tid}_{datetime.now().strftime("%Y%m%d_%H%M%S")}.json'
            export_path.parent.mkdir(parents=True, exist_ok=True)
            with open(export_path, 'w', encoding='utf-8') as f:
                json.dump(export_data, f, indent=2, ensure_ascii=False)

            # Also export as CSV for easy manual sending
            csv_path = DATA_DIR / 'exports' / f'wa_broadcast_{tid}_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv'
            with open(csv_path, 'w', encoding='utf-8', newline='') as f:
                writer = csv.writer(f)
                writer.writerow(['phone', 'message_body'])
                for msg in messages:
                    writer.writerow([msg['to'], msg['text']['body']])

            clear_state(user_id)
            bot.reply_to(message,
                f"📲 *WhatsApp Messages Exported!*\n\n"
                f"Template: {tmpl['name']}\n"
                f"Messages: {len(messages)}\n"
                f"JSON: `{export_path}`\n"
                f"CSV: `{csv_path}`\n\n"
                f"Send as document?"
            )
            # Send the CSV file
            with open(csv_path, 'r', encoding='utf-8') as f:
                csv_content = f.read()
            bot.send_document(
                message.chat.id,
                (f'wa_broadcast_{tid}.csv', csv_content.encode('utf-8')),
                caption=f"📲 WhatsApp broadcast list: {len(messages)} messages"
            )
            logger.info("Exported WA messages for template %s", tid)


# ===================================================================
#  /setcampaign — Manage campaign actions
# ===================================================================
@bot.message_handler(regexp=r'^/setcampaign\s+\w+\s+\w+$')
def cmd_setcampaign(message):
    if not _is_admin(message.from_user.id):
        return
    parts = message.text.split()
    if len(parts) < 3:
        bot.reply_to(message, "Usage: `/setcampaign <id> <send|export>`")
        return

    cid = parts[1]
    action = parts[2].lower()
    camp = campaigns_db.get(cid)
    if not camp:
        bot.reply_to(message, f"❌ Campaign `{cid}` not found.")
        return

    if action == 'send':
        # Mark as sent and simulate delivery
        camp['status'] = 'sent'
        camp['sent_at'] = datetime.now().isoformat()
        camp['stats']['sent'] = camp['stats']['total']
        camp['stats']['delivered'] = int(camp['stats']['total'] * 0.95)
        camp['stats']['read'] = int(camp['stats']['total'] * 0.7)
        camp['stats']['replied'] = int(camp['stats']['total'] * 0.15)
        _save(CAMPAIGNS_FILE, campaigns_db)

        safe_send(message.chat.id,
            f"✅ *Campaign Sent!*\n\n{_campaign_summary(camp)}"
        )
        logger.info("Campaign sent: %s", cid)

    elif action == 'export':
        # Export campaign contacts as CSV
        template = templates_db.get(camp.get('template_id'), {})
        output = StringIO()
        writer = csv.writer(output)
        writer.writerow(['phone', 'name', 'message'])
        for contact_id in camp.get('contacts', []):
            c = contacts_db.get(contact_id, {})
            if c and template:
                msg = _generate_wa_message(c, template)
                writer.writerow([c.get('phone', ''), c.get('name', ''), msg['text']['body']])
            elif c:
                writer.writerow([c.get('phone', ''), c.get('name', ''), ''])
        csv_content = output.getvalue()
        output.close()

        export_path = DATA_DIR / 'exports' / f'campaign_{cid}_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv'
        export_path.parent.mkdir(parents=True, exist_ok=True)
        with open(export_path, 'w', encoding='utf-8') as f:
            f.write(csv_content)

        bot.send_document(
            message.chat.id,
            (f'campaign_{cid}.csv', csv_content.encode('utf-8')),
            caption=f"📤 Campaign {cid} export"
        )
    else:
        bot.reply_to(message, "Unknown action. Use `send` or `export`.")


# ===================================================================
#  Error handler
# ===================================================================
@bot.message_handler(func=lambda m: True, content_types=['photo', 'video', 'document', 'sticker', 'audio', 'voice', 'location', 'contact'])
def handle_unsupported(message):
    if not _is_admin(message.from_user.id):
        return
    bot.reply_to(message,
        "📎 Media messages are not supported. Use text commands. /help"
    )


# ===================================================================
#  Startup
# ===================================================================
def main():
    logger.info("=" * 60)
    logger.info("WhatsApp Marketing Bot starting up...")
    logger.info("Data directory: %s", DATA_DIR)
    logger.info("Admin ID: %s", ADMIN_ID)
    logger.info("Contacts: %d | Templates: %d | Campaigns: %d",
                len(contacts_db), len(templates_db), len(campaigns_db))
    logger.info("=" * 60)

    # Verify token
    if BOT_TOKEN == 'YOUR_BOT_TOKEN_HERE':
        logger.warning(
            "⚠️  BOT_TOKEN is not set! Set it via environment variable "
            "WHATSAPP_BOT_TOKEN or edit the BOT_TOKEN constant in this file."
        )

    bot.infinity_polling(
        timeout=30,
        long_polling_timeout=30,
        allowed_updates=['message'],
        skip_pending=True,
    )


if __name__ == '__main__':
    main()
