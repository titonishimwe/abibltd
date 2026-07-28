"""
Passenger / cPanel WSGI entry point for Afrinnovator (Setup Python App).

In cPanel → Setup Python App:
  Application startup file: passenger_wsgi.py
  Application entry point:  application
"""
import os
import sys

APP_DIR = os.path.dirname(os.path.abspath(__file__))
if APP_DIR not in sys.path:
    sys.path.insert(0, APP_DIR)

# Load .env if present (optional; prefer Environment Variables in Setup Python App)
try:
    from dotenv import load_dotenv
    load_dotenv(os.path.join(APP_DIR, '.env'))
except ImportError:
    pass

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'abibltd.settings')

from django.core.wsgi import get_wsgi_application

application = get_wsgi_application()
