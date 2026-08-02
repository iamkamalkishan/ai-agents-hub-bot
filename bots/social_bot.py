#!/usr/bin/env python3
"""
Social Media Bot for Telegram
=============================
A production-ready Telegram bot for social media management.

Features:
  - Content calendar management (plan posts for next 7 days)
  - Post scheduling (multi-platform: Instagram, Facebook, Twitter, LinkedIn)
  - Hashtag research (topic-based suggestions + trending database)
  - Analytics dashboard (posts, engagement, best posting times)
  - Content ideas generator (tech, fashion, food, travel, fitness, etc.)
  - Pre-built post templates for each platform

Commands:
  /start      - Welcome and feature overview
  /calendar   - View content calendar by date/platform
  /create     - Create and schedule a new post
  /hashtags   - Research hashtags by topic
  /analytics  - View analytics dashboard
  /ideas      - Generate content ideas
  /templates  - Browse post templates
  /help       - Command reference
  /stats      - Quick statistics summary

Author: Hermes Agent
Version: 1.0.0
"""

import os
import sys
import json
import logging
import hashlib
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from enum import Enum

import telebot
from telebot import types

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

BOT_TOKEN = os.environ.get("SOCIAL_BOT_TOKEN", "YOUR_BOT_TOKEN_HERE")
ADMIN_ID = int(os.environ.get("SOCIAL_BOT_ADMIN", "123456789"))
DATA_DIR = os.path.expanduser("~/.hermes/data/social_bot")
BOT_NAME = "Social Media Manager"

# Ensure data directory exists
os.makedirs(DATA_DIR, exist_ok=True)

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler(os.path.join(DATA_DIR, "social_bot.log"), encoding="utf-8"),
    ],
)
logger = logging.getLogger("SocialBot")

# ---------------------------------------------------------------------------
# Data persistence helpers
# ---------------------------------------------------------------------------


def _data_path(filename: str) -> str:
    return os.path.join(DATA_DIR, filename)


def load_json(filename: str, default=None):
    path = _data_path(filename)
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError) as e:
            logger.error("Failed to load %s: %s", filename, e)
    return default if default is not None else {}


def save_json(filename: str, data):
    path = _data_path(filename)
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False, default=str)
    except IOError as e:
        logger.error("Failed to save %s: %s", filename, e)


# Load persisted data
calendar_data: Dict[str, Any] = load_json("calendar.json", {"posts": []})
posts_data: Dict[str, Any] = load_json("posts.json", {"posts": [], "sent": []})
analytics_data: Dict[str, Any] = load_json(
    "analytics.json",
    {
        "total_posts": 0,
        "by_platform": {},
        "engagement": [],
        "best_times": {},
        "daily_counts": {},
    },
)

# ---------------------------------------------------------------------------
# Platform definitions
# ---------------------------------------------------------------------------

PLATFORMS = {
    "instagram": {
        "name": "Instagram",
        "emoji": "📸",
        "max_length": 2200,
        "max_hashtags": 30,
        "best_hours": [11, 13, 17, 19],
        "tips": "Use 20-30 hashtags. Best times: 11 AM, 1 PM, 5 PM, 7 PM.",
    },
    "facebook": {
        "name": "Facebook",
        "emoji": "👍",
        "max_length": 63206,
        "max_hashtags": 3,
        "best_hours": [9, 13, 16],
        "tips": "Keep hashtags minimal (1-3). Best times: 9 AM, 1 PM, 4 PM.",
    },
    "twitter": {
        "name": "Twitter / X",
        "emoji": "🐦",
        "max_length": 280,
        "max_hashtags": 3,
        "best_hours": [8, 12, 17, 20],
        "tips": "Max 280 chars. 1-2 hashtags. Best times: 8 AM, noon, 5 PM, 8 PM.",
    },
    "linkedin": {
        "name": "LinkedIn",
        "emoji": "💼",
        "max_length": 3000,
        "max_hashtags": 5,
        "best_hours": [7, 8, 12, 17],
        "tips": "Professional tone. 3-5 hashtags. Best times: 7-8 AM, noon, 5 PM.",
    },
}

# ---------------------------------------------------------------------------
# Hashtag database
# ---------------------------------------------------------------------------

HASHTAG_DB: Dict[str, Dict[str, List[str]]] = {
    "tech": {
        "general": [
            "#Tech", "#Technology", "#Innovation", "#Digital", "#TechNews",
            "#Software", "#Coding", "#Programming", "#AI", "#MachineLearning",
            "#CyberSecurity", "#CloudComputing", "#DataScience", "#IoT",
            "#Blockchain", "#Startups", "#DevOps", "#Python", "#JavaScript",
            "#WebDev",
        ],
        "trending": [
            "#ChatGPT", "#OpenAI", "#ArtificialIntelligence", "#GenerativeAI",
            "#Web3", "#Metaverse", "#QuantumComputing", "#EdgeComputing",
            "#GreenTech", "#SustainableTech", "#5G", "#Automation",
        ],
        "niche": [
            "#IndieDev", "#CodeNewbie", "#100DaysOfCode", "#TechCommunity",
            "#StartupLife", "#BuiltInPublic", "#SaaS", "#B2BTech",
            "#TechTwitter", "#FutureTech",
        ],
    },
    "fashion": {
        "general": [
            "#Fashion", "#Style", "#OOTD", "#FashionBlogger", "#Fashionista",
            "#StreetStyle", "#FashionDesign", "#StyleInspo", "#TrendAlert",
            "#FashionWeek", "#LuxuryFashion", "#SustainableFashion",
            "#FashionLovers", "#LookOfTheDay", "#FashionDaily",
        ],
        "trending": [
            "#FashionTrends2026", "#QuietLuxury", "#DopamineDressing",
            "#Cottagecore", "#Y2KFashion", "#VintageStyle",
            "#GenderNeutralFashion", "#SlowFashion", "#CapsuleWardrobe",
        ],
        "niche": [
            "#MensFashion", "#WomensFashion", "#PlusSizeFashion",
            "#ModestFashion", "#StreetWear", "#HighFashion",
            "#FashionTech", "#EcoFashion", "#VintageFashion",
        ],
    },
    "food": {
        "general": [
            "#Food", "#Foodie", "#FoodPhotography", "#FoodLovers",
            "#InstaFood", "#FoodBlogger", "#HomeCooking", "#RecipeIdeas",
            "#Yummy", "#Delicious", "#FoodPorn", "#Cooking",
            "#FoodGasm", "#FoodOfInstagram", "#HealthyEating",
        ],
        "trending": [
            "#MealPrep", "#PlantBased", "#FermentedFoods", "#Sourdough",
            "#AirFryerRecipe", "#GutHealth", "#FoodTrends2026",
            "#OnePotMeal", "#QuickRecipes", "#FoodHacks",
        ],
        "niche": [
            "#VeganFood", "#Vegetarian", "#GlutenFree", "#KetoRecipes",
            "#Baking", "#StreetFood", "#FarmToTable", "#FoodArt",
            "#BrunchCulture", "#CoffeeCulture",
        ],
    },
    "travel": {
        "general": [
            "#Travel", "#TravelGram", "#TravelPhotography", "#Wanderlust",
            "#InstaTravel", "#TravelBlogger", "#Explore", "#Adventure",
            "#TravelDiaries", "#BucketList", "#WorldTravel",
            "#TravelAddict", "#RoadTrip", "#BeachLife", "#MountainLife",
        ],
        "trending": [
            "#SustainableTravel", "#DigitalNomad", "#SoloTravel",
            "#HiddenGems", "#TravelHacks", "#BudgetTravel",
            "#LuxuryTravel", "#OffTheBeatenPath", "#EcoTourism",
        ],
        "niche": [
            "#Backpacking", "#IslandHopping", "#CityBreak",
            "#TravelWithKids", "#CruiseLife", "#TravelCouple",
            "#FoodTravel", "#HistoricSites", "#NatureTravel",
        ],
    },
    "fitness": {
        "general": [
            "#Fitness", "#FitnessMotivation", "#Workout", "#Gym",
            "#FitLife", "#HealthyLifestyle", "#Exercise", "#FitnessGoals",
            "#FitFam", "#Training", "#GetFit", "#HealthAndFitness",
            "#BodyBuilding", "#WorkoutMotivation", "#FitnessJourney",
        ],
        "trending": [
            "#HIIT", "#HomeWorkout", "#Calisthenics", "#YogaLife",
            "#Pilates", "#StrengthTraining", "#MentalHealthMatters",
            "#Biohacking", "#LongevityFitness", "#FunctionalFitness",
        ],
        "niche": [
            "#RunningCommunity", "#CrossFit", "#WeightLoss",
            "#MuscleBuilding", "#Stretching", "#OutdoorFitness",
            "#FitnessOver40", "#FitnessLifestyle", "#GymLife",
        ],
    },
    "business": {
        "general": [
            "#Business", "#Entrepreneur", "#Marketing", "#Success",
            "#Motivation", "#SmallBusiness", "#DigitalMarketing",
            "#BrandBuilding", "#GrowthHacking", "#Leadership",
            "#Startup", "#BusinessTips", "#OnlineBusiness",
            "#SalesTips", "#Productivity",
        ],
        "trending": [
            "#AITools", "#RemoteWork", "#CreatorEconomy", "#SideHustle",
            "#PersonalBranding", "#B2BMarketing", "#GrowthMindset",
            "#Founder", "#Bootstrapping", "#LeanStartup",
        ],
        "niche": [
            "#FreelancerLife", "#AgencyLife", "#EcommerceTips",
            "#ContentCreator", "#InfluencerMarketing", "#SEO",
            "#EmailMarketing", "#AffiliateMarketing", "#Dropshipping",
        ],
    },
    "lifestyle": {
        "general": [
            "#Lifestyle", "#Life", "#Daily", "#Inspiration",
            "#Motivation", "#Happy", "#Love", "#LifeStyle",
            "#Beautiful", "#Photography", "#Nature", "#Art",
            "#Culture", "#Mindfulness", "#SelfCare",
        ],
        "trending": [
            "#Wellness", "#MentalHealth", "#Journaling", "#SlowLiving",
            "#IntentionalLiving", "#Minimalism", "#SelfImprovement",
            "#MorningRoutine", "#EveningRoutine", "#WorkLifeBalance",
        ],
        "niche": [
            "#AestheticLife", "#CozyVibes", "#SlowMorning",
            "#GreenLiving", "#SustainableLiving", "#BookstagramLife",
            "#PlantParent", "#PetLife", "#HomeDecor",
        ],
    },
}

