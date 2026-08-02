#!/usr/bin/env python3
"""Generate UPI payment screenshot images using pure Python (no dependencies)"""
import struct
import zlib
import os

UPI_ID = "7004384886@kotakbank"
BUSINESS_NAME = "AI Agents Hub"

def create_png(width, height, pixels):
    """Create PNG file from raw pixel data"""
    def chunk(chunk_type, data):
        c = chunk_type + data
        crc = struct.pack('>I', zlib.crc32(c) & 0xffffffff)
        return struct.pack('>I', len(data)) + c + crc
    
    # PNG signature
    sig = b'\x89PNG\r\n\x1a\n'
    
    # IHDR chunk
    ihdr = struct.pack('>IIBBBBB', width, height, 8, 2, 0, 0, 0)
    
    # IDAT chunk (compressed pixel data)
    raw_data = b''
    for y in range(height):
        raw_data += b'\x00'  # filter type: None
        for x in range(width):
            idx = (y * width + x) * 3
            raw_data += bytes(pixels[idx:idx+3])
    
    compressed = zlib.compress(raw_data)
    
    # IEND chunk
    iend = b''
    
    return sig + chunk(b'IHDR', ihdr) + chunk(b'IDAT', compressed) + chunk(b'IEND', iend)

def draw_rect(pixels, width, x1, y1, x2, y2, color, outline=None):
    """Draw filled rectangle with optional outline"""
    for y in range(max(0, y1), min(len(pixels)//(width*3), y2)):
        for x in range(max(0, x1), min(width, x2)):
            idx = (y * width + x) * 3
            if outline and (y == y1 or y == y2-1 or x == x1 or x == x2-1):
                pixels[idx:idx+3] = list(outline)
            else:
                pixels[idx:idx+3] = list(color)

def draw_text_simple(pixels, width, x, y, text, color, scale=1):
    """Draw simple block text (each char is 6x8 pixels scaled)"""
    # Simple 5x7 pixel font for digits and common chars
    font = {
        '0': [0x7C,0xC6,0xCE,0xD6,0xE6,0xC6,0x7C],
        '1': [0x30,0x70,0x30,0x30,0x30,0x30,0xFC],
        '2': [0x78,0xCC,0x0C,0x38,0x60,0xCC,0xFC],
        '3': [0x78,0xCC,0x0C,0x38,0x0C,0xCC,0x78],
        '4': [0x1C,0x3C,0x6C,0xCC,0xFE,0x0C,0x0C],
        '5': [0xFC,0xC0,0xF8,0x0C,0x0C,0xCC,0x78],
        '6': [0x38,0x60,0xC0,0xF8,0xCC,0xCC,0x78],
        '7': [0xFC,0xCC,0x0C,0x18,0x30,0x30,0x30],
        '8': [0x78,0xCC,0xCC,0x78,0xCC,0xCC,0x78],
        '9': [0x78,0xCC,0xCC,0x7C,0x0C,0x18,0x70],
        '@': [0x78,0xCC,0xDC,0xFC,0xC0,0xC0,0x78],
        '.': [0x00,0x00,0x00,0x00,0x00,0x30,0x30],
        ' ': [0x00,0x00,0x00,0x00,0x00,0x00,0x00],
        '₹': [0x78,0xCC,0xC0,0xFC,0xC0,0xC0,0xC0],
        '/': [0x04,0x0C,0x18,0x30,0x60,0xC0,0x80],
        '-': [0x00,0x00,0x00,0xFC,0x00,0x00,0x00],
        'O': [0x78,0xCC,0xCC,0xCC,0xCC,0xCC,0x78],
        'R': [0xF8,0xCC,0xCC,0xF8,0xD8,0xCC,0xCC],
        'D': [0xF0,0xD8,0xCC,0xCC,0xCC,0xD8,0xF0],
    }
    
    cx = x
    for ch in text:
        if ch.upper() in font:
            char_data = font[ch.upper()]
        elif ch in font:
            char_data = font[ch]
        else:
            cx += 7 * scale
            continue
        
        for row in range(7):
            for col in range(8):
                if char_data[row] & (0x80 >> col):
                    for sy in range(scale):
                        for sx in range(scale):
                            px = cx + col * scale + sx
                            py = y + row * scale + sy
                            if 0 <= px < width and 0 <= py < len(pixels) // (width * 3):
                                idx = (py * width + px) * 3
                                pixels[idx:idx+3] = list(color)
        cx += 8 * scale
    return cx

def create_payment_image(product_name, amount, order_id, plan_type="onetime"):
    """Create a professional UPI payment screenshot"""
    width, height = 600, 450
    
    # Create pixel array
    pixels = [0] * (width * height * 3)
    
    # Background gradient (dark blue to darker blue)
    for y in range(height):
        r = int(15 + (y / height) * 10)
        g = int(15 + (y / height) * 10)
        b = int(40 + (y / height) * 30)
        for x in range(width):
            idx = (y * width + x) * 3
            pixels[idx:idx+3] = [r, g, b]
    
    # Header bar
    draw_rect(pixels, width, 0, 0, width, 50, (15, 52, 96))
    
    # Title text
    draw_text_simple(pixels, width, 180, 15, "UPI PAYMENT", (255, 255, 255), 2)
    
    # Business name
    draw_text_simple(pixels, width, 200, 70, BUSINESS_NAME, (233, 69, 96), 2)
    
    # Amount box
    draw_rect(pixels, width, 30, 110, width-30, 200, (22, 33, 62), (233, 69, 96))
    draw_text_simple(pixels, width, 180, 120, "AMOUNT", (160, 160, 160), 1)
    amount_text = f"₹{amount}"
    draw_text_simple(pixels, width, 200, 145, amount_text, (0, 255, 136), 3)
    
    # UPI ID box
    draw_rect(pixels, width, 30, 220, width-30, 290, (22, 33, 62), (79, 172, 254))
    draw_text_simple(pixels, width, 200, 230, "UPI ID", (160, 160, 160), 1)
    draw_text_simple(pixels, width, 120, 255, UPI_ID, (79, 172, 254), 2)
    
    # Order details box
    draw_rect(pixels, width, 30, 310, width-30, 380, (22, 33, 62), (0, 242, 254))
    draw_text_simple(pixels, width, 170, 320, "ORDER", (160, 160, 160), 1)
    draw_text_simple(pixels, width, 100, 340, f"ID: {order_id}", (255, 255, 255), 2)
    plan_label = "ONE-TIME" if plan_type == "onetime" else "MONTHLY"
    draw_text_simple(pixels, width, 100, 360, f"PLAN: {plan_label}", (184, 184, 212), 1)
    
    # Footer
    draw_text_simple(pixels, width, 80, 400, "Pay via GPay PhonePe Paytm", (102, 102, 102), 1)
    draw_text_simple(pixels, width, 120, 420, "Screenshot bhejo after pay", (102, 102, 102), 1)
    
    return create_png(width, height, pixels)

# Generate images for all products
PRODUCTS = {
    "support": {"name": "Customer Support Bot", "onetime": 1999, "monthly": 299},
    "leads": {"name": "Lead Generation Bot", "onetime": 2499, "monthly": 399},
    "content": {"name": "Content Writer Bot", "onetime": 999, "monthly": 149},
    "whatsapp": {"name": "WhatsApp Marketing Bot", "onetime": 1499, "monthly": 249},
    "deals": {"name": "Deals Bot", "onetime": 799, "monthly": 129},
    "social": {"name": "Social Media Bot", "onetime": 1299, "monthly": 199},
}

if __name__ == "__main__":
    os.makedirs("payment_images", exist_ok=True)
    
    for product_id, product in PRODUCTS.items():
        # One-time image
        order_id = f"ORD-{product_id.upper()[:4]}-OT"
        img_data = create_payment_image(product['name'], product['onetime'], order_id, "onetime")
        with open(f"payment_images/{product_id}_onetime.png", "wb") as f:
            f.write(img_data)
        
        # Monthly image
        order_id = f"ORD-{product_id.upper()[:4]}-MO"
        img_data = create_payment_image(product['name'], product['monthly'], order_id, "monthly")
        with open(f"payment_images/{product_id}_monthly.png", "wb") as f:
            f.write(img_data)
        
        print(f"✅ {product['name']}: onetime + monthly")
    
    print("\n🎉 All 12 payment images created!")
