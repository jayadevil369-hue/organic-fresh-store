# 🌿 Organic Fresh — Full-Stack E-Commerce Website & Admin System

A modern, responsive full-stack e-commerce web platform for an **organic fresh vegetable business**. Built with clean HTML5/CSS3/JavaScript frontend and a robust Python backend with SQLite database persistence, REST API routes, and instant WhatsApp ordering.

---

## 🌟 Key Features

* **🌾 Customer Storefront**:
  * **Home Page**: Hero banner with organic visuals, value propositions (100% Fresh, Organic, Fast Delivery, Quality Guaranteed), and featured harvest items.
  * **Dynamic Catalog**: Filter by category (*Daily Essentials, Leafy Greens, Veggies, Roots & Tubers, Herbs & Chillies*), live keyword search, and price/alphabetical sorting.
  * **Interactive Shopping Cart**: Quantity increment/decrement, line subtotals, dynamic free delivery progress bar, and local storage persistence.
  * **Express Checkout & WhatsApp Ordering**: Form validation, automatic SQLite database persistence, and one-click formatted WhatsApp order dispatch to the store owner with complete item breakdowns and totals.
  * **About & Contact Pages**: Farm-to-table story, quality standards, business details, working inquiry form, and Google Maps embed.

* **🔐 Business Admin Dashboard**:
  * **Authentication**: Secure admin login (`admin` / `admin123`).
  * **Analytics & Stats**: Live summary of Total Revenue, Total Orders, Pending Deliveries, and Active Catalog items.
  * **Order Management**: Search, filter by status (*New, Confirmed, Preparing, Out for Delivery, Delivered, Cancelled*), view order details, update status, and direct WhatsApp customer messaging.
  * **Product Management (CRUD)**: Add new vegetables, edit prices/units, upload/change image URLs, toggle stock availability, and delete items.

---

## 📁 Project Architecture & Folder Breakdown

```
organic-fresh-store/
│
├── app.py                 # Flask production entrypoint (python app.py)
├── server.py              # Zero-dependency standard Python HTTP server (python server.py)
├── requirements.txt       # Production Python dependencies (Flask, Flask-Cors, gunicorn)
├── Procfile               # Cloud deployment process file (Render, Railway, Heroku)
├── Dockerfile             # Docker container definition
├── .env.example           # Environment variables configuration template
├── .gitignore             # Git ignore patterns
│
├── backend/               # ⚙️ MODULAR BACKEND APPLICATION
│   ├── app.py             # Flask App factory, CORS & static file router
│   ├── config.py          # Store settings & environment variable resolver
│   ├── database.py        # SQLite schema creation, migrations & seed data
│   └── routes/            # REST API Controllers
│       ├── products.py    # Public catalog & Admin Product CRUD endpoints
│       ├── orders.py      # Checkout submission, WhatsApp builder & order status
│       ├── admin.py       # Admin authentication, session check & dashboard metrics
│       └── contact.py     # Customer inquiries & public configuration
│
├── data/
│   └── organic_fresh.db   # SQLite database file (created automatically on startup)
│
├── public/                # 🎨 FRONTEND CLIENT FILES
│   ├── index.html         # Homepage (Hero, Featured Vegetables, Benefits, Reviews)
│   ├── products.html      # Catalog Page (Category filters, search, sorting)
│   ├── cart.html          # Dedicated Cart Page with Free Shipping progress
│   ├── checkout.html      # Checkout Form & WhatsApp order generator
│   ├── about.html         # Farm story, quality promises & organic practices
│   ├── contact.html       # Contact cards, maps embed, and customer contact form
│   ├── admin.html         # Admin Dashboard (Orders, Products, Inquiries & Stats)
│   │
│   ├── css/
│   │   ├── style.css      # Design system, CSS variables, components & cart drawer
│   │   ├── responsive.css # Mobile/Tablet/Desktop responsive breakpoints
│   │   └── admin.css      # Admin dashboard styles, data tables & modals
│   │
│   └── js/
│       ├── app.js         # Shared cart engine, drawer sync, toasts & config loader
│       ├── products.js    # Catalog loader, search/category filtering & card renderer
│       ├── checkout.js    # Validation, database order submission & WhatsApp redirect
│       └── admin.js       # Admin authentication, order workflows & product CRUD
│
└── verify_app.py          # Automated verification test suite
```

---

## 🚀 How to Run the Website Locally

You have **two convenient ways** to start the backend:

### Option A: Standard Flask Backend (Recommended)
```powershell
cd C:\Users\equity\.gemini\antigravity\scratch\organic-fresh-store
python app.py
```

### Option B: Zero-Dependency Server (No pip install needed)
```powershell
python server.py
```

Both start the full website on **[http://localhost:8000](http://localhost:8000)**!

---

## 🌐 Complete REST API Reference

| Method | Endpoint | Description | Auth Required |
| :--- | :--- | :--- | :---: |
| `GET` | `/api/config` | Get public store details, currency & delivery rules | No |
| `GET` | `/api/products` | Get active vegetables (`?category=...&search=...`) | No |
| `POST` | `/api/orders` | Place customer order & generate WhatsApp link | No |
| `POST` | `/api/contact` | Submit contact form inquiry | No |
| `POST` | `/api/admin/login` | Authenticate admin username & password | No |
| `GET` | `/api/admin/verify` | Verify active admin session token | Yes (Admin) |
| `GET` | `/api/admin/stats` | Get KPI metrics (revenue, order counts) | Yes (Admin) |
| `GET` | `/api/admin/logout` | Invalidate admin token | Yes (Admin) |
| `GET` | `/api/products/all` | Get all catalog products including out-of-stock | Yes (Admin) |
| `POST` | `/api/products` | Create a new vegetable product | Yes (Admin) |
| `PUT` | `/api/products/<id>` | Update vegetable price, unit, image, or details | Yes (Admin) |
| `PATCH`| `/api/products/<id>/toggle` | Toggle in-stock / out-of-stock status | Yes (Admin) |
| `DELETE`| `/api/products/<id>` | Remove vegetable product from catalog | Yes (Admin) |
| `GET` | `/api/orders` | List customer orders (`?status=...&search=...`) | Yes (Admin) |
| `GET` | `/api/orders/<id>` | Get single order details with itemized rows | Yes (Admin) |
| `PATCH`| `/api/orders/<id>/status` | Update order status (Confirmed, Delivered, etc.) | Yes (Admin) |
| `GET` | `/api/contacts` | View customer message inquiries | Yes (Admin) |

---

## 🔐 How to Access the Admin Panel

1. Go to [http://localhost:8000/admin.html](http://localhost:8000/admin.html)
2. Enter default credentials:
   * **Username**: `admin`
   * **Password**: `admin123`

---

## ☁️ How to Deploy Online (Free on Render.com)

1. Push this folder to your GitHub account:
   ```powershell
   git init
   git add .
   git commit -m "Full-stack organic fresh store"
   git branch -M main
   git remote add origin https://github.com/<YOUR_USER>/organic-fresh-store.git
   git push -u origin main
   ```
2. Log in to [Render.com](https://render.com) and click **"New Web Service"**.
3. Select your repository.
4. Set:
   * **Language**: `Python 3`
   * **Build Command**: `pip install -r requirements.txt`
   * **Start Command**: `python app.py`
5. Click **"Deploy"**. Your live URL (e.g. `https://organic-fresh.onrender.com`) will be active in seconds!