# ---------------------------------------------------------------------------
# Content ideas database
# ---------------------------------------------------------------------------

CONTENT_IDEAS: Dict[str, List[Dict[str, str]]] = {
    "tech": [
        {
            "title": "Weekly Tech Roundup",
            "description": "Summarize the top 5 tech news stories of the week with your take on each.",
            "platforms": ["twitter", "linkedin"],
            "format": "thread / carousel",
        },
        {
            "title": "Tool of the Week",
            "description": "Highlight a productivity or dev tool, show how it works, and why you love it.",
            "platforms": ["instagram", "twitter"],
            "format": "reel / short video",
        },
        {
            "title": "Code Snippet Share",
            "description": "Share a useful code snippet with a clean visual and brief explanation.",
            "platforms": ["twitter", "linkedin"],
            "format": "image post",
        },
        {
            "title": "Tech Myth Busting",
            "description": "Debunk a common tech myth or misconception with facts.",
            "platforms": ["facebook", "linkedin"],
            "format": "long-form post",
        },
        {
            "title": "Day in the Life of a Developer",
            "description": "Document your workday — meetings, coding, debugging, coffee breaks.",
            "platforms": ["instagram", "tiktok"],
            "format": "vlog / story",
        },
        {
            "title": "Before/After Code Refactor",
            "description": "Show messy code vs. clean refactor side by side with explanations.",
            "platforms": ["twitter", "linkedin"],
            "format": "carousel / thread",
        },
        {
            "title": "Tech Poll / Hot Take",
            "description": "Ask followers for their opinion on a trending tech debate (Vim vs Emacs, etc.).",
            "platforms": ["twitter", "linkedin"],
            "format": "poll / question",
        },
        {
            "title": "Startup Spotlight",
            "description": "Feature an interesting early-stage startup — what they do, why it matters.",
            "platforms": ["linkedin", "facebook"],
            "format": "feature post",
        },
    ],
    "fashion": [
        {
            "title": "OOTD (Outfit of the Day)",
            "description": "Showcase today's outfit with brand tags and style breakdown.",
            "platforms": ["instagram", "facebook"],
            "format": "photo post / reel",
        },
        {
            "title": "Seasonal Trend Guide",
            "description": "Highlight top fashion trends for the current season with lookbook photos.",
            "platforms": ["instagram", "pinterest"],
            "format": "carousel",
        },
        {
            "title": "Thrift Haul",
            "description": "Showcase thrift store finds with prices and styling ideas.",
            "platforms": ["instagram", "tiktok"],
            "format": "reel / video",
        },
        {
            "title": "Style Transformation",
            "description": "Before/after styling — take basic pieces and elevate the look.",
            "platforms": ["instagram", "tiktok"],
            "format": "reel / carousel",
        },
        {
            "title": "Brand Review",
            "description": "Honest review of a fashion brand — quality, price, sustainability.",
            "platforms": ["youtube", "facebook"],
            "format": "long-form review",
        },
        {
            "title": "Capsule Wardrobe Challenge",
            "description": "Create 7 days of outfits from 10 pieces. Show the versatility.",
            "platforms": ["instagram", "pinterest"],
            "format": "carousel / story",
        },
    ],
    "food": [
        {
            "title": "Quick Recipe Reel",
            "description": "60-second recipe video — ingredients, process, final plating.",
            "platforms": ["instagram", "tiktok"],
            "format": "reel / short video",
        },
        {
            "title": "Recipe of the Week",
            "description": "Share a full recipe with step-by-step photos and personal tips.",
            "platforms": ["facebook", "instagram"],
            "format": "carousel / long post",
        },
        {
            "title": "Restaurant Review",
            "description": "Visit a local restaurant, photograph dishes, and share honest feedback.",
            "platforms": ["instagram", "twitter"],
            "format": "story / thread",
        },
        {
            "title": "Kitchen Hack",
            "description": "Share a time-saving or money-saving cooking hack with demonstration.",
            "platforms": ["tiktok", "instagram"],
            "format": "reel / short video",
        },
        {
            "title": "Meal Prep Sunday",
            "description": "Document your weekly meal prep — recipes, containers, macros.",
            "platforms": ["instagram", "facebook"],
            "format": "carousel / reel",
        },
        {
            "title": "Taste Test Challenge",
            "description": "Try a viral food trend or international snack and rate it on camera.",
            "platforms": ["tiktok", "youtube"],
            "format": "video",
        },
    ],
    "travel": [
        {
            "title": "Destination Guide",
            "description": "Comprehensive guide to a city/country — must-sees, eats, hidden gems.",
            "platforms": ["instagram", "facebook"],
            "format": "carousel / long post",
        },
        {
            "title": "Travel Vlog",
            "description": "Cinematic highlights of a trip set to music with voiceover narration.",
            "platforms": ["youtube", "instagram"],
            "format": "video / reel",
        },
        {
            "title": "Budget Travel Tips",
            "description": "How to travel a destination on a budget — transport, food, accommodation.",
            "platforms": ["twitter", "youtube"],
            "format": "thread / video",
        },
        {
            "title": "Hidden Gems Series",
            "description": "Feature off-the-beaten-path spots that tourists usually miss.",
            "platforms": ["instagram", "tiktok"],
            "format": "reel / carousel",
        },
        {
            "title": "Packing Guide",
            "description": "What to pack for a specific destination or trip type with visuals.",
            "platforms": ["instagram", "youtube"],
            "format": "carousel / video",
        },
        {
            "title": "Travel Horror Story",
            "description": "Share a travel mishap with humor and lessons learned.",
            "platforms": ["twitter", "tiktok"],
            "format": "thread / reel",
        },
    ],
    "fitness": [
        {
            "title": "Workout of the Day",
            "description": "Full workout routine with sets, reps, and form tips.",
            "platforms": ["instagram", "tiktok"],
            "format": "reel / carousel",
        },
        {
            "title": "Transformation Tuesday",
            "description": "Before/after fitness journey with story and tips.",
            "platforms": ["instagram", "facebook"],
            "format": "photo post / carousel",
        },
        {
            "title": "Meal Plan",
            "description": "Full day of eating — meals, macros, grocery list.",
            "platforms": ["instagram", "tiktok"],
            "format": "carousel / reel",
        },
        {
            "title": "Exercise Tutorial",
            "description": "Break down proper form for a specific exercise with common mistakes.",
            "platforms": ["youtube", "instagram"],
            "format": "video / reel",
        },
        {
            "title": "Fitness Myth Busting",
            "description": "Debunk common fitness myths with science-backed explanations.",
            "platforms": ["linkedin", "facebook"],
            "format": "long-form post",
        },
        {
            "title": "Motivation Monday",
            "description": "Inspirational quote or story to kick off the week with energy.",
            "platforms": ["instagram", "twitter"],
            "format": "graphic / text post",
        },
    ],
    "business": [
        {
            "title": "Industry Insight",
            "description": "Share your perspective on a trending topic in your industry.",
            "platforms": ["linkedin", "twitter"],
            "format": "text post / thread",
        },
        {
            "title": "Case Study",
            "description": "Analyze a successful business strategy or campaign with takeaways.",
            "platforms": ["linkedin", "facebook"],
            "format": "long-form post",
        },
        {
            "title": "Business Tip Series",
            "description": "Quick, actionable business tips in a numbered series format.",
            "platforms": ["twitter", "linkedin"],
            "format": "thread / carousel",
        },
        {
            "title": "Behind the Scenes",
            "description": "Show the day-to-day operations of your business or team.",
            "platforms": ["instagram", "linkedin"],
            "format": "reel / story",
        },
        {
            "title": "Founder Story",
            "description": "Share your entrepreneurial journey — challenges, wins, lessons.",
            "platforms": ["linkedin", "youtube"],
            "format": "long-form / video",
        },
        {
            "title": "Tool Comparison",
            "description": "Compare 2-3 popular tools in your niche — features, pricing, verdict.",
            "platforms": ["youtube", "linkedin"],
            "format": "video / carousel",
        },
    ],
    "lifestyle": [
        {
            "title": "Morning Routine",
            "description": "Document your morning routine with timestamps and tips.",
            "platforms": ["instagram", "tiktok"],
            "format": "reel / video",
        },
        {
            "title": "Room/Home Tour",
            "description": "Showcase your living space with decor tips and product links.",
            "platforms": ["instagram", "youtube"],
            "format": "reel / video",
        },
        {
            "title": "Day in My Life",
            "description": "Document a typical day — activities, meals, thoughts.",
            "platforms": ["instagram", "tiktok"],
            "format": "vlog / story",
        },
        {
            "title": "Book / Podcast Review",
            "description": "Review a book or podcast you enjoyed with key takeaways.",
            "platforms": ["instagram", "linkedin"],
            "format": "carousel / text post",
        },
        {
            "title": "Self-Care Sunday",
            "description": "Share your self-care routine — activities, products, mindset.",
            "platforms": ["instagram", "facebook"],
            "format": "reel / carousel",
        },
        {
            "title": "Favorites of the Month",
            "description": "Round up your favorite products, shows, recipes, moments.",
            "platforms": ["instagram", "youtube"],
            "format": "carousel / video",
        },
    ],
}

