"""Base Django settings for Novixa."""

from __future__ import annotations

import os
from datetime import timedelta
from pathlib import Path

import environ
import structlog

BASE_DIR = Path(__file__).resolve().parent.parent.parent

env = environ.Env(
    DEBUG=(bool, False),
    ALLOWED_HOSTS=(list, ["localhost", "127.0.0.1"]),
    CORS_ALLOWED_ORIGINS=(list, []),
    CSRF_TRUSTED_ORIGINS=(list, []),
    JWT_ACCESS_TOKEN_LIFETIME_MINUTES=(int, 30),
    JWT_REFRESH_TOKEN_LIFETIME_DAYS=(int, 7),
    EMBEDDING_DIMENSIONS=(int, 1536),
    USE_S3=(bool, False),
    RENDER=(bool, False),
    WEB_CONCURRENCY=(int, 2),
    GUNICORN_TIMEOUT=(int, 120),
)

# Load .env from monorepo root or local api directory
_env_file = BASE_DIR.parent.parent / ".env"
if _env_file.exists():
    environ.Env.read_env(_env_file)
elif (BASE_DIR / ".env").exists():
    environ.Env.read_env(BASE_DIR / ".env")

SECRET_KEY = env("SECRET_KEY", default="insecure-dev-secret-key-change-me")
DEBUG = env.bool("DEBUG", default=False)
# Vercel sets VERCEL=1 on every deployment. Serverless mode disables Redis-only
# dependencies (cache, Celery broker) that are not available in a function.
SERVERLESS = env.bool("SERVERLESS", default=bool(os.environ.get("VERCEL")))
ALLOWED_HOSTS = env.list("ALLOWED_HOSTS", default=["localhost", "127.0.0.1"])
# Render injects this for every web service; health checks use the public hostname.
_render_hostname = env("RENDER_EXTERNAL_HOSTNAME", default="")
if _render_hostname and _render_hostname not in ALLOWED_HOSTS:
    ALLOWED_HOSTS.append(_render_hostname)
if SERVERLESS:
    # Vercel deployment/preview domains and custom production domains.
    for _vercel_host in (
        env("VERCEL_URL", default=""),
        env("VERCEL_BRANCH_URL", default=""),
        env("VERCEL_PROJECT_PRODUCTION_URL", default=""),
    ):
        if _vercel_host and _vercel_host not in ALLOWED_HOSTS:
            ALLOWED_HOSTS.append(_vercel_host)
    if ".vercel.app" not in ALLOWED_HOSTS:
        ALLOWED_HOSTS.append(".vercel.app")

DJANGO_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
]

THIRD_PARTY_APPS = [
    "rest_framework",
    "rest_framework_simplejwt",
    "rest_framework_simplejwt.token_blacklist",
    "corsheaders",
    "django_filters",
    "drf_spectacular",
    "django_celery_beat",
    "django_celery_results",
]

LOCAL_APPS = [
    "apps.core",
    "apps.accounts",
    "apps.organizations",
    "apps.workflows",
    "apps.automations",
    "apps.ai_engine",
    "apps.dashboard",
    "apps.assistant",
    "apps.knowledge",
    "apps.crm",
    "apps.finance",
    "apps.support",
    "apps.marketing",
    "apps.documents",
    "apps.exports",
    "apps.email",
    "apps.reports",
    "apps.meetings",
    "apps.agents",
    "apps.billing",
    "apps.analytics",
    "apps.security",
    "apps.platform_admin",
    "apps.developer",
    "apps.hr",
    "apps.projects",
    "apps.procurement",
    "apps.compliance",
    "apps.integrations",
    "apps.operations",
    "apps.approvals",
    "apps.communications",
]

INSTALLED_APPS = DJANGO_APPS + THIRD_PARTY_APPS + LOCAL_APPS

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

