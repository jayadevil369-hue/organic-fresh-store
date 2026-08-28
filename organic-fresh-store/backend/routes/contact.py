"""
Contact Form & Public Config API Routes
"""

from flask import Blueprint, request, jsonify
from .. import config, database
from .admin import is_authenticated_admin

contact_bp = Blueprint("contact_bp", __name__)

@contact_bp.route("/api/config", methods=["GET"])
def get_store_config():
    db_settings = database.get_all_settings()
    
    return jsonify({
        "success": True,
        "store_name": db_settings.get("store_name", config.STORE_NAME),
        "tagline": db_settings.get("tagline", config.TAGLINE),
        "phone": db_settings.get("phone", config.BUSINESS_PHONE),
        "whatsapp": db_settings.get("whatsapp", config.WHATSAPP_NUMBER),
        "email": db_settings.get("email", config.BUSINESS_EMAIL),
        "address": db_settings.get("address", config.BUSINESS_ADDRESS),
        "google_maps": db_settings.get("google_maps", config.GOOGLE_MAPS_EMBED_URL),
        "currency_symbol": db_settings.get("currency_symbol", config.CURRENCY_SYMBOL),
        "currency_code": db_settings.get("currency_code", config.CURRENCY_CODE),
        "delivery_fee": float(db_settings.get("delivery_fee", config.DELIVERY_FEE)),
        "free_delivery_threshold": float(db_settings.get("free_delivery_threshold", config.FREE_DELIVERY_THRESHOLD)),
        "delivery_time": db_settings.get("delivery_time", config.ESTIMATED_DELIVERY_TIME)
    })

@contact_bp.route("/api/contact", methods=["POST"])
def submit_contact_form():
    data = request.get_json() or {}
    name = data.get("name", "").strip()
    email = data.get("email", "").strip()
    phone = data.get("phone", "").strip()
    message = data.get("message", "").strip()

    if not name or not email or not message:
        return jsonify({"success": False, "error": "Name, email and message are required"}), 400

    conn = database.get_db_connection()
    conn.execute("INSERT INTO contacts (name, email, phone, message) VALUES (?, ?, ?, ?)",
                 (name, email, phone, message))
    conn.commit()
    conn.close()

    return jsonify({"success": True, "message": "Thank you! Your message has been received."})

@contact_bp.route("/api/contacts", methods=["GET"])
def get_contacts_admin():
    if not is_authenticated_admin(request):
        return jsonify({"success": False, "error": "Unauthorized"}), 401

    conn = database.get_db_connection()
    contacts = [dict(row) for row in conn.execute("SELECT * FROM contacts ORDER BY id DESC").fetchall()]
    conn.close()
    return jsonify({"success": True, "contacts": contacts})