# ---------------------------------------------------------------------------
# Post templates
# ---------------------------------------------------------------------------

POST_TEMPLATES: Dict[str, List[Dict[str, str]]] = {
    "instagram": [
        {
            "name": "Product Launch",
            "template": (
                "🚀 Introducing [Product Name]!\n\n"
                "We've been working on this for months, and we're thrilled to share it with you.\n\n"
                "✨ Key Features:\n"
                "• [Feature 1]\n"
                "• [Feature 2]\n"
                "• [Feature 3]\n\n"
                "🔗 Link in bio!\n\n"
                "#product #launch #new #innovation"
            ),
        },
        {
            "name": "Behind the Scenes",
            "template": (
                "📸 Behind the scenes at [Company/Event]!\n\n"
                "[Describe what's happening]\n\n"
                "Swipe left for more ➡️\n\n"
                "What do you think? Let us know in the comments! 👇\n\n"
                "#behindthescenes #bts #worklife"
            ),
        },
        {
            "name": "Testimonial",
            "template": (
                "💬 \"[Customer quote here]\" — [Customer Name]\n\n"
                "We're so grateful for your support. Stories like these fuel our mission.\n\n"
                "Ready to experience [Product/Service]? Link in bio!\n\n"
                "#testimonial #customerlove #reviews #thankyou"
            ),
        },
        {
            "name": "Tutorial / How-To",
            "template": (
                "📝 How to [Achieve Result] in [X] Steps:\n\n"
                "Step 1: [Action]\n"
                "Step 2: [Action]\n"
                "Step 3: [Action]\n"
                "Step 4: [Action]\n\n"
                "Save this for later! 🔖\n\n"
                "#tutorial #howto #tipsandtricks #learnsomethingnew"
            ),
        },
        {
            "name": "User-Generated Content",
            "template": (
                "🌟 Shoutout to @[username] for sharing this amazing [photo/video]!\n\n"
                "We love seeing how you use [Product/Service].\n\n"
                "Tag us for a chance to be featured! 📸\n\n"
                "#community #usergenerated #ugc #featurefriday"
            ),
        },
    ],
    "facebook": [
        {
            "name": "Event Announcement",
            "template": (
                "📢 You're Invited!\n\n"
                "[Event Name]\n"
                "📅 Date: [Date]\n"
                "🕐 Time: [Time]\n"
                "📍 Location: [Location]\n\n"
                "[Brief description of the event]\n\n"
                "Click 'Going' to RSVP and share with your friends!\n\n"
                "#event #invitation #community"
            ),
        },
        {
            "name": "Poll / Question",
            "template": (
                "🤔 Quick Question!\n\n"
                "[Ask your question here]\n\n"
                "A) [Option 1]\n"
                "B) [Option 2]\n"
                "C) [Option 3]\n"
                "D) [Option 4]\n\n"
                "Drop your answer in the comments! We'd love to hear from you. 👇"
            ),
        },
        {
            "name": "Company Milestone",
            "template": (
                "🎉 Milestone Alert!\n\n"
                "[Describe the achievement — e.g., 10,000 customers, 5-year anniversary, etc.]\n\n"
                "This wouldn't be possible without YOU. Thank you for being part of our journey.\n\n"
                "Here's to the next chapter! 🥂\n\n"
                "#milestone #grateful #journey #teamwork"
            ),
        },
        {
            "name": "Article Share",
            "template": (
                "📖 Interesting Read:\n\n"
                "[Article Title]\n\n"
                "[2-3 sentence summary of the article and why it's relevant]\n\n"
                "What are your thoughts? Let's discuss in the comments! 💬\n\n"
                "🔗 [Link]"
            ),
        },
    ],
    "twitter": [
        {
            "name": "Thread Opener",
            "template": (
                "🧵 [Topic] — everything you need to know:\n\n"
                "(A thread 👇)"
            ),
        },
        {
            "name": "Hot Take",
            "template": (
                "Hot take: [Your opinion on a trending topic]\n\n"
                "Here's why 👇\n"
                "1/ [First point]\n"
                "2/ [Second point]\n"
                "3/ [Third point]\n\n"
                "Agree or disagree? Reply!"
            ),
        },
        {
            "name": "Quick Tip",
            "template": (
                "💡 Quick tip:\n\n"
                "[Your tip in 1-2 sentences]\n\n"
                "Bookmark this for later 🔖\n\n"
                "#tip #advice"
            ),
        },
        {
            "name": "Announcement",
            "template": (
                "📢 Big news!\n\n"
                "[What you're announcing]\n\n"
                "[Key detail or two]\n\n"
                "More details: [link]"
            ),
        },
        {
            "name": "Engagement Question",
            "template": (
                "What's the best [thing related to your niche] you've discovered this week?\n\n"
                "Reply below! 👇"
            ),
        },
    ],
    "linkedin": [
        {
            "name": "Professional Update",
            "template": (
                "Excited to share that [your update — new role, project, achievement]!\n\n"
                "[2-3 sentences about the context]\n\n"
                "Key takeaways:\n"
                "• [Takeaway 1]\n"
                "• [Takeaway 2]\n"
                "• [Takeaway 3]\n\n"
                "Grateful to everyone who helped along the way. Onward! 🚀\n\n"
                "#linkedin #career #growth #professionaldevelopment"
            ),
        },
        {
            "name": "Industry Commentary",
            "template": (
                "[Industry] is evolving fast. Here's what I'm seeing:\n\n"
                "1️⃣ [Trend or observation]\n"
                "2️⃣ [Trend or observation]\n"
                "3️⃣ [Trend or observation]\n\n"
                "My prediction: [Your outlook]\n\n"
                "What trends are you watching? I'd love to hear your perspective. 👇\n\n"
                "#industry #trends #futureofwork"
            ),
        },
        {
            "name": "Lessons Learned",
            "template": (
                "After [X years/months] in [industry/role], here are [N] lessons I wish I knew sooner:\n\n"
                "1. [Lesson]\n"
                "2. [Lesson]\n"
                "3. [Lesson]\n"
                "4. [Lesson]\n"
                "5. [Lesson]\n\n"
                "What lesson would you add to this list? 👇\n\n"
                "#lessonslearned #careeradvice #growthmindset"
            ),
        },
        {
            "name": "Book / Resource Recommendation",
            "template": (
                "📚 Just finished reading [Book/Resource]\n\n"
                "Here are my top 3 takeaways:\n"
                "1. [Takeaway]\n"
                "2. [Takeaway]\n"
                "3. [Takeaway]\n\n"
                "Highly recommend for anyone in [relevant field].\n\n"
                "What book changed YOUR perspective recently? 👇\n\n"
                "#bookrecommendation #learning #growth"
            ),
        },
    ],
}

