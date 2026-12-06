import os
import sys
from pathlib import Path
import dj_database_url
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env", override=False)
def env_bool(name, default=False):
    return os.environ.get(name, str(default)).lower() in {"1", "true", "yes", "on"}

# A missed production environment variable must never expose Django debug pages.
DEBUG = env_bool("DJANGO_DEBUG", "test" in sys.argv)
SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "unsafe-local-development-key")
if not DEBUG and SECRET_KEY == "unsafe-local-development-key":
    raise RuntimeError("Set DJANGO_SECRET_KEY before running Django in production.")

ALLOWED_HOSTS = [host.strip() for host in os.environ.get(
    "DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1,.up.railway.app"
).split(",") if host.strip()]
CSRF_TRUSTED_ORIGINS = [origin.strip() for origin in os.environ.get(
    "DJANGO_CSRF_TRUSTED_ORIGINS", ""
).split(",") if origin.strip()]
INSTALLED_APPS = [
    "django.contrib.admin", "django.contrib.auth", "django.contrib.contenttypes",
    "django.contrib.sessions", "django.contrib.messages", "django.contrib.staticfiles",
    "rest_framework", "store",
]
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware", "whitenoise.middleware.WhiteNoiseMiddleware", "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware", "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware", "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "store.middleware.BrowserSecurityHeadersMiddleware",
]
ROOT_URLCONF = "config.urls"
TEMPLATES = [{"BACKEND": "django.template.backends.django.DjangoTemplates", "DIRS": [], "APP_DIRS": True,
              "OPTIONS": {"context_processors": ["django.template.context_processors.request", "django.contrib.auth.context_processors.auth", "django.contrib.messages.context_processors.messages", "store.context_processors.storefront_coupon"]}}]
WSGI_APPLICATION = "config.wsgi.application"
# Local development uses SQLite. Render supplies DATABASE_URL for managed PostgreSQL.
# DATA_DIR is used only for user-uploaded media in production.
DATA_DIR = Path(os.environ.get("DATA_DIR", BASE_DIR))
# Do not create DATA_DIR while importing settings.  Render runs management
# commands during its build phase, but persistent disks are mounted only when
# the deployed service starts; attempting to create /var/data in the build
# container fails with a read-only-filesystem error.  FileSystemStorage creates
# MEDIA_ROOT when an upload is saved, after the disk is mounted at runtime.
DATABASE_URL = os.environ.get("DATABASE_URL")
ALLOW_EPHEMERAL_SQLITE = env_bool("DJANGO_ALLOW_EPHEMERAL_SQLITE", False)
if not DATABASE_URL and not DEBUG and not ALLOW_EPHEMERAL_SQLITE:
    raise RuntimeError("DATABASE_URL is required when DJANGO_DEBUG=False. Configure a Render PostgreSQL database before deploying.")
DATABASES = {
    "default": dj_database_url.config(conn_max_age=600, conn_health_checks=True)
    if DATABASE_URL else {"ENGINE": "django.db.backends.sqlite3", "NAME": DATA_DIR / "db.sqlite3"}
}
LANGUAGE_CODE = "en-us"
TIME_ZONE = "Asia/Kolkata"
USE_I18N = True
USE_TZ = True
STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
# Django 5 requires an explicit default storage entry whenever STORAGES is
# configured. Product/admin image uploads use this backend and MEDIA_ROOT.
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"},
}
MEDIA_URL = "/media/"
MEDIA_ROOT = DATA_DIR / "media"

if not DEBUG:
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SECURE_SSL_REDIRECT = env_bool("DJANGO_SECURE_SSL_REDIRECT", True)
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    CSRF_COOKIE_SAMESITE = "Lax"
    SECURE_CONTENT_TYPE_NOSNIFF = True
    SECURE_REFERRER_POLICY = "same-origin"
    SECURE_HSTS_SECONDS = 31536000
    SECURE_HSTS_INCLUDE_SUBDOMAINS = False
    SECURE_HSTS_PRELOAD = False
    X_FRAME_OPTIONS = "DENY"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
LOGIN_URL = "login"
LOGIN_REDIRECT_URL = "account"
LOGOUT_REDIRECT_URL = "home"

# ZeptoMail uses HTTPS, including on Render Free. Leave unset to disable sending.
ZEPTOMAIL_API_URL = os.environ.get("ZEPTOMAIL_API_URL", "").strip()
ZEPTOMAIL_API_KEY = os.environ.get("ZEPTOMAIL_API_KEY", "").strip()
DEFAULT_FROM_EMAIL = os.environ.get("DEFAULT_FROM_EMAIL", "hdcare@harvisdelights.com")
SELLER_NOTIFICATION_EMAIL = os.environ.get("SELLER_NOTIFICATION_EMAIL", "hdcare@harvisdelights.com")
# This address is shown to customers in order-status emails. Keep it separate
# from the internal recipient for seller notifications.
CUSTOMER_SUPPORT_EMAIL = os.environ.get("CUSTOMER_SUPPORT_EMAIL", "hdcare@harvisdelights.com")
# Public, customer-facing Indian support number. Keep this separately
# configurable from email addresses used for delivery notifications.
CUSTOMER_SUPPORT_PHONE = os.environ.get("CUSTOMER_SUPPORT_PHONE", "6309605933").strip()
PUBLIC_SITE_URL = os.environ.get("PUBLIC_SITE_URL", "").rstrip("/")
EMAIL_BACKEND = "store.services.zeptomail.ZeptoMailBackend"
PASSWORD_RESET_TIMEOUT = 3600
RAZORPAY_KEY_ID = os.environ.get("RAZORPAY_KEY_ID", "").strip()
RAZORPAY_KEY_SECRET = os.environ.get("RAZORPAY_KEY_SECRET", "").strip()
RAZORPAY_WEBHOOK_SECRET = os.environ.get("RAZORPAY_WEBHOOK_SECRET", "").strip()
RAZORPAY_MODE = os.environ.get("RAZORPAY_MODE", "test").strip().lower()
RAZORPAY_LIVE_ENABLED = env_bool("RAZORPAY_LIVE_ENABLED", False)

# Render collects stdout/stderr. Keep request tracebacks available in its logs
# when DEBUG is disabled, without exposing them to customers.
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {
        "console": {"class": "logging.StreamHandler"},
    },
    "loggers": {
        "django.request": {"handlers": ["console"], "level": "ERROR", "propagate": False},
    },
}
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]
