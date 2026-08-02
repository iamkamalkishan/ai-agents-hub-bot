# 🤖 AI Agents Hub - Complete Documentation

## 📋 Table of Contents
1. [Overview](#overview)
2. [Products & Pricing](#products--pricing)
3. [Bot Features](#bot-features)
4. [Setup Guide](#setup-guide)
5. [User Guide](#user-guide)
6. [Admin Guide](#admin-guide)
7. [Payment System](#payment-system)
8. [Demo System](#demo-system)
9. [Troubleshooting](#troubleshooting)

---

## 🎯 Overview

**AI Agents Hub** is a SaaS platform selling ready-made AI chatbots for businesses. We offer 6 different bots that automate customer support, lead generation, content creation, and more.

### Key Features:
- ✅ **6 AI Bot Products** ready to deploy
- ✅ **Automated Payment System** (UPI)
- ✅ **Order Management** with tracking
- ✅ **Lead Capture** for sales
- ✅ **Live Demo** system
- ✅ **Admin Notifications** for orders

---

## 💰 Products & Pricing

### 1. 💬 Customer Support Bot
**Price:** ₹1,999 (One-Time) | ₹299/month

**Features:**
- 24/7 Auto Reply
- Order Tracking
- Multi-language Support (Hindi/English)
- FAQ Auto-Response
- Ticket Creation

**Best For:** E-commerce, Service Businesses, SaaS Companies

---

### 2. 📊 Lead Generation Bot
**Price:** ₹2,499 (One-Time) | ₹399/month

**Features:**
- Auto Lead Capture
- Lead Scoring (Hot/Warm/Cold)
- CRM Integration
- Follow-up Automation
- Analytics Dashboard

**Best For:** Real Estate, Coaching, B2B Services

---

### 3. ✍️ Content Writer Bot
**Price:** ₹999 (One-Time) | ₹149/month

**Features:**
- SEO Optimized Articles
- Social Media Captions
- Email Templates
- Blog Posts
- Bulk Generation

**Best For:** Bloggers, Digital Marketers, Agencies

---

### 4. 📢 WhatsApp Marketing Bot
**Price:** ₹1,499 (One-Time) | ₹249/month

**Features:**
- Bulk Messages
- Auto Follow-up
- Broadcast Lists
- Template Messages
- Analytics

**Best For:** Local Businesses, E-commerce, Events

---

### 5. 🛒 Deals Bot
**Price:** ₹799 (One-Time) | ₹129/month

**Features:**
- Auto Deal Finding
- Price Comparison
- Affiliate Links
- Category Filters
- Alert System

**Best For:** Affiliate Marketers, Deal Hunters

---

### 6. 🎯 Social Media Bot
**Price:** ₹1,299 (One-Time) | ₹199/month

**Features:**
- Auto Content Creation
- Multi-platform Posting
- Hashtag Optimization
- Analytics
- Scheduling

**Best For:** Social Media Managers, Influencers, Businesses

---

## 🤖 Bot Features

### Main Menu Options:
| Button | Function |
|--------|----------|
| 🤖 Products | View all 6 AI bots |
| 💰 Pricing | Check prices & plans |
| 🛒 Order Now | Place new order |
| 📦 My Orders | Check order status |
| 🎮 Live Demo | Try interactive demos |
| 📞 Support | Contact human support |

### Deep Links (Website → Bot):
| Product | Demo Link | Buy Link |
|---------|-----------|----------|
| Support Bot | `?start=demo_support` | `?start=buy_support` |
| Lead Gen | `?start=demo_leads` | `?start=buy_leads` |
| Content Writer | `?start=demo_content` | `?start=buy_content` |
| WhatsApp Marketing | `?start=demo_whatsapp` | `?start=buy_whatsapp` |
| Deals Bot | `?start=demo_deals` | `?start=buy_deals` |
| Social Media | `?start=demo_social` | `?start=buy_social` |

---

## ⚙️ Setup Guide

### Prerequisites:
- Python 3.8+
- Telegram Bot Token
- UPI ID for payments

### Installation:

```bash
# 1. Clone the repository
cd ~/ai-agents-hub-bot

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure bot token in bot_v3.py
# BOT_TOKEN = "your_bot_token_here"

# 4. Run the bot
python3 bot_v3.py
```

### Configuration (bot_v3.py):
```python
BOT_TOKEN = "8900119486:YOUR_TOKEN"
ADMIN_CHAT_ID = 928948673  # Your Telegram user ID
UPI_ID = "7004384886@kotakbank"
```

---

## 👤 User Guide

### How to Start:
1. Open Telegram
2. Search for **@aiagents_support_bot**
3. Click **Start** or send `/start`
4. Use the menu buttons to navigate

### How to Buy:
1. Click **🤖 Products** or **🛒 Order Now**
2. Select a product
3. Click **💳 Buy Now**
4. Note your **Order ID**
5. Pay via UPI to `7004384886@kotakbank`
6. Send payment screenshot to bot
7. Wait for admin confirmation
8. Bot delivered in 24 hours!

### How to Check Order Status:
1. Click **📦 My Orders**
2. Enter your **Order ID** (e.g., `ORD-123456`)
3. See current status

### How to Try Demo:
1. Click **🎮 Live Demo**
2. Select a product
3. Watch the interactive demo
4. See how the bot works in real-time

---

## 🔧 Admin Guide

### Admin Notifications:
When someone places an order, you'll receive:
- User details (name, username)
- Product & price
- Order ID
- Payment confirmation button

### Order Management:
1. Receive notification with order details
2. Click **✅ Confirm** after verifying payment
3. Or **❌ Reject** if payment not received

### Order Status Options:
- `pending_payment` - Waiting for payment
- `pending_verification` - Payment received, verifying
- `confirmed` - Payment verified
- `delivered` - Bot delivered to customer
- `cancelled` - Order cancelled

---

## 💳 Payment System

### Payment Flow:
```
User clicks Buy → Order ID created → User pays via UPI → 
User sends screenshot → Admin notified → Admin confirms → 
Bot delivered
```

### UPI Details:
- **UPI ID:** `7004384886@kotakbank`
- **Name:** (Your name)

### Payment Verification:
1. User sends screenshot
2. Bot forwards to admin (chat_id: 928948673)
3. Admin checks payment
4. Admin clicks Confirm/Reject
5. User gets notified

---

## 🎮 Demo System

### How Demos Work:
1. User clicks "Try Demo" on website or bot
2. Bot shows interactive chat simulation
3. User sees "You" messages and "Bot" responses
4. Demo ends with Buy Now button

### Demo Products:
- **Support Bot:** Customer support simulation
- **Lead Gen:** Lead capture simulation
- **Content Writer:** Content creation simulation
- **WhatsApp:** Marketing campaign simulation
- **Deals Bot:** Deal finding simulation
- **Social Media:** Post creation simulation

---

## 🐛 Troubleshooting

### Common Issues:

**1. Bot not responding:**
```bash
# Check if bot is running
ps aux | grep bot_v3

# Restart bot
kill -9 $(pgrep -f "bot_v3")
python3 bot_v3.py
```

**2. 409 Conflict Error:**
- Another instance is running
- Kill all bot processes
- Restart fresh

**3. Demo not showing:**
- Check if bot_v3.py is updated
- Restart bot after changes
- Clear Telegram cache

**4. Payment not received:**
- Check UPI ID is correct
- Verify screenshot is clear
- Contact admin

---

## 📁 File Structure

```
ai-agents-hub-bot/
├── bot_v3.py          # Main bot (v3 with payments)
├── bot_v2.py          # Previous version
├── bot.py             # Old config
├── handlers.py        # Old handlers
├── responses.py       # Old responses
├── main.py            # Old entry point
├── requirements.txt   # Python dependencies
├── leads.json         # Captured leads data
├── orders.json        # Order tracking data
└── README.md          # This documentation
```

---

## 🔗 Important Links

- **Website:** [aiagents.youthhosting.in](https://aiagents.youthosting.in)
- **Bot:** [@aiagents_support_bot](https://t.me/aiagents_support_bot)
- **Support:** [@awaaraladkaa](https://t.me/awaaraladkaa)
- **WhatsApp:** [wa.me/919304486938](https://wa.me/919304486938)

---

## 📞 Support

For any issues:
- **Telegram:** @awaaraladkaa
- **WhatsApp:** 9304486938
- **Email:** (Your email)

---

## 📝 Version History

### v3.0 (Latest)
- ✅ Payment system with UPI
- ✅ Order ID generation
- ✅ Admin notifications
- ✅ Interactive demos
- ✅ Lead capture

### v2.0
- Basic product listing
- Simple responses

### v1.0
- Initial release

---

**Last Updated:** August 1, 2026
**Author:** AI Agents Hub Team