# ---------------------------------------------------------------------------
# Conversation state management
# ---------------------------------------------------------------------------

user_states: Dict[int, Dict[str, Any]] = {}


def get_state(user_id: int) -> Optional[Dict[str, Any]]:
    return user_states.get(user_id)


def set_state(user_id: int, state: Dict[str, Any]):
    user_states[user_id] = state


def clear_state(user_id: int):
    user_states.pop(user_id, None)


# ---------------------------------------------------------------------------
# Bot initialization
# ---------------------------------------------------------------------------

bot = telebot.TeleBot(BOT_TOKEN, parse_mode="HTML")


# ---------------------------------------------------------------------------
# Utility functions
# ---------------------------------------------------------------------------


def is_admin(message) -> bool:
    return message.from_user.id == ADMIN_ID


def get_next_7_days() -> List[str]:
    """Return a list of date strings for the next 7 days."""
    today = datetime.now()
    return [(today + timedelta(days=i)).strftime("%Y-%m-%d") for i in range(7)]


def format_date_display(date_str: str) -> str:
    """Format a date string for display."""
    try:
        dt = datetime.strptime(date_str, "%Y-%m-%d")
        day_name = dt.strftime("%A")
        return f"{day_name}, {dt.strftime('%b %d')}"
    except ValueError:
        return date_str


def generate_post_id() -> str:
    """Generate a unique post ID."""
    raw = f"{datetime.now().isoformat()}-{os.urandom(4).hex()}"
    return hashlib.md5(raw.encode()).hexdigest()[:12]


def record_post_analytics(platform: str, post_type: str = "scheduled"):
    """Record a post in analytics."""
    today = datetime.now().strftime("%Y-%m-%d")
    current_hour = str(datetime.now().hour)

    analytics_data["total_posts"] += 1
    analytics_data["by_platform"][platform] = (
        analytics_data["by_platform"].get(platform, 0) + 1
    )
    analytics_data["daily_counts"][today] = (
        analytics_data["daily_counts"].get(today, 0) + 1
    )
    analytics_data["best_times"][current_hour] = (
        analytics_data["best_times"].get(current_hour, 0) + 1
    )
    save_json("analytics.json", analytics_data)


def record_engagement(platform: str, likes: int = 0, comments: int = 0, shares: int = 0):
    """Record engagement metrics for a post."""
    entry = {
        "platform": platform,
        "likes": likes,
        "comments": comments,
        "shares": shares,
        "total": likes + comments + shares,
        "date": datetime.now().strftime("%Y-%m-%d"),
    }
    analytics_data["engagement"].append(entry)
    save_json("analytics.json", analytics_data)


# ---------------------------------------------------------------------------
# Command handlers
# ---------------------------------------------------------------------------


@bot.message_handler(commands=["start"])
def cmd_start(message):
    """Welcome message with feature overview."""
    user = message.from_user
    name = user.first_name or "there"

    welcome = (
        f"👋 Hello, <b>{name}</b>!\n\n"
        f"Welcome to <b>{BOT_NAME}</b> — your all-in-one social media management assistant.\n\n"
        "📌 <b>Available Commands:</b>\n\n"
        "📅 /calendar — Plan & view your content calendar\n"
        "✍️ /create — Create & schedule a new post\n"
        "🔍 /hashtags — Research hashtags by topic\n"
        "📊 /analytics — View your analytics dashboard\n"
        "💡 /ideas — Generate content ideas\n"
        "📝 /templates — Browse pre-built post templates\n"
        "📈 /stats — Quick statistics summary\n"
        "❓ /help — Detailed command reference\n\n"
        "Supported platforms: Instagram, Facebook, Twitter/X, LinkedIn\n\n"
        "Let's get started! Pick a command above or type /help for details. 🚀"
    )
    bot.reply_to(message, welcome)


