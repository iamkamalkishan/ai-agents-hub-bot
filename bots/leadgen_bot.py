#!/usr/bin/env python3
"""
Lead Generation Bot for Telegram
================================
A production-ready bot that scrapes business leads from multiple sources,
scores them, and exports data. Supports Google Search, Google Maps,
JustDial, and IndiaMART scraping.

Features:
- Multi-source lead scraping with rate limiting
- Lead scoring system (0-100)
- CSV export of all leads
- Hot lead alerts via Telegram
- Auto-qualification flow
- Admin commands for lead management
- Data persistence via leads.json

Author: Hermes Agent
License: MIT
"""

import os
import re
import csv
import json
import time
import logging
import hashlib
import random
import io
from datetime import datetime, timedelta
from typing import Optional, Dict, List, Any, Tuple
from urllib.parse import quote_plus, urljoin

import requests
from bs4 import BeautifulSoup
import telebot
from telebot import types

# ============================================================================
# Configuration
# ============================================================================

BOT_TOKEN = os.getenv('LEADGEN_BOT_TOKEN', 'YOUR_BOT_TOKEN_HERE')
ADMIN_ID = int(os.getenv('LEADGEN_ADMIN_ID', '123456789'))
DATA_DIR = os.path.expanduser('~/.hermes/data/leadgen_bot')
LEADS_FILE = os.path.join(DATA_DIR, 'leads.json')
LOG_FILE = os.path.join(DATA_DIR, 'leadgen_bot.log')

# Scraping configuration
SCRAPE_DELAY_MIN = 2.0  # Minimum delay between requests (seconds)
SCRAPE_DELAY_MAX = 5.0  # Maximum delay between requests (seconds)
MAX_RESULTS_PER_QUERY = 20
REQUEST_TIMEOUT = 15
USER_AGENTS = [
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0',
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2 Safari/605.1.15',
]

# Lead scoring weights
SCORE_WEIGHTS = {
    'phone': 20,
    'email': 20,
    'website': 15,
    'reviews': 25,
    'social': 20,
}

# Hot lead threshold
HOT_LEAD_THRESHOLD = 70

# Qualification questions
QUALIFICATION_QUESTIONS = [
    ('budget', '💰 What is your approximate budget for this service?'),
    ('timeline', '⏰ When do you need this service by?'),
    ('company_size', '🏢 How many employees does your company have?'),
    ('decision_maker', '👤 Are you the decision maker for this purchase?'),
    ('current_solution', '🔧 Are you currently using any similar service?'),
]

# ============================================================================
# Logging Setup
# ============================================================================

