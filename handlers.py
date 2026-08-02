from responses import *

def process_message(message_text, user_id):
    """Process incoming message and return appropriate response"""
    text = message_text.lower().strip()
    
    # Greeting patterns
    if any(greeting in text for greeting in ["hi", "hello", "hey", "hii", "hlo"]):
        return get_welcome_message()
    
    # Help
    if "help" in text:
        return get_help_menu()
    
    # Products (1 or products)
    if text == "1" or "product" in text:
        return get_products_list()
    
    # Pricing (2 or pricing)
    if text == "2" or "pricing" in text or "price" in text:
        return get_pricing()
    
    # Order (3 or order)
    if text == "3" or "order" in text or "buy" in text or "purchase" in text:
        return get_order_info()
    
    # Status (4 or status)
    if text == "4" or "status" in text:
        return get_status_prompt()
    
    # Payment (5 or payment)
    if text == "5" or "payment" in text or "pay" in text:
        return get_payment_info()
    
    # Support (6 or support)
    if text == "6" or "support" in text or "human" in text or "talk" in text:
        return get_human_support()
    
    # Refund
    if "refund" in text or "money back" in text:
        return get_refund_policy()
    
    # Default
    return get_default_response()

def handle_start(message):
    """Handle /start command"""
    user_id = message.from_user.id
    active_users[user_id] = {"last_active": time.time(), "state": "menu"}
    return get_welcome_message()

def handle_message(message):
    """Handle regular messages"""
    user_id = message.from_user.id
    text = message.text
    
    # Update user activity
    active_users[user_id] = {"last_active": time.time(), "state": "menu"}
    
    # Process and return response
    return process_message(text, user_id)