@bot.message_handler(commands=["help"])
def cmd_help(message):
    """Detailed help message."""
    help_text = (
        "📚 <b>Command Reference</b>\n\n"
        "📅 <b>/calendar</b>\n"
        "  View your content calendar for the next 7 days.\n"
        "  Filter by platform or see all posts.\n\n"
        "✍️ <b>/create</b>\n"
        "  Create a new post step by step:\n"
        "  1. Choose platform → 2. Enter content → 3. Add hashtags → 4. Pick date\n\n"
        "🔍 <b>/hashtags</b>\n"
        "  Research hashtags by topic.\n"
        "  Categories: tech, fashion, food, travel, fitness, business, lifestyle\n\n"
        "📊 <b>/analytics</b>\n"
        "  View your analytics dashboard:\n"
        "  Total posts, platform breakdown, engagement metrics, best posting times.\n\n"
        "💡 <b>/ideas</b>\n"
        "  Generate content ideas for your niche.\n"
        "  Choose from categories or get random suggestions.\n\n"
        "📝 <b>/templates</b>\n"
        "  Browse pre-built post templates for each platform.\n\n"
        "📈 <b>/stats</b>\n"
        "  Quick overview of your posting activity.\n\n"
        "🔑 <b>/hashtags &lt;topic&gt;</b>\n"
        "  Get hashtags for a specific topic.\n"
        "  Example: /hashtags tech\n\n"
        "💡 <b>/ideas &lt;category&gt;</b>\n"
        "  Get ideas for a specific category.\n"
        "  Example: /ideas food\n\n"
        "─────────────────────\n"
        f"<i>{BOT_NAME} v1.0.0 — by Hermes Agent</i>"
    )
    bot.reply_to(message, help_text)


# ---------------------------------------------------------------------------
# /create — Post creation wizard
# ---------------------------------------------------------------------------


@bot.message_handler(commands=["create"])
def cmd_create(message):
    """Start the post creation wizard."""
    user_id = message.from_user.id

    # Check admin access
    if not is_admin(message):
        bot.reply_to(message, "🔒 This command is restricted to the admin.")
        return

    set_state(user_id, {"flow": "create", "step": "platform"})

    keyboard = types.InlineKeyboardMarkup(row_width=2)
    for key, info in PLATFORMS.items():
        keyboard.add(
            types.InlineKeyboardButton(
                text=f"{info['emoji']} {info['name']}", callback_data=f"platform:{key}"
            )
        )

    bot.reply_to(
        message,
        "✍️ <b>Create a New Post</b>\n\nStep 1/4 — Choose a platform:",
        reply_markup=keyboard,
    )


@bot.callback_query_handler(func=lambda c: c.data.startswith("platform:"))
def cb_platform(message):
    """Handle platform selection."""
    user_id = message.from_user.id
    platform = message.data.split(":")[1]
    state = get_state(user_id)

    if not state or state.get("flow") != "create":
        bot.answer_callback_query(message.id, "Session expired. Use /create to start again.")
        return

    state["platform"] = platform
    state["step"] = "content"
    set_state(user_id, state)

    platform_info = PLATFORMS[platform]
    bot.edit_message_text(
        chat_id=message.message.chat.id,
        message_id=message.message.message_id,
        text=(
            f"✍️ <b>Create a New Post</b>\n\n"
            f"Platform: {platform_info['emoji']} <b>{platform_info['name']}</b>\n"
            f"Max length: {platform_info['max_length']} chars\n\n"
            f"Step 2/4 — Enter your post content:"
        ),
    )
    bot.answer_callback_query(message.id)


@bot.message_handler(
    func=lambda m: get_state(m.from_user.id)
    and get_state(m.from_user.id).get("step") == "content"
)
def handle_content(message):
    """Handle content input."""
    user_id = message.from_user.id
    state = get_state(user_id)

    if not state or state.get("flow") != "create":
        return

    platform = state["platform"]
    platform_info = PLATFORMS[platform]
    content = message.text

    # Validate content length
    if len(content) > platform_info["max_length"]:
        bot.reply_to(
            message,
            f"⚠️ Content is {len(content)} characters — exceeds {platform_info['name']}'s "
            f"limit of {platform_info['max_length']}.\n\nPlease try again with shorter content.",
        )
        return

    state["content"] = content
    state["step"] = "hashtags"
    set_state(user_id, state)

    bot.reply_to(
        message,
        (
            f"✅ Content saved! ({len(content)} chars)\n\n"
            f"Step 3/4 — Add hashtags (optional):\n\n"
            f"Enter hashtags separated by spaces, or type <b>skip</b> to add none.\n"
            f"Example: <code>#marketing #socialmedia #tips</code>\n\n"
            f"<i>Max {platform_info['max_hashtags']} hashtags for {platform_info['name']}.</i>"
        ),
    )


@bot.message_handler(
    func=lambda m: get_state(m.from_user.id)
    and get_state(m.from_user.id).get("step") == "hashtags"
)
def handle_hashtags(message):
    """Handle hashtag input."""
    user_id = message.from_user.id
    state = get_state(user_id)

    if not state or state.get("flow") != "create":
        return

    platform = state["platform"]
    platform_info = PLATFORMS[platform]

    if message.text.lower() == "skip":
        state["hashtags"] = ""
    else:
        # Parse hashtags
        raw = message.text.strip()
        tags = [t.strip() for t in raw.split() if t.strip().startswith("#")]
        if len(tags) > platform_info["max_hashtags"]:
            tags = tags[: platform_info["max_hashtags"]]
            bot.reply_to(
                message,
                f"⚠️ Trimmed to {platform_info['max_hashtags']} hashtags (platform limit).",
            )
        state["hashtags"] = " ".join(tags)

    state["step"] = "date"
    set_state(user_id, state)

    # Show date options
    days = get_next_7_days()
    keyboard = types.InlineKeyboardMarkup(row_width=2)
    buttons = []
    for date_str in days:
        display = format_date_display(date_str)
        buttons.append(
            types.InlineKeyboardButton(text=display, callback_data=f"date:{date_str}")
        )
    # Add buttons in pairs
    for i in range(0, len(buttons), 2):
        row = buttons[i : i + 2]
        keyboard.row(*row)

    bot.reply_to(
        message,
        "✅ Hashtags saved!\n\nStep 4/4 — Choose a date to schedule:",
        reply_markup=keyboard,
    )


@bot.callback_query_handler(func=lambda c: c.data.startswith("date:"))
def cb_date(message):
    """Handle date selection and finalize post."""
    user_id = message.from_user.id
    state = get_state(user_id)

    if not state or state.get("flow") != "create":
        bot.answer_callback_query(message.id, "Session expired. Use /create to start again.")
        return

    date_str = message.data.split(":", 1)[1]
    state["date"] = date_str

    platform = state["platform"]
    platform_info = PLATFORMS[platform]
    content = state["content"]
    hashtags = state.get("hashtags", "")
    post_id = generate_post_id()

    # Build the post
    post_entry = {
        "id": post_id,
        "platform": platform,
        "content": content,
        "hashtags": hashtags,
        "date": date_str,
        "created_at": datetime.now().isoformat(),
        "status": "scheduled",
        "user_id": user_id,
    }

    calendar_data["posts"].append(post_entry)
    posts_data["posts"].append(post_entry)
    save_json("calendar.json", calendar_data)
    save_json("posts.json", posts_data)

    # Record analytics
    record_post_analytics(platform, "scheduled")

    # Clear state
    clear_state(user_id)

    # Build confirmation
    full_content = content
    if hashtags:
        full_content += f"\n\n{hashtags}"

    confirmation = (
        f"✅ <b>Post Scheduled Successfully!</b>\n\n"
        f"🆔 ID: <code>{post_id}</code>\n"
        f"📱 Platform: {platform_info['emoji']} <b>{platform_info['name']}</b>\n"
        f"📅 Date: <b>{format_date_display(date_str)}</b>\n\n"
        f"📝 <b>Content Preview:</b>\n"
        f"─────────────────────\n"
        f"{full_content}\n"
        f"─────────────────────\n\n"
        f"Your post has been added to the calendar. Use /calendar to view all scheduled posts."
    )

    bot.edit_message_text(
        chat_id=message.message.chat.id,
        message_id=message.message.message_id,
        text=f"✅ Post scheduled for {format_date_display(date_str)}!",
    )
    bot.reply_to(message.message, confirmation)
    bot.answer_callback_query(message.id, "Post scheduled!")


