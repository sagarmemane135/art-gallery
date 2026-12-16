"""Base Django settings for Art Gallery.

Environment-specific settings live in `config.settings.dev` and `config.settings.prod`.
"""
import os
from pathlib import Path

from django.templatetags.static import static
from django.urls import reverse_lazy
from dotenv import load_dotenv

# src/ directory and repository root
BASE_DIR = Path(__file__).resolve().parent.parent.parent
REPO_ROOT = BASE_DIR.parent

load_dotenv(REPO_ROOT / ".env")

INSTALLED_APPS = [
    # Django Unfold must be loaded before django.contrib.admin
    "unfold",
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # Project apps
    "apps.core",
    "apps.accounts",
    "apps.catalog",
    "apps.inventory",
    "apps.wishlist",
    "apps.orders",
    "apps.payments",
    "apps.store_settings",
    "apps.analytics",
    "apps.notifications",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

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
                "apps.store_settings.context_processors.store_settings",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

# Database (D-021: SQLite initially; keep ORM portable for future PostgreSQL migration)
_sqlite_path = Path(os.environ.get("DJANGO_SQLITE_PATH", "db.sqlite3"))
if not _sqlite_path.is_absolute():
    _sqlite_path = REPO_ROOT / _sqlite_path

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": _sqlite_path,
    }
}

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = os.environ.get("DJANGO_TIME_ZONE", "Asia/Kolkata")
USE_I18N = True
USE_TZ = True

# Static and Media files (D-022: local folder media storage initially)
STATIC_URL = "/static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
_static_root = Path(os.environ.get("DJANGO_STATIC_ROOT", "staticfiles"))
STATIC_ROOT = _static_root if _static_root.is_absolute() else REPO_ROOT / _static_root

MEDIA_URL = "/media/"
_media_root = Path(os.environ.get("DJANGO_MEDIA_ROOT", "media"))
MEDIA_ROOT = _media_root if _media_root.is_absolute() else REPO_ROOT / _media_root

# Product image upload limits (FR-032, FR-037, NFR-003, D-026)
PRODUCT_IMAGE_MAX_BYTES = int(os.environ.get("DJANGO_PRODUCT_IMAGE_MAX_BYTES", str(8 * 1024 * 1024)))
PRODUCT_IMAGE_MAX_WIDTH = int(os.environ.get("DJANGO_PRODUCT_IMAGE_MAX_WIDTH", "6000"))
PRODUCT_IMAGE_MAX_HEIGHT = int(os.environ.get("DJANGO_PRODUCT_IMAGE_MAX_HEIGHT", "6000"))
PRODUCT_IMAGE_ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP"}

# Customisation reference image upload limits (D-032, FR-041, NFR-003)
CUSTOMISATION_IMAGE_MAX_BYTES = int(
    os.environ.get("DJANGO_CUSTOMISATION_IMAGE_MAX_BYTES", str(5 * 1024 * 1024))
)
CUSTOMISATION_IMAGE_MAX_WIDTH = int(os.environ.get("DJANGO_CUSTOMISATION_IMAGE_MAX_WIDTH", "4000"))
CUSTOMISATION_IMAGE_MAX_HEIGHT = int(os.environ.get("DJANGO_CUSTOMISATION_IMAGE_MAX_HEIGHT", "4000"))

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

AUTH_USER_MODEL = "accounts.User"
LOGIN_URL = "accounts:login"
LOGIN_REDIRECT_URL = "accounts:profile"
LOGOUT_REDIRECT_URL = "core:home"

DEFAULT_FROM_EMAIL = os.environ.get("DJANGO_DEFAULT_FROM_EMAIL", "no-reply@artgallery.local")
EMAIL_VERIFICATION_TIMEOUT_SECONDS = int(
    os.environ.get("DJANGO_EMAIL_VERIFICATION_TIMEOUT_SECONDS", "86400")
)
DISPOSABLE_EMAIL_EXTRA_DOMAINS = [
    d.strip().lower()
    for d in os.environ.get("DJANGO_DISPOSABLE_EMAIL_EXTRA_DOMAINS", "").split(",")
    if d.strip()
]

CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "art-gallery-default-cache",
    }
}

# Baseline security headers and cookies
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SAMESITE = "Lax"
X_FRAME_OPTIONS = "DENY"
SECURE_CONTENT_TYPE_NOSNIFF = True

