"""
Orders & WhatsApp Checkout API Routes
"""

from flask import Blueprint, request, jsonify
import urllib.parse
import secrets
import datetime
from .. import config, database
from .admin import is_authenticated_admin

orders_bp = Blueprint("orders_bp", __name__)

@orders_bp.route("/api/orders", methods=["POST"])
def place_order():
    data = request.get_json() or {}
    customer_name = data.get("customer_name", "").strip()
    phone = data.get("phone", "").strip()
    whatsapp_number = data.get("whatsapp_number", phone).strip()
    address = data.get("address", "").strip()
    city = data.get("city", "").strip()
    pincode = data.get("pincode", "").strip()
    notes = data.get("notes", "").strip()
    items = data.get("items", [])

    if not customer_name:
        return jsonify({"success": False, "error": "Customer name is required"}), 400
    if not phone or len(phone) < 7:
        return jsonify({"success": False, "error": "A valid mobile number is required"}), 400
    if not address or not city or not pincode:
        return jsonify({"success": False, "error": "Complete address, city and pincode are required"}), 400
    if not items or not isinstance(items, list) or len(items) == 0:
        return jsonify({"success": False, "error": "Your shopping cart is empty"}), 400

    subtotal = 0.0
    order_items_to_save = []

    conn = database.get_db_connection()
    for itm in items:
        p_id = itm.get("product_id")
        qty = int(itm.get("quantity", 1))
        if qty <= 0:
            continue

        product_row = None
        if p_id:
            product_row = conn.execute("SELECT * FROM products WHERE id = ?", (p_id,)).fetchone()

        if product_row:
            p_name = product_row["name"]
            p_price = float(product_row["price"])
            p_unit = product_row["unit"]
        else:
            p_name = itm.get("name", "Organic Vegetable")
            p_price = float(itm.get("price", 0))
            p_unit = itm.get("unit", "1 kg")

        line_total = round(p_price * qty, 2)
        subtotal += line_total
        order_items_to_save.append({
            "product_id": p_id,
            "product_name": p_name,
            "price": p_price,
            "unit": p_unit,
            "quantity": qty,
            "line_total": line_total
        })

    if len(order_items_to_save) == 0:
        conn.close()
        return jsonify({"success": False, "error": "No valid items in cart"}), 400

    delivery_fee = 0.0 if subtotal >= config.FREE_DELIVERY_THRESHOLD else config.DELIVERY_FEE
    total_amount = round(subtotal + delivery_fee, 2)

    now = datetime.datetime.now()
    rand_code = secrets.randbelow(9000) + 1000
    order_number = f"OF-{now.strftime('%Y%m%d')}-{rand_code}"

    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO orders (order_number, customer_name, phone, whatsapp_number, address, city, pincode, notes, subtotal, delivery_fee, total_amount, status)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'New')
    """, (order_number, customer_name, phone, whatsapp_number, address, city, pincode, notes, subtotal, delivery_fee, total_amount))
    
    order_id = cursor.lastrowid

    for itm in order_items_to_save:
        cursor.execute("""
            INSERT INTO order_items (order_id, product_id, product_name, price, unit, quantity, line_total)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (order_id, itm["product_id"], itm["product_name"], itm["price"], itm["unit"], itm["quantity"], itm["line_total"]))

    conn.commit()
    conn.close()

    # Formatted WhatsApp message
    items_text_list = []
    for idx, itm in enumerate(order_items_to_save, 1):
        items_text_list.append(f"{idx}. *{itm['product_name']}* ({itm['unit']}) × {itm['quantity']} = {config.CURRENCY_SYMBOL}{itm['line_total']:.2f}")

    items_formatted = "\n".join(items_text_list)
    delivery_text = f"FREE (Order above {config.CURRENCY_SYMBOL}{config.FREE_DELIVERY_THRESHOLD})" if delivery_fee == 0 else f"{config.CURRENCY_SYMBOL}{delivery_fee:.2f}"
    notes_section = f"\n📝 *Notes:* {notes}" if notes else ""

    whatsapp_message = (
        f"🌿 *NEW ORDER: {order_number}*\n"
        f"----------------------------------------\n"
        f"👤 *Customer:* {customer_name}\n"
        f"📞 *Phone:* {phone}\n"
        f"💬 *WhatsApp:* {whatsapp_number}\n"
        f"📍 *Address:* {address}, {city} - {pincode}{notes_section}\n"
        f"----------------------------------------\n"
        f"🛒 *ORDERED ITEMS:*\n"
        f"{items_formatted}\n"
        f"----------------------------------------\n"
        f"💵 *Subtotal:* {config.CURRENCY_SYMBOL}{subtotal:.2f}\n"
        f"🚚 *Delivery:* {delivery_text}\n"
        f"💰 *Grand Total:* *{config.CURRENCY_SYMBOL}{total_amount:.2f}*\n"
        f"----------------------------------------\n"
        f"🌱 Thank you for choosing *{config.STORE_NAME}*!"
    )

    encoded_msg = urllib.parse.quote(whatsapp_message)
    whatsapp_url = f"https://wa.me/{config.WHATSAPP_NUMBER}?text={encoded_msg}"

    return jsonify({
        "success": True,
        "message": "Order placed successfully!",
        "order_id": order_id,
        "order_number": order_number,
        "subtotal": subtotal,
        "delivery_fee": delivery_fee,
        "total_amount": total_amount,
        "whatsapp_message": whatsapp_message,
        "whatsapp_url": whatsapp_url
    }), 201

