from datetime import timedelta
from pathlib import Path
from typing import Any

from corsheaders.defaults import default_headers
from dotenv import load_dotenv

from shopdjango.env import env_bool, env_int, env_list, env_required

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR.parent / ".env")

DEBUG = env_bool("DEBUG")

SECRET_KEY = env_required(
    "SECRET_KEY", debug=DEBUG, debug_default="insecure-development-only-key"
)

ALLOWED_HOSTS = [
    host.strip()
    for host in env_required(
        "ALLOWED_HOSTS", debug=DEBUG, debug_default="localhost,127.0.0.1,0.0.0.0"
    ).split(",")
]

FRONTEND_URL = env_required(
    "FRONTEND_URL", debug=DEBUG, debug_default="http://localhost:3000"
)

AUTHENTICATION_BACKENDS = [
    "django.contrib.auth.backends.ModelBackend",
    "allauth.account.auth_backends.AuthenticationBackend",
]

DJANGO_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "whitenoise.runserver_nostatic",
    "django.contrib.staticfiles",
    "django.contrib.sites",
]

THIRD_PARTY_APPS = [
    "rest_framework",
    "drf_spectacular",
    "django_filters",
    "allauth",
    "allauth.account",
    "allauth.socialaccount",
    "allauth.headless",
    "corsheaders",
]

LOCAL_APPS = [
    "apps.profile",
    "apps.geographic",
    "apps.catalog",
    "apps.checkout",
]

INSTALLED_APPS = DJANGO_APPS + THIRD_PARTY_APPS + LOCAL_APPS

MIDDLEWARE = [
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "allauth.account.middleware.AccountMiddleware",
]

ROOT_URLCONF = "shopdjango.urls"
WSGI_APPLICATION = "shopdjango.wsgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

DATABASES: dict[str, dict[str, Any]] = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": env_required("POSTGRES_DB", debug=DEBUG, debug_default="shopdjango"),
        "USER": env_required("POSTGRES_USER", debug=DEBUG, debug_default="admin"),
        "PASSWORD": env_required(
            "POSTGRES_PASSWORD", debug=DEBUG, debug_default="secret"
        ),
        "HOST": env_required("POSTGRES_HOST", debug=DEBUG, debug_default="localhost"),
        "PORT": env_int("POSTGRES_PORT", 5432),
        "CONN_MAX_AGE": env_int("POSTGRES_CONN_MAX_AGE", 60),
        "CONN_HEALTH_CHECKS": True,
    }
}

CACHES: dict[str, dict[str, Any]] = {
    "default": {
        "BACKEND": "django.core.cache.backends.redis.RedisCache",
        "LOCATION": env_required(
            "CACHE_URL", debug=DEBUG, debug_default="redis://localhost:6379/2"
        ),
    }
}

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": f"django.contrib.auth.password_validation.{name}"}
    for name in (
        "UserAttributeSimilarityValidator",
        "MinimumLengthValidator",
        "CommonPasswordValidator",
        "NumericPasswordValidator",
    )
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
SITE_ID = 1

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
MEDIA_URL = "/media/"

AWS_ACCESS_KEY_ID = env_required(
    "AWS_ACCESS_KEY_ID", debug=DEBUG, debug_default="development"
)
AWS_SECRET_ACCESS_KEY = env_required(
    "AWS_SECRET_ACCESS_KEY", debug=DEBUG, debug_default="development-secret"
)
AWS_STORAGE_BUCKET_NAME = env_required(
    "AWS_STORAGE_BUCKET_NAME", debug=DEBUG, debug_default="product-images"
)
AWS_S3_ENDPOINT_URL = env_required(
    "AWS_S3_ENDPOINT_URL", debug=DEBUG, debug_default="http://localhost:9000"
)
MEDIA_PUBLIC_ENDPOINT_URL = env_required(
    "MEDIA_PUBLIC_ENDPOINT_URL", debug=DEBUG, debug_default="http://localhost:9000"
)
AWS_S3_REGION_NAME = env_required(
    "AWS_S3_REGION_NAME", debug=DEBUG, debug_default="us-east-1"
)
AWS_S3_SIGNATURE_VERSION = "s3v4"
AWS_S3_ADDRESSING_STYLE = "path"
AWS_S3_FILE_OVERWRITE = False
AWS_DEFAULT_ACL = None
AWS_QUERYSTRING_AUTH = True
AWS_QUERYSTRING_EXPIRE = 3600
AWS_S3_OBJECT_PARAMETERS = {"CacheControl": "max-age=86400"}

