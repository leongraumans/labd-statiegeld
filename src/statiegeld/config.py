import os
import secrets

ADMIN_USERNAME = os.environ.get("ADMIN_USERNAME", "")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "")
# Admin auth is optional: when no credentials are configured, login is skipped.
ADMIN_AUTH_ENABLED = bool(ADMIN_USERNAME and ADMIN_PASSWORD)
SECRET_KEY = os.environ.get("SECRET_KEY", secrets.token_hex(32))
API_KEY = os.environ.get("API_KEY", "statiegeld-scanner")
