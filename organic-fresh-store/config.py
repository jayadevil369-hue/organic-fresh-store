"""
Store Configuration for Organic Fresh
Easily customize business details, contact information, delivery fees, and currencies here.
"""

import os

# Business Contact & Social Information
STORE_NAME = "Organic Fresh"
TAGLINE = "100% Pure, Farm-Fresh Organic Vegetables Delivered to Your Doorstep"
BUSINESS_PHONE = "+91 98765 43210"
WHATSAPP_NUMBER = "919876543210"  # Format without '+' or spaces for wa.me links
BUSINESS_EMAIL = "hello@organicfreshstore.com"
BUSINESS_ADDRESS = "Plot 42, Green Valley Farm Road, Eco Farm Zone, Pune, Maharashtra 411001"
GOOGLE_MAPS_EMBED_URL = "https://www.google.com/maps/embed?pb=!1m18!1m12!1m3!1d121059.04360431327!2d73.7929267204918!3d18.524616450000004!2m3!1f0!2f0!3f0!3m2!1i1024!2i768!4f13.1!3m3!1m2!1s0x3bc2bf2e67461101%3A0x828d43bf9d30e32f!2sPune%2C%20Maharashtra!5e0!3m2!1sen!2sin!4v1700000000000"

# E-Commerce & Pricing Settings
CURRENCY_SYMBOL = "₹"
CURRENCY_CODE = "INR"
DELIVERY_FEE = 30.00          # Standard delivery fee
FREE_DELIVERY_THRESHOLD = 499.00  # Orders equal to or above this amount get FREE delivery
ESTIMATED_DELIVERY_TIME = "Within 2 to 4 Hours"

# Server Settings
PORT = int(os.environ.get("PORT", 8000))
HOST = "0.0.0.0"
DATABASE_PATH = os.path.join(os.path.dirname(__file__), "data", "organic_fresh.db")

# Admin Security Settings
# Default credentials for first-time login
DEFAULT_ADMIN_USERNAME = "admin"
DEFAULT_ADMIN_PASSWORD = "admin123"
ADMIN_SESSION_SECRET = "organic_fresh_super_secure_secret_key_2026"
SESSION_EXPIRY_HOURS = 24