# ---------------------------------------------------------------------------
# Database (PostgreSQL + pgvector)
# ---------------------------------------------------------------------------
DATABASES = {
    "default": env.db(
        "DATABASE_URL",
        default="postgresql://novixa:novixa_dev_password@localhost:5432/novixa",
    )
}
DATABASES["default"]["ATOMIC_REQUESTS"] = True
# The knowledge/AI migrations cast embedding columns to pgvector's native
# `vector` type whenever the extension is available (Neon has it). The model
# must therefore also use VectorField, otherwise inserts send jsonb and fail
# with "column embedding is of type vector but expression is of type jsonb".
# Set PGVECTOR_EXTENSION_ENABLED=False on PostgreSQL without pgvector.
PGVECTOR_EXTENSION_ENABLED = env.bool(
    "PGVECTOR_EXTENSION_ENABLED",
    default="postgresql" in (DATABASES["default"].get("ENGINE", "") or ""),
)
DATABASES["default"]["CONN_MAX_AGE"] = env.int("CONN_MAX_AGE", default=60)
DATABASES["default"]["OPTIONS"] = {"connect_timeout": 10}
if SERVERLESS:
    # Functions are short-lived and may open many connections; rely on Neon's
    # pooler (use the -pooler host for DATABASE_URL) and never hold connections.
    DATABASES["default"]["CONN_MAX_AGE"] = 0
    DATABASES["default"]["DISABLE_SERVER_SIDE_CURSORS"] = True
    _db_options = dict(DATABASES["default"].get("OPTIONS") or {})
    _db_options.setdefault("sslmode", "require")
    DATABASES["default"]["OPTIONS"] = _db_options

# ---------------------------------------------------------------------------
# Auth
# ---------------------------------------------------------------------------
AUTH_USER_MODEL = "accounts.User"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# ---------------------------------------------------------------------------
# Internationalization
# ---------------------------------------------------------------------------
LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

# ---------------------------------------------------------------------------
# Static / Media
# ---------------------------------------------------------------------------
STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_DIRS: list[Path] = []
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage",
    },
}

USE_S3 = env.bool("USE_S3", default=False)
if USE_S3:
    INSTALLED_APPS = [*INSTALLED_APPS, "storages"]
    STORAGES["default"] = {"BACKEND": "storages.backends.s3.S3Storage"}
    AWS_ACCESS_KEY_ID = env("AWS_ACCESS_KEY_ID", default="")
    AWS_SECRET_ACCESS_KEY = env("AWS_SECRET_ACCESS_KEY", default="")
    AWS_STORAGE_BUCKET_NAME = env("AWS_STORAGE_BUCKET_NAME", default="")
    AWS_S3_REGION_NAME = env("AWS_S3_REGION_NAME", default="us-east-1")
    AWS_S3_ENDPOINT_URL = env("AWS_S3_ENDPOINT_URL", default="") or None
    AWS_S3_CUSTOM_DOMAIN = env("AWS_S3_CUSTOM_DOMAIN", default="") or None
    AWS_DEFAULT_ACL = None
    AWS_QUERYSTRING_AUTH = env.bool("AWS_QUERYSTRING_AUTH", default=False)
    AWS_S3_FILE_OVERWRITE = False

MEDIA_URL = "/media/"
# Serverless filesystems are read-only outside /tmp; default local media there
# so uploads (e.g. organization logos) succeed during the request. Configure
# S3 (USE_S3=True) for durable media.
MEDIA_ROOT = Path(
    env(
        "MEDIA_ROOT",
        default="/tmp/novixa-media" if SERVERLESS else str(BASE_DIR / "media"),
    )
)

# Directory used by `manage.py backup_database` / run_database_backup.
BACKUP_DIR = env("BACKUP_DIR", default=str(BASE_DIR / "backups"))

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# ---------------------------------------------------------------------------
# CORS / CSRF
# ---------------------------------------------------------------------------
FRONTEND_URL = env("FRONTEND_URL", default="http://localhost:3000").rstrip("/")

