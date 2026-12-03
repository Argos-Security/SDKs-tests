"""Minimal Django settings for the Argos integration demo.

The only Argos-specific lines are ``ARGOS_API_KEY`` / ``ARGOS_BASE_URL`` and
the first entry in ``MIDDLEWARE``.
"""

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = "argos-integration-demo-not-a-secret"
DEBUG = False
ALLOWED_HOSTS = ["*"]

INSTALLED_APPS = [
    "django.contrib.contenttypes",
    "django.contrib.staticfiles",
    "todo",
]

MIDDLEWARE = [
    # Argos must be first so it sees every request before Django consumes it.
    "argos.middleware.django.DjangoMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "django.middleware.common.CommonMiddleware",
]

ROOT_URLCONF = "todo_project.urls"
WSGI_APPLICATION = "todo_project.wsgi.application"

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}

LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True
STATIC_URL = "/static/"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# ── Argos ────────────────────────────────────────────────────────────────
ARGOS_API_KEY = os.environ.get(
    "ARGOS_API_KEY", "argus_env_f52569707c0778c53a85203022e59a95"
)
ARGOS_BASE_URL = os.environ.get("ARGOS_BASE_URL", "https://api.argossecops.com")
ARGOS_MODE = "sync"
