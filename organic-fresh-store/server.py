"""
REST API and Static Web Server for Organic Fresh
Built with Python standard libraries (Zero pip dependencies required).
"""

import http.server
import socketserver
import urllib.parse
import json
import os
import sys
import mimetypes
import secrets
import datetime
import sqlite3

# Ensure UTF-8 stdout encoding for Windows console
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

import config
import database

# In-memory admin session storage: token -> {username, expires_at}
ADMIN_SESSIONS = {}

def create_admin_session(username: str) -> str:
    """Generate a secure session token valid for 24 hours."""
    token = secrets.token_hex(32)
    expires = datetime.datetime.now() + datetime.timedelta(hours=config.SESSION_EXPIRY_HOURS)
    ADMIN_SESSIONS[token] = {
        "username": username,
        "expires_at": expires
    }
    return token

def validate_admin_session(token: str) -> bool:
    """Validate if the provided admin token is active."""
    if not token or token not in ADMIN_SESSIONS:
        return False
    session = ADMIN_SESSIONS[token]
    if datetime.datetime.now() > session["expires_at"]:
        del ADMIN_SESSIONS[token]
        return False
    return True

class OrganicFreshHandler(http.server.BaseHTTPRequestHandler):
    """Custom HTTP Handler supporting JSON REST APIs and clean static file serving."""

    def _send_json(self, data, status=200):
        """Helper to send JSON response with appropriate headers."""
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, PUT, PATCH, DELETE, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
        self.end_headers()
        self.wfile.write(json.dumps(data, default=str).encode('utf-8'))

    def _send_error(self, message, status=400):
        """Helper to send error JSON response."""
        self._send_json({"success": False, "error": message}, status=status)

    def _get_auth_token(self):
        """Extract Bearer token from Authorization header or query param."""
        auth_header = self.headers.get("Authorization", "")
        if auth_header.startswith("Bearer "):
            return auth_header.split(" ", 1)[1].strip()
        parsed = urllib.parse.urlparse(self.path)
        params = urllib.parse.parse_qs(parsed.query)
        return params.get("token", [None])[0]

    def _is_admin(self):
        """Check if request has a valid admin session."""
        token = self._get_auth_token()
        return validate_admin_session(token)

    def _read_json_body(self):
        """Read and parse JSON request body."""
        try:
            content_length = int(self.headers.get('Content-Length', 0))
            if content_length == 0:
                return {}
            body_bytes = self.rfile.read(content_length)
            return json.loads(body_bytes.decode('utf-8'))
        except Exception:
            return None

    def do_OPTIONS(self):
        """Handle CORS pre-flight requests."""
        self.send_response(200)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, PUT, PATCH, DELETE, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
        self.end_headers()

    def do_GET(self):
        """Route GET requests to API endpoints or static files."""
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        params = urllib.parse.parse_qs(parsed.query)

        # -------------------------------------------------------------
        # API Routes
        # -------------------------------------------------------------
        if path.startswith("/api/"):
            # 1. Store Public Config
            if path == "/api/config":
                db_settings = database.get_all_settings()
                return self._send_json({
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

            # 1b. Admin Settings Get
            elif path == "/api/admin/settings":
                if not self._is_admin():
                    return self._send_error("Unauthorized access", 401)
                return self._send_json({
                    "success": True,
                    "settings": database.get_all_settings()
                })

            # 2. Get Products (Public Store)
            elif path == "/api/products":
                category = params.get("category", [None])[0]
                search = params.get("search", [None])[0]
                featured = params.get("featured", [None])[0]

                conn = database.get_db_connection()
                query = "SELECT * FROM products WHERE is_available = 1"
                sql_params = []

                if category and category.lower() != 'all':
                    query += " AND category = ?"
                    sql_params.append(category)

                if search:
                    query += " AND (name LIKE ? OR description LIKE ?)"
                    sql_params.extend([f"%{search}%", f"%{search}%"])

                if featured == "1":
                    query += " AND is_featured = 1"

                query += " ORDER BY is_featured DESC, id ASC"

                products = [dict(row) for row in conn.execute(query, sql_params).fetchall()]
                conn.close()
                return self._send_json({"success": True, "products": products})

            # 3. Get All Products (Admin - including out of stock)
            elif path == "/api/products/all":
                if not self._is_admin():
                    return self._send_error("Unauthorized access", 401)
                conn = database.get_db_connection()
                products = [dict(row) for row in conn.execute("SELECT * FROM products ORDER BY id DESC").fetchall()]
                conn.close()
                return self._send_json({"success": True, "products": products})

            # 4. Get Admin Session Verification
            elif path == "/api/admin/verify":
                if self._is_admin():
                    return self._send_json({"success": True, "authenticated": True})
                return self._send_json({"success": False, "authenticated": False}, 401)

            # 5. Get Admin Dashboard Summary Stats
            elif path == "/api/admin/stats":
                if not self._is_admin():
                    return self._send_error("Unauthorized access", 401)
                conn = database.get_db_connection()
                total_orders = conn.execute("SELECT COUNT(*) as c FROM orders").fetchone()['c']
                pending_orders = conn.execute("SELECT COUNT(*) as c FROM orders WHERE status IN ('New', 'Confirmed', 'Preparing', 'Out for Delivery')").fetchone()['c']
                delivered_orders = conn.execute("SELECT COUNT(*) as c FROM orders WHERE status = 'Delivered'").fetchone()['c']
                total_revenue = conn.execute("SELECT COALESCE(SUM(total_amount), 0) as r FROM orders WHERE status != 'Cancelled'").fetchone()['r']
                total_products = conn.execute("SELECT COUNT(*) as c FROM products").fetchone()['c']
                active_products = conn.execute("SELECT COUNT(*) as c FROM products WHERE is_available = 1").fetchone()['c']
                
                recent_orders = [dict(r) for r in conn.execute("SELECT * FROM orders ORDER BY id DESC LIMIT 5").fetchall()]
                conn.close()

                return self._send_json({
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

            # 6. Get Orders List (Admin)
            elif path == "/api/orders":
                if not self._is_admin():
                    return self._send_error("Unauthorized access", 401)
                status_filter = params.get("status", [None])[0]
                search = params.get("search", [None])[0]

                conn = database.get_db_connection()
                query = "SELECT * FROM orders WHERE 1=1"
                sql_params = []

                if status_filter and status_filter.lower() != 'all':
                    query += " AND status = ?"
                    sql_params.append(status_filter)

                if search:
                    query += " AND (customer_name LIKE ? OR phone LIKE ? OR order_number LIKE ?)"
                    sql_params.extend([f"%{search}%", f"%{search}%", f"%{search}%"])

                query += " ORDER BY id DESC"
                orders = [dict(row) for row in conn.execute(query, sql_params).fetchall()]
                conn.close()
                return self._send_json({"success": True, "orders": orders})

            # 7. Get Single Order Details with Items (Admin)
            elif path.startswith("/api/orders/"):
                if not self._is_admin():
                    return self._send_error("Unauthorized access", 401)
                try:
                    order_id = int(path.split("/api/orders/")[1].split("/")[0])
                except ValueError:
                    return self._send_error("Invalid order ID", 400)

                conn = database.get_db_connection()
                order = conn.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
                if not order:
                    conn.close()
                    return self._send_error("Order not found", 404)

                items = [dict(r) for r in conn.execute("SELECT * FROM order_items WHERE order_id = ?", (order_id,)).fetchall()]
                conn.close()

                order_dict = dict(order)
                order_dict["items"] = items
                return self._send_json({"success": True, "order": order_dict})

            # 8. Get Contacts List (Admin)
            elif path == "/api/contacts":
                if not self._is_admin():
                    return self._send_error("Unauthorized access", 401)
                conn = database.get_db_connection()
                contacts = [dict(row) for row in conn.execute("SELECT * FROM contacts ORDER BY id DESC").fetchall()]
                conn.close()
                return self._send_json({"success": True, "contacts": contacts})

            return self._send_error("API Endpoint not found", 404)

        # -------------------------------------------------------------
        # Static Web File Serving
        # -------------------------------------------------------------
        self._serve_static(path)

    def do_POST(self):
        """Route POST requests for data creation and actions."""
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        body = self._read_json_body()

        if body is None:
            return self._send_error("Invalid JSON body in request", 400)

        # 1. Admin Login
        if path == "/api/admin/login":
            username = body.get("username", "").strip()
            password = body.get("password", "")

            if not username or not password:
                return self._send_error("Username and password are required", 400)

            conn = database.get_db_connection()
            admin = conn.execute("SELECT * FROM admins WHERE username = ?", (username,)).fetchone()
            conn.close()

            if admin and database.verify_password(password, admin['password_hash']):
                token = create_admin_session(username)
                return self._send_json({
                    "success": True,
                    "message": "Login successful",
                    "token": token,
                    "username": username
                })
            else:
                return self._send_error("Invalid username or password", 401)

        # 2. Admin Logout
        elif path == "/api/admin/logout":
            token = self._get_auth_token()
            if token and token in ADMIN_SESSIONS:
                del ADMIN_SESSIONS[token]
            return self._send_json({"success": True, "message": "Logged out successfully"})

        # 3. Create Product (Admin Only)
        elif path == "/api/products":
            if not self._is_admin():
                return self._send_error("Unauthorized access", 401)

            name = body.get("name", "").strip()
            category = body.get("category", "Veggies").strip()
            price = float(body.get("price", 0))
            unit = body.get("unit", "1 kg").strip()
            image_url = body.get("image_url", "").strip()
            description = body.get("description", "").strip()
            is_available = int(body.get("is_available", 1))
            is_featured = int(body.get("is_featured", 0))

            if not name or price <= 0 or not unit:
                return self._send_error("Product name, valid price, and unit are required", 400)

            if not image_url:
                image_url = "https://images.unsplash.com/photo-1540420773420-3366772f4999?auto=format&fit=crop&w=600&q=80"

            conn = database.get_db_connection()
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO products (name, category, price, unit, image_url, description, is_available, is_featured)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (name, category, price, unit, image_url, description, is_available, is_featured))
            new_id = cursor.lastrowid
            conn.commit()
            conn.close()

            return self._send_json({
                "success": True,
                "message": "Product created successfully",
                "product_id": new_id
            }, 201)

        # 4. Place Customer Order (Public Checkout)
        elif path == "/api/orders":
            customer_name = body.get("customer_name", "").strip()
            phone = body.get("phone", "").strip()
            whatsapp_number = body.get("whatsapp_number", phone).strip()
            address = body.get("address", "").strip()
            city = body.get("city", "").strip()
            pincode = body.get("pincode", "").strip()
            notes = body.get("notes", "").strip()
            items = body.get("items", [])

            if not customer_name:
                return self._send_error("Customer name is required", 400)
            if not phone or len(phone) < 7:
                return self._send_error("A valid mobile number is required", 400)
            if not address or not city or not pincode:
                return self._send_error("Complete delivery address, city, and pincode are required", 400)
            if not items or not isinstance(items, list) or len(items) == 0:
                return self._send_error("Your shopping cart is empty", 400)

            # Calculate subtotal & verify items
            subtotal = 0.0
            order_items_to_save = []

            conn = database.get_db_connection()
            for item in items:
                p_id = item.get("product_id")
                qty = int(item.get("quantity", 1))
                if qty <= 0:
                    continue

                product_row = None
                if p_id:
                    product_row = conn.execute("SELECT * FROM products WHERE id = ?", (p_id,)).fetchone()

                if product_row:
                    p_name = product_row['name']
                    p_price = float(product_row['price'])
                    p_unit = product_row['unit']
                else:
                    p_name = item.get("name", "Organic Vegetable")
                    p_price = float(item.get("price", 0))
                    p_unit = item.get("unit", "1 kg")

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
                return self._send_error("No valid items in the cart", 400)

            # Calculate delivery fee & grand total
            delivery_fee = 0.0 if subtotal >= config.FREE_DELIVERY_THRESHOLD else config.DELIVERY_FEE
            total_amount = round(subtotal + delivery_fee, 2)

            # Generate Unique Human-Readable Order ID (e.g., OF-20260828-4921)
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

            # Build WhatsApp formatted message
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

            return self._send_json({
                "success": True,
                "message": "Order placed successfully!",
                "order_id": order_id,
                "order_number": order_number,
                "subtotal": subtotal,
                "delivery_fee": delivery_fee,
                "total_amount": total_amount,
                "whatsapp_message": whatsapp_message,
                "whatsapp_url": whatsapp_url
            }, 201)

        # 5. Contact Form Submission
        elif path == "/api/contact":
            name = body.get("name", "").strip()
            email = body.get("email", "").strip()
            phone = body.get("phone", "").strip()
            message = body.get("message", "").strip()

            if not name or not email or not message:
                return self._send_error("Name, email, and message are required", 400)

            conn = database.get_db_connection()
            conn.execute("INSERT INTO contacts (name, email, phone, message) VALUES (?, ?, ?, ?)",
                         (name, email, phone, message))
            conn.commit()
            conn.close()

            return self._send_json({"success": True, "message": "Thank you! Your message has been received."})

        # 6. Update Admin Settings
        elif path == "/api/admin/settings":
            if not self._is_admin():
                return self._send_error("Unauthorized access", 401)

            allowed_keys = [
                "store_name", "tagline", "phone", "whatsapp", "email",
                "address", "google_maps", "delivery_fee", "free_delivery_threshold", "delivery_time"
            ]

            for key in allowed_keys:
                if key in body:
                    val = str(body[key]).strip()
                    database.set_setting(key, val)

            return self._send_json({
                "success": True,
                "message": "Store settings saved successfully!",
                "settings": database.get_all_settings()
            })

        # 7. Change Admin Password
        elif path == "/api/admin/change-password":
            if not self._is_admin():
                return self._send_error("Unauthorized access", 401)

            current_password = body.get("current_password", "")
            new_password = body.get("new_password", "")

            if not current_password or not new_password:
                return self._send_error("Both current and new passwords are required", 400)

            if len(new_password) < 6:
                return self._send_error("New password must be at least 6 characters long", 400)

            conn = database.get_db_connection()
            admin = conn.execute("SELECT * FROM admins ORDER BY id ASC LIMIT 1").fetchone()

            if not admin or not database.verify_password(current_password, admin["password_hash"]):
                conn.close()
                return self._send_error("Current password is incorrect", 400)

            new_hash = database.hash_password(new_password)
            conn.execute("UPDATE admins SET password_hash = ? WHERE id = ?", (new_hash, admin["id"]))
            conn.commit()
            conn.close()

            return self._send_json({"success": True, "message": "Admin password updated successfully!"})

        return self._send_error("API Endpoint not found", 404)

    def do_PUT(self):
        """Route PUT requests for resource updates."""
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        body = self._read_json_body()

        if body is None:
            return self._send_error("Invalid JSON body", 400)

        # Edit Product (Admin Only)
        if path.startswith("/api/products/"):
            if not self._is_admin():
                return self._send_error("Unauthorized access", 401)
            try:
                product_id = int(path.split("/api/products/")[1].split("/")[0])
            except ValueError:
                return self._send_error("Invalid product ID", 400)

            name = body.get("name", "").strip()
            category = body.get("category", "Veggies").strip()
            price = float(body.get("price", 0))
            unit = body.get("unit", "1 kg").strip()
            image_url = body.get("image_url", "").strip()
            description = body.get("description", "").strip()
            is_available = int(body.get("is_available", 1))
            is_featured = int(body.get("is_featured", 0))

            if not name or price <= 0 or not unit:
                return self._send_error("Valid name, price, and unit are required", 400)

            conn = database.get_db_connection()
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE products
                SET name = ?, category = ?, price = ?, unit = ?, image_url = ?, description = ?, is_available = ?, is_featured = ?
                WHERE id = ?
            """, (name, category, price, unit, image_url, description, is_available, is_featured, product_id))
            conn.commit()
            changes = cursor.rowcount
            conn.close()

            if changes == 0:
                return self._send_error("Product not found", 404)

            return self._send_json({"success": True, "message": "Product updated successfully"})

        return self._send_error("API Endpoint not found", 404)

    def do_PATCH(self):
        """Route PATCH requests for partial resource updates."""
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        body = self._read_json_body()

        if body is None:
            return self._send_error("Invalid JSON body", 400)

        # 1. Update Order Status (Admin Only)
        if path.startswith("/api/orders/") and path.endswith("/status"):
            if not self._is_admin():
                return self._send_error("Unauthorized access", 401)
            try:
                order_id = int(path.split("/api/orders/")[1].split("/status")[0])
            except ValueError:
                return self._send_error("Invalid order ID", 400)

            new_status = body.get("status", "").strip()
            valid_statuses = ["New", "Confirmed", "Preparing", "Out for Delivery", "Delivered", "Cancelled"]
            if new_status not in valid_statuses:
                return self._send_error(f"Invalid status. Must be one of: {', '.join(valid_statuses)}", 400)

            conn = database.get_db_connection()
            cursor = conn.cursor()
            cursor.execute("UPDATE orders SET status = ? WHERE id = ?", (new_status, order_id))
            conn.commit()
            changes = cursor.rowcount
            conn.close()

            if changes == 0:
                return self._send_error("Order not found", 404)

            return self._send_json({"success": True, "message": f"Order status updated to {new_status}"})

        # 2. Toggle Product Availability (Admin Only)
        elif path.startswith("/api/products/") and path.endswith("/toggle"):
            if not self._is_admin():
                return self._send_error("Unauthorized access", 401)
            try:
                product_id = int(path.split("/api/products/")[1].split("/toggle")[0])
            except ValueError:
                return self._send_error("Invalid product ID", 400)

            conn = database.get_db_connection()
            cursor = conn.cursor()
            cursor.execute("UPDATE products SET is_available = CASE WHEN is_available = 1 THEN 0 ELSE 1 END WHERE id = ?", (product_id,))
            conn.commit()
            changes = cursor.rowcount

            # Fetch updated state
            row = conn.execute("SELECT is_available FROM products WHERE id = ?", (product_id,)).fetchone()
            conn.close()

            if changes == 0 or not row:
                return self._send_error("Product not found", 404)

            return self._send_json({
                "success": True,
                "message": "Product availability toggled",
                "is_available": row['is_available']
            })

        return self._send_error("API Endpoint not found", 404)

    def do_DELETE(self):
        """Route DELETE requests."""
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        # Delete Product (Admin Only)
        if path.startswith("/api/products/"):
            if not self._is_admin():
                return self._send_error("Unauthorized access", 401)
            try:
                product_id = int(path.split("/api/products/")[1].split("/")[0])
            except ValueError:
                return self._send_error("Invalid product ID", 400)

            conn = database.get_db_connection()
            cursor = conn.cursor()
            cursor.execute("DELETE FROM products WHERE id = ?", (product_id,))
            conn.commit()
            changes = cursor.rowcount
            conn.close()

            if changes == 0:
                return self._send_error("Product not found", 404)

            return self._send_json({"success": True, "message": "Product deleted successfully"})

        return self._send_error("API Endpoint not found", 404)

    def _serve_static(self, path):
        """Serve frontend static files from the ./public directory."""
        public_dir = os.path.join(os.path.dirname(__file__), "public")
        
        # Default route mappings
        if path == "/" or path == "":
            file_path = os.path.join(public_dir, "index.html")
        else:
            # Strip leading slash
            clean_path = path.lstrip("/")
            file_path = os.path.join(public_dir, clean_path)

            # If path without extension exists with .html (e.g. /products -> /products.html)
            if not os.path.exists(file_path) and os.path.exists(file_path + ".html"):
                file_path = file_path + ".html"

        # Security check: prevent directory traversal
        abs_file_path = os.path.abspath(file_path)
        abs_public_dir = os.path.abspath(public_dir)
        if not abs_file_path.startswith(abs_public_dir):
            self.send_response(403)
            self.end_headers()
            self.wfile.write(b"403 Forbidden")
            return

        if os.path.exists(abs_file_path) and not os.path.isdir(abs_file_path):
            mime_type, _ = mimetypes.guess_type(abs_file_path)
            if not mime_type:
                mime_type = "application/octet-stream"
            if mime_type.startswith("text/") or mime_type in ["application/javascript", "application/json"]:
                mime_type += "; charset=utf-8"

            try:
                with open(abs_file_path, "rb") as f:
                    content = f.read()
                self.send_response(200)
                self.send_header("Content-Type", mime_type)
                self.send_header("Content-Length", str(len(content)))
                self.end_headers()
                self.wfile.write(content)
            except Exception as e:
                self.send_response(500)
                self.end_headers()
                self.wfile.write(f"500 Internal Server Error: {str(e)}".encode('utf-8'))
        else:
            self.send_response(404)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(b"<h1>404 Not Found</h1><p>The requested page or resource could not be found.</p><p><a href='/'>Go to Homepage</a></p>")


def run_server():
    """Initialize database and start the HTTP server."""
    database.init_database()
    
    server_address = (config.HOST, config.PORT)
    httpd = socketserver.TCPServer(server_address, OrganicFreshHandler)
    httpd.allow_reuse_address = True

    print("\n========================================================")
    print(f"  * {config.STORE_NAME} - Organic Vegetable Store")
    print(f"  * Server running at: http://localhost:{config.PORT}")
    print(f"  * Customer Store:    http://localhost:{config.PORT}/")
    print(f"  * Admin Dashboard:   http://localhost:{config.PORT}/admin.html")
    print(f"  * Default Admin:     username: {config.DEFAULT_ADMIN_USERNAME} | password: {config.DEFAULT_ADMIN_PASSWORD}")
    print("========================================================\n")

    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down server...")
        httpd.server_close()

if __name__ == "__main__":
    run_server()
