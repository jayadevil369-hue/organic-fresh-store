"""
Automated Verification Test Suite for Organic Fresh Store
Validates database, REST API endpoints, static files, admin authentication, and order workflows.
"""

import sys
import os

# Ensure UTF-8 stdout encoding for Windows console
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding='utf-8')

import urllib.request
import urllib.parse
import json
import threading
import time

# Add store directory to sys.path
sys.path.insert(0, os.path.dirname(__file__))

import config
import database
import server

def run_tests():
    print("=" * 60)
    print(">>> STARTING ORGANIC FRESH STORE VERIFICATION TESTS")
    print("=" * 60)

    # 1. Test Database Initialization & Seeding
    print("\n[1/7] Testing SQLite database initialization & seeding...")
    database.init_database()
    conn = database.get_db_connection()
    products_count = conn.execute("SELECT COUNT(*) as c FROM products").fetchone()['c']
    admin = conn.execute("SELECT * FROM admins WHERE username = ?", (config.DEFAULT_ADMIN_USERNAME,)).fetchone()
    conn.close()

    assert products_count >= 12, f"Expected at least 12 seeded products, found {products_count}"
    assert admin is not None, "Expected default admin account to be created"
    print(f"  [OK] Database verified: {products_count} organic vegetables seeded, admin account ready.")

    # 2. Start HTTP server in a background daemon thread for testing
    print("\n[2/7] Starting test server on http://127.0.0.1:8000 ...")
    test_server = server.socketserver.TCPServer((config.HOST, config.PORT), server.OrganicFreshHandler)
    test_server.allow_reuse_address = True
    server_thread = threading.Thread(target=test_server.serve_forever, daemon=True)
    server_thread.start()
    time.sleep(0.5)
    print("  [OK] Server started successfully.")

    base_url = f"http://127.0.0.1:{config.PORT}"

    def http_req(path, method="GET", data=None, headers=None):
        if headers is None:
            headers = {}
        url = f"{base_url}{path}"
        req_data = None
        if data is not None:
            req_data = json.dumps(data).encode('utf-8')
            headers['Content-Type'] = 'application/json'
        
        req = urllib.request.Request(url, data=req_data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req) as resp:
                status = resp.status
                body = resp.read().decode('utf-8')
                try:
                    return status, json.loads(body)
                except Exception:
                    return status, body
        except urllib.error.HTTPError as e:
            body = e.read().decode('utf-8')
            try:
                return e.code, json.loads(body)
            except Exception:
                return e.code, body

    # 3. Test Config & Products GET API
    print("\n[3/7] Testing Public GET Endpoints...")
    status, config_res = http_req("/api/config")
    assert status == 200 and config_res.get("success"), "Failed /api/config"
    print(f"  [OK] /api/config returned store: {config_res.get('store_name')}, WhatsApp: {config_res.get('whatsapp')}")

    status, products_res = http_req("/api/products")
    assert status == 200 and len(products_res.get("products", [])) > 0, "Failed /api/products"
    print(f"  [OK] /api/products returned {len(products_res['products'])} active vegetables.")

    # 4. Test Customer Order Placement & WhatsApp Generation
    print("\n[4/7] Testing Customer Order Submission (Checkout flow)...")
    sample_order = {
        "customer_name": "Anita Deshmukh",
        "phone": "9876543210",
        "whatsapp_number": "9876543210",
        "address": "Flat 304, Green Meadows, Kothrud",
        "city": "Pune",
        "pincode": "411038",
        "notes": "Please call before delivery",
        "items": [
            {
                "product_id": products_res["products"][0]["id"],
                "quantity": 2
            },
            {
                "product_id": products_res["products"][1]["id"],
                "quantity": 1
            }
        ]
    }
    status, order_res = http_req("/api/orders", method="POST", data=sample_order)
    assert status == 201 and order_res.get("success"), f"Failed /api/orders: {order_res}"
    order_id = order_res["order_id"]
    order_number = order_res["order_number"]
    assert "https://wa.me/" in order_res.get("whatsapp_url", ""), "WhatsApp URL missing"
    print(f"  [OK] Order placed successfully: #{order_number} (ID: {order_id})")
    print(f"  [OK] WhatsApp Link generated: {order_res['whatsapp_url'][:60]}...")

    # 5. Test Admin Login & Session Token
    print("\n[5/7] Testing Admin Authentication...")
    login_payload = {"username": "admin", "password": "admin123"}
    status, login_res = http_req("/api/admin/login", method="POST", data=login_payload)
    assert status == 200 and login_res.get("success"), f"Admin login failed: {login_res}"
    admin_token = login_res["token"]
    auth_header = {"Authorization": f"Bearer {admin_token}"}
    print("  [OK] Admin authenticated successfully. Session token acquired.")

    # 6. Test Admin Protected Endpoints & Workflows
    print("\n[6/7] Testing Admin Operations (Stats, Orders, Product CRUD)...")
    
    # Stats
    status, stats_res = http_req("/api/admin/stats", headers=auth_header)
    assert status == 200 and stats_res["stats"]["total_orders"] >= 1, "Stats check failed"
    print(f"  [OK] Stats loaded: Total Orders = {stats_res['stats']['total_orders']}, Revenue = {stats_res['stats']['total_revenue']}")

    # Single Order View
    status, single_order_res = http_req(f"/api/orders/{order_id}", headers=auth_header)
    assert status == 200 and len(single_order_res["order"]["items"]) == 2, "Order details check failed"
    print(f"  [OK] Order #{order_number} details verified with {len(single_order_res['order']['items'])} line items.")

    # Update Status
    status, status_update_res = http_req(f"/api/orders/{order_id}/status", method="PATCH", data={"status": "Out for Delivery"}, headers=auth_header)
    assert status == 200 and status_update_res.get("success"), "Order status update failed"
    print("  [OK] Order status successfully updated to 'Out for Delivery'.")

    # Create New Product
    new_prod_payload = {
        "name": "Test Organic Zucchini",
        "category": "Veggies",
        "price": 65.0,
        "unit": "500 g",
        "image_url": "https://images.unsplash.com/photo-1540420773420-3366772f4999",
        "description": "Test farm zucchini",
        "is_available": 1,
        "is_featured": 0
    }
    status, new_prod_res = http_req("/api/products", method="POST", data=new_prod_payload, headers=auth_header)
    assert status == 201 and new_prod_res.get("success"), "Product creation failed"
    new_prod_id = new_prod_res["product_id"]
    print(f"  [OK] New product created with ID: {new_prod_id}")

    # Toggle stock
    status, toggle_res = http_req(f"/api/products/{new_prod_id}/toggle", method="PATCH", headers=auth_header)
    assert status == 200 and toggle_res["is_available"] == 0, "Stock toggle failed"
    print("  [OK] Product stock toggled to Out of Stock.")

    # Delete product
    status, del_res = http_req(f"/api/products/{new_prod_id}", method="DELETE", headers=auth_header)
    assert status == 200 and del_res.get("success"), "Product delete failed"
    print("  [OK] Test product cleaned up successfully.")

    # 7. Test Static File Serving
    print("\n[7/7] Testing Static Frontend Assets...")
    pages = ["/", "/index.html", "/products.html", "/cart.html", "/checkout.html", "/about.html", "/contact.html", "/admin.html", "/css/style.css", "/js/app.js"]
    for page in pages:
        status, content = http_req(page)
        assert status == 200, f"Static asset {page} failed with status {status}"
    print(f"  [OK] All {len(pages)} static frontend pages, scripts, and stylesheets responded with HTTP 200 OK.")

    print("\n" + "=" * 60)
    print(">>> ALL TESTS PASSED SUCCESSFULLY! STORE IS 100% OPERATIONAL.")
    print("=" * 60 + "\n")

    test_server.shutdown()
    test_server.server_close()

if __name__ == "__main__":
    run_tests()