CORS_ALLOWED_ORIGINS = env.list(
    "CORS_ALLOWED_ORIGINS",
    default=["http://localhost:3000", "http://127.0.0.1:3000"],
)
# Blank Render sync:false env vars become [] and must not wipe defaults.
if not CORS_ALLOWED_ORIGINS:
    CORS_ALLOWED_ORIGINS = ["http://localhost:3000", "http://127.0.0.1:3000"]
if FRONTEND_URL and FRONTEND_URL not in CORS_ALLOWED_ORIGINS:
    CORS_ALLOWED_ORIGINS.append(FRONTEND_URL)

CORS_ALLOW_CREDENTIALS = True
CORS_ALLOW_HEADERS = [
    "accept",
    "authorization",
    "content-type",
    "origin",
    "user-agent",
    "x-csrftoken",
    "x-requested-with",
]

CSRF_TRUSTED_ORIGINS = env.list(
    "CSRF_TRUSTED_ORIGINS",
    default=["http://localhost:3000", "http://127.0.0.1:3000"],
)
if not CSRF_TRUSTED_ORIGINS:
    CSRF_TRUSTED_ORIGINS = ["http://localhost:3000", "http://127.0.0.1:3000"]
if FRONTEND_URL and FRONTEND_URL not in CSRF_TRUSTED_ORIGINS:
    CSRF_TRUSTED_ORIGINS.append(FRONTEND_URL)

# ---------------------------------------------------------------------------
# Cache
# ---------------------------------------------------------------------------
if SERVERLESS:
    # No Redis in a Vercel Function: use per-instance memory.
    CACHES = {
        "default": {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
            "LOCATION": "novixa-locmem",
            "TIMEOUT": 60 * 15,
        }
    }
else:
    CACHES = {
        "default": {
            "BACKEND": "django.core.cache.backends.redis.RedisCache",
            "LOCATION": env("CACHE_URL", default="redis://localhost:6379/3"),
            "KEY_PREFIX": "novixa",
            "TIMEOUT": 60 * 15,
        }
    }

# ---------------------------------------------------------------------------
# Celery
# ---------------------------------------------------------------------------
CELERY_BROKER_URL = env("CELERY_BROKER_URL", default="redis://localhost:6379/1")
CELERY_RESULT_BACKEND = env("CELERY_RESULT_BACKEND", default="redis://localhost:6379/2")
CELERY_ACCEPT_CONTENT = ["json"]
CELERY_TASK_SERIALIZER = "json"
CELERY_RESULT_SERIALIZER = "json"
CELERY_TIMEZONE = TIME_ZONE
CELERY_TASK_TRACK_STARTED = True
CELERY_TASK_TIME_LIMIT = 30 * 60
CELERY_RESULT_EXTENDED = True
CELERY_BEAT_SCHEDULER = "django_celery_beat.schedulers:DatabaseScheduler"
if SERVERLESS:
    # No worker or broker in serverless mode; run tasks inline in the request.
    CELERY_TASK_ALWAYS_EAGER = True
    CELERY_TASK_EAGER_PROPAGATES = False
    CELERY_BROKER_URL = "memory://"
    CELERY_RESULT_BACKEND = "cache+memory://"