# ---------------------------------------------------------------------------
# /calendar — Content calendar
# ---------------------------------------------------------------------------


@bot.message_handler(commands=["calendar"])
def cmd_calendar(message):
    """View content calendar."""
    args = message.text.split(maxsplit=1)
    filter_platform = None

    if len(args) > 1:
        filter_platform = args[1].strip().lower()
        if filter_platform not in PLATFORMS:
            bot.reply_to(
                message,
                f"❌ Unknown platform: <code>{filter_platform}</code>\n"
                f"Available: {', '.join(PLATFORMS.keys())}",
            )
            return

    posts = calendar_data.get("posts", [])
    days = get_next_7_days()

    if not posts:
        bot.reply_to(
            message,
            "📅 <b>Content Calendar</b>\n\n"
            "No posts scheduled yet!\n\n"
            "Use /create to schedule your first post.",
        )
        return

    # Group posts by date
    calendar_lines = ["📅 <b>Content Calendar — Next 7 Days</b>\n"]
    has_content = False

    for date_str in days:
        day_posts = [
            p
            for p in posts
            if p["date"] == date_str
            and (filter_platform is None or p.get("platform") == filter_platform)
            and p.get("status") != "deleted"
        ]

        if day_posts:
            has_content = True
            calendar_lines.append(f"\n📆 <b>{format_date_display(date_str)}</b>")
            for p in day_posts:
                plat = PLATFORMS.get(p["platform"], {"emoji": "❓", "name": "Unknown"})
                preview = p["content"][:60] + ("..." if len(p["content"]) > 60 else "")
                hashtags = p.get("hashtags", "")
                hashtag_preview = ""
                if hashtags:
                    tags = hashtags.split()
                    hashtag_preview = f" | {' '.join(tags[:3])}"
                calendar_lines.append(
                    f"  {plat['emoji']} <b>{plat['name']}</b> — {preview}{hashtag_preview}"
                )

    if not has_content:
        filter_msg = f" for <b>{PLATFORMS[filter_platform]['name']}</b>" if filter_platform else ""
        calendar_lines.append(f"\nNo posts scheduled{filter_msg} for the next 7 days.")

    if filter_platform:
        calendar_lines.append(
            f"\n\n<i>Filtered by: {PLATFORMS[filter_platform]['name']}</i>"
        )
        calendar_lines.append("Use /calendar to see all platforms.")

    bot.reply_to(message, "\n".join(calendar_lines))


# ---------------------------------------------------------------------------
# /hashtags — Hashtag research
# ---------------------------------------------------------------------------


@bot.message_handler(commands=["hashtags"])
def cmd_hashtags(message):
    """Hashtag research by topic."""
    args = message.text.split(maxsplit=1)

    if len(args) > 1:
        topic = args[1].strip().lower()
        _show_hashtags_for_topic(message, topic)
    else:
        # Show category selection
        keyboard = types.InlineKeyboardMarkup(row_width=2)
        buttons = []
        for topic in sorted(HASHTAG_DB.keys()):
            buttons.append(
                types.InlineKeyboardButton(
                    text=topic.title(), callback_data=f"hashtag_topic:{topic}"
                )
            )
        for i in range(0, len(buttons), 2):
            row = buttons[i : i + 2]
            keyboard.row(*row)

        bot.reply_to(
            message,
            "🔍 <b>Hashtag Research</b>\n\n"
            "Choose a topic to get hashtag suggestions:",
            reply_markup=keyboard,
        )


def cb_hashtag_topic(message):
    """Handle hashtag topic selection."""
    topic = message.data.split(":", 1)[1]
    bot.edit_message_text(
        chat_id=message.message.chat.id,
        message_id=message.message.message_id,
        text=f"🔍 Fetching hashtags for <b>{topic.title()}</b>...",
    )
    _show_hashtags_for_topic(message.message, topic)
    bot.answer_callback_query(message.id)


bot.callback_query_handler(func=lambda c: c.data.startswith("hashtag_topic:"))(
    cb_hashtag_topic
)


def _show_hashtags_for_topic(message, topic: str):
    """Display hashtags for a given topic."""
    topic_lower = topic.lower()

    if topic_lower not in HASHTAG_DB:
        available = ", ".join(sorted(HASHTAG_DB.keys()))
        bot.reply_to(
            message,
            f"❌ No hashtag data for <code>{topic}</code>.\n\n"
            f"Available topics: {available}",
        )
        return

    db = HASHTAG_DB[topic_lower]
    lines = [f"🔍 <b>Hashtags for #{topic.title()}</b>\n"]

    # General hashtags
    general = db.get("general", [])
    if general:
        lines.append("📌 <b>General:</b>")
        lines.append("  " + "  ".join(general[:10]))

    # Trending hashtags
    trending = db.get("trending", [])
    if trending:
        lines.append("\n🔥 <b>Trending:</b>")
        lines.append("  " + "  ".join(trending[:10]))

    # Niche hashtags
    niche = db.get("niche", [])
    if niche:
        lines.append("\n🎯 <b>Niche:</b>")
        lines.append("  " + "  ".join(niche[:10]))

    total = len(general) + len(trending) + len(niche)
    lines.append(f"\n\n💡 <b>Total available: {total} hashtags</b>")
    lines.append("Copy hashtags by typing them. Use /hashtags &lt;topic&gt; for quick access.")

    bot.reply_to(message, "\n".join(lines))


# ---------------------------------------------------------------------------
# /analytics — Analytics dashboard
# ---------------------------------------------------------------------------


