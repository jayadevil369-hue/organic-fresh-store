"""
Entrypoint for Organic Fresh Flask Backend Application
Run with: python app.py
"""

from backend.app import app
import backend.config as config

if __name__ == "__main__":
    print("\n========================================================")
    print(f"  * {config.STORE_NAME} - Flask Backend Server")
    print(f"  * Server running at: http://localhost:{config.PORT}")
    print(f"  * Customer Store:    http://localhost:{config.PORT}/")
    print(f"  * Admin Dashboard:   http://localhost:{config.PORT}/admin.html")
    print(f"  * Default Admin:     username: {config.DEFAULT_ADMIN_USERNAME} | password: {config.DEFAULT_ADMIN_PASSWORD}")
    print("========================================================\n")
    app.run(host=config.HOST, port=config.PORT, debug=False)
