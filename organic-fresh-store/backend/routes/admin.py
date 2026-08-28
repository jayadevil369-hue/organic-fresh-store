"""
Admin Authentication, Dashboard Stats & Store Settings Routes
"""

from flask import Blueprint, request, jsonify
import secrets
import datetime
from .. import config, database

admin_bp = Blueprint("admin_bp", __name__)

ADMIN_SESSIONS = {}

def create_admin_session(username: str) -> str:
    """Generate session token."""
    token = secrets.token_hex(32)
    expires = datetime.datetime.now() + datetime.timedelta(hours=config.SESSION_EXPIRY_HOURS)
    ADMIN_SESSIONS[token] = {"username": username, "expires_at": expires}
    return token

def is_authenticated_admin(req) -> bool:
    """Check Authorization Bearer token."""
    auth_header = req.headers.get("Authorization", "")
    token = None
    if auth_header.startswith("Bearer "):
        token = auth_header.split(" ", 1)[1].strip()
    else:
        token = req.args.get("token")
    
    if not token or token not in ADMIN_SESSIONS:
        return False
    
    if datetime.datetime.now() > ADMIN_SESSIONS[token]["expires_at"]:
        del ADMIN_SESSIONS[token]
        return False
    return True

@admin_bp.route("/api/admin/login", methods=["POST"])
def admin_login():
    data = request.get_json() or {}
    username = data.get("username", "").strip()
    password = data.get("password", "")

    if not username or not password:
        return jsonify({"success": False, "error": "Username and password are required"}), 400

    conn = database.get_db_connection()
    admin = conn.execute("SELECT * FROM admins WHERE username = ?", (username,)).fetchone()
    conn.close()

    if admin and database.verify_password(password, admin["password_hash"]):
        token = create_admin_session(username)
        return jsonify({
            "success": True,
            "message": "Login successful",
            "token": token,
            "username": username
        })
    return jsonify({"success": False, "error": "Invalid username or password"}), 401

@admin_bp.route("/api/admin/verify", methods=["GET"])
def admin_verify():
    if is_authenticated_admin(request):
        return jsonify({"success": True, "authenticated": True})
    return jsonify({"success": False, "authenticated": False}), 401

@admin_bp.route("/api/admin/logout", methods=["POST"])
def admin_logout():
    auth_header = request.headers.get("Authorization", "")
    if auth_header.startswith("Bearer "):
        token = auth_header.split(" ", 1)[1].strip()
        if token in ADMIN_SESSIONS:
            del ADMIN_SESSIONS[token]
    return jsonify({"success": True, "message": "Logged out successfully"})

@admin_bp.route("/api/admin/stats", methods=["GET"])
def admin_stats():
    if not is_authenticated_admin(request):
        return jsonify({"success": False, "error": "Unauthorized"}), 401

    conn = database.get_db_connection()
    total_orders = conn.execute("SELECT COUNT(*) as c FROM orders").fetchone()["c"]
    pending_orders = conn.execute("SELECT COUNT(*) as c FROM orders WHERE status IN ('New', 'Confirmed', 'Preparing', 'Out for Delivery')").fetchone()["c"]
    delivered_orders = conn.execute("SELECT COUNT(*) as c FROM orders WHERE status = 'Delivered'").fetchone()["c"]
    total_revenue = conn.execute("SELECT COALESCE(SUM(total_amount), 0) as r FROM orders WHERE status != 'Cancelled'").fetchone()["r"]
    total_products = conn.execute("SELECT COUNT(*) as c FROM products").fetchone()["c"]
    active_products = conn.execute("SELECT COUNT(*) as c FROM products WHERE is_available = 1").fetchone()["c"]
    recent_orders = [dict(r) for r in conn.execute("SELECT * FROM orders ORDER BY id DESC LIMIT 5").fetchall()]
    conn.close()

    return jsonify({
        "success": True,
        "stats": {
            "total_orders": total_orders,
            "pending_orders": pending_orders,
            "delivered_orders": delivered_orders,
            "total_revenue": round(total_revenue, 2),
            "total_products": total_products,
            "active_products": active_products
        },
        "recent_orders": recent_orders
    })

@admin_bp.route("/api/admin/settings", methods=["GET"])
def get_admin_settings():
    if not is_authenticated_admin(request):
        return jsonify({"success": False, "error": "Unauthorized"}), 401
    
    settings = database.get_all_settings()
    return jsonify({
        "success": True,
        "settings": settings
    })

@admin_bp.route("/api/admin/settings", methods=["POST"])
def update_admin_settings():
    if not is_authenticated_admin(request):
        return jsonify({"success": False, "error": "Unauthorized"}), 401

    data = request.get_json() or {}
    
    allowed_keys = [
        "store_name", "tagline", "phone", "whatsapp", "email",
        "address", "google_maps", "delivery_fee", "free_delivery_threshold", "delivery_time"
    ]

    for key in allowed_keys:
        if key in data:
            val = str(data[key]).strip()
            database.set_setting(key, val)

    return jsonify({
        "success": True,
        "message": "Store settings saved successfully!",
        "settings": database.get_all_settings()
    })

@admin_bp.route("/api/admin/change-password", methods=["POST"])
def change_admin_password():
    if not is_authenticated_admin(request):
        return jsonify({"success": False, "error": "Unauthorized"}), 401

    data = request.get_json() or {}
    current_password = data.get("current_password", "")
    new_password = data.get("new_password", "")

    if not current_password or not new_password:
        return jsonify({"success": False, "error": "Both current and new passwords are required"}), 400

    if len(new_password) < 6:
        return jsonify({"success": False, "error": "New password must be at least 6 characters long"}), 400

    conn = database.get_db_connection()
    admin = conn.execute("SELECT * FROM admins ORDER BY id ASC LIMIT 1").fetchone()

    if not admin or not database.verify_password(current_password, admin["password_hash"]):
        conn.close()
        return jsonify({"success": False, "error": "Current password is incorrect"}), 400

    new_hash = database.hash_password(new_password)
    conn.execute("UPDATE admins SET password_hash = ? WHERE id = ?", (new_hash, admin["id"]))
    conn.commit()
    conn.close()

    return jsonify({"success": True, "message": "Admin password updated successfully!"})
