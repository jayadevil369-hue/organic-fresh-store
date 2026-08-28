"""
Database Manager for Organic Fresh
Handles SQLite schema creation, migrations, seed data, settings, and query utilities.
"""

import sqlite3
import os
import hashlib
import config

def get_db_connection():
    """Create and return a database connection with dictionary row formatting."""
    db_dir = os.path.dirname(config.DATABASE_PATH)
    if not os.path.exists(db_dir):
        os.makedirs(db_dir, exist_ok=True)
    
    conn = sqlite3.connect(config.DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

def hash_password(password: str) -> str:
    """Hash password using SHA-256 with a salt."""
    salt = config.ADMIN_SESSION_SECRET
    return hashlib.sha256((salt + password).encode('utf-8')).hexdigest()

def verify_password(password: str, hashed: str) -> bool:
    """Verify password against stored hash."""
    return hash_password(password) == hashed

def get_setting(key: str, default=None):
    """Retrieve a configuration value from database."""
    conn = get_db_connection()
    row = conn.execute("SELECT value FROM store_settings WHERE key = ?", (key,)).fetchone()
    conn.close()
    return row["value"] if row else default

def set_setting(key: str, value: str):
    """Save or update a configuration value in database."""
    conn = get_db_connection()
    conn.execute("INSERT INTO store_settings (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                 (key, str(value)))
    conn.commit()
    conn.close()

def get_all_settings():
    """Get all settings as a dictionary."""
    conn = get_db_connection()
    rows = conn.execute("SELECT key, value FROM store_settings").fetchall()
    conn.close()
    return {r["key"]: r["value"] for r in rows}

def init_database():
    """Initialize database tables and seed with initial catalog data if empty."""
    conn = get_db_connection()
    cursor = conn.cursor()

    # 1. Products Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS products (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        category TEXT NOT NULL DEFAULT 'Veggies',
        price REAL NOT NULL,
        unit TEXT NOT NULL DEFAULT '1 kg',
        image_url TEXT NOT NULL,
        description TEXT NOT NULL,
        is_available INTEGER NOT NULL DEFAULT 1,
        is_featured INTEGER NOT NULL DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """)

    # 2. Orders Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        order_number TEXT UNIQUE NOT NULL,
        customer_name TEXT NOT NULL,
        phone TEXT NOT NULL,
        whatsapp_number TEXT NOT NULL,
        address TEXT NOT NULL,
        city TEXT NOT NULL,
        pincode TEXT NOT NULL,
        notes TEXT DEFAULT '',
        subtotal REAL NOT NULL,
        delivery_fee REAL NOT NULL DEFAULT 0.0,
        total_amount REAL NOT NULL,
        status TEXT NOT NULL DEFAULT 'New',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """)

    # 3. Order Items Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS order_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        order_id INTEGER NOT NULL,
        product_id INTEGER,
        product_name TEXT NOT NULL,
        price REAL NOT NULL,
        unit TEXT NOT NULL,
        quantity INTEGER NOT NULL,
        line_total REAL NOT NULL,
        FOREIGN KEY (order_id) REFERENCES orders (id) ON DELETE CASCADE
    );
    """)

    # 4. Contacts Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS contacts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT NOT NULL,
        phone TEXT DEFAULT '',
        message TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """)

    # 5. Admins Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS admins (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """)

    # 6. Store Settings Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS store_settings (
        key TEXT PRIMARY KEY,
        value TEXT NOT NULL
    );
    """)

    # Seed Default Settings if empty
    cursor.execute("SELECT COUNT(*) as c FROM store_settings")
    if cursor.fetchone()["c"] == 0:
        default_settings = [
            ("store_name", config.STORE_NAME),
            ("tagline", config.TAGLINE),
            ("phone", config.BUSINESS_PHONE),
            ("whatsapp", config.WHATSAPP_NUMBER),
            ("email", config.BUSINESS_EMAIL),
            ("address", config.BUSINESS_ADDRESS),
            ("google_maps", config.GOOGLE_MAPS_EMBED_URL),
            ("currency_symbol", config.CURRENCY_SYMBOL),
            ("currency_code", config.CURRENCY_CODE),
            ("delivery_fee", str(config.DELIVERY_FEE)),
            ("free_delivery_threshold", str(config.FREE_DELIVERY_THRESHOLD)),
            ("delivery_time", config.ESTIMATED_DELIVERY_TIME)
        ]
        cursor.executemany("INSERT INTO store_settings (key, value) VALUES (?, ?)", default_settings)

    # Check and seed default admin
    cursor.execute("SELECT id FROM admins WHERE username = ?", (config.DEFAULT_ADMIN_USERNAME,))
    if not cursor.fetchone():
        admin_pass_hash = hash_password(config.DEFAULT_ADMIN_PASSWORD)
        cursor.execute("INSERT INTO admins (username, password_hash) VALUES (?, ?)",
                       (config.DEFAULT_ADMIN_USERNAME, admin_pass_hash))
        print(f"[*] Initialized default admin account: {config.DEFAULT_ADMIN_USERNAME}")

    # Check and seed initial organic vegetable products
    cursor.execute("SELECT COUNT(*) as count FROM products")
    count = cursor.fetchone()['count']

    if count == 0:
        seed_products = [
            (
                "Fresh Organic Tomato",
                "Daily Essentials",
                45.0,
                "1 kg",
                "https://images.unsplash.com/photo-1592924357228-91a4daadcfea?auto=format&fit=crop&w=600&q=80",
                "Juicy, naturally ripened farm-fresh organic tomatoes rich in Lycopene and Vitamin C. Chemical & pesticide free.",
                1,
                1
            ),
            (
                "Organic Baby Potato",
                "Roots & Tubers",
                40.0,
                "1 kg",
                "https://images.unsplash.com/photo-1518977676601-b53f82aba655?auto=format&fit=crop&w=600&q=80",
                "Naturally cultivated unpolished organic potatoes with rich earthy flavor and wholesome nutrients.",
                1,
                1
            ),
            (
                "Farm Fresh Red Onion",
                "Daily Essentials",
                35.0,
                "1 kg",
                "https://images.unsplash.com/photo-1618512496248-a07fe83aa8cb?auto=format&fit=crop&w=600&q=80",
                "Crispy, aromatic and pungent organic red onions handpicked directly from certified eco farms.",
                1,
                1
            ),
            (
                "Sweet Organic Carrot",
                "Roots & Tubers",
                55.0,
                "500 g",
                "https://images.unsplash.com/photo-1598170845058-32b9d6a5da37?auto=format&fit=crop&w=600&q=80",
                "Crunchy, vibrant orange carrots packed with Beta-Carotene and natural sweetness. Perfect for salads and juicing.",
                1,
                1
            ),
            (
                "Tender Organic Spinach (Palak)",
                "Leafy Greens",
                30.0,
                "1 bunch",
                "https://images.unsplash.com/photo-1576045057995-568f588f82fb?auto=format&fit=crop&w=600&q=80",
                "Freshly harvested emerald green spinach leaves loaded with Iron, Calcium, and essential dietary fibers.",
                1,
                1
            ),
            (
                "Crispy Green Cabbage",
                "Veggies",
                38.0,
                "1 pc (approx 700g)",
                "https://images.unsplash.com/photo-1594282486552-05b4d80fbb9f?auto=format&fit=crop&w=600&q=80",
                "Tightly wrapped, crisp pesticide-free green cabbage head. Excellent for crunchy stir-fries and fresh slaws.",
                1,
                0
            ),
            (
                "Snow White Cauliflower",
                "Veggies",
                50.0,
                "1 pc",
                "https://images.unsplash.com/photo-1568584711075-3d021a7c3ca3?auto=format&fit=crop&w=600&q=80",
                "Clean, tightly packed organic white cauliflower florets. Grown naturally without synthetic spray fertilizers.",
                1,
                1
            ),
            (
                "Glossy Purple Brinjal (Eggplant)",
                "Veggies",
                42.0,
                "500 g",
                "https://images.unsplash.com/photo-1615485290382-441e4d049cb5?auto=format&fit=crop&w=600&q=80",
                "Deep purple, tender organic eggplants with soft seeds and succulent texture for roasting and curries.",
                1,
                0
            ),
            (
                "Spicy Green Chilli",
                "Herbs & Chillies",
                20.0,
                "200 g",
                "https://images.unsplash.com/photo-1588252303782-cb80119abd6d?auto=format&fit=crop&w=600&q=80",
                "Zesty, fiery green chillies grown organically. Adds authentic aroma and hot punch to all your gourmet recipes.",
                1,
                0
            ),
            (
                "Tender French Beans",
                "Veggies",
                60.0,
                "500 g",
                "https://images.unsplash.com/photo-1557844352-761f2565b576?auto=format&fit=crop&w=600&q=80",
                "Stringless, crispy and nutrient-rich organic green beans picked at the peak of tender freshness.",
                1,
                0
            ),
            (
                "Crisp Salad Cucumber",
                "Veggies",
                35.0,
                "500 g",
                "https://images.unsplash.com/photo-1449300079323-02e209d9d3a6?auto=format&fit=crop&w=600&q=80",
                "Refreshing, ultra-hydrating organic cucumbers with thin skin and crisp refreshing crunch.",
                1,
                1
            ),
            (
                "Fresh Lady Finger (Bhindi / Okra)",
                "Veggies",
                48.0,
                "500 g",
                "https://images.unsplash.com/photo-1628771065518-0d82f1938462?auto=format&fit=crop&w=600&q=80",
                "Tender, slender green okras freshly picked with zero chemicals. Cooks quickly into delightful crispy dishes.",
                1,
                1
            ),
            (
                "Green Bell Pepper (Capsicum)",
                "Veggies",
                55.0,
                "500 g",
                "https://images.unsplash.com/photo-1563565375-f3fdfdbefa83?auto=format&fit=crop&w=600&q=80",
                "Thick, crunchy and sweet organic green bell peppers. Ideal for stir-fries, pizzas, and fajitas.",
                1,
                0
            ),
            (
                "Fresh Green Broccoli",
                "Veggies",
                75.0,
                "1 pc (approx 400g)",
                "https://images.unsplash.com/photo-1459411621453-7b03977f4bfc?auto=format&fit=crop&w=600&q=80",
                "Superfood crown packed with potent antioxidants, Vitamin K, and high fiber. Organically nourished.",
                1,
                1
            ),
            (
                "Aromatic Fresh Mint (Pudina)",
                "Herbs & Chillies",
                15.0,
                "1 bunch",
                "https://images.unsplash.com/photo-1608686207856-001b95cf60ca?auto=format&fit=crop&w=600&q=80",
                "Intensely fragrant organic mint leaves. Perfect for refreshing chutneys, herbal teas, and summer coolers.",
                1,
                0
            ),
            (
                "Earthy Organic Ginger (Adrak)",
                "Roots & Tubers",
                40.0,
                "250 g",
                "https://images.unsplash.com/photo-1615485290382-441e4d049cb5?auto=format&fit=crop&w=600&q=80",
                "Fiery, aromatic fresh ginger root loaded with natural gingerol for immune boosting teas and dishes.",
                1,
                0
            )
        ]

        cursor.executemany("""
        INSERT INTO products (name, category, price, unit, image_url, description, is_available, is_featured)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, seed_products)
        print(f"[*] Seeded {len(seed_products)} initial organic vegetable products into database.")

    conn.commit()
    conn.close()

if __name__ == "__main__":
    init_database()
    print("Database initialized successfully.")