# ---------------------------------------------------------------------------
# Django REST Framework
# ---------------------------------------------------------------------------
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "infrastructure.authentication.OnboardingJWTAuthentication",
    ),
    "DEFAULT_PERMISSION_CLASSES": ("rest_framework.permissions.IsAuthenticated",),
    "DEFAULT_FILTER_BACKENDS": (
        "django_filters.rest_framework.DjangoFilterBackend",
        "rest_framework.filters.SearchFilter",
        "rest_framework.filters.OrderingFilter",
    ),
    "DEFAULT_PAGINATION_CLASS": "apps.core.interfaces.api.pagination.StandardResultsSetPagination",
    "PAGE_SIZE": 20,
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "DEFAULT_RENDERER_CLASSES": ("rest_framework.renderers.JSONRenderer",),
    "DEFAULT_PARSER_CLASSES": (
        "rest_framework.parsers.JSONParser",
        "rest_framework.parsers.FormParser",
        "rest_framework.parsers.MultiPartParser",
    ),
    "EXCEPTION_HANDLER": "apps.core.interfaces.api.exception_handler.custom_exception_handler",
    "DATETIME_FORMAT": "%Y-%m-%dT%H:%M:%S.%fZ",
}

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(
        minutes=env.int("JWT_ACCESS_TOKEN_LIFETIME_MINUTES", default=30)
    ),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=env.int("JWT_REFRESH_TOKEN_LIFETIME_DAYS", default=7)),
    "ROTATE_REFRESH_TOKENS": True,
    "BLACKLIST_AFTER_ROTATION": True,
    "UPDATE_LAST_LOGIN": True,
    "ALGORITHM": "HS256",
    "SIGNING_KEY": env("JWT_SIGNING_KEY", default=SECRET_KEY),
    "AUTH_HEADER_TYPES": ("Bearer",),
    "USER_ID_FIELD": "id",
    "USER_ID_CLAIM": "user_id",
}

# Google OAuth (web client). The browser sends a one-time authorization code;
# the API exchanges it with PKCE and verifies Google's ID token server-side.
GOOGLE_OAUTH_CLIENT_ID = env("GOOGLE_OAUTH_CLIENT_ID", default="") or env(
    "GOOGLE_CLIENT_ID", default=""
)
GOOGLE_OAUTH_CLIENT_IDS = [
    client_id.strip()
    for client_id in [
        *env.list("GOOGLE_OAUTH_CLIENT_IDS", default=[]),
        *env.list("GOOGLE_CLIENT_IDS", default=[]),
    ]
    if client_id.strip()
]
if GOOGLE_OAUTH_CLIENT_ID and GOOGLE_OAUTH_CLIENT_ID not in GOOGLE_OAUTH_CLIENT_IDS:
    GOOGLE_OAUTH_CLIENT_IDS.append(GOOGLE_OAUTH_CLIENT_ID)
GOOGLE_OAUTH_CLIENT_SECRET = env("GOOGLE_OAUTH_CLIENT_SECRET", default="") or env(
    "GOOGLE_CLIENT_SECRET", default=""
)

# Google Workspace OAuth client for Calendar/Meet and Gmail (falls back to the
# sign-in client when a separate one is not configured).
GOOGLE_CALENDAR_CLIENT_ID = env("GOOGLE_CALENDAR_CLIENT_ID", default=GOOGLE_OAUTH_CLIENT_ID)
GOOGLE_CALENDAR_CLIENT_SECRET = env(
    "GOOGLE_CALENDAR_CLIENT_SECRET", default=GOOGLE_OAUTH_CLIENT_SECRET
)

SPECTACULAR_SETTINGS = {
    "TITLE": "Novixa API",
    "DESCRIPTION": "AI Business Operating System — REST API",
    "VERSION": "1.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
    "COMPONENT_SPLIT_REQUEST": True,
    "SCHEMA_PATH_PREFIX": "/api/v1",
}