@bot.message_handler(commands=["analytics"])
def cmd_analytics(message):
    """View analytics dashboard."""
    total = analytics_data.get("total_posts", 0)
    by_platform = analytics_data.get("by_platform", {})
    engagement = analytics_data.get("engagement", [])
    best_times = analytics_data.get("best_times", {})
    daily_counts = analytics_data.get("daily_counts", {})

    lines = [
        "📊 <b>Analytics Dashboard</b>",
        "━━━━━━━━━━━━━━━━━━━━━━━━━\n",
        f"📝 <b>Total Posts:</b> {total}\n",
    ]

    # Platform breakdown
    if by_platform:
        lines.append("📱 <b>Posts by Platform:</b>")
        for platform, count in sorted(by_platform.items(), key=lambda x: -x[1]):
            info = PLATFORMS.get(platform, {"emoji": "❓", "name": platform})
            pct = (count / total * 100) if total > 0 else 0
            bar_len = int(pct / 5)
            bar = "█" * bar_len + "░" * (20 - bar_len)
            lines.append(
                f"  {info['emoji']} {info['name']}: {count} posts ({pct:.0f}%)\n  {bar}"
            )
        lines.append("")

    # Engagement summary
    if engagement:
        total_likes = sum(e.get("likes", 0) for e in engagement)
        total_comments = sum(e.get("comments", 0) for e in engagement)
        total_shares = sum(e.get("shares", 0) for e in engagement)
        total_engagement = total_likes + total_comments + total_shares
        avg_engagement = total_engagement / len(engagement) if engagement else 0

        lines.append("❤️ <b>Engagement Summary:</b>")
        lines.append(f"  👍 Likes: {total_likes:,}")
        lines.append(f"  💬 Comments: {total_comments:,}")
        lines.append(f"  🔄 Shares: {total_shares:,}")
        lines.append(f"  📈 Total Engagement: {total_engagement:,}")
        lines.append(f"  📊 Avg per Post: {avg_engagement:.1f}\n")

    # Best posting times
    if best_times:
        sorted_times = sorted(best_times.items(), key=lambda x: -x[1])[:5]
        lines.append("⏰ <b>Best Posting Times:</b>")
        for hour, count in sorted_times:
            h = int(hour)
            period = "AM" if h < 12 else "PM"
            display_h = h if h <= 12 else h - 12
            if display_h == 0:
                display_h = 12
            lines.append(f"  🕐 {display_h}:00 {period} — {count} posts")
        lines.append("")

    # Daily activity
    if daily_counts:
        recent_days = sorted(daily_counts.items(), key=lambda x: -x[0])[:7]
        lines.append("📅 <b>Recent Daily Activity:</b>")
        for date, count in recent_days:
            bar = "▓" * min(count, 20)
            lines.append(f"  {date}: {count} posts {bar}")
        lines.append("")

    if total == 0:
        lines.append("💡 <i>No data yet. Start creating posts to see analytics!</i>")

    bot.reply_to(message, "\n".join(lines))


# ---------------------------------------------------------------------------
# /ideas — Content ideas generator
# ---------------------------------------------------------------------------


@bot.message_handler(commands=["ideas"])
def cmd_ideas(message):
    """Generate content ideas."""
    args = message.text.split(maxsplit=1)

    if len(args) > 1:
        category = args[1].strip().lower()
        _show_ideas_for_category(message, category)
    else:
        # Show category selection
        keyboard = types.InlineKeyboardMarkup(row_width=2)
        buttons = []
        for cat in sorted(CONTENT_IDEAS.keys()):
            emoji_map = {
                "tech": "💻",
                "fashion": "👗",
                "food": "🍕",
                "travel": "✈️",
                "fitness": "💪",
                "business": "💼",
                "lifestyle": "🌟",
            }
            emoji = emoji_map.get(cat, "📌")
            buttons.append(
                types.InlineKeyboardButton(
                    text=f"{emoji} {cat.title()}",
                    callback_data=f"idea_cat:{cat}",
                )
            )
        for i in range(0, len(buttons), 2):
            row = buttons[i : i + 2]
            keyboard.row(*row)

        # Add a random button
        keyboard.row(
            types.InlineKeyboardButton(
                text="🎲 Random Ideas", callback_data="idea_cat:random"
            )
        )

        bot.reply_to(
            message,
            "💡 <b>Content Ideas Generator</b>\n\n"
            "Choose a category to get tailored content ideas:",
            reply_markup=keyboard,
        )


@bot.callback_query_handler(func=lambda c: c.data.startswith("idea_cat:"))
def cb_idea_category(message):
    """Handle idea category selection."""
    category = message.data.split(":", 1)[1]

    if category == "random":
        import random

        category = random.choice(list(CONTENT_IDEAS.keys()))

    bot.edit_message_text(
        chat_id=message.message.chat.id,
        message_id=message.message.message_id,
        text=f"💡 Generating ideas for <b>{category.title()}</b>...",
    )
    _show_ideas_for_category(message.message, category)
    bot.answer_callback_query(message.id)


def _show_ideas_for_category(message, category: str):
    """Display content ideas for a category."""
    category_lower = category.lower()

    if category_lower not in CONTENT_IDEAS:
        available = ", ".join(sorted(CONTENT_IDEAS.keys()))
        bot.reply_to(
            message,
            f"❌ No ideas for <code>{category}</code>.\n\n"
            f"Available categories: {available}",
        )
        return

    ideas = CONTENT_IDEAS[category_lower]
    import random

    selected = random.sample(ideas, min(4, len(ideas)))

    emoji_map = {
        "tech": "💻",
        "fashion": "👗",
        "food": "🍕",
        "travel": "✈️",
        "fitness": "💪",
        "business": "💼",
        "lifestyle": "🌟",
    }
    emoji = emoji_map.get(category_lower, "📌")

    lines = [
        f"{emoji} <b>Content Ideas — {category.title()}</b>",
        "━━━━━━━━━━━━━━━━━━━━━━━━━\n",
    ]

    for i, idea in enumerate(selected, 1):
        platforms_str = ", ".join(
            PLATFORMS.get(p, {"emoji": "❓", "name": p})["name"]
            for p in idea.get("platforms", [])
        )
        lines.append(f"<b>{i}. {idea['title']}</b>")
        lines.append(f"  📝 {idea['description']}")
        lines.append(f"  📱 Platforms: {platforms_str}")
        lines.append(f"  🎬 Format: {idea.get('format', 'N/A')}")
        lines.append("")

    lines.append("💡 Use /ideas &lt;category&gt; for quick access.")
    lines.append(f"Available: {', '.join(sorted(CONTENT_IDEAS.keys()))}")

    bot.reply_to(message, "\n".join(lines))


# ---------------------------------------------------------------------------
# /templates — Post templates
# ---------------------------------------------------------------------------


@bot.message_handler(commands=["templates"])
def cmd_templates(message):
    """Browse post templates."""
    keyboard = types.InlineKeyboardMarkup(row_width=2)
    buttons = []
    for key, info in PLATFORMS.items():
        buttons.append(
            types.InlineKeyboardButton(
                text=f"{info['emoji']} {info['name']}",
                callback_data=f"template:{key}",
            )
        )
    for i in range(0, len(buttons), 2):
        row = buttons[i : i + 2]
        keyboard.row(*row)

    bot.reply_to(
        message,
        "📝 <b>Post Templates</b>\n\n"
        "Choose a platform to browse templates:",
        reply_markup=keyboard,
    )


@bot.callback_query_handler(func=lambda c: c.data.startswith("template:"))
def cb_template(message):
    """Show templates for a platform."""
    platform = message.data.split(":", 1)[1]
    platform_info = PLATFORMS.get(platform)
    templates = POST_TEMPLATES.get(platform, [])

    if not templates:
        bot.answer_callback_query(message.id, "No templates available.")
        return

    lines = [
        f"{platform_info['emoji']} <b>{platform_info['name']} Templates</b>",
        "━━━━━━━━━━━━━━━━━━━━━━━━━\n",
    ]

    for i, tmpl in enumerate(templates, 1):
        lines.append(f"<b>{i}. {tmpl['name']}</b>")
        # Escape the template for display
        escaped = tmpl["template"].replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        lines.append(f"<pre>{escaped}</pre>")
        lines.append("")

    lines.append("💡 Copy any template and customize it for your post!")

    bot.edit_message_text(
        chat_id=message.message.chat.id,
        message_id=message.message.message_id,
        text="\n".join(lines),
        parse_mode="HTML",
    )
    bot.answer_callback_query(message.id)


# ---------------------------------------------------------------------------
# /stats — Quick stats
# ---------------------------------------------------------------------------