STORAGES = {
    "default": {"BACKEND": "storages.backends.s3boto3.S3Boto3Storage"},
    "staticfiles": {
        "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"
        if DEBUG
        else "whitenoise.storage.CompressedManifestStaticFilesStorage"
    },
}

PRODUCT_IMAGE_MAX_BYTES = 10 * 1024 * 1024
PRODUCT_IMAGE_MAX_PIXELS = 40_000_000
PRODUCT_IMAGE_MAX_PER_PRODUCT = 20
DATA_UPLOAD_MAX_MEMORY_SIZE = 2 * 1024 * 1024

TRUSTED_PROXY_COUNT = env_int("TRUSTED_PROXY_COUNT", 0)
ALLAUTH_TRUSTED_PROXY_COUNT = TRUSTED_PROXY_COUNT

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "shopdjango.authentication.SessionTokenAuthentication",
        "rest_framework.authentication.SessionAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
    "DEFAULT_PARSER_CLASSES": [
        "rest_framework.parsers.JSONParser",
        "rest_framework.parsers.MultiPartParser",
        "rest_framework.parsers.FormParser",
    ],
    "DEFAULT_PAGINATION_CLASS": "shopdjango.pagination.StandardPagination",
    "PAGE_SIZE": 10,
    "DEFAULT_THROTTLE_CLASSES": [
        "rest_framework.throttling.AnonRateThrottle",
        "rest_framework.throttling.UserRateThrottle",
        "rest_framework.throttling.ScopedRateThrottle",
    ],
    "DEFAULT_THROTTLE_RATES": {
        "anon": "100/hour",
        "user": "5000/hour",
        "coupon": "30/hour",
        "checkout": "120/hour",
        "export": "60/hour",
    },
    "NUM_PROXIES": TRUSTED_PROXY_COUNT,
    "EXCEPTION_HANDLER": "shopdjango.exceptions.exception_handler",
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
}

SPECTACULAR_SETTINGS = {
    "TITLE": "ShopDjango API",
    "DESCRIPTION": "API for ShopDjango project",
    "VERSION": "2.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
    "SERVE_PERMISSIONS": [
        "rest_framework.permissions.AllowAny"
        if DEBUG
        else "apps.profile.permissions.IsStaffRole"
    ],
    "COMPONENT_SPLIT_REQUEST": True,
    "EXTERNAL_DOCS": {
        "description": "AllAuth API specification",
        "url": "/_allauth/openapi.html",
    },
    "ENUM_NAME_OVERRIDES": {
        "CartStatusEnum": "apps.checkout.models.cart.Cart.CartStatus",
        "OrderStatusEnum": "apps.checkout.models.order.Order.OrderStatus",
        "PaymentStatusEnum": "apps.checkout.models.payment.Payment.PaymentStatus",
        "NotificationStatusEnum": (
            "apps.catalog.models.notification.NotificationHistory.DeliveryStatus"
        ),
    },
}

HEADLESS_ONLY = True
HEADLESS_FRONTEND_URLS = {
    "account_confirm_email": f"{FRONTEND_URL}/account/verify-email/{{key}}",
    "account_reset_password": f"{FRONTEND_URL}/account/password/reset",
    "account_reset_password_from_key": (
        f"{FRONTEND_URL}/account/password/reset/key/{{key}}"
    ),
    "account_signup": f"{FRONTEND_URL}/account/signup",
    "socialaccount_login_error": f"{FRONTEND_URL}/account/provider/callback",
}
HEADLESS_SPECIFICATION_TEMPLATE_NAME = "headless/spec/swagger_cdn.html"
HEADLESS_SERVE_SPECIFICATION = DEBUG
SOCIALACCOUNT_PROVIDERS: dict[str, Any] = {}
ACCOUNT_SIGNUP_FIELDS = ["email*", "password1*", "password2*"]
ACCOUNT_LOGIN_METHODS = {"email"}
ACCOUNT_EMAIL_VERIFICATION = "none"