# Django Unfold configuration (D-023; light green & white palette per UI/UX guidelines)
UNFOLD = {
    "SITE_TITLE": "Art Gallery Admin",
    "SITE_HEADER": "Art Gallery",
    "SITE_SUBHEADER": "Creator Studio",
    "THEME": "light",
    "DASHBOARD_CALLBACK": "apps.analytics.dashboard.studio_dashboard_callback",
    "SITE_FAVICONS": [
        {
            "rel": "manifest",
            "href": lambda request: "/admin-manifest.webmanifest",
        },
        {
            "rel": "apple-touch-icon",
            "sizes": "180x180",
            "href": lambda request: static("icons/apple-touch-icon.png"),
        },
        {
            "rel": "icon",
            "sizes": "192x192",
            "type": "image/png",
            "href": lambda request: static("icons/icon-192.png"),
        },
    ],
    "STYLES": [
        lambda request: static("css/admin-mobile.css"),
    ],
    "SCRIPTS": [
        lambda request: static("js/pwa-register.js"),
        lambda request: static("js/admin-mobile.js"),
    ],
    "COLORS": {
        "primary": {
            "50": "240 253 244",
            "100": "220 252 231",
            "200": "187 247 208",
            "300": "134 239 172",
            "400": "74 222 128",
            "500": "34 197 94",
            "600": "22 163 74",
            "700": "21 128 61",
            "800": "22 101 52",
            "900": "20 83 45",
            "950": "5 46 22",
        },
    },
    "SIDEBAR": {
        "show_search": True,
        "show_all_applications": False,
        "navigation": [
            {
                "title": "Catalogue",
                "items": [
                    {
                        "title": "Categories",
                        "icon": "category",
                        "link": reverse_lazy("admin:catalog_category_changelist"),
                    },
                    {
                        "title": "Products",
                        "icon": "palette",
                        "link": reverse_lazy("admin:catalog_product_changelist"),
                    },
                    {
                        "title": "Price Audit Log",
                        "icon": "history",
                        "link": reverse_lazy("admin:catalog_catalogpriceauditlog_changelist"),
                    },
                ],
            },
            {
                "title": "Inventory",
                "items": [
                    {
                        "title": "Stock Levels",
                        "icon": "inventory_2",
                        "link": reverse_lazy("admin:inventory_inventoryitem_changelist"),
                    },
                    {
                        "title": "Stock Movements",
                        "icon": "swap_vert",
                        "link": reverse_lazy("admin:inventory_stockmovement_changelist"),
                    },
                ],
            },
            {
                "title": "Orders",
                "items": [
                    {
                        "title": "Orders & Quotes",
                        "icon": "receipt_long",
                        "link": reverse_lazy("admin:orders_order_changelist"),
                    },
                    {
                        "title": "Customisation Requests",
                        "icon": "brush",
                        "link": reverse_lazy("admin:orders_customisationrequest_changelist"),
                    },
                    {
                        "title": "Order Prep Bags",
                        "icon": "shopping_bag",
                        "link": reverse_lazy("admin:orders_orderprepitem_changelist"),
                    },
                    {
                        "title": "Notification Logs",
                        "icon": "notifications",
                        "link": reverse_lazy("admin:notifications_notificationlog_changelist"),
                    },
                ],
            },
            {
                "title": "Payments",
                "items": [
                    {
                        "title": "Payment Submissions",
                        "icon": "payments",
                        "link": reverse_lazy("admin:payments_paymentsubmission_changelist"),
                    },
                    {
                        "title": "Payment Instructions",
                        "icon": "account_balance",
                        "link": reverse_lazy("admin:payments_paymentinstruction_changelist"),
                    },
                    {
                        "title": "Payment Audit Log",
                        "icon": "fact_check",
                        "link": reverse_lazy("admin:payments_paymentinstructionauditlog_changelist"),
                    },
                ],
            },
            {
                "title": "Analytics",
                "items": [
                    {
                        "title": "Creator Dashboard",
                        "icon": "monitoring",
                        "link": reverse_lazy("analytics:dashboard"),
                    },
                ],
            },
            {
                "title": "Store Settings",
                "items": [
                    {
                        "title": "Store Profile & WhatsApp",
                        "icon": "storefront",
                        "link": reverse_lazy("admin:store_settings_storeprofilesettings_changelist"),
                    },
                    {
                        "title": "Tax & Invoice Settings",
                        "icon": "receipt",
                        "link": reverse_lazy("admin:store_settings_taxinvoicesettings_changelist"),
                    },
                    {
                        "title": "Tax Settings Audit Log",
                        "icon": "policy",
                        "link": reverse_lazy("admin:store_settings_taxinvoicesettingsauditlog_changelist"),
                    },
                ],
            },
            {
                "title": "Customers",
                "items": [
                    {
                        "title": "Users",
                        "icon": "group",
                        "link": reverse_lazy("admin:accounts_user_changelist"),
                    },
                    {
                        "title": "Customer Profiles",
                        "icon": "badge",
                        "link": reverse_lazy("admin:accounts_customerprofile_changelist"),
                    },
                    {
                        "title": "Delivery Addresses",
                        "icon": "location_on",
                        "link": reverse_lazy("admin:accounts_customeraddress_changelist"),
                    },
                    {
                        "title": "Wishlists",
                        "icon": "favorite",
                        "link": reverse_lazy("admin:wishlist_wishlistitem_changelist"),
                    },
                ],
            },
        ],
    },
}
