"""
Flask Application Factory for Organic Fresh Store
Integrates REST API blueprints, database lifecycle, and static file serving.
"""

from flask import Flask, send_from_directory, abort
from flask_cors import CORS
import os
import sys

# Ensure UTF-8 stdout encoding for Windows console
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

from . import config, database
from .routes.products import products_bp
from .routes.orders import orders_bp
from .routes.admin import admin_bp
from .routes.contact import contact_bp

def create_app():
    """Application factory."""
    app = Flask(__name__, static_folder=config.STATIC_FOLDER)
    CORS(app)

    # Initialize Database & seed data
    database.init_database()

    # Register API Blueprints
    app.register_blueprint(products_bp)
    app.register_blueprint(orders_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(contact_bp)

    # Static frontend page routes
    @app.route("/", defaults={"path": "index.html"})
    @app.route("/<path:path>")
    def serve_frontend(path):
        # Clean path mapping (e.g. /products -> /products.html)
        target = os.path.join(app.static_folder, path)
        if not os.path.exists(target) and os.path.exists(target + ".html"):
            path = path + ".html"

        if os.path.exists(os.path.join(app.static_folder, path)):
            return send_from_directory(app.static_folder, path)
        elif os.path.exists(os.path.join(app.static_folder, "index.html")):
            return send_from_directory(app.static_folder, "index.html")
        else:
            abort(404)

    return app

app = create_app()

if __name__ == "__main__":
    print("\n========================================================")
    print(f"  * {config.STORE_NAME} - Flask Backend Server")
    print(f"  * Server running at: http://localhost:{config.PORT}")
    print(f"  * Customer Store:    http://localhost:{config.PORT}/")
    print(f"  * Admin Dashboard:   http://localhost:{config.PORT}/admin.html")
    print(f"  * Default Admin:     username: {config.DEFAULT_ADMIN_USERNAME} | password: {config.DEFAULT_ADMIN_PASSWORD}")
    print("========================================================\n")
    app.run(host=config.HOST, port=config.PORT, debug=False)