# ---------------------------------------------------------------------------
# AI / Embeddings
# ---------------------------------------------------------------------------
OPENAI_API_KEY = env("OPENAI_API_KEY", default="") or env("LLM_API_KEY", default="")
# Optional OpenAI-compatible gateway (auto-set for OpenRouter sk-or-* keys)
OPENAI_BASE_URL = env("OPENAI_BASE_URL", default="")
ANTHROPIC_API_KEY = env("ANTHROPIC_API_KEY", default="")
# Kept for backwards compatibility; the endpoint above is what is used.
AI_PROVIDER = env("AI_PROVIDER", default="openai")
AI_DEFAULT_PROVIDER = env("AI_DEFAULT_PROVIDER", default="openai")
# OpenRouter model ids (e.g. meta/muse-ember-1.1:free).
AI_DEFAULT_MODEL = env("AI_DEFAULT_MODEL", default="nvidia/nemotron-3.5-super-vl:free")
# Fallback chat models tried in rotation when the primary is unavailable
# (rate-limited, down, or returns no visible text). Order matters.
AI_FALLBACK_MODELS = env.list(
    "AI_FALLBACK_MODELS",
    default=[
        "prime-intellect/intellect-4:free",
        "google/gemma-4-31b-it:free",
        "google/gemma-4-26b-a4b-it:free",
        "nvidia/nemotron-3-ultra-550b-a55b:free",
        "recursive/flint-v1.1:free",
    ],
)
# Voice: speech-to-text and text-to-speech models, tried in order until one
# succeeds (OpenRouter audio endpoints).
AUDIO_TRANSCRIPTION_MODELS = env.list(
    "AUDIO_TRANSCRIPTION_MODELS", default=["fish-audio/transcribe-2-pro:free"]
)
AUDIO_SPEECH_MODELS = env.list("AUDIO_SPEECH_MODELS", default=["fish-audio/s3-pro:free"])
AUDIO_REQUEST_TIMEOUT = env.int("AUDIO_REQUEST_TIMEOUT", default=25)
# OpenRouter image model used by the Creative Studio (needs paid credits).
AI_IMAGE_MODEL = env("AI_IMAGE_MODEL", default="tencent/hy-image-v3.5-preview")

# Cap completion size so low-credit OpenRouter accounts are not blocked by model max (e.g. 16384).
# Reasoning models share this budget with visible text, so keep room for both.
AI_MAX_TOKENS = env.int("AI_MAX_TOKENS", default=3000)
# Reasoning effort for models that support it (OpenRouter): minimal/low/medium/high.
AI_REASONING_EFFORT = env("AI_REASONING_EFFORT", default="low")
# Keep AI requests inside the serverless function limit instead of timing out.
AI_REQUEST_TIMEOUT = env.int("AI_REQUEST_TIMEOUT", default=30)
AI_TOTAL_TIMEOUT_SECONDS = env.int("AI_TOTAL_TIMEOUT_SECONDS", default=45)
AI_MAX_RETRIES = env.int("AI_MAX_RETRIES", default=0)
# Global caps (0 = use each plan's allowance). They can only lower a plan limit.
AI_MONTHLY_TOKEN_LIMIT = env.int("AI_MONTHLY_TOKEN_LIMIT", default=0)
AI_DAILY_TOKEN_LIMIT = env.int("AI_DAILY_TOKEN_LIMIT", default=0)
# Free org plan: monthly AI request cap and short completion budget
FREE_AI_REQUEST_LIMIT = env.int("FREE_AI_REQUEST_LIMIT", default=5)
FREE_AI_MAX_TOKENS = env.int("FREE_AI_MAX_TOKENS", default=180)
TRIAL_AI_REQUEST_LIMIT = env.int("TRIAL_AI_REQUEST_LIMIT", default=100)
EMBEDDING_MODEL = env("EMBEDDING_MODEL", default="text-embedding-3-small")
EMBEDDING_DIMENSIONS = env.int("EMBEDDING_DIMENSIONS", default=1536)

# ---------------------------------------------------------------------------
# Email
# ---------------------------------------------------------------------------
EMAIL_BACKEND = env(
    "EMAIL_BACKEND",
    default="django.core.mail.backends.console.EmailBackend",
)
EMAIL_HOST = env("EMAIL_HOST", default="localhost")
EMAIL_PORT = env.int("EMAIL_PORT", default=587)
EMAIL_HOST_USER = env("EMAIL_HOST_USER", default="")
EMAIL_HOST_PASSWORD = env("EMAIL_HOST_PASSWORD", default="")
EMAIL_USE_TLS = env.bool("EMAIL_USE_TLS", default=True)
DEFAULT_FROM_EMAIL = env("DEFAULT_FROM_EMAIL", default="noreply@novixa.ai")

