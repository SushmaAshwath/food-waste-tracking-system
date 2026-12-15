"""
WSGI Production Entry Point for Smart Food Waste Tracker
Used by Gunicorn, Waitress, or any WSGI-compliant production server.
"""
from app import create_app

app = create_app()

if __name__ == "__main__":
    app.run()
