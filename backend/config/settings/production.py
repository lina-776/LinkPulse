import os

import dj_database_url

from .base import *

DEBUG = False

# Allowed backend hostnames.
ALLOWED_HOSTS = [
    host.strip()
    for host in os.getenv("DJANGO_ALLOWED_HOSTS", "").split(",")
    if host.strip()
]

# Explicitly trusted frontend origins.
CORS_ALLOWED_ORIGINS = [
    origin.strip().rstrip("/")
    for origin in os.getenv("DJANGO_CORS_ALLOWED_ORIGINS", "").split(",")
    if origin.strip()
]

# CORS application and middleware.
INSTALLED_APPS += ["corsheaders"]

MIDDLEWARE.insert(0, "corsheaders.middleware.CorsMiddleware")

# WhiteNoise must be immediately after SecurityMiddleware.
# CorsMiddleware is at position 0, SecurityMiddleware at position 1.
MIDDLEWARE.insert(2, "whitenoise.middleware.WhiteNoiseMiddleware")

# Production PostgreSQL database.
DATABASES = {"default": dj_database_url.config(default=os.getenv("DATABASE_URL"))}

# A production secret key is mandatory.
SECRET_KEY = os.environ["DJANGO_SECRET_KEY"]

# Static files.
STATIC_URL = "/static/"
STATIC_ROOT = os.path.join(BASE_DIR, "backend", "staticfiles")

# Django 5.2 storage configuration.
STORAGES = {
    "default": {
        "BACKEND": "django.core.files.storage.FileSystemStorage",
    },
    "staticfiles": {
        "BACKEND": ("whitenoise.storage.CompressedManifestStaticFilesStorage"),
    },
}

# Trust the hosting proxy for HTTPS.
SECURE_PROXY_SSL_HEADER = (
    "HTTP_X_FORWARDED_PROTO",
    "https",
)

# HTTPS settings.
SECURE_SSL_REDIRECT = os.getenv("DJANGO_SECURE_SSL_REDIRECT", "true").lower() in (
    "true",
    "1",
    "yes",
)

SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True

# Browser security headers.
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"
X_FRAME_OPTIONS = "DENY"

# Enable HSTS only after the production HTTPS domain is confirmed.
SECURE_HSTS_SECONDS = int(os.getenv("DJANGO_SECURE_HSTS_SECONDS", "0"))
SECURE_HSTS_INCLUDE_SUBDOMAINS = False
SECURE_HSTS_PRELOAD = False

# Explicit trusted origins for CSRF protection.
CSRF_TRUSTED_ORIGINS = [
    origin.strip().rstrip("/")
    for origin in os.getenv("DJANGO_CSRF_TRUSTED_ORIGINS", "").split(",")
    if origin.strip()
]

# Password hashing.
PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.Argon2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2SHA1PasswordHasher",
]