# ---------------------------------------------------------------------------
# Logging (structlog)
# ---------------------------------------------------------------------------
LOG_LEVEL = env("LOG_LEVEL", default="INFO")

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "json": {
            "()": structlog.stdlib.ProcessorFormatter,
            "processor": structlog.processors.JSONRenderer(),
        },
        "console": {
            "()": structlog.stdlib.ProcessorFormatter,
            "processor": structlog.dev.ConsoleRenderer(),
        },
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "console",
        },
    },
    "root": {
        "handlers": ["console"],
        "level": LOG_LEVEL,
    },
    "loggers": {
        "django": {"handlers": ["console"], "level": LOG_LEVEL, "propagate": False},
        "celery": {"handlers": ["console"], "level": LOG_LEVEL, "propagate": False},
        "apps": {"handlers": ["console"], "level": LOG_LEVEL, "propagate": False},
    },
}

structlog.configure(
    processors=[
        structlog.contextvars.merge_contextvars,
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.UnicodeDecoder(),
        structlog.stdlib.ProcessorFormatter.wrap_for_formatter,
    ],
    logger_factory=structlog.stdlib.LoggerFactory(),
    wrapper_class=structlog.stdlib.BoundLogger,
    cache_logger_on_first_use=True,
)

# ---------------------------------------------------------------------------
# Misc
# ---------------------------------------------------------------------------
SENTRY_DSN = env("SENTRY_DSN", default="")
SENTRY_ENVIRONMENT = env("SENTRY_ENVIRONMENT", default="development")
REDIS_URL = env("REDIS_URL", default="redis://localhost:6379/0")

# Manual mobile-money payment instructions (interim until card processor is live)
MTN_MOMO_NUMBER = env("MTN_MOMO_NUMBER", default="")
MTN_MOMO_ACCOUNT_NAME = env("MTN_MOMO_ACCOUNT_NAME", default="Novixa")
ORANGE_MONEY_NUMBER = env("ORANGE_MONEY_NUMBER", default="")
ORANGE_MONEY_ACCOUNT_NAME = env("ORANGE_MONEY_ACCOUNT_NAME", default="Novixa")
# Payments are USD-only (plan prices and manual MoMo/Orange requests).
MANUAL_PAYMENT_CURRENCY = env("MANUAL_PAYMENT_CURRENCY", default="usd").lower()
if MANUAL_PAYMENT_CURRENCY != "usd":
    MANUAL_PAYMENT_CURRENCY = "usd"

# Card processor (Dodo) — empty key keeps local stub checkout + auto-charge.
DODO_API_KEY = env("DODO_API_KEY", default="")
DODO_WEBHOOK_SECRET = env("DODO_WEBHOOK_SECRET", default="")
DODO_ENVIRONMENT = env("DODO_ENVIRONMENT", default="live_mode")
BILLING_STUB_ENABLED = env.bool("BILLING_STUB_ENABLED", default=DEBUG)
DODO_PRODUCT_STARTER = env("DODO_PRODUCT_STARTER", default="")
DODO_PRODUCT_PRO = env("DODO_PRODUCT_PRO", default=env("DODO_PRODUCT_GROWTH", default=""))
DODO_PRODUCT_BUSINESS = env("DODO_PRODUCT_BUSINESS", default=env("DODO_PRODUCT_SCALE", default=""))

# WinAggregator (Winlib) payments: MTN MoMo, Orange Money, and cards in Liberia.
WINLIB_API_KEY = env("WINLIB_API_KEY", default="")
WINLIB_BASE_URL = env("WINLIB_BASE_URL", default="https://winaggregator.com/api/v1")
WINLIB_WEBHOOK_SECRET = env("WINLIB_WEBHOOK_SECRET", default="")
WINLIB_TIMEOUT = env.int("WINLIB_TIMEOUT", default=20)
# Admin gets an SMS for every new signup (empty disables).
ADMIN_NOTIFICATION_PHONE = env("ADMIN_NOTIFICATION_PHONE", default="0775592486")
# Sender ID shown on SMS (1-10 ASCII letters/digits; empty uses the configured one).
WINLIB_SMS_SENDER_ID = env("WINLIB_SMS_SENDER_ID", default="")