# The console backend would write password reset links to the production log.
EMAIL_BACKEND = (
    "django.core.mail.backends.console.EmailBackend"
    if DEBUG
    else "django.core.mail.backends.dummy.EmailBackend"
)

CORS_ALLOWED_ORIGINS = env_list(
    "CORS_ALLOWED_ORIGINS",
    ["http://localhost:3000", "http://127.0.0.1:3000"] if DEBUG else [FRONTEND_URL],
)
CORS_ALLOW_HEADERS = (
    *default_headers,
    "x-session-token",
    "x-email-verification-key",
    "x-password-reset-key",
)
CORS_ALLOW_CREDENTIALS = True
CSRF_TRUSTED_ORIGINS = env_list(
    "CSRF_TRUSTED_ORIGINS",
    ["http://localhost:8000", *CORS_ALLOWED_ORIGINS] if DEBUG else CORS_ALLOWED_ORIGINS,
)

SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "same-origin"
X_FRAME_OPTIONS = "DENY"
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_DOMAIN = env_list("CSRF_COOKIE_DOMAIN", [""])[0] or None

if not DEBUG:
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_SSL_REDIRECT = env_bool("SECURE_SSL_REDIRECT", True)
    SECURE_REDIRECT_EXEMPT = [r"^healthz$", r"^readyz$"]
    SECURE_HSTS_SECONDS = env_int("SECURE_HSTS_SECONDS", 31_536_000)
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = True
    if TRUSTED_PROXY_COUNT > 0:
        SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

SHOP_CURRENCY = "usd"
MINIMUM_CHARGE_CENTS = 50
CHECKOUT_RESERVATION = timedelta(minutes=env_int("CHECKOUT_RESERVATION_MINUTES", 30))
STRIPE_SECRET_KEY = env_required(
    "STRIPE_SECRET_KEY", debug=DEBUG, debug_default="sk_test_not_configured"
)
STRIPE_WEBHOOK_SECRET = env_required(
    "STRIPE_WEBHOOK_SECRET", debug=DEBUG, debug_default=""
)

CELERY_BROKER_URL = env_required(
    "CELERY_BROKER_URL", debug=DEBUG, debug_default="redis://localhost:6379/0"
)
CELERY_TASK_IGNORE_RESULT = True
CELERY_ACCEPT_CONTENT = ["json"]
CELERY_TASK_SERIALIZER = "json"
CELERY_TIMEZONE = "UTC"
CELERY_TASK_ACKS_LATE = True
CELERY_TASK_REJECT_ON_WORKER_LOST = True
CELERY_WORKER_PREFETCH_MULTIPLIER = 1
CELERY_TASK_SOFT_TIME_LIMIT = 120
CELERY_TASK_TIME_LIMIT = 150
CELERY_BROKER_CONNECTION_RETRY_ON_STARTUP = True
CELERY_BROKER_TRANSPORT_OPTIONS = {"socket_timeout": 5, "socket_connect_timeout": 5}
CELERY_BEAT_SCHEDULE = {
    "settle-expired-checkouts": {
        "task": "checkout.settle_expired_checkouts",
        "schedule": timedelta(minutes=1),
    },
    "retry-refunds": {
        "task": "checkout.retry_refunds",
        "schedule": timedelta(minutes=5),
    },
    "create-missing-invoices": {
        "task": "checkout.create_missing_invoices",
        "schedule": timedelta(minutes=5),
    },
    "announce-started-sales": {
        "task": "catalog.announce_started_sales",
        "schedule": timedelta(minutes=5),
    },
}

SIMULATOR_PUSH_RELAY_URL = env_list("SIMULATOR_PUSH_RELAY_URL", [""])[0]
SIMULATOR_PUSH_RELAY_TOKEN = env_list("SIMULATOR_PUSH_RELAY_TOKEN", [""])[0]

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "standard": {"format": "%(asctime)s %(levelname)s %(name)s %(message)s"}
    },
    "handlers": {
        "console": {"class": "logging.StreamHandler", "formatter": "standard"}
    },
    "root": {"handlers": ["console"], "level": "INFO"},
    "loggers": {
        "django.request": {"level": "ERROR"},
        "fontTools": {"level": "WARNING"},
        "weasyprint": {"level": "ERROR"},
    },
}