os.makedirs(DATA_DIR, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(LOG_FILE),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger('LeadGenBot')

# ============================================================================
# Bot Initialization
# ============================================================================

bot = telebot.TeleBot(BOT_TOKEN, parse_mode='HTML')

# ============================================================================
# Data Management
# ============================================================================


class LeadManager:
    """Manages lead storage, retrieval, and persistence."""

    def __init__(self, filepath: str):
        self.filepath = filepath
        self.leads: List[Dict[str, Any]] = []
        self.source_config: Dict[str, Any] = {
            'active_source': 'google',
            'search_queries': [],
            'locations': [],
        }
        self.stats: Dict[str, int] = {
            'total_scraped': 0,
            'hot_leads': 0,
            'exported': 0,
        }
        self.load()

    def load(self):
        """Load leads from JSON file."""
        if os.path.exists(self.filepath):
            try:
                with open(self.filepath, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.leads = data.get('leads', [])
                    self.source_config = data.get('source_config', self.source_config)
                    self.stats = data.get('stats', self.stats)
                logger.info(f"Loaded {len(self.leads)} leads from {self.filepath}")
            except (json.JSONDecodeError, IOError) as e:
                logger.error(f"Error loading leads: {e}")
                self.leads = []
        else:
            logger.info("No existing leads file found, starting fresh")

    def save(self):
        """Save leads to JSON file."""
        try:
            data = {
                'leads': self.leads,
                'source_config': self.source_config,
                'stats': self.stats,
                'last_updated': datetime.now().isoformat(),
            }
            with open(self.filepath, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            logger.info(f"Saved {len(self.leads)} leads to {self.filepath}")
        except IOError as e:
            logger.error(f"Error saving leads: {e}")

    def generate_lead_id(self, lead: Dict[str, Any]) -> str:
        """Generate a unique ID for a lead based on its content."""
        unique_str = f"{lead.get('name', '')}-{lead.get('phone', '')}-{lead.get('source', '')}"
        return hashlib.md5(unique_str.encode()).hexdigest()[:12]

    def add_lead(self, lead: Dict[str, Any]) -> bool:
        """Add a lead if it doesn't already exist. Returns True if new."""
        lead_id = self.generate_lead_id(lead)

        # Check for duplicates
        for existing in self.leads:
            if existing.get('id') == lead_id:
                # Update if we have new data
                self._merge_lead(existing, lead)
                return False

        lead['id'] = lead_id
        lead['added_at'] = datetime.now().isoformat()
        lead['score'] = self.calculate_score(lead)
        lead['qualified'] = False
        lead['qualification_data'] = {}
        lead['contacted'] = False
        lead['notes'] = ''

        self.leads.append(lead)
        self.stats['total_scraped'] += 1

        if lead['score'] >= HOT_LEAD_THRESHOLD:
            self.stats['hot_leads'] += 1

        self.save()
        return True

    def _merge_lead(self, existing: Dict, new: Dict):
        """Merge new data into existing lead, keeping the best values."""
        for key in ['phone', 'email', 'website', 'address', 'rating',
                     'reviews_count', 'social_links', 'description']:
            if new.get(key) and (not existing.get(key) or
                                  (isinstance(new[key], (int, float)) and
                                   new[key] > existing.get(key, 0))):
                existing[key] = new[key]
        existing['score'] = self.calculate_score(existing)
        self.save()

    def calculate_score(self, lead: Dict[str, Any]) -> int:
        """Calculate lead score (0-100) based on data completeness."""
        score = 0

        if lead.get('phone') and lead['phone'] not in ['N/A', 'Not Available', '']:
            score += SCORE_WEIGHTS['phone']
        if lead.get('email') and lead['email'] not in ['N/A', 'Not Available', '']:
            score += SCORE_WEIGHTS['email']
        if lead.get('website') and lead['website'] not in ['N/A', 'Not Available', '']:
            score += SCORE_WEIGHTS['website']
        if lead.get('reviews_count', 0) > 0:
            # Scale reviews score: 0 reviews = 0, 50+ reviews = full score
            review_score = min(lead['reviews_count'] / 50, 1.0) * SCORE_WEIGHTS['reviews']
            score += int(review_score)
        if lead.get('social_links'):
            score += SCORE_WEIGHTS['social']
        if lead.get('rating', 0) >= 4.0:
            score = min(score + 5, 100)  # Bonus for high ratings

        return min(score, 100)

    def get_leads(self, min_score: int = 0, source: str = None,
                  limit: int = 50) -> List[Dict]:
        """Get leads filtered by score and source."""
        filtered = self.leads
        if min_score > 0:
            filtered = [l for l in filtered if l.get('score', 0) >= min_score]
        if source:
            filtered = [l for l in filtered if l.get('source') == source]
        # Sort by score descending
        filtered.sort(key=lambda x: x.get('score', 0), reverse=True)
        return filtered[:limit]

    def get_lead_by_id(self, lead_id: str) -> Optional[Dict]:
        """Get a specific lead by ID."""
        for lead in self.leads:
            if lead.get('id') == lead_id:
                return lead
        return None

    def update_lead(self, lead_id: str, updates: Dict) -> bool:
        """Update a specific lead."""
        lead = self.get_lead_by_id(lead_id)
        if lead:
            lead.update(updates)
            lead['score'] = self.calculate_score(lead)
            self.save()
            return True
        return False

    def export_csv(self) -> str:
        """Export all leads to CSV format. Returns CSV as string."""
        if not self.leads:
            return ""

        output = io.StringIO()
        fieldnames = [
            'id', 'name', 'phone', 'email', 'website', 'address',
            'source', 'rating', 'reviews_count', 'score', 'category',
            'social_links', 'description', 'added_at', 'qualified',
            'contacted', 'notes'
        ]

        writer = csv.DictWriter(output, fieldnames=fieldnames, extrasaction='ignore')
        writer.writeheader()

        for lead in self.leads:
            # Flatten social_links for CSV
            row = dict(lead)
            if isinstance(row.get('social_links'), dict):
                row['social_links'] = json.dumps(row['social_links'])
            writer.writerow(row)

        self.stats['exported'] += 1
        self.save()
        return output.getvalue()

    def get_stats(self) -> Dict[str, Any]:
        """Get comprehensive statistics."""
        scores = [l.get('score', 0) for l in self.leads]
        sources = {}
        for l in self.leads:
            src = l.get('source', 'unknown')
            sources[src] = sources.get(src, 0) + 1

        return {
            'total_leads': len(self.leads),
            'hot_leads': len([s for s in scores if s >= HOT_LEAD_THRESHOLD]),
            'avg_score': sum(scores) / len(scores) if scores else 0,
            'sources': sources,
            'qualified': len([l for l in self.leads if l.get('qualified')]),
            'contacted': len([l for l in self.leads if l.get('contacted')]),
            **self.stats,
        }


# Initialize lead manager
lead_manager = LeadManager(LEADS_FILE)

# ============================================================================
# Scraping Utilities
# ============================================================================


class RateLimiter:
    """Simple rate limiter for scraping."""

    def __init__(self, min_delay: float = SCRAPE_DELAY_MIN,
                 max_delay: float = SCRAPE_DELAY_MAX):
        self.min_delay = min_delay
        self.max_delay = max_delay
        self.last_request_time = 0.0

    def wait(self):
        """Wait appropriate time between requests."""
        elapsed = time.time() - self.last_request_time
        delay = random.uniform(self.min_delay, self.max_delay)
        if elapsed < delay:
            sleep_time = delay - elapsed
            logger.debug(f"Rate limiting: sleeping {sleep_time:.2f}s")
            time.sleep(sleep_time)
        self.last_request_time = time.time()


rate_limiter = RateLimiter()


def get_headers() -> Dict[str, str]:
    """Get random headers for requests."""
    return {
        'User-Agent': random.choice(USER_AGENTS),
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
        'Accept-Language': 'en-US,en;q=0.9',
        'Accept-Encoding': 'gzip, deflate, br',
        'Connection': 'keep-alive',
    }


def safe_request(url: str, params: Dict = None,
                 timeout: int = REQUEST_TIMEOUT) -> Optional[requests.Response]:
    """Make a safe HTTP request with error handling."""
    try:
        rate_limiter.wait()
        response = requests.get(
            url, params=params, headers=get_headers(),
            timeout=timeout, allow_redirects=True
        )
        response.raise_for_status()
        return response
    except requests.exceptions.Timeout:
        logger.warning(f"Request timeout: {url}")
    except requests.exceptions.HTTPError as e:
        logger.warning(f"HTTP error {e.response.status_code}: {url}")
    except requests.exceptions.ConnectionError:
        logger.warning(f"Connection error: {url}")
    except requests.exceptions.RequestException as e:
        logger.warning(f"Request error: {url} - {e}")
    return None


# ============================================================================
# Lead Scrapers
# ============================================================================


class GoogleSearchScraper:
    """Scrape business leads from Google Search results."""

    SOURCE_NAME = 'google'

    @staticmethod
    def scrape(query: str, location: str = '', max_results: int = 10) -> List[Dict]:
        """Scrape Google search results for business leads."""
        leads = []
        search_query = f"{query} {location}".strip()
        url = "https://www.google.com/search"

        params = {
            'q': search_query,
            'num': min(max_results, 20),
            'hl': 'en',
        }

        logger.info(f"Scraping Google for: {search_query}")
        response = safe_request(url, params=params)

        if not response:
            logger.warning("Google search request failed")
            return leads

        try:
            soup = BeautifulSoup(response.text, 'html.parser')

            # Parse search result containers
            result_divs = soup.find_all('div', class_='g')

            for div in result_divs[:max_results]:
                try:
                    lead = GoogleSearchScraper._parse_result(div, query)
                    if lead:
                        leads.append(lead)
                except Exception as e:
                    logger.debug(f"Error parsing result: {e}")
                    continue

            # Also try to find local pack / knowledge panel results
            local_leads = GoogleSearchScraper._parse_local_results(soup, query)
            leads.extend(local_leads)

        except Exception as e:
            logger.error(f"Error parsing Google results: {e}")

        logger.info(f"Found {len(leads)} leads from Google Search")
        return leads

    @staticmethod
    def _parse_result(div, query: str) -> Optional[Dict]:
        """Parse a single Google search result into a lead."""
        title_elem = div.find('h3')
        if not title_elem:
            return None

        name = title_elem.get_text(strip=True)
        link_elem = div.find('a')
        website = link_elem['href'] if link_elem and link_elem.get('href') else None

        # Extract snippet for additional info
        snippet_elem = div.find('span', class_='st') or div.find('div', class_='VwiC3b')
        snippet = snippet_elem.get_text(strip=True) if snippet_elem else ''

        # Try to extract phone from snippet
        phone = GoogleSearchScraper._extract_phone(snippet + ' ' + name)

        # Try to extract email
        email = GoogleSearchScraper._extract_email(snippet)

        lead = {
            'name': name,
            'phone': phone or 'N/A',
            'email': email or 'N/A',
            'website': website or 'N/A',
            'address': 'N/A',
            'source': GoogleSearchScraper.SOURCE_NAME,
            'category': query,
            'rating': 0,
            'reviews_count': 0,
            'social_links': {},
            'description': snippet[:200] if snippet else '',
            'raw_data': {},
        }

        # Only return if we have at least a name
        if name and name not in ['Images', 'Videos', 'News', 'Maps']:
            return lead
        return None

    @staticmethod
    def _parse_local_results(soup, query: str) -> List[Dict]:
        """Parse local/knowledge panel results from Google."""
        leads = []
        # Try to find local business listings
        local_results = soup.find_all('div', {'data-attrid': True})

        for result in local_results:
            try:
                text = result.get_text(strip=True)
                if len(text) < 10:
                    continue

                phone = GoogleSearchScraper._extract_phone(text)
                email = GoogleSearchScraper._extract_email(text)

                if phone or email:
                    # Try to extract business name from nearby heading
                    name_elem = result.find(['h3', 'h2', 'span'],
                                            class_=re.compile(r'title|heading|name', re.I))
                    name = name_elem.get_text(strip=True) if name_elem else text[:50]

                    leads.append({
                        'name': name,
                        'phone': phone or 'N/A',
                        'email': email or 'N/A',
                        'website': 'N/A',
                        'address': 'N/A',
                        'source': 'google_local',
                        'category': query,
                        'rating': 0,
                        'reviews_count': 0,
                        'social_links': {},
                        'description': text[:200],
                        'raw_data': {},
                    })
            except Exception:
                continue

        return leads[:5]  # Limit local results

    @staticmethod
    def _extract_phone(text: str) -> Optional[str]:
        """Extract phone number from text."""
        patterns = [
            r'[\+]?[(]?[0-9]{1,4}[)]?[-\s\./0-9]{7,15}',
            r'\b\d{3}[-.\s]?\d{3}[-.\s]?\d{4}\b',
            r'\b\d{10}\b',
        ]
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                phone = match.group().strip()
                # Basic validation: at least 7 digits
                digits = re.sub(r'\D', '', phone)
                if 7 <= len(digits) <= 15:
                    return phone
        return None

    @staticmethod
    def _extract_email(text: str) -> Optional[str]:
        """Extract email address from text."""
        pattern = r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
        match = re.search(pattern, text)
        return match.group() if match else None


class GoogleMapsScraper:
    """Scrape business leads from Google Maps/Local results."""

    SOURCE_NAME = 'google_maps'

    @staticmethod
    def scrape(business_type: str, location: str,
               max_results: int = 10) -> List[Dict]:
        """Scrape Google Maps local results."""
        leads = []
        query = f"{business_type} in {location}"
        url = "https://www.google.com/maps/search/"

        logger.info(f"Scraping Google Maps for: {query}")
        response = safe_request(url, params={'q': query})

        if not response:
            return leads

        try:
            soup = BeautifulSoup(response.text, 'html.parser')

            # Parse business cards from Maps results
            # Google Maps HTML structure varies; try multiple selectors
            cards = soup.find_all('div', {'role': 'article'})

            for card in cards[:max_results]:
                try:
                    lead = GoogleMapsScraper._parse_card(card, business_type)
                    if lead:
                        leads.append(lead)
                except Exception as e:
                    logger.debug(f"Error parsing Maps card: {e}")
                    continue

            # Fallback: try to extract from data attributes
            if not leads:
                leads = GoogleMapsScraper._parse_from_text(soup, business_type)

        except Exception as e:
            logger.error(f"Error parsing Google Maps: {e}")

        logger.info(f"Found {len(leads)} leads from Google Maps")
        return leads

    @staticmethod
    def _parse_card(card, category: str) -> Optional[Dict]:
        """Parse a Google Maps business card."""
        name_elem = card.find(['span', 'div'], {'role': 'heading'})
        name = name_elem.get_text(strip=True) if name_elem else None
        if not name:
            return None

        text = card.get_text(' ', strip=True)
        phone = GoogleSearchScraper._extract_phone(text)
        rating_elem = card.find('span', class_=re.compile(r'rating', re.I))
        rating = 0.0
        if rating_elem:
            try:
                rating = float(re.search(r'[\d.]+', rating_elem.get_text()).group())
            except (AttributeError, ValueError):
                pass

        reviews_match = re.search(r'\((\d[\d,]*)\)', text)
        reviews_count = int(reviews_match.group(1).replace(',', '')) if reviews_match else 0

        # Extract website if present
        website_elem = card.find('a', href=re.compile(r'https?://'))
        website = website_elem['href'] if website_elem else 'N/A'

        return {
            'name': name,
            'phone': phone or 'N/A',
            'email': 'N/A',
            'website': website if website and website != 'N/A' else 'N/A',
            'address': 'N/A',
            'source': GoogleMapsScraper.SOURCE_NAME,
            'category': category,
            'rating': rating,
            'reviews_count': reviews_count,
            'social_links': {},
            'description': text[:200],
            'raw_data': {},
        }

    @staticmethod
    def _parse_from_text(soup, category: str) -> List[Dict]:
        """Fallback: extract leads from page text."""
        leads = []
        text_blocks = soup.find_all(['div', 'section'])

        for block in text_blocks:
            full_text = block.get_text(strip=True)
            phone = GoogleSearchScraper._extract_phone(full_text)
            if phone and len(full_text) > 20:
                # Try to find a heading nearby
                heading = block.find(['h1', 'h2', 'h3', 'h4'])
                name = heading.get_text(strip=True) if heading else full_text[:60]

                leads.append({
                    'name': name,
                    'phone': phone,
                    'email': 'N/A',
                    'website': 'N/A',
                    'address': 'N/A',
                    'source': GoogleMapsScraper.SOURCE_NAME,
                    'category': category,
                    'rating': 0,
                    'reviews_count': 0,
                    'social_links': {},
                    'description': full_text[:200],
                    'raw_data': {},
                })

        return leads[:5]


class JustDialScraper:
    """Scrape business leads from JustDial."""

    SOURCE_NAME = 'justdial'

    @staticmethod
    def scrape(business_type: str, city: str,
               max_results: int = 10) -> List[Dict]:
        """Scrape JustDial for business leads."""
        leads = []

        # JustDial URL pattern
        city_slug = city.lower().replace(' ', '-')
        search_slug = business_type.lower().replace(' ', '-')
        url = f"https://www.justdial.com/{city_slug}/{search_slug}"

        logger.info(f"Scraping JustDial for: {business_type} in {city}")

        headers = get_headers()
        headers['Referer'] = f"https://www.justdial.com/{city_slug}"

        try:
            rate_limiter.wait()
            response = requests.get(url, headers=headers,
                                    timeout=REQUEST_TIMEOUT, allow_redirects=True)

            if response.status_code == 403:
                logger.warning("JustDial blocked the request (403)")
                return leads

            response.raise_for_status()

        except requests.exceptions.RequestException as e:
            logger.warning(f"JustDial request failed: {e}")
            return leads

        try:
            soup = BeautifulSoup(response.text, 'html.parser')

            # JustDial uses various class names; try common patterns
            business_cards = (
                soup.find_all('div', class_=re.compile(r'card|listing|result', re.I)) or
                soup.find_all('li', class_=re.compile(r'card|listing|result', re.I)) or
                soup.find_all('div', {'data-listing': True})
            )

            for card in business_cards[:max_results]:
                try:
                    lead = JustDialScraper._parse_card(card, business_type, city)
                    if lead:
                        leads.append(lead)
                except Exception as e:
                    logger.debug(f"Error parsing JustDial card: {e}")
                    continue

            # Fallback: try JSON-LD structured data
            if not leads:
                leads = JustDialScraper._parse_jsonld(soup, business_type)

        except Exception as e:
            logger.error(f"Error parsing JustDial: {e}")

        logger.info(f"Found {len(leads)} leads from JustDial")
        return leads

    @staticmethod
    def _parse_card(card, category: str, city: str) -> Optional[Dict]:
        """Parse a JustDial business card."""
        name_elem = card.find(['h2', 'h3', 'span'],
                              class_=re.compile(r'name|title|heading', re.I))
        name = name_elem.get_text(strip=True) if name_elem else None
        if not name:
            return None

        text = card.get_text(' ', strip=True)
        phone = GoogleSearchScraper._extract_phone(text)
        email = GoogleSearchScraper._extract_email(text)

        # Extract rating
        rating = 0.0
        rating_elem = card.find('span', class_=re.compile(r'rating|star', re.I))
        if rating_elem:
            try:
                rating = float(re.search(r'[\d.]+', rating_elem.get_text()).group())
            except (AttributeError, ValueError):
                pass

        # Extract address
        address_elem = card.find(['span', 'div', 'p'],
                                 class_=re.compile(r'address|location', re.I))
        address = address_elem.get_text(strip=True) if address_elem else f'{city}, India'

        return {
            'name': name,
            'phone': phone or 'N/A',
            'email': email or 'N/A',
            'website': 'N/A',
            'address': address,
            'source': JustDialScraper.SOURCE_NAME,
            'category': category,
            'rating': rating,
            'reviews_count': 0,
            'social_links': {},
            'description': text[:200],
            'raw_data': {},
        }

    @staticmethod
    def _parse_jsonld(soup, category: str) -> List[Dict]:
        """Parse JSON-LD structured data from JustDial."""
        leads = []
        scripts = soup.find_all('script', type='application/ld+json')

        for script in scripts:
            try:
                data = json.loads(script.string)
                if isinstance(data, list):
                    for item in data:
                        lead = JustDialScraper._jsonld_to_lead(item, category)
                        if lead:
                            leads.append(lead)
                elif isinstance(data, dict):
                    lead = JustDialScraper._jsonld_to_lead(data, category)
                    if lead:
                        leads.append(lead)
            except (json.JSONDecodeError, TypeError):
                continue

        return leads[:10]

    @staticmethod
    def _jsonld_to_lead(data: Dict, category: str) -> Optional[Dict]:
        """Convert JSON-LD data to a lead."""
        if data.get('@type') not in ['LocalBusiness', 'Organization',
                                       'Restaurant', 'Store']:
            return None

        name = data.get('name')
        if not name:
            return None

        phone = data.get('telephone', 'N/A')
        email = data.get('email', 'N/A')
        address_obj = data.get('address', {})
        address = f"{address_obj.get('streetAddress', '')}, {address_obj.get('addressLocality', '')}" if address_obj else 'N/A'

        rating_data = data.get('aggregateRating', {})
        rating = float(rating_data.get('ratingValue', 0))
        reviews = int(rating_data.get('reviewCount', 0))

        return {
            'name': name,
            'phone': phone or 'N/A',
            'email': email or 'N/A',
            'website': data.get('url', 'N/A'),
            'address': address or 'N/A',
            'source': JustDialScraper.SOURCE_NAME,
            'category': category,
            'rating': rating,
            'reviews_count': reviews,
            'social_links': {},
            'description': data.get('description', '')[:200],
            'raw_data': {},
        }


class IndiaMARTScraper:
    """Scrape business leads from IndiaMART."""

    SOURCE_NAME = 'indiamart'

    @staticmethod
    def scrape(product: str, location: str = '',
               max_results: int = 10) -> List[Dict]:
        """Scrape IndiaMART for supplier leads."""
        leads = []
        search_query = f"{product} {location}".strip()
        url = f"https://dir.indiamart.com/search.mp"

        logger.info(f"Scraping IndiaMART for: {search_query}")

        params = {
            'ss': search_query,
            'catid': '',
            'mpr': str(max_results),
        }

        response = safe_request(url, params=params)
        if not response:
            return leads

        try:
            soup = BeautifulSoup(response.text, 'html.parser')

            # IndiaMART product cards
            cards = (
                soup.find_all('div', class_=re.compile(r'card|product|listing', re.I)) or
                soup.find_all('div', class_='product-card') or
                soup.find_all('div', {'data-csftoken': True})
            )

            for card in cards[:max_results]:
                try:
                    lead = IndiaMARTScraper._parse_card(card, product)
                    if lead:
                        leads.append(lead)
                except Exception as e:
                    logger.debug(f"Error parsing IndiaMART card: {e}")
                    continue

            # Fallback: parse any business listings
            if not leads:
                leads = IndiaMARTScraper._parse_business_listings(soup, product)

        except Exception as e:
            logger.error(f"Error parsing IndiaMART: {e}")

        logger.info(f"Found {len(leads)} leads from IndiaMART")
        return leads

    @staticmethod
    def _parse_card(card, category: str) -> Optional[Dict]:
        """Parse an IndiaMART product/supplier card."""
        # Company name
        name_elem = card.find(['h2', 'h3', 'span', 'a'],
                              class_=re.compile(r'company|name|title', re.I))
        name = name_elem.get_text(strip=True) if name_elem else None
        if not name:
            return None

        text = card.get_text(' ', strip=True)

        # Phone numbers - IndiaMART often masks them, but some are visible
        phone = GoogleSearchScraper._extract_phone(text)
        email = GoogleSearchScraper._extract_email(text)

        # Website/link
        link_elem = card.find('a', href=True)
        website = 'N/A'
        if link_elem and link_elem.get('href', '').startswith('http'):
            website = link_elem['href']

        # Location
        location_elem = card.find(['span', 'div'],
                                   class_=re.compile(r'location|address|city', re.I))
        address = location_elem.get_text(strip=True) if location_elem else 'N/A'

        # Trust score / rating
        rating = 0.0
        trust_elem = card.find(['span', 'div'],
                                class_=re.compile(r'trust|rating|score', re.I))
        if trust_elem:
            try:
                rating = float(re.search(r'[\d.]+', trust_elem.get_text()).group())
                rating = min(rating, 5.0)  # Normalize to 5-star scale
            except (AttributeError, ValueError):
                pass

        return {
            'name': name,
            'phone': phone or 'N/A',
            'email': email or 'N/A',
            'website': website,
            'address': address,
            'source': IndiaMARTScraper.SOURCE_NAME,
            'category': category,
            'rating': rating,
            'reviews_count': 0,
            'social_links': {},
            'description': text[:200],
            'raw_data': {},
        }

    @staticmethod
    def _parse_business_listings(soup, category: str) -> List[Dict]:
        """Fallback: parse any business listing data."""
        leads = []

        # Look for structured data
        scripts = soup.find_all('script', type='application/ld+json')
        for script in scripts:
            try:
                data = json.loads(script.string)
                items = data if isinstance(data, list) else [data]
                for item in items:
                    if item.get('@type') in ['Organization', 'LocalBusiness']:
                        phone = item.get('telephone', 'N/A')
                        email = item.get('email', 'N/A')
                        leads.append({
                            'name': item.get('name', 'Unknown'),
                            'phone': phone or 'N/A',
                            'email': email or 'N/A',
                            'website': item.get('url', 'N/A'),
                            'address': item.get('address', {}).get('streetAddress', 'N/A'),
                            'source': IndiaMARTScraper.SOURCE_NAME,
                            'category': category,
                            'rating': 0,
                            'reviews_count': 0,
                            'social_links': {},
                            'description': item.get('description', '')[:200],
                            'raw_data': {},
                        })
            except (json.JSONDecodeError, TypeError):
                continue

        return leads[:10]


# Scrapers registry
SCRAPERS = {
    'google': GoogleSearchScraper,
    'google_maps': GoogleMapsScraper,
    'justdial': JustDialScraper,
    'indiamart': IndiaMARTScraper,
}

# ============================================================================
# Qualification Flow Management
# ============================================================================

# Store pending qualification sessions: user_id -> {lead_id, current_question, answers}
qualification_sessions: Dict[int, Dict] = {}


def start_qualification(user_id: int, lead_id: str) -> Optional[str]:
    """Start qualification flow for a lead. Returns first question."""
    lead = lead_manager.get_lead_by_id(lead_id)
    if not lead:
        return None

    qualification_sessions[user_id] = {
        'lead_id': lead_id,
        'current_question': 0,
        'answers': {},
    }

    _, question_text = QUALIFICATION_QUESTIONS[0]
    return f"📋 Qualifying lead: *{lead.get('name', 'Unknown')}*\n\n{question_text}"


def process_qualification_answer(user_id: int, answer: str) -> Tuple[bool, str]:
    """Process an answer in qualification flow. Returns (done, next_message)."""
    session = qualification_sessions.get(user_id)
    if not session:
        return True, "No active qualification session."

    current_q = session['current_question']
    question_key, _ = QUALIFICATION_QUESTIONS[current_q]
    session['answers'][question_key] = answer

    # Move to next question
    session['current_question'] += 1

    if session['current_question'] >= len(QUALIFICATION_QUESTIONS):
        # Qualification complete
        lead_id = session['lead_id']
        lead_manager.update_lead(lead_id, {
            'qualified': True,
            'qualification_data': session['answers'],
        })

        del qualification_sessions[user_id]

        lead = lead_manager.get_lead_by_id(lead_id)
        score = lead.get('score', 0) if lead else 0

        summary = f"✅ Qualification complete for *{lead.get('name', 'Unknown')}*\n\n"
        summary += f"📊 Lead Score: {score}/100\n"
        summary += f"{'🔥 HOT LEAD' if score >= HOT_LEAD_THRESHOLD else '📊 Standard Lead'}\n\n"
        summary += "📝 Qualification Summary:\n"
        for key, val in session['answers'].items():
            summary += f"  • {key.replace('_', ' ').title()}: {val}\n"

        return True, summary
    else:
        _, next_question = QUALIFICATION_QUESTIONS[session['current_question']]
        progress = f"({session['current_question'] + 1}/{len(QUALIFICATION_QUESTIONS)})"
        return False, f"{progress} {next_question}"


# ============================================================================
# Bot Commands
# ============================================================================


@bot.message_handler(commands=['start', 'help'])
def send_welcome(message):
    """Handle /start and /help commands."""
    user_id = message.from_user.id
    is_admin = user_id == ADMIN_ID

    welcome = (
        "🤖 *Lead Generation Bot*\n"
        "━━━━━━━━━━━━━━━━━━━━━\n\n"
        "Welcome! I help you find and manage business leads.\n\n"
    )

    if is_admin:
        welcome += (
            "🔑 *Admin Commands:*\n"
            "  /search <query> - Search for leads\n"
            "  /search_maps <type> <location> - Search Google Maps\n"
            "  /search_jd <type> <city> - Search JustDial\n"
            "  /search_im <product> - Search IndiaMART\n"
            "  /leads - View all leads\n"
            "  /leads_hot - View hot leads (score ≥70)\n"
            "  /export - Export leads to CSV\n"
            "  /score - View lead scores\n"
            "  /source - Change active source\n"
            "  /stats - View statistics\n"
            "  /qualify <lead_id> - Qualify a lead\n"
            "  /lead <lead_id> - View lead details\n"
            "  /delete <lead_id> - Delete a lead\n\n"
        )

    welcome += (
        "📊 *Lead Scoring:*\n"
        "  Phone: +20 | Email: +20\n"
        "  Website: +15 | Reviews: +25\n"
        "  Social: +20\n\n"
        f"🔥 Hot leads: score ≥ {HOT_LEAD_THRESHOLD}\n"
        f"📁 Data: {DATA_DIR}"
    )

    bot.reply_to(message, welcome, parse_mode='HTML')


@bot.message_handler(commands=['search'])
def search_leads(message):
    """Search for business leads via Google Search."""
    user_id = message.from_user.id
    if user_id != ADMIN_ID:
        bot.reply_to(message, "⛔ Access denied. Admin only.")
        return

    query = message.text.replace('/search', '').strip()
    if not query:
        bot.reply_to(message,
                     "Usage: /search <query>\n"
                     "Example: /search restaurants in Mumbai")
        return

    msg = bot.reply_to(message, f"🔍 Searching Google for: *{query}*\n⏳ Please wait...")

    try:
        leads = GoogleSearchScraper.scrape(query, max_results=10)
        new_count = 0
        for lead in leads:
            if lead_manager.add_lead(lead):
                new_count += 1

        if leads:
            response = f"✅ Found *{len(leads)}* results, *{new_count}* new leads added.\n\n"
            for i, lead in enumerate(leads[:5], 1):
                score = lead_manager.calculate_score(lead)
                response += (
                    f"{i}. *{lead['name']}*\n"
                    f"   📞 {lead['phone']}\n"
                    f"   📧 {lead['email']}\n"
                    f"   🌐 {lead['website']}\n"
                    f"   📊 Score: {score}/100\n\n"
                )
            if len(leads) > 5:
                response += f"... and {len(leads) - 5} more. Use /leads to see all."
        else:
            response = "❌ No leads found for this search. Try a different query."

        bot.edit_message_text(response, msg.chat.id, msg.message_id, parse_mode='HTML')

        # Send alert for hot leads
        for lead in leads:
            score = lead_manager.calculate_score(lead)
            if score >= HOT_LEAD_THRESHOLD:
                _send_hot_lead_alert(lead)

    except Exception as e:
        logger.error(f"Search error: {e}")
        bot.edit_message_text(f"❌ Search failed: {str(e)}", msg.chat.id, msg.message_id)


@bot.message_handler(commands=['search_maps'])
def search_google_maps(message):
    """Search Google Maps for business leads."""
    user_id = message.from_user.id
    if user_id != ADMIN_ID:
        bot.reply_to(message, "⛔ Access denied. Admin only.")
        return

    parts = message.text.replace('/search_maps', '').strip().split(maxsplit=1)
    if len(parts) < 2:
        bot.reply_to(message,
                     "Usage: /search_maps <business_type> <location>\n"
                     "Example: /search_maps restaurants Mumbai")
        return

    business_type, location = parts
    msg = bot.reply_to(message,
                       f"🗺️ Searching Google Maps: *{business_type}* in *{location}*\n"
                       f"⏳ Please wait...")

    try:
        leads = GoogleMapsScraper.scrape(business_type, location, max_results=10)
        new_count = 0
        for lead in leads:
            if lead_manager.add_lead(lead):
                new_count += 1

        if leads:
            response = f"✅ Found *{len(leads)}* businesses, *{new_count}* new leads.\n\n"
            for i, lead in enumerate(leads[:5], 1):
                stars = '⭐' * int(lead.get('rating', 0)) if lead.get('rating') else ''
                response += (
                    f"{i}. *{lead['name']}* {stars}\n"
                    f"   📞 {lead['phone']} | ⭐ {lead.get('rating', 'N/A')}\n"
                    f"   📍 {lead['address']}\n\n"
                )
        else:
            response = "❌ No businesses found. Try a different type or location."

        bot.edit_message_text(response, msg.chat.id, msg.message_id, parse_mode='HTML')

        for lead in leads:
            score = lead_manager.calculate_score(lead)
            if score >= HOT_LEAD_THRESHOLD:
                _send_hot_lead_alert(lead)

    except Exception as e:
        logger.error(f"Maps search error: {e}")
        bot.edit_message_text(f"❌ Search failed: {str(e)}", msg.chat.id, msg.message_id)


@bot.message_handler(commands=['search_jd'])
def search_justdial(message):
    """Search JustDial for business leads."""
    user_id = message.from_user.id
    if user_id != ADMIN_ID:
        bot.reply_to(message, "⛔ Access denied. Admin only.")
        return

    parts = message.text.replace('/search_jd', '').strip().split(maxsplit=1)
    if len(parts) < 2:
        bot.reply_to(message,
                     "Usage: /search_jd <business_type> <city>\n"
                     "Example: /search_jd restaurants Mumbai")
        return

    business_type, city = parts
    msg = bot.reply_to(message,
                       f"📞 Searching JustDial: *{business_type}* in *{city}*\n"
                       f"⏳ Please wait...")

    try:
        leads = JustDialScraper.scrape(business_type, city, max_results=10)
        new_count = 0
        for lead in leads:
            if lead_manager.add_lead(lead):
                new_count += 1

        if leads:
            response = f"✅ Found *{len(leads)}* results, *{new_count}* new.\n\n"
            for i, lead in enumerate(leads[:5], 1):
                response += (
                    f"{i}. *{lead['name']}*\n"
                    f"   📞 {lead['phone']}\n"
                    f"   📍 {lead['address']}\n\n"
                )
        else:
            response = "❌ No results found on JustDial."

        bot.edit_message_text(response, msg.chat.id, msg.message_id, parse_mode='HTML')

        for lead in leads:
            score = lead_manager.calculate_score(lead)
            if score >= HOT_LEAD_THRESHOLD:
                _send_hot_lead_alert(lead)

    except Exception as e:
        logger.error(f"JustDial search error: {e}")
        bot.edit_message_text(f"❌ Search failed: {str(e)}", msg.chat.id, msg.message_id)


@bot.message_handler(commands=['search_im'])
def search_indiamart(message):
    """Search IndiaMART for supplier leads."""
    user_id = message.from_user.id
    if user_id != ADMIN_ID:
        bot.reply_to(message, "⛔ Access denied. Admin only.")
        return

    parts = message.text.replace('/search_im', '').strip().split(maxsplit=1)
    if len(parts) < 1:
        bot.reply_to(message,
                     "Usage: /search_im <product> [location]\n"
                     "Example: /search_im steel pipes Mumbai")
        return

    product = parts[0]
    location = parts[1] if len(parts) > 1 else ''
    msg = bot.reply_to(message,
                       f"🏭 Searching IndiaMART: *{product}*\n"
                       f"⏳ Please wait...")

    try:
        leads = IndiaMARTScraper.scrape(product, location, max_results=10)
        new_count = 0
        for lead in leads:
            if lead_manager.add_lead(lead):
                new_count += 1

        if leads:
            response = f"✅ Found *{len(leads)}* suppliers, *{new_count}* new.\n\n"
            for i, lead in enumerate(leads[:5], 1):
                response += (
                    f"{i}. *{lead['name']}*\n"
                    f"   📞 {lead['phone']}\n"
                    f"   📍 {lead['address']}\n\n"
                )
        else:
            response = "❌ No suppliers found on IndiaMART."

        bot.edit_message_text(response, msg.chat.id, msg.message_id, parse_mode='HTML')

        for lead in leads:
            score = lead_manager.calculate_score(lead)
            if score >= HOT_LEAD_THRESHOLD:
                _send_hot_lead_alert(lead)

    except Exception as e:
        logger.error(f"IndiaMART search error: {e}")
        bot.edit_message_text(f"❌ Search failed: {str(e)}", msg.chat.id, msg.message_id)


@bot.message_handler(commands=['leads'])
def view_leads(message):
    """View all leads with pagination."""
    user_id = message.from_user.id
    if user_id != ADMIN_ID:
        bot.reply_to(message, "⛔ Access denied. Admin only.")
        return

    leads = lead_manager.get_leads(limit=20)
    if not leads:
        bot.reply_to(message, "📭 No leads found. Use /search to find some!")
        return

    response = f"📋 *All Leads* ({len(leads)} shown)\n━━━━━━━━━━━━━━━━━━━━━\n\n"

    for i, lead in enumerate(leads, 1):
        score = lead.get('score', 0)
        emoji = '🔥' if score >= HOT_LEAD_THRESHOLD else '📊'
        response += (
            f"{emoji} {i}. *{lead['name']}*\n"
            f"   ID: `{lead['id']}` | Score: {score}/100\n"
            f"   📞 {lead.get('phone', 'N/A')}\n"
            f"   📧 {lead.get('email', 'N/A')}\n"
            f"   🔗 Source: {lead.get('source', 'N/A')}\n\n"
        )

    if len(lead_manager.leads) > 20:
        response += f"\n... showing 20 of {len(lead_manager.leads)} total leads"

    bot.reply_to(message, response, parse_mode='HTML')


@bot.message_handler(commands=['leads_hot'])
def view_hot_leads(message):
    """View hot leads (score >= threshold)."""
    user_id = message.from_user.id
    if user_id != ADMIN_ID:
        bot.reply_to(message, "⛔ Access denied. Admin only.")
        return

    leads = lead_manager.get_leads(min_score=HOT_LEAD_THRESHOLD, limit=20)
    if not leads:
        bot.reply_to(message, "📭 No hot leads found yet.")
        return

    response = f"🔥 *Hot Leads* (score ≥ {HOT_LEAD_THRESHOLD})\n━━━━━━━━━━━━━━━━━━━━━\n\n"

    for i, lead in enumerate(leads, 1):
        response += (
            f"🔥 {i}. *{lead['name']}* - Score: {lead['score']}/100\n"
            f"   📞 {lead.get('phone', 'N/A')}\n"
            f"   📧 {lead.get('email', 'N/A')}\n"
            f"   🌐 {lead.get('website', 'N/A')}\n\n"
        )

    bot.reply_to(message, response, parse_mode='HTML')


@bot.message_handler(commands=['export'])
def export_leads(message):
    """Export all leads to CSV."""
    user_id = message.from_user.id
    if user_id != ADMIN_ID:
        bot.reply_to(message, "⛔ Access denied. Admin only.")
        return

    if not lead_manager.leads:
        bot.reply_to(message, "📭 No leads to export.")
        return

    csv_content = lead_manager.export_csv()
    if not csv_content:
        bot.reply_to(message, "❌ Error generating CSV.")
        return

    # Save CSV file
    csv_path = os.path.join(DATA_DIR, f'leads_export_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv')
    with open(csv_path, 'w', encoding='utf-8') as f:
        f.write(csv_content)

    # Send as document
    with open(csv_path, 'rb') as f:
        bot.send_document(
            message.chat.id,
            f,
            caption=f"📊 Lead Export - {len(lead_manager.leads)} leads\n"
                    f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        )

    # Also send summary
    stats = lead_manager.get_stats()
    response = (
        f"✅ Export complete!\n\n"
        f"📊 *Export Summary:*\n"
        f"  Total leads: {stats['total_leads']}\n"
        f"  Hot leads: {stats['hot_leads']}\n"
        f"  Average score: {stats['avg_score']:.1f}\n"
        f"  Sources: {json.dumps(stats['sources'])}\n\n"
        f"📁 File: {csv_path}"
    )
    bot.reply_to(message, response, parse_mode='HTML')


@bot.message_handler(commands=['score'])
def view_scores(message):
    """View lead scores breakdown."""
    user_id = message.from_user.id
    if user_id != ADMIN_ID:
        bot.reply_to(message, "⛔ Access denied. Admin only.")
        return

    leads = lead_manager.get_leads(limit=15)
    if not leads:
        bot.reply_to(message, "📭 No leads found.")
        return

    response = "📊 *Lead Scores*\n━━━━━━━━━━━━━━━━━━━━━\n\n"

    for lead in leads:
        score = lead.get('score', 0)
        # Score breakdown
        has_phone = '✅' if lead.get('phone', 'N/A') not in ['N/A', ''] else '❌'
        has_email = '✅' if lead.get('email', 'N/A') not in ['N/A', ''] else '❌'
        has_website = '✅' if lead.get('website', 'N/A') not in ['N/A', ''] else '❌'
        has_reviews = '✅' if lead.get('reviews_count', 0) > 0 else '❌'
        has_social = '✅' if lead.get('social_links') else '❌'

        bar_length = score // 5
        bar = '█' * bar_length + '░' * (20 - bar_length)

        response += (
            f"*{lead['name']}*\n"
            f"  Score: {score}/100\n"
            f"  {bar}\n"
            f"  📞{has_phone} 📧{has_email} 🌐{has_website} "
            f"⭐{has_reviews} 👥{has_social}\n\n"
        )

    bot.reply_to(message, response, parse_mode='HTML')


@bot.message_handler(commands=['source'])
def change_source(message):
    """View/change active scraping source."""
    user_id = message.from_user.id
    if user_id != ADMIN_ID:
        bot.reply_to(message, "⛔ Access denied. Admin only.")
        return

    parts = message.text.replace('/source', '').strip().split()
    current = lead_manager.source_config.get('active_source', 'google')

    if not parts:
        response = (
            f"🔗 *Active Source:* {current}\n\n"
            f"Available sources:\n"
            f"  • google - Google Search\n"
            f"  • google_maps - Google Maps\n"
            f"  • justdial - JustDial\n"
            f"  • indiamart - IndiaMART\n\n"
            f"Usage: /source <source_name>"
        )
        bot.reply_to(message, response, parse_mode='HTML')
        return

    new_source = parts[0].lower()
    if new_source not in SCRAPERS:
        bot.reply_to(message,
                     f"❌ Unknown source: {new_source}\n"
                     f"Available: {', '.join(SCRAPERS.keys())}")
        return

    lead_manager.source_config['active_source'] = new_source
    lead_manager.save()
    bot.reply_to(message, f"✅ Active source changed to: *{new_source}*", parse_mode='HTML')


@bot.message_handler(commands=['stats'])
def view_stats(message):
    """View comprehensive statistics."""
    user_id = message.from_user.id
    if user_id != ADMIN_ID:
        bot.reply_to(message, "⛔ Access denied. Admin only.")
        return

    stats = lead_manager.get_stats()

    response = (
        "📊 *Bot Statistics*\n"
        "━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"📁 Total Leads: {stats['total_leads']}\n"
        f"🔥 Hot Leads: {stats['hot_leads']}\n"
        f"📋 Qualified: {stats['qualified']}\n"
        f"📞 Contacted: {stats['contacted']}\n"
        f"📊 Avg Score: {stats['avg_score']:.1f}/100\n"
        f"🔄 Total Scraped: {stats['total_scraped']}\n"
        f"📥 Total Exported: {stats['exported']}\n\n"
        f"📍 *Sources Breakdown:*\n"
    )

    for source, count in stats.get('sources', {}).items():
        response += f"  • {source}: {count} leads\n"

    if not stats.get('sources'):
        response += "  No data yet.\n"

    bot.reply_to(message, response, parse_mode='HTML')


@bot.message_handler(commands=['lead'])
def view_lead_detail(message):
    """View detailed info for a specific lead."""
    user_id = message.from_user.id
    if user_id != ADMIN_ID:
        bot.reply_to(message, "⛔ Access denied. Admin only.")
        return

    parts = message.text.replace('/lead', '').strip().split()
    if not parts:
        bot.reply_to(message, "Usage: /lead <lead_id>\nUse /leads to see IDs.")
        return

    lead_id = parts[0]
    lead = lead_manager.get_lead_by_id(lead_id)

    if not lead:
        bot.reply_to(message, f"❌ Lead not found: {lead_id}")
        return

    score = lead.get('score', 0)
    emoji = '🔥' if score >= HOT_LEAD_THRESHOLD else '📊'

    response = (
        f"{emoji} *Lead Details*\n"
        f"━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"📌 *Name:* {lead.get('name', 'N/A')}\n"
        f"🆔 *ID:* `{lead.get('id', 'N/A')}`\n"
        f"📊 *Score:* {score}/100\n"
        f"🔗 *Source:* {lead.get('source', 'N/A')}\n"
        f"📂 *Category:* {lead.get('category', 'N/A')}\n\n"
        f"📞 *Phone:* {lead.get('phone', 'N/A')}\n"
        f"📧 *Email:* {lead.get('email', 'N/A')}\n"
        f"🌐 *Website:* {lead.get('website', 'N/A')}\n"
        f"📍 *Address:* {lead.get('address', 'N/A')}\n"
        f"⭐ *Rating:* {lead.get('rating', 'N/A')}\n"
        f"💬 *Reviews:* {lead.get('reviews_count', 0)}\n\n"
        f"👥 *Social:* {json.dumps(lead.get('social_links', {}), indent=2)}\n"
        f"📝 *Description:* {lead.get('description', 'N/A')[:200]}\n\n"
        f"✅ *Qualified:* {'Yes' if lead.get('qualified') else 'No'}\n"
        f"📞 *Contacted:* {'Yes' if lead.get('contacted') else 'No'}\n"
        f"📅 *Added:* {lead.get('added_at', 'N/A')}\n"
        f"📝 *Notes:* {lead.get('notes', 'None')}\n"
    )

    if lead.get('qualification_data'):
        response += "\n📋 *Qualification Data:*\n"
        for key, val in lead['qualification_data'].items():
            response += f"  • {key}: {val}\n"

    bot.reply_to(message, response, parse_mode='HTML')


@bot.message_handler(commands=['qualify'])
def qualify_lead(message):
    """Start qualification flow for a lead."""
    user_id = message.from_user.id
    if user_id != ADMIN_ID:
        bot.reply_to(message, "⛔ Access denied. Admin only.")
        return

    parts = message.text.replace('/qualify', '').strip().split()
    if not parts:
        bot.reply_to(message, "Usage: /qualify <lead_id>")
        return

    lead_id = parts[0]
    result = start_qualification(user_id, lead_id)

    if result:
        bot.reply_to(message, result, parse_mode='HTML')
    else:
        bot.reply_to(message, f"❌ Lead not found: {lead_id}")


@bot.message_handler(commands=['delete'])
def delete_lead(message):
    """Delete a lead."""
    user_id = message.from_user.id
    if user_id != ADMIN_ID:
        bot.reply_to(message, "⛔ Access denied. Admin only.")
        return

    parts = message.text.replace('/delete', '').strip().split()
    if not parts:
        bot.reply_to(message, "Usage: /delete <lead_id>")
        return

    lead_id = parts[0]
    lead = lead_manager.get_lead_by_id(lead_id)

    if not lead:
        bot.reply_to(message, f"❌ Lead not found: {lead_id}")
        return

    # Remove from list
    lead_manager.leads = [l for l in lead_manager.leads if l.get('id') != lead_id]
    lead_manager.save()

    bot.reply_to(message,
                 f"✅ Deleted lead: *{lead.get('name', 'Unknown')}*\n"
                 f"ID: `{lead_id}`",
                 parse_mode='HTML')


@bot.message_handler(commands=['notes'])
def add_notes(message):
    """Add notes to a lead."""
    user_id = message.from_user.id
    if user_id != ADMIN_ID:
        bot.reply_to(message, "⛔ Access denied. Admin only.")
        return

    parts = message.text.replace('/notes', '').strip().split(maxsplit=1)
    if len(parts) < 2:
        bot.reply_to(message, "Usage: /notes <lead_id> <note text>")
        return

    lead_id = parts[0]
    note_text = parts[1]

    if lead_manager.update_lead(lead_id, {'notes': note_text}):
        bot.reply_to(message, f"✅ Notes added to lead `{lead_id}`")
    else:
        bot.reply_to(message, f"❌ Lead not found: {lead_id}")


@bot.message_handler(commands=['contacted'])
def mark_contacted(message):
    """Mark a lead as contacted."""
    user_id = message.from_user.id
    if user_id != ADMIN_ID:
        bot.reply_to(message, "⛔ Access denied. Admin only.")
        return

    parts = message.text.replace('/contacted', '').strip().split()
    if not parts:
        bot.reply_to(message, "Usage: /contacted <lead_id>")
        return

    lead_id = parts[0]

    if lead_manager.update_lead(lead_id, {'contacted': True}):
        lead = lead_manager.get_lead_by_id(lead_id)
        bot.reply_to(message,
                     f"✅ Marked as contacted: *{lead.get('name', 'Unknown')}*",
                     parse_mode='HTML')
    else:
        bot.reply_to(message, f"❌ Lead not found: {lead_id}")


@bot.message_handler(commands=['search_batch'])
def batch_search(message):
    """Search multiple queries at once."""
    user_id = message.from_user.id
    if user_id != ADMIN_ID:
        bot.reply_to(message, "⛔ Access denied. Admin only.")
        return

    queries_text = message.text.replace('/search_batch', '').strip()
    if not queries_text:
        bot.reply_to(message,
                     "Usage: /search_batch <query1>, <query2>, ...\n"
                     "Example: /search_batch restaurants Mumbai, hotels Delhi, cafes Bangalore")
        return

    queries = [q.strip() for q in queries_text.split(',') if q.strip()]
    if not queries:
        bot.reply_to(message, "No valid queries found.")
        return

    msg = bot.reply_to(message,
                       f"🔍 Batch search: *{len(queries)}* queries\n"
                       f"⏳ This may take a while...")

    total_leads = 0
    total_new = 0
    results_summary = []

    for i, query in enumerate(queries, 1):
        try:
            leads = GoogleSearchScraper.scrape(query, max_results=5)
            new_count = 0
            for lead in leads:
                if lead_manager.add_lead(lead):
                    new_count += 1

            total_leads += len(leads)
            total_new += new_count
            results_summary.append(f"  {i}. {query}: {len(leads)} found, {new_count} new")

            # Update progress
            if i % 3 == 0:
                try:
                    bot.edit_message_text(
                        f"🔍 Processing... {i}/{len(queries)} queries\n"
                        f"📊 So far: {total_leads} leads, {total_new} new",
                        msg.chat.id, msg.message_id
                    )
                except Exception:
                    pass

        except Exception as e:
            results_summary.append(f"  {i}. {query}: Error - {str(e)}")
            logger.error(f"Batch search error for '{query}': {e}")

    response = (
        f"✅ Batch search complete!\n\n"
        f"📊 *Results:*\n"
        f"  Total found: {total_leads}\n"
        f"  New leads: {total_new}\n\n"
        f"📋 *Per Query:*\n"
    )
    response += '\n'.join(results_summary)

    bot.edit_message_text(response, msg.chat.id, msg.message_id, parse_mode='HTML')


# ============================================================================
# Hot Lead Alert System
# ============================================================================


def _send_hot_lead_alert(lead: Dict):
    """Send a hot lead alert to the admin."""
    if ADMIN_ID == 123456789:
        return  # Don't send if using placeholder admin ID

    score = lead.get('score', 0)
    alert = (
        f"🔥 *HOT LEAD ALERT!*\n"
        f"━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"📌 *{lead.get('name', 'Unknown')}*\n"
        f"📊 Score: {score}/100\n"
        f"📞 {lead.get('phone', 'N/A')}\n"
        f"📧 {lead.get('email', 'N/A')}\n"
        f"🌐 {lead.get('website', 'N/A')}\n"
        f"🔗 Source: {lead.get('source', 'N/A')}\n"
        f"🆔 ID: `{lead.get('id', 'N/A')}`\n\n"
        f"Use /qualify {lead.get('id', '')} to start qualification."
    )

    try:
        bot.send_message(ADMIN_ID, alert, parse_mode='HTML')
    except Exception as e:
        logger.error(f"Failed to send hot lead alert: {e}")


# ============================================================================
# Message Handler for Qualification Flow
# ============================================================================


@bot.message_handler(func=lambda message: message.from_user.id in qualification_sessions)
def handle_qualification_response(message):
    """Handle responses during qualification flow."""
    user_id = message.from_user.id
    answer = message.text.strip()

    if answer.lower() in ['cancel', 'stop', 'quit']:
        if user_id in qualification_sessions:
            del qualification_sessions[user_id]
        bot.reply_to(message, "❌ Qualification cancelled.")
        return

    done, response = process_qualification_answer(user_id, answer)
    bot.reply_to(message, response, parse_mode='HTML')


# ============================================================================
# Error Handler
# ============================================================================


@bot.message_handler(func=lambda message: True)
def handle_unknown(message):
    """Handle unknown commands."""
    user_id = message.from_user.id
    if user_id in qualification_sessions:
        # Let qualification flow handle it
        return

    bot.reply_to(message,
                 "🤔 I don't understand that command.\n\n"
                 "Type /help to see available commands.")


# ============================================================================
# Bot Startup
# ============================================================================


def main():
    """Main entry point."""
    logger.info("=" * 50)
    logger.info("Lead Generation Bot Starting...")
    logger.info(f"Data directory: {DATA_DIR}")
    logger.info(f"Leads file: {LEADS_FILE}")
    logger.info(f"Admin ID: {ADMIN_ID}")
    logger.info(f"Existing leads: {len(lead_manager.leads)}")
    logger.info("=" * 50)

    # Verify token
    if BOT_TOKEN == 'YOUR_BOT_TOKEN_HERE':
        logger.error("BOT_TOKEN not configured! Set LEADGEN_BOT_TOKEN env var.")
        print("❌ Error: BOT_TOKEN not configured!")
        print("Set the environment variable: export LEADGEN_BOT_TOKEN='your_token'")
        print("Or edit BOT_TOKEN in the source code.")
        return

    # Start polling
    logger.info("Bot is now polling...")
    print(f"✅ Lead Generation Bot started!")
    print(f"📊 Loaded {len(lead_manager.leads)} existing leads")
    print(f"📁 Data: {DATA_DIR}")
    print("Press Ctrl+C to stop.")

    try:
        bot.infinity_polling(
            timeout=60,
            long_polling_timeout=60,
            allowed_updates=telebot.util.update_types,
        )
    except KeyboardInterrupt:
        logger.info("Bot stopped by user")
        print("\n👋 Bot stopped.")
    except Exception as e:
        logger.error(f"Bot crashed: {e}")
        raise


if __name__ == '__main__':
    main()
