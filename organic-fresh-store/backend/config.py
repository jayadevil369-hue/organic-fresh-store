"""
Backend Configuration for Organic Fresh
Loads environment variables and store configuration.
"""

import os

# Business Contact & Details
STORE_NAME = os.environ.get("STORE_NAME", "Organic Fresh")
TAGLINE = os.environ.get("TAGLINE", "100% Pure, Farm-Fresh Organic Vegetables Delivered to Your Doorstep")
BUSINESS_PHONE = os.environ.get("BUSINESS_PHONE", "+91 98765 43210")
WHATSAPP_NUMBER = os.environ.get("WHATSAPP_NUMBER", "919876543210")  # Country code + number without +
BUSINESS_EMAIL = os.environ.get("BUSINESS_EMAIL", "hello@organicfreshstore.com")
BUSINESS_ADDRESS = os.environ.get("BUSINESS_ADDRESS", "Plot 42, Green Valley Farm Road, Eco Farm Zone, Pune, Maharashtra 411001")
GOOGLE_MAPS_EMBED_URL = os.environ.get("GOOGLE_MAPS_EMBED_URL", "https://www.google.com/maps/embed?pb=!1m18!1m12!1m3!1d121059.04360431327!2d73.7929267204918!3d18.524616450000004!2m3!1f0!2f0!3f0!3m2!1i1024!2i768!4f13.1!3m3!1m2!1s0x3bc2bf2e67461101%3A0x828d43bf9d30e32f!2sPune%2C%20Maharashtra!5e0!3m2!1sen!2sin!4v1700000000000")

# E-Commerce & Pricing Rules
CURRENCY_SYMBOL = os.environ.get("CURRENCY_SYMBOL", "₹")
CURRENCY_CODE = os.environ.get("CURRENCY_CODE", "INR")
DELIVERY_FEE = float(os.environ.get("DELIVERY_FEE", 30.00))
FREE_DELIVERY_THRESHOLD = float(os.environ.get("FREE_DELIVERY_THRESHOLD", 499.00))
ESTIMATED_DELIVERY_TIME = os.environ.get("ESTIMATED_DELIVERY_TIME", "Within 2 to 4 Hours")

# Database & Server
PORT = int(os.environ.get("PORT", 8000))
HOST = os.environ.get("HOST", "0.0.0.0")

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATABASE_PATH = os.environ.get("DATABASE_PATH", os.path.join(BASE_DIR, "data", "organic_fresh.db"))
STATIC_FOLDER = os.path.join(BASE_DIR, "public")

# Admin Authentication
DEFAULT_ADMIN_USERNAME = os.environ.get("ADMIN_USERNAME", "admin")
DEFAULT_ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "admin123")
SECRET_KEY = os.environ.get("SECRET_KEY", "organic_fresh_super_secure_secret_key_2026")
SESSION_EXPIRY_HOURS = 24
