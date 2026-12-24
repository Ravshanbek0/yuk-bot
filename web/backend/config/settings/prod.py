from django.core.exceptions import ImproperlyConfigured

from .base import *

DEBUG = False

# The placeholder from .env.example must never reach a real deployment.
if SECRET_KEY.startswith("change-me") or len(SECRET_KEY) < 40:
    raise ImproperlyConfigured("DJANGO_SECRET_KEY is a placeholder or too short for production.")

# HTTPS-specific hardening (HSTS, secure redirects) is added with the production
# Compose file in Phase 7, where the proxy in front of the app is defined.