@bot.message_handler(commands=["stats"])
def cmd_stats(message):
    """Quick statistics overview."""
    total = analytics_data.get("total_posts", 0)
    by_platform = analytics_data.get("by_platform", {})
    engagement = analytics_data.get("engagement", [])

    scheduled = len([p for p in posts_data.get("posts", []) if p.get("status") == "scheduled"])
    published = len([p for p in posts_data.get("posts", []) if p.get("status") == "published"])

    total_engagement = sum(e.get("total", 0) for e in engagement)
    avg_engagement = total_engagement / len(engagement) if engagement else 0

    top_platform = ""
    if by_platform:
        top_platform = max(by_platform, key=by_platform.get)
        top_platform = PLATFORMS.get(top_platform, {}).get("name", top_platform)

    lines = [
        "📈 <b>Quick Stats</b>",
        "━━━━━━━━━━━━━━━━━━━━━━━━━\n",
        f"📝 Total posts created: <b>{total}</b>",
        f"📅 Scheduled: <b>{scheduled}</b>",
        f"✅ Published: <b>{published}</b>",
        f"📱 Platforms used: <b>{len(by_platform)}</b>",
        f"🏆 Top platform: <b>{top_platform or 'N/A'}</b>",
        f"❤️ Total engagement: <b>{total_engagement:,}</b>",
        f"📊 Avg engagement/post: <b>{avg_engagement:.1f}</b>",
        f"\n💡 <i>Tip: Use /analytics for detailed insights.</i>",
    ]

    bot.reply_to(message, "\n".join(lines))


# ---------------------------------------------------------------------------
# /delete — Delete a scheduled post
# ---------------------------------------------------------------------------


@bot.message_handler(commands=["delete"])
def cmd_delete(message):
    """Delete a scheduled post by ID."""
    if not is_admin(message):
        bot.reply_to(message, "🔒 This command is restricted to the admin.")
        return

    args = message.text.split(maxsplit=1)
    if len(args) < 2:
        bot.reply_to(message, "Usage: /delete &lt;post_id&gt;\n\nUse /calendar to find post IDs.")
        return

    post_id = args[1].strip()
    posts = calendar_data.get("posts", [])
    found = False
    for post in posts:
        if post.get("id") == post_id and post.get("status") != "deleted":
            post["status"] = "deleted"
            found = True
            break

    if found:
        save_json("calendar.json", calendar_data)
        bot.reply_to(message, f"🗑️ Post <code>{post_id}</code> has been deleted.")
    else:
        bot.reply_to(message, f"❌ Post <code>{post_id}</code> not found.")


# ---------------------------------------------------------------------------
# /edit — Edit a scheduled post
# ---------------------------------------------------------------------------


@bot.message_handler(commands=["edit"])
def cmd_edit(message):
    """Edit a scheduled post's content."""
    if not is_admin(message):
        bot.reply_to(message, "🔒 This command is restricted to the admin.")
        return

    args = message.text.split(maxsplit=1)
    if len(args) < 2:
        bot.reply_to(message, "Usage: /edit &lt;post_id&gt;\n\nUse /calendar to find post IDs.")
        return

    post_id = args[1].strip()
    posts = calendar_data.get("posts", [])
    for post in posts:
        if post.get("id") == post_id and post.get("status") != "deleted":
            user_id = message.from_user.id
            set_state(user_id, {
                "flow": "edit",
                "step": "new_content",
                "post_id": post_id,
            })
            platform = PLATFORMS.get(post.get("platform"), {"name": "Unknown"})
            bot.reply_to(
                message,
                f"✏️ Editing post <code>{post_id}</code> for {platform['name']}.\n\n"
                f"Current content:\n<code>{post['content'][:200]}</code>\n\n"
                f"Enter the new content:",
            )
            return

    bot.reply_to(message, f"❌ Post <code>{post_id}</code> not found.")


@bot.message_handler(
    func=lambda m: get_state(m.from_user.id)
    and get_state(m.from_user.id).get("flow") == "edit"
    and get_state(m.from_user.id).get("step") == "new_content"
)
def handle_edit_content(message):
    """Handle edited content."""
    user_id = message.from_user.id
    state = get_state(user_id)
    post_id = state["post_id"]
    new_content = message.text

    for post in calendar_data.get("posts", []):
        if post.get("id") == post_id:
            post["content"] = new_content
            break

    save_json("calendar.json", calendar_data)
    clear_state(user_id)

    bot.reply_to(
        message,
        f"✅ Post <code>{post_id}</code> updated successfully!\n\n"
        f"New content preview: {new_content[:100]}{'...' if len(new_content) > 100 else ''}",
    )


# ---------------------------------------------------------------------------
# /list — List all posts with IDs
# ---------------------------------------------------------------------------


@bot.message_handler(commands=["list"])
def cmd_list(message):
    """List all posts with their IDs."""
    posts = calendar_data.get("posts", [])
    active = [p for p in posts if p.get("status") != "deleted"]

    if not active:
        bot.reply_to(message, "📋 No posts found. Use /create to add one.")
        return

    lines = [
        "📋 <b>All Scheduled Posts</b>",
        "━━━━━━━━━━━━━━━━━━━━━━━━━\n",
    ]

    for p in active:
        plat = PLATFORMS.get(p.get("platform"), {"emoji": "❓", "name": "Unknown"})
        status_emoji = "📅" if p.get("status") == "scheduled" else "✅"
        preview = p["content"][:40] + ("..." if len(p["content"]) > 40 else "")
        lines.append(
            f"{status_emoji} <code>{p['id']}</code> | {plat['emoji']} {plat['name']} | {p.get('date', 'TBD')}"
        )
        lines.append(f"   {preview}\n")

    lines.append(f"Total: <b>{len(active)}</b> posts")
    lines.append("Use /delete &lt;id&gt; to remove a post.")

    bot.reply_to(message, "\n".join(lines))


# ---------------------------------------------------------------------------
# Error handler
# ---------------------------------------------------------------------------


@bot.message_handler(func=lambda message: True)
def handle_unknown(message):
    """Handle unknown commands."""
    text = message.text or ""
    if text.startswith("/"):
        bot.reply_to(
            message,
            f"❌ Unknown command: <code>{text}</code>\n\n"
            "Use /help to see available commands.",
        )


@bot.callback_query_handler(func=lambda c: True)
def handle_unknown_callback(callback):
    """Handle unrecognized callbacks."""
    bot.answer_callback_query(callback.id, "Unknown action. Use /help for available commands.")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------


def main():
    """Start the bot."""
    logger.info("=" * 50)
    logger.info("Starting %s v1.0.0", BOT_NAME)
    logger.info("Data directory: %s", DATA_DIR)
    logger.info("Admin ID: %s", ADMIN_ID)

    if BOT_TOKEN == "YOUR_BOT_TOKEN_HERE":
        logger.warning("=" * 50)
        logger.warning("⚠️  BOT_TOKEN is not set!")
        logger.warning("Set your bot token via:")
        logger.warning("  export SOCIAL_BOT_TOKEN='your-actual-token'")
        logger.warning("  or edit the BOT_TOKEN variable in this file.")
        logger.warning("=" * 50)
        print("\n⚠️  Please set your BOT_TOKEN before running!")
        print("   export SOCIAL_BOT_TOKEN='your-token-here'")
        print("   or set the SOCIAL_BOT_TOKEN environment variable.\n")
        sys.exit(1)

    try:
        bot.infinity_polling(
            timeout=30,
            long_polling_timeout=30,
            allowed_updates=telebot.util.update_types,
        )
    except KeyboardInterrupt:
        logger.info("Bot stopped by user.")
    except Exception as e:
        logger.error("Bot crashed: %s", e, exc_info=True)
        raise


if __name__ == "__main__":
    main()
