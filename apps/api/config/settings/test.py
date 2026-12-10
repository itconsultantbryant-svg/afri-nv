"""Test settings for Novixa."""

from __future__ import annotations

from .base import *  # noqa: F403

DEBUG = False
SECRET_KEY = "test-secret-key-not-for-production"
BILLING_STUB_ENABLED = True

PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.MD5PasswordHasher",
]

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": ":memory:",
    }
}

CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "novixa-test",
    }
}

DATABASES["default"]["ATOMIC_REQUESTS"] = False
CELERY_TASK_ALWAYS_EAGER = True
CELERY_TASK_EAGER_PROPAGATES = True
CELERY_BROKER_URL = "memory://"
CELERY_RESULT_BACKEND = "cache+memory://"

EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"

# Disable whitenoise manifest for tests
STORAGES = {
    "default": {
        "BACKEND": "django.core.files.storage.FileSystemStorage",
    },
    "staticfiles": {
        "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage",
    },
}

# Skip OpenAI calls in tests
OPENAI_API_KEY = ""
AI_PROVIDER = "openai"
MUSE_SPARK_API_KEY = ""
MUSE_SPARK_SELF_HOSTED = False
MUSE_SPARK_BASE_URL = ""
EMBEDDING_DIMENSIONS = 1536