# Phone OTP sign-in. Codes are hashed, expire quickly, and are rate limited.
OTP_CODE_TTL_SECONDS = env.int("OTP_CODE_TTL_SECONDS", default=600)
OTP_MAX_ATTEMPTS = env.int("OTP_MAX_ATTEMPTS", default=5)
OTP_RESEND_COOLDOWN_SECONDS = env.int("OTP_RESEND_COOLDOWN_SECONDS", default=60)
OTP_SEND_LIMIT = env.int("OTP_SEND_LIMIT", default=3)
OTP_SEND_WINDOW_SECONDS = env.int("OTP_SEND_WINDOW_SECONDS", default=900)

# Free trial policy. New workspaces get 30 days of full access; after the trial
# ends, access continues on a paid plan. Card capture is opt-in so the public
# site only says "No card required" when the billing flow can start cardless.
TRIAL_DAYS = env.int("TRIAL_DAYS", default=30)
TRIAL_REQUIRES_CARD = env.bool("TRIAL_REQUIRES_CARD", default=False)
# Days a past-due subscription keeps access while renewal payment is resolved.
BILLING_GRACE_PERIOD_DAYS = env.int("BILLING_GRACE_PERIOD_DAYS", default=7)

# Team invitation links (hashed tokens, single use, email-bound).
INVITATION_EXPIRY_DAYS = env.int("INVITATION_EXPIRY_DAYS", default=7)

# Vercel Cron (or any external scheduler) authenticates with
# `Authorization: Bearer <CRON_SECRET>`. Empty disables the endpoint.
CRON_SECRET = env("CRON_SECRET", default="")

# Where assisted-setup requests are announced (leave empty to persist only).
SETUP_NOTIFICATION_EMAIL = env("SETUP_NOTIFICATION_EMAIL", default="")

# First-party, PII-free product analytics for the public site.
PUBLIC_ANALYTICS_ENABLED = env.bool("PUBLIC_ANALYTICS_ENABLED", default=True)
PUBLIC_ANALYTICS_SALT = env("PUBLIC_ANALYTICS_SALT", default="novixa-public")

# Meta Graph / WhatsApp Cloud publishing.
META_GRAPH_ACCESS_TOKEN = env("META_GRAPH_ACCESS_TOKEN", default="")
META_GRAPH_VERSION = env("META_GRAPH_VERSION", default="v27.0")
META_WHATSAPP_PHONE_NUMBER_ID = env("META_WHATSAPP_PHONE_NUMBER_ID", default="")
META_WHATSAPP_DEFAULT_TO = env("META_WHATSAPP_DEFAULT_TO", default="")
# Meta app OAuth ("Connect Meta / WhatsApp"). Create an app at
# developers.facebook.com with Facebook Login + WhatsApp products and set the
# redirect URI to <FRONTEND_URL>/marketing/callback (or override below).
META_APP_ID = env("META_APP_ID", default="")
META_APP_SECRET = env("META_APP_SECRET", default="")
META_CONFIG_ID = env("META_CONFIG_ID", default="")
META_OAUTH_REDIRECT_URI = env("META_OAUTH_REDIRECT_URI", default="")
META_OAUTH_SCOPES = env("META_OAUTH_SCOPES", default="")

# Process knowledge uploads in-request unless a Celery worker is always running.
KNOWLEDGE_PROCESS_INLINE = env.bool("KNOWLEDGE_PROCESS_INLINE", default=True)
REPORTS_PROCESS_INLINE = env.bool("REPORTS_PROCESS_INLINE", default=True)
