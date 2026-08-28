"""
Product Catalog & Inventory API Routes
"""

from flask import Blueprint, request, jsonify
from .. import database
from .admin import is_authenticated_admin

products_bp = Blueprint("products_bp", __name__)

@products_bp.route("/api/products", methods=["GET"])
def get_public_products():
    category = request.args.get("category")
    search = request.args.get("search")
    featured = request.args.get("featured")

    conn = database.get_db_connection()
    query = "SELECT * FROM products WHERE is_available = 1"
    params = []

    if category and category.lower() != "all":
        query += " AND category = ?"
        params.append(category)

    if search:
        query += " AND (name LIKE ? OR description LIKE ?)"
        params.extend([f"%{search}%", f"%{search}%"])

    if featured == "1":
        query += " AND is_featured = 1"

    query += " ORDER BY is_featured DESC, id ASC"

    products = [dict(row) for row in conn.execute(query, params).fetchall()]
    conn.close()
    return jsonify({"success": True, "products": products})

@products_bp.route("/api/products/all", methods=["GET"])
def get_all_products_admin():
    if not is_authenticated_admin(request):
        return jsonify({"success": False, "error": "Unauthorized"}), 401
    
    conn = database.get_db_connection()
    products = [dict(row) for row in conn.execute("SELECT * FROM products ORDER BY id DESC").fetchall()]
    conn.close()
    return jsonify({"success": True, "products": products})

@products_bp.route("/api/products", methods=["POST"])
def create_product():
    if not is_authenticated_admin(request):
        return jsonify({"success": False, "error": "Unauthorized"}), 401

    data = request.get_json() or {}
    name = data.get("name", "").strip()
    category = data.get("category", "Veggies").strip()
    price = float(data.get("price", 0))
    unit = data.get("unit", "1 kg").strip()
    image_url = data.get("image_url", "").strip()
    description = data.get("description", "").strip()
    is_available = int(data.get("is_available", 1))
    is_featured = int(data.get("is_featured", 0))

    if not name or price <= 0 or not unit:
        return jsonify({"success": False, "error": "Valid name, price and unit are required"}), 400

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

    return jsonify({"success": True, "message": "Product created successfully", "product_id": new_id}), 201

@products_bp.route("/api/products/<int:product_id>", methods=["PUT"])
def update_product(product_id):
    if not is_authenticated_admin(request):
        return jsonify({"success": False, "error": "Unauthorized"}), 401

    data = request.get_json() or {}
    name = data.get("name", "").strip()
    category = data.get("category", "Veggies").strip()
    price = float(data.get("price", 0))
    unit = data.get("unit", "1 kg").strip()
    image_url = data.get("image_url", "").strip()
    description = data.get("description", "").strip()
    is_available = int(data.get("is_available", 1))
    is_featured = int(data.get("is_featured", 0))

    if not name or price <= 0 or not unit:
        return jsonify({"success": False, "error": "Valid name, price and unit are required"}), 400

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
        return jsonify({"success": False, "error": "Product not found"}), 404

    return jsonify({"success": True, "message": "Product updated successfully"})

@products_bp.route("/api/products/<int:product_id>/toggle", methods=["PATCH"])
def toggle_product_availability(product_id):
    if not is_authenticated_admin(request):
        return jsonify({"success": False, "error": "Unauthorized"}), 401

    conn = database.get_db_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE products SET is_available = CASE WHEN is_available = 1 THEN 0 ELSE 1 END WHERE id = ?", (product_id,))
    conn.commit()
    changes = cursor.rowcount
    row = conn.execute("SELECT is_available FROM products WHERE id = ?", (product_id,)).fetchone()
    conn.close()

    if changes == 0 or not row:
        return jsonify({"success": False, "error": "Product not found"}), 404

    return jsonify({"success": True, "message": "Availability updated", "is_available": row["is_available"]})

@products_bp.route("/api/products/<int:product_id>", methods=["DELETE"])
def delete_product(product_id):
    if not is_authenticated_admin(request):
        return jsonify({"success": False, "error": "Unauthorized"}), 401

    conn = database.get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM products WHERE id = ?", (product_id,))
    conn.commit()
    changes = cursor.rowcount
    conn.close()

    if changes == 0:
        return jsonify({"success": False, "error": "Product not found"}), 404

    return jsonify({"success": True, "message": "Product deleted successfully"})