@orders_bp.route("/api/orders", methods=["GET"])
def get_orders_admin():
    if not is_authenticated_admin(request):
        return jsonify({"success": False, "error": "Unauthorized"}), 401

    status_filter = request.args.get("status")
    search = request.args.get("search")

    conn = database.get_db_connection()
    query = "SELECT * FROM orders WHERE 1=1"
    params = []

    if status_filter and status_filter.lower() != "all":
        query += " AND status = ?"
        params.append(status_filter)

    if search:
        query += " AND (customer_name LIKE ? OR phone LIKE ? OR order_number LIKE ?)"
        params.extend([f"%{search}%", f"%{search}%", f"%{search}%"])

    query += " ORDER BY id DESC"
    orders = [dict(row) for row in conn.execute(query, params).fetchall()]
    conn.close()
    return jsonify({"success": True, "orders": orders})

@orders_bp.route("/api/orders/<int:order_id>", methods=["GET"])
def get_order_details(order_id):
    if not is_authenticated_admin(request):
        return jsonify({"success": False, "error": "Unauthorized"}), 401

    conn = database.get_db_connection()
    order = conn.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
    if not order:
        conn.close()
        return jsonify({"success": False, "error": "Order not found"}), 404

    items = [dict(r) for r in conn.execute("SELECT * FROM order_items WHERE order_id = ?", (order_id,)).fetchall()]
    conn.close()

    order_dict = dict(order)
    order_dict["items"] = items
    return jsonify({"success": True, "order": order_dict})

@orders_bp.route("/api/orders/<int:order_id>/status", methods=["PATCH"])
def update_order_status(order_id):
    if not is_authenticated_admin(request):
        return jsonify({"success": False, "error": "Unauthorized"}), 401

    data = request.get_json() or {}
    new_status = data.get("status", "").strip()
    valid_statuses = ["New", "Confirmed", "Preparing", "Out for Delivery", "Delivered", "Cancelled"]
    if new_status not in valid_statuses:
        return jsonify({"success": False, "error": f"Must be one of: {', '.join(valid_statuses)}"}), 400

    conn = database.get_db_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE orders SET status = ? WHERE id = ?", (new_status, order_id))
    conn.commit()
    changes = cursor.rowcount
    conn.close()

    if changes == 0:
        return jsonify({"success": False, "error": "Order not found"}), 404

    return jsonify({"success": True, "message": f"Status updated to {new_status}"})
