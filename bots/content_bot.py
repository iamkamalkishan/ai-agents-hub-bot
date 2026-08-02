#!/usr/bin/env python3
"""
Content Writer Bot for Telegram
Production-ready template-based content generation bot.
Features: blog articles, social media posts, product descriptions,
email templates, hashtags, SEO meta descriptions.
"""

import os
import json
import logging
import random
import time
from datetime import datetime
from pathlib import Path

import telebot
from telebot import types

# ── Configuration ──────────────────────────────────────────────────────
BOT_TOKEN = 'YOUR_BOT_TOKEN_HERE'
ADMIN_ID = 123456789
DATA_DIR = os.path.expanduser('~/.hermes/data/content_bot')

# ── Logging ────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(name)s: %(message)s',
    handlers=[
        logging.FileHandler(os.path.join(DATA_DIR, 'content_bot.log'), encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger('ContentWriterBot')

# ── Ensure data directory ──────────────────────────────────────────────
Path(DATA_DIR).mkdir(parents=True, exist_ok=True)

# ── Bot instance ───────────────────────────────────────────────────────
bot = telebot.TeleBot(BOT_TOKEN, parse_mode='HTML')

# ── History file ───────────────────────────────────────────────────────
HISTORY_FILE = os.path.join(DATA_DIR, 'content_history.json')

def load_history():
    """Load content generation history from JSON file."""
    if os.path.exists(HISTORY_FILE):
        try:
            with open(HISTORY_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError):
            logger.warning("History file corrupted, resetting.")
    return {"generations": [], "stats": {
        "total_generated": 0, "by_type": {}, "by_category": {}, "by_tone": {}
    }}

def save_history(data):
    """Save content generation history to JSON file."""
    try:
        with open(HISTORY_FILE, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    except IOError as e:
        logger.error(f"Failed to save history: {e}")

content_history = load_history()

# ── User state tracking ───────────────────────────────────────────────
user_states = {}  # chat_id -> current workflow state

CATEGORIES = ["tech", "fashion", "food", "health", "business"]
TONES = ["professional", "casual", "funny", "formal"]
LENGTHS = {"short": 100, "medium": 300, "long": 1000}

# ── Content Templates ──────────────────────────────────────────────────
# Each template has category-specific variations with random fillers

TECH_TEMPLATES = {
    "blog": {
        "titles": [
            "The Future of {topic}: What You Need to Know",
            "How {topic} Is Revolutionizing the Industry",
            "A Deep Dive into {topic}: Trends and Insights",
            "Why {topic} Matters in 2024 and Beyond",
            "{topic}: The Complete Beginner's Guide",
        ],
        "intros": [
            "In today's rapidly evolving digital landscape, {topic} has emerged as a transformative force that is reshaping how we approach technology. From startups to enterprise giants, organizations are embracing this paradigm shift.",
            "The world of technology never stands still, and {topic} represents one of the most significant developments in recent memory. As we navigate through an era of unprecedented innovation, understanding this technology has become essential.",
            "Few technological advancements have generated as much excitement as {topic}. Industry experts predict it will fundamentally change the way businesses operate, communicate, and deliver value to customers.",
        ],
        "sections": [
            "Understanding the Basics\nTo truly appreciate the impact of {topic}, it's essential to understand its foundational principles. At its core, this technology leverages advanced algorithms and computational methods to solve complex problems that were previously intractable. The architecture behind {topic} combines scalability with efficiency, enabling real-world applications across multiple domains.",
            "Current State of the Market\nThe market for {topic} has experienced exponential growth over the past few years. According to industry reports, adoption rates have increased by over 200% annually. Major players including Google, Microsoft, and Amazon have invested billions in developing their own implementations, while a vibrant ecosystem of startups continues to push the boundaries of what's possible.",
            "Key Benefits and Advantages\nImplementing {topic} offers numerous advantages for organizations of all sizes. Enhanced efficiency, reduced operational costs, and improved decision-making are just the beginning. Companies that have adopted this technology report significant competitive advantages, including faster time-to-market and better customer experiences.",
            "Challenges and Considerations\nDespite its promise, {topic} is not without challenges. Integration with legacy systems, the need for specialized talent, and concerns around data privacy remain significant hurdles. Organizations must carefully evaluate their readiness and develop a comprehensive strategy before embarking on implementation.",
            "Future Outlook\nLooking ahead, the trajectory for {topic} is overwhelmingly positive. Emerging trends suggest we're only scratching the surface of what's possible. As the technology matures and becomes more accessible, we can expect to see even more innovative applications and widespread adoption across industries.",
        ],
        "conclusions": [
            "In conclusion, {topic} represents a pivotal moment in technological evolution. Organizations that embrace this change and invest in understanding its potential will be well-positioned to thrive in the digital future. The key is to start now, experiment boldly, and iterate continuously.",
            "As we've explored, {topic} is more than just a buzzword—it's a fundamental shift in how technology creates value. The organizations that recognize this and act decisively will define the next decade of innovation.",
        ],
    },
    "product": {
        "descriptions": [
            "Introducing our cutting-edge {product}, designed specifically for the modern tech professional. This {product} combines powerful performance with intuitive design, delivering an unparalleled user experience. Whether you're building complex systems or streamlining workflows, our {product} provides the tools you need to succeed. Featuring state-of-the-art architecture and seamless integration capabilities, it's the ultimate solution for forward-thinking teams.",
            "Meet the {product}—built for developers, by developers. Packed with advanced features and lightning-fast processing, this {product} transforms how you work. Its robust API ecosystem and extensive documentation make integration a breeze. Join thousands of satisfied users who have already made the switch.",
        ],
    },
    "email": {
        "templates": [
            "Subject: Introducing {product} - Transform Your Workflow\n\nHi {name},\n\nI'm excited to share our latest innovation in the tech space. The {product} is designed to solve the exact challenges you face daily.\n\nKey highlights:\n• {benefit1}\n• {benefit2}\n• {benefit3}\n\nWe'd love to give you an exclusive early access. Simply reply to this email to get started.\n\nBest regards,\nThe Team",
            "Subject: Quick Update on {product} Development\n\nDear {name},\n\nI wanted to personally update you on our progress with {product}. We've achieved several key milestones this quarter and are on track for an exciting launch.\n\nHere's what's new:\n→ {benefit1}\n→ {benefit2}\n→ {benefit3}\n\nWe value your partnership and look forward to your feedback.\n\nWarm regards,\nThe Team",
        ],
    },
}

FASHION_TEMPLATES = {
    "blog": {
        "titles": [
            "The Ultimate Guide to {topic} This Season",
            "{topic}: How to Master the Look",
            "Style Report: Everything You Need to Know About {topic}",
            "{topic} Trends That Are Dominating 2024",
            "From Runway to Real Life: The {topic} Edition",
        ],
        "intros": [
            "Fashion is more than clothing—it's a form of self-expression, and {topic} is leading the conversation this season. From bold statements to subtle elegance, this trend is redefining what it means to dress with intention.",
            "The fashion world is buzzing about {topic}, and for good reason. This trend captures the perfect balance between timeless style and contemporary innovation, making it accessible to fashion lovers everywhere.",
            "Style evolves, but some trends leave a lasting impression. {topic} is one of those rare movements that transcends seasons, offering a fresh perspective on how we approach our everyday wardrobe.",
        ],
        "sections": [
            "The Origins of This Trend\nEvery great fashion movement has its roots, and {topic} is no exception. Drawing inspiration from street culture, high fashion runways, and cross-cultural influences, this trend has evolved into a global phenomenon. Designers worldwide have embraced its versatility and expressive potential.",
            "How to Style {topic}\nThe beauty of {topic} lies in its adaptability. For a casual daytime look, pair it with neutral tones and minimal accessories. For evening elegance, consider layering with metallic accents and statement jewelry. The key is to let the piece speak while maintaining overall harmony.",
            "Best Brands and Designers\nLeading fashion houses have all incorporated elements of {topic} into their latest collections. From luxury labels to accessible high-street brands, there are options at every price point. Look for quality fabrics, thoughtful construction, and designs that complement your personal style.",
            "Celebrity Inspiration\nYour favorite style icons are already embracing {topic}. From red carpet appearances to street style captures, celebrities are proving that this trend works for every occasion. Take cues from their styling choices and adapt them to fit your own aesthetic.",
            "Sustainability Angle\nAs the fashion industry moves toward greater sustainability, {topic} aligns perfectly with the conscious consumer movement. Many of the pieces in this trend are timeless enough to wear season after season, reducing the need for fast fashion purchases.",
        ],
        "conclusions": [
            "Fashion is personal, and {topic} offers something for everyone. Whether you prefer bold statements or understated elegance, there's a way to make this trend your own. The most important rule? Wear it with confidence.",
            "As we've seen, {topic} isn't just a fleeting trend—it's a shift in how we think about personal style. Embrace it at your own pace, experiment fearlessly, and remember that true style always comes from within.",
        ],
    },
    "product": {
        "descriptions": [
            "Elevate your wardrobe with our {product}, a masterpiece of contemporary design. Crafted from premium materials and finished with meticulous attention to detail, this piece seamlessly blends comfort with sophistication. Whether dressing up for a special occasion or styling a casual ensemble, our {product} adds an effortless touch of elegance to any look.",
            "Discover the {product}—where timeless style meets modern sensibility. Every stitch tells a story of craftsmanship, every detail reflects our commitment to quality. Available in a curated range of colors and sizes to complement every body and every mood.",
        ],
    },
    "email": {
        "templates": [
            "Subject: Your New Favorites Have Arrived 🛍️\n\nHi {name},\n\nWe've just dropped our latest collection featuring {product}, and we couldn't wait to share it with you.\n\nWhat's trending:\n• {benefit1}\n• {benefit2}\n• {benefit3}\n\nAs a valued member, enjoy early access before it hits the stores.\n\nStay stylish,\nThe Fashion Team",
            "Subject: Exclusive Style Tips Just for You\n\nDear {name},\n\nThis season is all about {product}, and we've put together our top styling tips to help you wear it your way.\n\nTry pairing your {product} with:\n→ {benefit1}\n→ {benefit2}\n→ {benefit3}\n\nShop the look now and save with your exclusive discount.\n\nXO,\nThe Fashion Team",
        ],
    },
}

FOOD_TEMPLATES = {
    "blog": {
        "titles": [
            "The Ultimate Guide to {topic} for Home Cooks",
            "{topic}: A Culinary Journey Worth Taking",
            "Mastering {topic}: Tips from Professional Chefs",
            "Why {topic} Is Taking the Food World by Storm",
            "Everything You Need to Know About {topic}",
        ],
        "intros": [
            "Food has the power to bring people together, and {topic} is a perfect example of culinary artistry at its finest. Whether you're a seasoned home cook or just beginning your gastronomic journey, this dish offers something truly special.",
            "There's something magical about {topic} that captivates food lovers around the world. Its rich flavors, diverse textures, and cultural significance make it far more than just a meal—it's an experience.",
            "From bustling street markets to Michelin-starred kitchens, {topic} continues to inspire chefs and food enthusiasts alike. In this guide, we'll explore what makes this dish a timeless classic.",
        ],
        "sections": [
            "A Brief History\nThe story of {topic} spans centuries and crosses many borders. What began as humble regional cuisine has evolved into a globally celebrated dish. Each culture has added its own twist, creating a rich tapestry of flavors and traditions that continue to evolve today.\n\nEssential Ingredients\nThe secret to great {topic} lies in the quality of its ingredients. Fresh, locally sourced produce makes an enormous difference in the final result. Key components include carefully selected spices, seasonal vegetables, and quality proteins that come together to create layers of complex flavor.\n\nStep-by-Step Preparation\nCreating {topic} at home is both rewarding and surprisingly accessible. Start by preparing your mise en place—having everything chopped, measured, and ready to go. Build flavors gradually, allowing each ingredient to contribute its unique character to the dish. Patience is your greatest ally here.\n\nServing Suggestions\nThe presentation of {topic} is nearly as important as its preparation. Consider pairing it with complementary side dishes, fresh garnishes, and the right beverages. A well-composed plate elevates the dining experience from satisfying to memorable.\n\nNutritional Benefits\nBeyond its incredible taste, {topic} offers impressive nutritional value. Rich in essential vitamins, minerals, and antioxidants, this dish nourishes as well as delights. It's proof that eating well and eating deliciously are not mutually exclusive.",
        ],
        "conclusions": [
            "Whether you're cooking for family, friends, or yourself, {topic} is a dish that never disappoints. With its perfect balance of flavors, nutritional benefits, and sheer comfort, it deserves a permanent place in your recipe collection.",
            "Great food is about passion, quality ingredients, and a willingness to experiment. {topic} embodies all three. So grab your apron, gather your ingredients, and discover why this dish has been loved for generations.",
        ],
    },
    "product": {
        "descriptions": [
            "Introducing {product}, your new kitchen essential. Designed for both amateur cooks and culinary professionals, this product delivers exceptional performance with every use. Made from food-grade materials and built to last, {product} combines functionality with elegant design. Transform your cooking experience and discover the joy of preparing restaurant-quality meals at home.",
            "Meet the {product}—the secret weapon in every great kitchen. Expertly crafted and thoughtfully designed, it makes food preparation faster, easier, and more enjoyable. From quick weeknight dinners to elaborate weekend feasts, {product} rises to every occasion.",
        ],
    },
    "email": {
        "templates": [
            "Subject: New Recipes Featuring {product} Are Here! \U0001f37d\ufe0f\n\nHi {name},\n\nGet ready to elevate your cooking with our latest recipes using {product}.\n\nThis week's highlights:\n• {benefit1}\n• {benefit2}\n• {benefit3}\n\nDownload the free recipe guide and start cooking today.\n\nBon appetit!\nThe Food Team",
            "Subject: Your Kitchen Upgrade Starts Here\n\nDear {name},\n\nWe're thrilled to introduce {product}, designed to make every meal prep session a pleasure.\n\nWhy you'll love it:\n→ {benefit1}\n→ {benefit2}\n→ {benefit3}\n\nOrder now and get free shipping on your first purchase.\n\nHappy cooking,\nThe Food Team",
        ],
    },
}

HEALTH_TEMPLATES = {
    "blog": {
        "titles": [
            "The Complete Guide to {topic} for Better Health",
            "{topic}: What Science Says About Its Benefits",
            "How {topic} Can Transform Your Wellness Routine",
            "Expert Insights on {topic} and Your Wellbeing",
            "{topic}: Evidence-Based Benefits You Should Know",
        ],
        "intros": [
            "In the pursuit of optimal health, {topic} has emerged as a cornerstone of modern wellness. Backed by growing research and real-world results, this approach offers practical, sustainable ways to enhance your quality of life.",
            "Health is our most valuable asset, and {topic} provides a powerful framework for protecting and improving it. As more people prioritize their wellbeing, understanding the science behind {topic} has never been more important.",
            "The wellness landscape is constantly evolving, but {topic} has proven itself to be more than just a passing trend. Its evidence-based benefits and practical applications make it an essential component of any comprehensive health strategy.",
        ],
        "sections": [
            "The Science Behind {topic}\nResearchers have been studying {topic} for decades, and the evidence is compelling. Studies published in leading medical journals demonstrate significant benefits across multiple health markers. From improved cardiovascular function to enhanced mental clarity, the research consistently supports the positive impact of {topic} on overall health.\n\nPractical Implementation\nIncorporating {topic} into your daily routine doesn't require a complete lifestyle overhaul. Start with small, manageable changes and gradually build upon your success. Whether it's a morning routine, dietary adjustment, or mindfulness practice, consistency is the key to lasting results.\n\nCommon Mistakes to Avoid\nMany people approach {topic} with unrealistic expectations or incorrect information. Avoid the trap of all-or-nothing thinking, and don't fall for quick-fix promises. Sustainable health improvements come from evidence-based approaches applied consistently over time.\n\nBuilding a Support System\nYour wellness journey is more successful when you don't go it alone. Connect with like-minded individuals, consult with healthcare professionals, and leverage available resources. A strong support system makes the difference between temporary change and lasting transformation.\n\nMeasuring Progress\nTrack your progress using objective measures and subjective observations. Keep a wellness journal, monitor key health indicators, and celebrate small victories along the way. Remember that meaningful change takes time—patience and persistence are your greatest allies.",
        ],
        "conclusions": [
            "Your health journey is unique, and {topic} offers a versatile framework that adapts to your individual needs. Start where you are, use what you have, and trust the process. The investment you make in your wellbeing today pays dividends for a lifetime.",
            "Wellness is not a destination but a lifelong journey. {topic} provides the tools and knowledge to make that journey rewarding, sustainable, and truly transformative. Take the first step today—your future self will thank you.",
        ],
    },
    "product": {
        "descriptions": [
            "Discover {product}, your partner in achieving wellness goals. Formulated with clinically studied ingredients and designed for maximum bioavailability, {product} delivers real, measurable results. Whether you're focusing on energy, immunity, or overall vitality, this product provides the nutritional foundation your body needs to thrive.",
            "Introducing {product}—where science meets self-care. Developed by health experts and rigorously tested for purity and potency, this product supports your body's natural balance. Feel the difference from day one and make {product} a cornerstone of your daily wellness routine.",
        ],
    },
    "email": {
        "templates": [
            "Subject: Your Wellness Journey Starts with {product} \U0001f49a\n\nHi {name},\n\nWe believe everyone deserves to feel their best. That's why we created {product}—designed to support your unique health goals.\n\nWhat you can expect:\n• {benefit1}\n• {benefit2}\n• {benefit3}\n\nStart your 30-day wellness challenge today.\n\nTo your health,\nThe Wellness Team",
            "Subject: Simple Steps to Better Health This Week\n\nDear {name},\n\nSmall changes lead to big results. Here's how {product} fits into your wellness routine:\n\nTry this:\n→ {benefit1}\n→ {benefit2}\n→ {benefit3}\n\nClaim your exclusive wellness bundle offer before it expires.\n\nStay well,\nThe Wellness Team",
        ],
    },
}

BUSINESS_TEMPLATES = {
    "blog": {
        "titles": [
            "Strategic Insights: Mastering {topic} for Business Growth",
            "{topic}: A Business Leader's Comprehensive Guide",
            "How Top Companies Are Leveraging {topic} for Success",
            "{topic} in 2024: Strategies That Drive Results",
            "The Business Case for {topic}: ROI and Beyond",
        ],
        "intros": [
            "In today's competitive marketplace, mastering {topic} is no longer optional—it's essential for business survival and growth. Companies that invest in understanding and implementing {topic} consistently outperform their peers, achieving stronger margins and more sustainable growth trajectories.",
            "Business leaders across industries are recognizing {topic} as a critical driver of competitive advantage. The evidence is clear: organizations that prioritize {topic} see measurable improvements in efficiency, revenue, and market positioning.",
            "The intersection of strategy and execution is where {topic} delivers its greatest value. As markets become more complex and customer expectations continue to rise, businesses that embrace {topic} position themselves for long-term success.",
        ],
        "sections": [
            "Market Analysis and Opportunity\nThe global market for {topic} continues to expand at an impressive rate. Industry analysts project sustained growth driven by increasing demand, technological advancement, and evolving consumer behavior. Early adopters have already demonstrated the significant returns possible when {topic} is implemented strategically.\n\nImplementation Framework\nSuccessful adoption of {topic} requires a structured approach. Begin with a thorough assessment of your current capabilities and identify the gaps that {topic} can address. Develop a phased implementation plan with clear milestones, KPIs, and accountability measures.\n\nROI and Measuring Success\nOne of the strongest arguments for investing in {topic} is the demonstrable return on investment. Organizations report efficiency gains of 20-40%, cost reductions of 15-25%, and revenue increases of 10-30% within the first year of implementation.\n\nRisk Management\nEvery business initiative carries risk, and {topic} is no exception. Common pitfalls include inadequate change management, insufficient training, and unrealistic timelines. A proactive risk management strategy that addresses these factors dramatically improves your chances of success.\n\nScaling and Future Growth\nOnce initial implementation proves successful, the focus shifts to scaling {topic} across the organization. This phase requires strong leadership, continuous measurement, and a culture of continuous improvement. The organizations that master this scaling process gain compounding advantages over time.",
        ],
        "conclusions": [
            "The business case for {topic} is compelling and continues to strengthen. Organizations that act now—thoughtfully, strategically, and decisively—will define the competitive landscape for years to come. Don't let hesitation be the barrier between your business and its potential.",
            "Success in business requires courage, strategy, and execution. {topic} provides the strategic foundation; your leadership provides the rest. The opportunity is here, the evidence is clear, and the time to act is now.",
        ],
    },
    "product": {
        "descriptions": [
            "Introducing {product}—the business solution designed for results. Built on proven methodologies and powered by modern technology, {product} streamlines operations, enhances team productivity, and delivers actionable insights. Trusted by leading organizations worldwide, this is the tool your business needs to gain a competitive edge.",
            "Meet {product}, your all-in-one business advantage. From strategic planning to execution, {product} provides the visibility and control you need to make smarter decisions faster. With enterprise-grade security and intuitive design, it's powerful enough for large teams yet simple enough for immediate adoption.",
        ],
    },
    "email": {
        "templates": [
            "Subject: Drive Growth with {product} — Free Consultation\n\nHi {name},\n\nIn today's competitive landscape, having the right tools makes all the difference. {product} is helping businesses like yours achieve breakthrough results.\n\nKey results our clients see:\n• {benefit1}\n• {benefit2}\n• {benefit3}\n\nBook a free 30-minute consultation to see how {product} fits your strategy.\n\nBest,\nThe Business Solutions Team",
            "Subject: Quarterly Review: {product} Impact Report\n\nDear {name},\n\nAs we close another quarter, I wanted to share the impressive results our clients are achieving with {product}.\n\nHighlights:\n→ {benefit1}\n→ {benefit2}\n→ {benefit3}\n\nSchedule your year-end strategy session to maximize your ROI.\n\nRegards,\nThe Business Solutions Team",
        ],
    },
}

ALL_TEMPLATES = {
    "tech": TECH_TEMPLATES,
    "fashion": FASHION_TEMPLATES,
    "food": FOOD_TEMPLATES,
    "health": HEALTH_TEMPLATES,
    "business": BUSINESS_TEMPLATES,
}

# ── Social Media Templates ────────────────────────────────────────────
SOCIAL_TEMPLATES = {
    "instagram": {
        "casual": [
            "{topic} hits different when you really think about it {emoji} Who else is obsessed? Drop a {emoji} below!\n\n#love #trending #life #inspiration #daily",
            "POV: You just discovered something amazing about {topic} {emoji} This is your sign to dive deeper.\n\nTell me your thoughts in the comments! {emoji}",
            "Living my best {topic} life {emoji} Here's what I've learned:\n\n✨ {detail1}\n✨ {detail2}\n✨ {detail3}\n\nWhat would you add to this list?",
        ],
        "professional": [
            "Excited to share our latest insights on {topic}. Here's what industry leaders need to know:\n\n📊 {detail1}\n📊 {detail2}\n📊 {detail3}\n\n#business #innovation #leadership #growth",
            "The future of {topic} is here. Our team has compiled the key takeaways you need to stay ahead.\n\nRead more in our latest publication. Link in bio.",
        ],
        "funny": [
            "Me trying to explain {topic} to my friends: {emoji} {emoji} {emoji}\n\nJust kidding, here's the real scoop:\n\n😂 {detail1}\n😂 {detail2}\n😂 {detail3}\n\nTag someone who needs to see this!",
            "Nobody:\nAbsolutely nobody:\nMe at 3am: I should learn more about {topic} {emoji}\n\nDon't judge, it's actually fascinating!",
        ],
        "formal": [
            "We are pleased to present our comprehensive analysis of {topic}. Key findings include:\n\n1. {detail1}\n2. {detail2}\n3. {detail3}\n\nFor the full report, please visit our website.",
        ],
    },
    "facebook": {
        "casual": [
            "Hey everyone! Just wanted to share some thoughts on {topic}. It's been on my mind lately and I'd love to hear what you think!\n\n{detail1}\n{detail2}\n{detail3}\n\nWhat's your experience with this? Let me know in the comments!",
            "Quick {topic} update! {emoji} Things are changing fast and here's what you should know:\n\n• {detail1}\n• {detail2}\n• {detail3}\n\nShare this with someone who'd find it useful!",
        ],
        "professional": [
            "We're excited to announce our latest developments in {topic}. As the landscape continues to evolve, here are the key insights our team has identified:\n\n{detail1}\n{detail2}\n{detail3}\n\nFor more information, visit our website or contact our team directly.",
        ],
        "funny": [
            "Breaking news: {topic} is still amazing {emoji} I know, I know, shocker.\n\nBut seriously though:\n{detail1}\n{detail2}\n{detail3}\n\nFeel free to share if you agree (or disagree, I can take it {emoji})",
        ],
        "formal": [
            "We would like to bring to your attention the following important developments regarding {topic}:\n\n{detail1}\n{detail2}\n{detail3}\n\nWe welcome your feedback and encourage you to share this information with your network.",
        ],
    },
    "twitter": {
        "casual": [
            "hot take: {topic} is underrated {emoji} here's why:\n\n- {detail1}\n- {detail2}\n- {detail3}\n\nagree or disagree? 👇",
            "just spent way too long thinking about {topic} and honestly? no regrets {emoji} the rabbit hole goes deep.",
        ],
        "professional": [
            "Key insights on {topic}:\n\n{detail1}\n{detail2}\n{detail3}\n\nThe implications for our industry are significant. What are your thoughts?",
        ],
        "funny": [
            "me: I'm not going to get obsessed with {topic}\nalso me: *writes a 500-word thread about it*\n\nanyway here are my findings {emoji}",
        ],
        "formal": [
            "Regarding {topic}: {detail1}. Additionally, {detail2}. Finally, {detail3}. Full analysis available on our platform.",
        ],
    },
    "linkedin": {
        "casual": [
            "I've been thinking a lot about {topic} lately, and here are 3 things I've learned:\n\n1. {detail1}\n2. {detail2}\n3. {detail3}\n\nWhat's your perspective? I'd love to hear from others in my network.",
        ],
        "professional": [
            "After extensive research and hands-on experience, here are our key findings on {topic}:\n\n📊 {detail1}\n📊 {detail2}\n📊 {detail3}\n\nThe data speaks for itself. Organizations that prioritize {topic} are seeing measurable results.\n\nWhat strategies has your organization implemented?",
        ],
        "funny": [
            "Confession: I became a {topic} enthusiast completely by accident {emoji}\n\nHere's what happened:\n→ {detail1}\n→ {detail2}\n→ {detail3}\n\nSometimes the best professional growth comes from unexpected places!",
        ],
        "formal": [
            "It is our pleasure to share key insights regarding {topic}.\n\n{detail1}\n{detail2}\n{detail3}\n\nWe invite professional discussion and look forward to exchanging perspectives with industry colleagues.",
        ],
    },
}

# ── Hashtag Templates ──────────────────────────────────────────────────
HASHTAG_POOLS = {
    "tech": ["#technology", "#innovation", "#AI", "#tech", "#digital", "#coding", "#startup",
             "#software", "#data", "#future", "#programming", "#machinelearning", "#cloud",
             "#cybersecurity", "#IoT", "#blockchain", "#automation", "#devops"],
    "fashion": ["#fashion", "#style", "#ootd", "#fashionista", "#trends", "#luxury",
                "#streetstyle", "#designer", "#beauty", "#accessories", "#couture",
                "#fashionweek", "#sustainablefashion", "#outfitinspo", "#lookoftheday"],
    "food": ["#foodie", "#food", "#cooking", "#recipe", "#homemade", "#chef",
             "#delicious", "#yummy", "#instafood", "#foodiesofinstagram", "#baking",
             "#foodporn", "#healthyfood", "#plantbased", "#mealprep", "#kitchen"],
    "health": ["#health", "#wellness", "#fitness", "#healthy", "#selfcare",
               "#mentalhealth", "#nutrition", "#mindfulness", "#yoga", "#meditation",
               "#wellbeing", "#holistic", "#fitnessmotivation", "#healthylifestyle"],
    "business": ["#business", "#entrepreneur", "#marketing", "#success", "#growth",
                 "#leadership", "#startup", "#motivation", "#productivity", "#strategy",
                 "#branding", "#management", "#finance", "#innovation", "#networking"],
}

GENERIC_HASHTAGS = ["#trending", "#viral", "#explore", "#contentcreator",
                    "#socialmedia", "#digitalmarketing", "#onlinebusiness"]

# ── SEO Meta Description Templates ─────────────────────────────────────
SEO_TEMPLATES = {
    "tech": [
        "Discover everything about {topic}. Our comprehensive guide covers key insights, latest trends, and expert analysis. Stay ahead in the tech world.",
        "Learn how {topic} is transforming the industry. Get expert tips, detailed analysis, and actionable strategies for success.",
        "A deep dive into {topic} — from fundamentals to advanced applications. Your complete resource for staying informed and competitive.",
    ],
    "fashion": [
        "Explore the latest {topic} trends. Style guide, expert tips, and inspiration to elevate your wardrobe. Discover your perfect look.",
        "Your ultimate guide to {topic} — trends, styling tips, and curated recommendations. Stay fashionable with confidence.",
        "Discover the art of {topic}. From runway trends to everyday styling, find everything you need to look your best.",
    ],
    "food": [
        "Master {topic} with our expert guide. Step-by-step recipes, pro tips, and nutritional insights for food lovers.",
        "Everything you need to know about {topic} — from ingredients to preparation. Create restaurant-quality dishes at home.",
        "Discover the flavors of {topic}. Complete recipes, cooking techniques, and serving suggestions for every occasion.",
    ],
    "health": [
        "Evidence-based guide to {topic}. Discover proven benefits, practical tips, and expert recommendations for better health.",
        "Transform your wellness with {topic}. Science-backed insights, practical strategies, and measurable results.",
        "Your complete resource for {topic}. Expert analysis, proven benefits, and actionable steps for optimal health.",
    ],
    "business": [
        "Strategic insights on {topic}. Data-driven analysis, expert recommendations, and proven strategies for business growth.",
        "Master {topic} for competitive advantage. Industry insights, implementation frameworks, and ROI-focused strategies.",
        "The definitive business guide to {topic}. Market analysis, best practices, and actionable strategies for leaders.",
    ],
}

# ── Social media detail fillers per category ────────────────────────────
SOCIAL_DETAILS = {
    "tech": [
        ["AI adoption is accelerating faster than predicted",
         "Cloud infrastructure costs continue to drop",
         "Remote-first tools are becoming the new standard"],
        ["Quantum computing is entering practical applications",
         "Cybersecurity demands have tripled year-over-year",
         "Open-source ecosystems are driving innovation"],
    ],
    "fashion": [
        ["Sustainable fabrics are no longer a niche—they're the norm",
         "Gender-fluid fashion is reshaping industry standards",
         "Minimalist wardrobes are making a major comeback"],
        ["Street style is influencing haute couture more than ever",
         "Vintage and thrift fashion are booming globally",
         "Athleisure continues to dominate casual wear"],
    ],
    "food": [
        ["Plant-based cooking has never been more delicious",
         "Fermented foods are a gut-health game changer",
         "One-pot meals save time without sacrificing flavor"],
        ["Global spices transform simple dishes into adventures",
         "Farm-to-table isn't just a trend—it's a movement",
         "Meal prep is the secret to stress-free weeknight dinners"],
    ],
    "health": [
        ["Sleep quality is the foundation of all health goals",
         "Mindfulness practices reduce stress by up to 40%",
         "Regular movement outperforms intense occasional workouts"],
        ["Gut health impacts everything from mood to immunity",
         "Hydration is the most underrated wellness habit",
         "Consistency beats perfection in any wellness routine"],
    ],
    "business": [
        ["Data-driven decisions outperform gut instinct every time",
         "Employee retention is the new competitive advantage",
         "Content marketing delivers 3x more leads than paid ads"],
        ["Agile methodologies accelerate time-to-market",
         "Customer experience is the top differentiator",
         "Remote teams can outperform co-located ones"],
    ],
}

# ── Emoji sets per tone ────────────────────────────────────────────────
EMOJI_SETS = {
    "casual": ["🔥", "✨", "💪", "🌟", "😍", "🙌", "💡", "🎯", "❤️", "🚀"],
    "professional": ["📊", "📈", "💡", "🎯", "✅", "📋", "🏆", "💼", "🔍", "📌"],
    "funny": ["😂", "🤣", "😅", "😬", "🤷", "💀", "🤯", "🙃", "😏", "🫠"],
    "formal": ["📌", "📋", "✅", "🔍", "📊", "📈", "💼", "🏆", "⚡", "🎯"],
}


# ════════════════════════════════════════════════════════════════════════
# CONTENT GENERATION ENGINE
# ════════════════════════════════════════════════════════════════════════

def random_fill(text, replacements):
    """Apply random replacements to template text for uniqueness."""
    for key, values in replacements.items():
        if isinstance(values, list) and values:
            text = text.replace(key, random.choice(values))
    return text


def scale_content(text, target_words):
    """Repeat and expand content to approximate a target word count."""
    words = text.split()
    current = len(words)
    if current >= target_words:
        return text
    # Add transitional filler paragraphs to reach target
    fillers = [
        "\n\nThis is an important aspect that deserves careful consideration. "
        "Industry experts agree that continued attention to this area will "
        "yield significant benefits over time. Organizations and individuals "
        "alike stand to gain from a deeper understanding of these principles.",
        "\n\nIt's worth noting that the landscape continues to evolve rapidly. "
        "Staying informed and adaptable is crucial for anyone looking to "
        "maximize the value of this approach. Regular review and adjustment "
        "of strategies ensures continued relevance and effectiveness.",
        "\n\nAs we look to the future, the potential applications are vast and "
        "varied. From emerging use cases to refined methodologies, there's "
        "always more to explore. The journey of discovery is ongoing, and "
        "those who embrace it will find themselves well ahead of the curve.",
        "\n\nPractical application is where theory meets reality. By focusing "
        "on actionable steps and measurable outcomes, you can ensure that "
        "your efforts translate into tangible results. Start with clear "
        "objectives, track your progress, and celebrate your milestones.",
        "\n\nCommunity and collaboration amplify individual efforts. When "
        "knowledge is shared openly, everyone benefits. Consider joining "
        "relevant communities, attending industry events, and contributing "
        "your own insights to the collective knowledge base.",
    ]
    random.shuffle(fillers)
    while len(text.split()) < target_words:
        text += fillers[len(text.split()) % len(fillers)]
    return text.strip()


def generate_blog(category, topic, tone, length):
    """Generate a full blog article from templates."""
    cat_templates = ALL_TEMPLATES.get(category, ALL_TEMPLATES["tech"])
    blog = cat_templates.get("blog", cat_templates.get("blog", {}))
    target = LENGTHS.get(length, 300)
    emoji = random.choice(EMOJI_SETS.get(tone, EMOJI_SETS["professional"]))

    title = random.choice(blog.get("titles", [f"About {topic}"]))
    intro = random.choice(blog.get("intros", [f"Let's talk about {topic}."]))
    conclusion = random.choice(blog.get("conclusions", ["In summary, this is valuable."]))

    # Pick 3 sections for medium, all for long, 2 for short
    available = blog.get("sections", ["Default section content."])
    if length == "short":
        sections = random.sample(available, min(2, len(available)))
    elif length == "medium":
        sections = random.sample(available, min(3, len(available)))
    else:
        sections = available[:]
        random.shuffle(sections)

    title = random_fill(title, {"{topic}": [topic], "{emoji}": [emoji]})
    intro = random_fill(intro, {"{topic}": [topic], "{emoji}": [emoji]})
    conclusion = random_fill(conclusion, {"{topic}": [topic], "{emoji}": [emoji]})
    filled_sections = []
    for s in sections:
        filled_sections.append(random_fill(s, {"{topic}": [topic], "{emoji}": [emoji]}))

    article = f"📝 **{title}**\n\n"
    article += f"{intro}\n\n"
    for i, sec in enumerate(filled_sections, 1):
        # Extract section heading if present
        lines = sec.split("\n", 1)
        if len(lines) > 1 and len(lines[0]) < 80 and not lines[0].endswith("."):
            article += f"**{i}. {lines[0].strip()}**\n"
            article += lines[1].strip() + "\n\n"
        else:
            article += f"**{i}. Section {i}**\n"
            article += sec + "\n\n"
    article += f"---\n\n{conclusion}"

    article = scale_content(article, target)
    return title, article


def generate_social_media(platform, category, topic, tone):
    """Generate a social media post."""
    templates = SOCIAL_TEMPLATES.get(platform, SOCIAL_TEMPLATES.get("instagram", {}))
    tone_templates = templates.get(tone, templates.get("casual", []))
    template = random.choice(tone_templates)
    emoji = random.choice(EMOJI_SETS.get(tone, EMOJI_SETS["casual"]))

    detail_sets = SOCIAL_DETAILS.get(category, SOCIAL_DETAILS.get("tech", [["Topic detail"]]))
    details = random.choice(detail_sets)

    post = random_fill(template, {
        "{topic}": [topic],
        "{emoji}": [emoji],
        "{detail1}": [details[0]],
        "{detail2}": [details[1]],
        "{detail3}": [details[2]],
    })
    return post


def generate_product_description(category, product_name):
    """Generate a product description."""
    cat_templates = ALL_TEMPLATES.get(category, ALL_TEMPLATES["tech"])
    descriptions = cat_templates.get("product", {}).get("descriptions", [
        f"Introducing {product_name}—a premium solution designed for excellence."
    ])
    template = random.choice(descriptions)
    return random_fill(template, {"{product}": [product_name]})


def generate_email(category, product_name, recipient_name):
    """Generate an email template."""
    cat_templates = ALL_TEMPLATES.get(category, ALL_TEMPLATES["tech"])
    email_templates = cat_templates.get("email", {}).get("templates", [
        f"Subject: About {product_name}\n\nDear {recipient_name},\n\nWe have exciting news."
    ])
    template = random.choice(email_templates)

    benefit_pool = [
        "Save up to 40% on operational costs",
        "Boost team productivity by 3x",
        "Join 10,000+ satisfied customers worldwide",
        "24/7 expert support included",
        "Seamless integration with your existing tools",
        "Data-driven insights for smarter decisions",
        "Industry-leading security and compliance",
        "Free onboarding and training resources",
    ]
    benefits = random.sample(benefit_pool, 3)

    return random_fill(template, {
        "{product}": [product_name],
        "{name}": [recipient_name],
        "{benefit1}": [benefits[0]],
        "{benefit2}": [benefits[1]],
        "{benefit3}": [benefits[2]],
    })


def generate_hashtags(category, count=15):
    """Generate a set of relevant hashtags."""
    pool = HASHTAG_POOLS.get(category, HASHTAG_POOLS.get("tech", []))
    specific = random.sample(pool, min(count - 5, len(pool)))
    generic = random.sample(GENERIC_HASHTAGS, min(5, len(GENERIC_HASHTAGS)))
    all_tags = specific + generic
    random.shuffle(all_tags)
    return " ".join(all_tags[:count])


def generate_seo_meta(category, topic):
    """Generate an SEO meta description."""
    templates = SEO_TEMPLATES.get(category, SEO_TEMPLATES.get("tech", []))
    template = random.choice(templates)
    return random_fill(template, {"{topic}": [topic]})[:160]  # SEO best practice: 155-160 chars


def record_generation(chat_id, content_type, category, tone, topic, content_preview):
    """Record a content generation to history."""
    entry = {
        "timestamp": datetime.now().isoformat(),
        "chat_id": chat_id,
        "type": content_type,
        "category": category,
        "tone": tone,
        "topic": topic,
        "preview": content_preview[:200],
    }
    content_history["generations"].append(entry)
    # Keep last 500 entries
    if len(content_history["generations"]) > 500:
        content_history["generations"] = content_history["generations"][-500:]
    # Update stats
    content_history["stats"]["total_generated"] += 1
    content_history["stats"]["by_type"][content_type] = \
        content_history["stats"]["by_type"].get(content_type, 0) + 1
    content_history["stats"]["by_category"][category] = \
        content_history["stats"]["by_category"].get(category, 0) + 1
    content_history["stats"]["by_tone"][tone] = \
        content_history["stats"]["by_tone"].get(tone, 0) + 1
    save_history(content_history)


def send_as_file(chat_id, content, filename):
    """Send content as a .txt file attachment."""
    try:
        file_path = os.path.join(DATA_DIR, filename)
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content)
        with open(file_path, 'rb') as f:
            bot.send_document(chat_id, f, caption=f"📄 {filename}")
    except Exception as e:
        logger.error(f"Failed to send file: {e}")
        bot.send_message(chat_id, "❌ Failed to generate file. Please try again.")
    finally:
        # Clean up temp file
        try:
            os.remove(file_path)
        except OSError:
            pass


def is_admin(message):
    """Check if message sender is an admin."""
    return message.from_user.id == ADMIN_ID


# ════════════════════════════════════════════════════════════════════════
# INLINE KEYBOARDS
# ════════════════════════════════════════════════════════════════════════

def main_menu_keyboard():
    """Create the main menu inline keyboard."""
    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.row(
        types.InlineKeyboardButton("📝 Blog Article", callback_data="menu_blog"),
        types.InlineKeyboardButton("📱 Social Post", callback_data="menu_social"),
    )
    markup.row(
        types.InlineKeyboardButton("🏷️ Product Description", callback_data="menu_product"),
        types.InlineKeyboardButton("📧 Email Template", callback_data="menu_email"),
    )
    markup.row(
        types.InlineKeyboardButton("#️⃣ Hashtags", callback_data="menu_hashtags"),
        types.InlineKeyboardButton("🔍 SEO Meta", callback_data="menu_seo"),
    )
    return markup


def category_keyboard(callback_prefix):
    """Create category selection keyboard."""
    markup = types.InlineKeyboardMarkup(row_width=2)
    cats = []
    for cat in CATEGORIES:
        cats.append(types.InlineKeyboardButton(
            cat.capitalize(), callback_data=f"{callback_prefix}_{cat}"
        ))
    markup.row(*cats[:2])
    if len(cats) > 2:
        markup.row(*cats[2:4])
    if len(cats) > 4:
        markup.row(cats[4])
    markup.row(types.InlineKeyboardButton("◀️ Back", callback_data="back_main"))
    return markup


def tone_keyboard(callback_prefix):
    """Create tone selection keyboard."""
    markup = types.InlineKeyboardMarkup(row_width=2)
    emojis = {"professional": "💼", "casual": "😎", "funny": "😂", "formal": "📋"}
    buttons = []
    for t in TONES:
        buttons.append(types.InlineKeyboardButton(
            f"{emojis.get(t, '')} {t.capitalize()}", callback_data=f"{callback_prefix}_{t}"
        ))
    markup.row(*buttons[:2])
    markup.row(*buttons[2:])
    markup.row(types.InlineKeyboardButton("◀️ Back", callback_data="back_main"))
    return markup


def length_keyboard(callback_prefix):
    """Create length selection keyboard."""
    markup = types.InlineKeyboardMarkup(row_width=3)
    markup.row(
        types.InlineKeyboardButton("⚡ Short (~100w)", callback_data=f"{callback_prefix}_short"),
        types.InlineKeyboardButton("📄 Medium (~300w)", callback_data=f"{callback_prefix}_medium"),
        types.InlineKeyboardButton("📚 Long (~1000w)", callback_data=f"{callback_prefix}_long"),
    )
    markup.row(types.InlineKeyboardButton("◀️ Back", callback_data="back_main"))
    return markup


def platform_keyboard(callback_prefix):
    """Create social media platform selection keyboard."""
    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.row(
        types.InlineKeyboardButton("📸 Instagram", callback_data=f"{callback_prefix}_instagram"),
        types.InlineKeyboardButton("📘 Facebook", callback_data=f"{callback_prefix}_facebook"),
    )
    markup.row(
        types.InlineKeyboardButton("🐦 Twitter", callback_data=f"{callback_prefix}_twitter"),
        types.InlineKeyboardButton("💼 LinkedIn", callback_data=f"{callback_prefix}_linkedin"),
    )
    markup.row(types.InlineKeyboardButton("◀️ Back", callback_data="back_main"))
    return markup


def export_keyboard(content, filename):
    """Create export options keyboard."""
    markup = types.InlineKeyboardMarkup(row_width=2)
    # Store content in callback data would be too long, use file approach
    export_id = f"export_{int(time.time())}_{random.randint(1000, 9999)}"
    # Save content temporarily for export
    export_file = os.path.join(DATA_DIR, f"{export_id}.txt")
    try:
        with open(export_file, 'w', encoding='utf-8') as f:
            f.write(content)
    except IOError:
        pass
    markup.row(
        types.InlineKeyboardButton("📄 Export as .txt", callback_data=f"export_{export_id}"),
        types.InlineKeyboardButton("📋 Copy Above", callback_data="noop"),
    )
    markup.row(
        types.InlineKeyboardButton("🔄 New Content", callback_data="back_main"),
    )
    return markup, export_id


# ════════════════════════════════════════════════════════════════════════
# BOT COMMAND HANDLERS
# ════════════════════════════════════════════════════════════════════════

@bot.message_handler(commands=['start'])
def cmd_start(message):
    """Handle /start command."""
    welcome = (
        f"👋 Welcome to <b>Content Writer Bot</b>, "
        f"<b>{message.from_user.first_name}</b>!\n\n"
        "I'm your AI-powered content creation assistant. "
        "I can generate professional content across multiple categories "
        "and platforms — all without any external AI API.\n\n"
        "✨ <b>What I can create:</b>\n"
        "📝 Blog articles (title + outline + full post)\n"
        "📱 Social media posts (Instagram, Facebook, Twitter, LinkedIn)\n"
        "🏷️ Product descriptions\n"
        "📧 Email templates\n"
        "#️⃣ Hashtag sets\n"
        "🔍 SEO meta descriptions\n\n"
        "📂 <b>Categories:</b> Tech, Fashion, Food, Health, Business\n"
        "🎯 <b>Tones:</b> Professional, Casual, Funny, Formal\n"
        "📏 <b>Lengths:</b> Short (~100w), Medium (~300w), Long (~1000w)\n\n"
        "👇 Choose what to create:"
    )
    bot.send_message(message.chat.id, welcome, reply_markup=main_menu_keyboard())


@bot.message_handler(commands=['help'])
def cmd_help(message):
    """Handle /help command."""
    help_text = (
        "📖 <b>Content Writer Bot — Help Guide</b>\n\n"
        "<b>Content Types:</b>\n"
        "📝 <b>Blog Article</b> — Full article with title, intro, sections, and conclusion\n"
        "📱 <b>Social Post</b> — Platform-specific posts for Instagram, Facebook, Twitter, LinkedIn\n"
        "🏷️ <b>Product Description</b> — Compelling product copy\n"
        "📧 <b>Email Template</b> — Professional email templates\n"
        "#️⃣ <b>Hashtags</b> — Curated hashtag sets for any category\n"
        "🔍 <b>SEO Meta</b> — Search-engine-optimized meta descriptions\n\n"
        "<b>How it works:</b>\n"
        "1. Select a content type\n"
        "2. Choose a category (tech, fashion, food, health, business)\n"
        "3. Pick a tone (professional, casual, funny, formal)\n"
        "4. Enter your topic/product name\n"
        "5. Get your content instantly!\n\n"
        "<b>Commands:</b>\n"
        "/start — Main menu\n"
        "/help — This help guide\n"
        "/templates — View available templates\n"
        "/stats — Content generation statistics\n"
        "/history — Recent content generations\n\n"
        "<b>Export:</b> Every generated piece can be exported as a .txt file.\n\n"
        "💡 <b>Tip:</b> Each generation uses random variations, so running the "
        "same request twice gives unique content!"
    )
    bot.send_message(message.chat.id, help_text)


@bot.message_handler(commands=['templates'])
def cmd_templates(message):
    """Handle /templates command - show available template categories."""
    if not is_admin(message):
        bot.send_message(message.chat.id, "🔒 This command is for admins only.")
        return

    text = "📋 <b>Available Content Templates</b>\n\n"
    for cat_name, cat_data in ALL_TEMPLATES.items():
        types_available = list(cat_data.keys())
        text += f"📂 <b>{cat_name.capitalize()}</b>\n"
        text += f"   Types: {', '.join(types_available)}\n"
        blog = cat_data.get("blog", {})
        text += f"   Blog titles: {len(blog.get('titles', []))}\n"
        text += f"   Blog intros: {len(blog.get('intros', []))}\n"
        text += f"   Sections: {len(blog.get('sections', []))}\n"
        text += f"   Conclusions: {len(blog.get('conclusions', []))}\n"
        prod = cat_data.get("product", {})
        text += f"   Product descriptions: {len(prod.get('descriptions', []))}\n"
        email = cat_data.get("email", {})
        text += f"   Email templates: {len(email.get('templates', []))}\n\n"
    text += f"📱 <b>Social Media Templates:</b>\n"
    for platform in SOCIAL_TEMPLATES:
        tone_count = {t: len(v) for t, v in SOCIAL_TEMPLATES[platform].items()}
        text += f"   {platform.capitalize()}: {tone_count}\n"
    text += f"\n#️⃣ <b>Hashtag pools:</b> {len(HASHTAG_POOLS)} categories\n"
    text += f"🔍 <b>SEO templates:</b> {len(SEO_TEMPLATES)} categories\n"
    bot.send_message(message.chat.id, text)


@bot.message_handler(commands=['stats'])
def cmd_stats(message):
    """Handle /stats command - show content generation statistics."""
    if not is_admin(message):
        bot.send_message(message.chat.id, "🔒 This command is for admins only.")
        return

    stats = content_history["stats"]
    text = "📊 <b>Content Generation Statistics</b>\n\n"
    text += f"🔢 <b>Total generated:</b> {stats['total_generated']}\n\n"

    text += "📂 <b>By Category:</b>\n"
    for cat, count in sorted(stats.get("by_category", {}).items(), key=lambda x: -x[1]):
        bar = "█" * min(count, 20)
        text += f"   {cat.capitalize()}: {count} {bar}\n"

    text += "\n📝 <b>By Content Type:</b>\n"
    for ctype, count in sorted(stats.get("by_type", {}).items(), key=lambda x: -x[1]):
        bar = "█" * min(count, 20)
        text += f"   {ctype}: {count} {bar}\n"

    text += "\n🎯 <b>By Tone:</b>\n"
    for tone, count in sorted(stats.get("by_tone", {}).items(), key=lambda x: -x[1]):
        bar = "█" * min(count, 20)
        text += f"   {tone}: {count} {bar}\n"

    bot.send_message(message.chat.id, text)


@bot.message_handler(commands=['history'])
def cmd_history(message):
    """Handle /history command - show recent content generations."""
    if not is_admin(message):
        bot.send_message(message.chat.id, "🔒 This command is for admins only.")
        return

    gens = content_history["generations"][-10:]  # Last 10
    if not gens:
        bot.send_message(message.chat.id, "📜 No content generated yet.")
        return

    text = "📜 <b>Recent Content Generations</b> (last 10)\n\n"
    for i, g in enumerate(reversed(gens), 1):
        ts = g.get("timestamp", "N/A")
        try:
            dt = datetime.fromisoformat(ts)
            ts = dt.strftime("%Y-%m-%d %H:%M")
        except (ValueError, TypeError):
            pass
        text += (
            f"<b>{i}.</b> {g.get('type', 'N/A')} | "
            f"{g.get('category', 'N/A')} | "
            f"{g.get('tone', 'N/A')} | "
            f"<i>{g.get('topic', 'N/A')[:30]}</i>\n"
            f"   🕐 {ts}\n\n"
        )
    bot.send_message(message.chat.id, text)


# ════════════════════════════════════════════════════════════════════════
# CALLBACK QUERY HANDLER (Main Logic Engine)
# ════════════════════════════════════════════════════════════════════════

@bot.callback_query_handler(func=lambda call: True)
def handle_callback(call):
    """Route all inline keyboard callbacks."""
    chat_id = call.message.chat.id
    data = call.data

    try:
        bot.answer_callback_query(call.id)
    except Exception:
        pass

    # ── Back to main menu ──
    if data == "back_main":
        bot.edit_message_text(
            "👋 <b>What would you like to create?</b>",
            chat_id, call.message.message_id,
            reply_markup=main_menu_keyboard()
        )
        return

    # ── No-op ──
    if data == "noop":
        bot.answer_callback_query(call.id, "Select another option above.")
        return

    # ── Export handler ──
    if data.startswith("export_"):
        export_id = data.replace("export_", "")
        export_file = os.path.join(DATA_DIR, f"{export_id}.txt")
        if os.path.exists(export_file):
            try:
                with open(export_file, 'r', encoding='utf-8') as f:
                    content = f.read()
                fname = f"content_{export_id.split('_')[1]}.txt"
                send_as_file(chat_id, content, fname)
                try:
                    os.remove(export_file)
                except OSError:
                    pass
            except Exception as e:
                logger.error(f"Export error: {e}")
                bot.send_message(chat_id, "❌ Export failed. Try again.")
        else:
            bot.send_message(chat_id, "❌ Content expired. Generate new content.")
        return

    # ── Main menu selections ──
    if data == "menu_blog":
        user_states[chat_id] = {"flow": "blog", "step": "category"}
        bot.edit_message_text(
            "📝 <b>Blog Article Generator</b>\n\nChoose a category:",
            chat_id, call.message.message_id,
            reply_markup=category_keyboard("blog_cat")
        )
        return

    if data == "menu_social":
        user_states[chat_id] = {"flow": "social", "step": "platform"}
        bot.edit_message_text(
            "📱 <b>Social Media Post Generator</b>\n\nChoose a platform:",
            chat_id, call.message.message_id,
            reply_markup=platform_keyboard("social_plat")
        )
        return

    if data == "menu_product":
        user_states[chat_id] = {"flow": "product", "step": "category"}
        bot.edit_message_text(
            "🏷️ <b>Product Description Generator</b>\n\nChoose a category:",
            chat_id, call.message.message_id,
            reply_markup=category_keyboard("prod_cat")
        )
        return

    if data == "menu_email":
        user_states[chat_id] = {"flow": "email", "step": "category"}
        bot.edit_message_text(
            "📧 <b>Email Template Generator</b>\n\nChoose a category:",
            chat_id, call.message.message_id,
            reply_markup=category_keyboard("email_cat")
        )
        return

    if data == "menu_hashtags":
        user_states[chat_id] = {"flow": "hashtags", "step": "category"}
        bot.edit_message_text(
            "#️⃣ <b>Hashtag Generator</b>\n\nChoose a category:",
            chat_id, call.message.message_id,
            reply_markup=category_keyboard("hash_cat")
        )
        return

    if data == "menu_seo":
        user_states[chat_id] = {"flow": "seo", "step": "category"}
        bot.edit_message_text(
            "🔍 <b>SEO Meta Description Generator</b>\n\nChoose a category:",
            chat_id, call.message.message_id,
            reply_markup=category_keyboard("seo_cat")
        )
        return

    # ── Blog flow: category → tone → length → topic ──
    if data.startswith("blog_cat_"):
        category = data.replace("blog_cat_", "")
        user_states[chat_id] = {"flow": "blog", "step": "tone", "category": category}
        bot.edit_message_text(
            f"📝 <b>Blog Article</b> — {category.capitalize()}\n\nChoose a tone:",
            chat_id, call.message.message_id,
            reply_markup=tone_keyboard("blog_tone")
        )
        return

    if data.startswith("blog_tone_"):
        tone = data.replace("blog_tone_", "")
        state = user_states.get(chat_id, {})
        state["tone"] = tone
        state["step"] = "length"
        user_states[chat_id] = state
        bot.edit_message_text(
            f"📝 <b>Blog Article</b> — {state['category'].capitalize()} | {tone.capitalize()}\n\nChoose length:",
            chat_id, call.message.message_id,
            reply_markup=length_keyboard("blog_len")
        )
        return

    if data.startswith("blog_len_"):
        length = data.replace("blog_len_", "")
        state = user_states.get(chat_id, {})
        state["length"] = length
        state["step"] = "topic"
        user_states[chat_id] = state
        length_label = {"short": "~100 words", "medium": "~300 words", "long": "~1000 words"}
        bot.edit_message_text(
            f"📝 <b>Blog Article</b>\n"
            f"📂 {state['category'].capitalize()} | 🎯 {state['tone'].capitalize()} | "
            f"📏 {length_label.get(length, length)}\n\n"
            f"✏️ <b>Enter your topic:</b>\n"
            f"<i>e.g., artificial intelligence, sustainable fashion, keto diet</i>",
            chat_id, call.message.message_id
        )
        return

    # ── Social flow: platform → category → tone → topic ──
    if data.startswith("social_plat_"):
        platform = data.replace("social_plat_", "")
        user_states[chat_id] = {"flow": "social", "step": "category", "platform": platform}
        bot.edit_message_text(
            f"📱 <b>{platform.capitalize()} Post</b>\n\nChoose a category:",
            chat_id, call.message.message_id,
            reply_markup=category_keyboard("soc_cat")
        )
        return

    if data.startswith("soc_cat_"):
        category = data.replace("soc_cat_", "")
        state = user_states.get(chat_id, {})
        state["category"] = category
        state["step"] = "tone"
        user_states[chat_id] = state
        bot.edit_message_text(
            f"📱 <b>{state['platform'].capitalize()} Post</b> — {category.capitalize()}\n\nChoose a tone:",
            chat_id, call.message.message_id,
            reply_markup=tone_keyboard("soc_tone")
        )
        return

    if data.startswith("soc_tone_"):
        tone = data.replace("soc_tone_", "")
        state = user_states.get(chat_id, {})
        state["tone"] = tone
        state["step"] = "topic"
        user_states[chat_id] = state
        bot.edit_message_text(
            f"📱 <b>{state['platform'].capitalize()} Post</b>\n"
            f"📂 {state['category'].capitalize()} | 🎯 {tone.capitalize()}\n\n"
            f"✏️ <b>Enter your topic:</b>\n"
            f"<i>e.g., new product launch, wellness tips, tech trends</i>",
            chat_id, call.message.message_id
        )
        return

    # ── Product flow: category → topic ──
    if data.startswith("prod_cat_"):
        category = data.replace("prod_cat_", "")
        user_states[chat_id] = {"flow": "product", "step": "topic", "category": category}
        bot.edit_message_text(
            f"🏷️ <b>Product Description</b> — {category.capitalize()}\n\n"
            f"✏️ <b>Enter your product name:</b>\n"
            f"<i>e.g., ProMax Wireless Earbuds, SmartHome Hub</i>",
            chat_id, call.message.message_id
        )
        return

    # ── Email flow: category → topic ──
    if data.startswith("email_cat_"):
        category = data.replace("email_cat_", "")
        user_states[chat_id] = {"flow": "email", "step": "product", "category": category}
        bot.edit_message_text(
            f"📧 <b>Email Template</b> — {category.capitalize()}\n\n"
            f"✏️ <b>Enter the product/service name:</b>\n"
            f"<i>e.g., CloudSync Pro, StyleBox Subscription</i>",
            chat_id, call.message.message_id
        )
        return

    # ── Hashtag flow: category → generate ──
    if data.startswith("hash_cat_"):
        category = data.replace("hash_cat_", "")
        hashtags = generate_hashtags(category)
        record_generation(chat_id, "hashtags", category, "n/a", category,
                          hashtags[:200])
        text = (
            f"#️⃣ <b>Hashtags for {category.capitalize()}</b>\n\n"
            f"{hashtags}\n\n"
            f"💡 Copy the hashtags above and paste them into your post."
        )
        markup, _ = export_keyboard(hashtags, f"hashtags_{category}.txt")
        bot.edit_message_text(
            text, chat_id, call.message.message_id,
            reply_markup=markup
        )
        return

    # ── SEO flow: category → topic ──
    if data.startswith("seo_cat_"):
        category = data.replace("seo_cat_", "")
        user_states[chat_id] = {"flow": "seo", "step": "topic", "category": category}
        bot.edit_message_text(
            f"🔍 <b>SEO Meta Description</b> — {category.capitalize()}\n\n"
            f"✏️ <b>Enter your topic/keyword:</b>\n"
            f"<i>e.g., best running shoes, Python tutorial, organic skincare</i>",
            chat_id, call.message.message_id
        )
        return

    # ── Unknown callback ──
    logger.warning(f"Unhandled callback data: {data}")


# ════════════════════════════════════════════════════════════════════════
# TEXT MESSAGE HANDLER (Processes user input for content generation)
# ════════════════════════════════════════════════════════════════════════

@bot.message_handler(func=lambda m: True, content_types=['text'])
def handle_text(message):
    """Handle text messages — route to content generation based on user state."""
    chat_id = message.chat.id
    state = user_states.get(chat_id)

    if not state:
        bot.send_message(
            chat_id,
            "👋 I'm ready to create content for you! Use /start to begin.",
            reply_markup=main_menu_keyboard()
        )
        return

    topic = message.text.strip()
    if len(topic) < 2:
        bot.send_message(chat_id, "❌ Please enter a valid topic (at least 2 characters).")
        return
    if len(topic) > 200:
        bot.send_message(chat_id, "❌ Topic too long. Please keep it under 200 characters.")
        return

    flow = state.get("flow")
    category = state.get("category", "tech")

    try:
        bot.send_chat_action(chat_id, "typing")

        if flow == "blog":
            tone = state.get("tone", "professional")
            length = state.get("length", "medium")
            title, article = generate_blog(category, topic, tone, length)
            record_generation(chat_id, "blog", category, tone, topic, article[:200])
            # Send in parts if too long (Telegram limit ~4096 chars)
            if len(article) <= 4000:
                markup, eid = export_keyboard(article, f"blog_{topic[:30]}.txt")
                bot.send_message(chat_id, article, reply_markup=markup)
            else:
                # Split into parts
                parts = []
                current = ""
                for line in article.split("\n"):
                    if len(current) + len(line) + 1 > 3900:
                        parts.append(current)
                        current = line
                    else:
                        current += "\n" + line if current else line
                if current:
                    parts.append(current)
                for i, part in enumerate(parts):
                    if i == len(parts) - 1:
                        markup, eid = export_keyboard(article, f"blog_{topic[:30]}.txt")
                        bot.send_message(chat_id, part, reply_markup=markup)
                    else:
                        bot.send_message(chat_id, part)

        elif flow == "social":
            platform = state.get("platform", "instagram")
            tone = state.get("tone", "casual")
            post = generate_social_media(platform, category, topic, tone)
            record_generation(chat_id, f"social_{platform}", category, tone, topic, post[:200])
            header = f"📱 <b>{platform.capitalize()} Post</b> ({tone})\n\n"
            full = header + post
            markup, eid = export_keyboard(full, f"{platform}_{topic[:30]}.txt")
            bot.send_message(chat_id, full, reply_markup=markup)

        elif flow == "product":
            description = generate_product_description(category, topic)
            record_generation(chat_id, "product", category, "professional", topic, description[:200])
            header = f"🏷️ <b>Product Description</b> — {category.capitalize()}\n\n"
            full = header + description
            markup, eid = export_keyboard(full, f"product_{topic[:30]}.txt")
            bot.send_message(chat_id, full, reply_markup=markup)

        elif flow == "email":
            email_body = generate_email(category, topic, "{name}")
            record_generation(chat_id, "email", category, "professional", topic, email_body[:200])
            header = f"📧 <b>Email Template</b> — {category.capitalize()}\n\n"
            full = header + email_body
            markup, eid = export_keyboard(full, f"email_{topic[:30]}.txt")
            bot.send_message(chat_id, full, reply_markup=markup)

        elif flow == "seo":
            meta = generate_seo_meta(category, topic)
            record_generation(chat_id, "seo_meta", category, "professional", topic, meta)
            header = f"🔍 <b>SEO Meta Description</b> ({len(meta)} chars)\n\n"
            full = header + f"<code>{meta}</code>"
            bot.send_message(chat_id, full, reply_markup=main_menu_keyboard())

        else:
            bot.send_message(chat_id, "🤔 I'm not sure what you'd like. Let's start over!",
                             reply_markup=main_menu_keyboard())

    except Exception as e:
        logger.error(f"Content generation error for user {chat_id}: {e}", exc_info=True)
        bot.send_message(
            chat_id,
            "❌ An error occurred while generating content. Please try again.",
            reply_markup=main_menu_keyboard()
        )

    # Clear state after generation
    user_states.pop(chat_id, None)


# ════════════════════════════════════════════════════════════════════════
# ERROR HANDLERS
# ════════════════════════════════════════════════════════════════════════

@bot.message_handler(func=lambda m: True, content_types=['photo', 'video', 'document', 'audio', 'voice', 'sticker', 'location', 'contact'])
def handle_non_text(message):
    """Handle non-text messages gracefully."""
    bot.send_message(
        message.chat.id,
        "📝 I can only process text messages. Use /start to create content!",
    )


# ════════════════════════════════════════════════════════════════════════
# BOT ENTRY POINT
# ════════════════════════════════════════════════════════════════════════

def main():
    """Start the bot with logging and error handling."""
    logger.info("=" * 60)
    logger.info("Content Writer Bot starting...")
    logger.info(f"Data directory: {DATA_DIR}")
    logger.info(f"History file: {HISTORY_FILE}")
    logger.info(f"Total templates loaded: {len(ALL_TEMPLATES)} categories")
    logger.info(f"Social platforms: {list(SOCIAL_TEMPLATES.keys())}")
    logger.info(f"Previous generations loaded: {len(content_history['generations'])}")
    logger.info("=" * 60)

    try:
        bot.infinity_polling(timeout=30, long_polling_timeout=20)
    except KeyboardInterrupt:
        logger.info("Bot stopped by user (KeyboardInterrupt)")
    except Exception as e:
        logger.critical(f"Bot crashed: {e}", exc_info=True)
    finally:
        save_history(content_history)
        logger.info("History saved. Bot shutdown complete.")


if __name__ == '__main__':
    main()
