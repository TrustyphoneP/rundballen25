"""
rundballen25 – Django Settings
Umgebungsabhängige Konfiguration via .env (django-environ)
"""
from pathlib import Path
from datetime import timedelta

import environ

BASE_DIR = Path(__file__).resolve().parent.parent

env = environ.Env(
    DEBUG=(bool, False),
    ALLOWED_HOSTS=(list, ["localhost", "127.0.0.1", "192.168.2.34"]),
)
environ.Env.read_env(BASE_DIR / ".env")

SECRET_KEY = env("SECRET_KEY")
DEBUG = env("DEBUG")
# Rezept-App: liefert nginx selbst aus, nur /accounts/ kommt von hier
KH_HOST = "kh.rundballen24.de"
# Rollen mit Zugang, z. B. KH_ROLLEN=admin,leitung,kitchen in der .env. Leer = alle Benutzer.
KH_ROLLEN = env.list("KH_ROLLEN", default=[])

ALLOWED_HOSTS = [*env("ALLOWED_HOSTS"), KH_HOST]

CSRF_TRUSTED_ORIGINS = [
    "https://rundballen24.de",
    "https://www.rundballen24.de",
    f"https://{KH_HOST}",
]

# ---------------------------------------------------------------------------
# Apps
# ---------------------------------------------------------------------------
INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "rest_framework_simplejwt",
    "corsheaders",
    "apps.mobile_api",
    "apps.mobil",
    "apps.riddle",

    # Third-party
    "channels",
    "drf_spectacular",
    "django_htmx",
    "crispy_forms",
    "crispy_tailwind",
    "django_extensions",

    # rundballen25 Apps
    "apps.accounts.apps.AccountsConfig",
    "apps.camps.apps.CampsConfig",
    "apps.meals.apps.MealsConfig",
    "apps.recipes.apps.RecipesConfig",
    "apps.shopping.apps.ShoppingConfig",
    "apps.feedback.apps.FeedbackConfig",
    "apps.voting.apps.VotingConfig",
    "apps.rechnungen.apps.RechnungenConfig",
    "apps.kh.apps.KhConfig",
]

MIDDLEWARE = [
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "apps.accounts.middleware.ForcePasswordChangeMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "django_htmx.middleware.HtmxMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

# ---------------------------------------------------------------------------
# Templates
# ---------------------------------------------------------------------------
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "apps.camps.context_processors.active_camp",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

# ---------------------------------------------------------------------------
# Database
# ---------------------------------------------------------------------------
DATABASES = {
    "default": {
        "ENGINE": env("DB_ENGINE", default="django.db.backends.postgresql"),
        "NAME": env("DB_NAME", default="rundballen25"),
        "USER": env("DB_USER", default="rundballen"),
        "PASSWORD": env("DB_PASSWORD", default="changeme"),
        "HOST": env("DB_HOST", default="localhost"),
        "PORT": env("DB_PORT", default="5432"),
    }
}

# ---------------------------------------------------------------------------
# Cache & Channels (Redis)
# ---------------------------------------------------------------------------
REDIS_URL = env("REDIS_URL", default="redis://localhost:6379/0")

CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.redis.RedisCache",
        "LOCATION": REDIS_URL,
    }
}

CHANNEL_LAYERS = {
    "default": {
        "BACKEND": "channels_redis.core.RedisChannelLayer",
        "CONFIG": {"hosts": [REDIS_URL]},
    }
}

# ---------------------------------------------------------------------------
# Auth
# ---------------------------------------------------------------------------
AUTH_USER_MODEL = "accounts.User"
LOGIN_URL = "/accounts/login/"
LOGIN_REDIRECT_URL = "/"
LOGOUT_REDIRECT_URL = "/"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# ---------------------------------------------------------------------------
# Static & Media
# ---------------------------------------------------------------------------
STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATICFILES_STORAGE = "whitenoise.storage.CompressedManifestStaticFilesStorage"

MEDIA_URL = "/media/"
MEDIA_ROOT = env.path("MEDIA_ROOT", default=str(BASE_DIR / "media"))()

# ---------------------------------------------------------------------------
# REST Framework
# ---------------------------------------------------------------------------
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework_simplejwt.authentication.JWTAuthentication",
        "rest_framework.authentication.SessionAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
    ],
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
}

# ---------------------------------------------------------------------------
# Crispy Forms (Tailwind)
# ---------------------------------------------------------------------------
CRISPY_ALLOWED_TEMPLATE_PACKS = "tailwind"
CRISPY_TEMPLATE_PACK = "tailwind"

# ---------------------------------------------------------------------------
# Internationalisierung
# ---------------------------------------------------------------------------
LANGUAGE_CODE = "de-de"
TIME_ZONE = "Europe/Berlin"
USE_I18N = True
USE_TZ = True

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# ---------------------------------------------------------------------------
# Email
# ---------------------------------------------------------------------------
EMAIL_HOST = env("EMAIL_HOST", default="localhost")
EMAIL_PORT = env.int("EMAIL_PORT", default=25)
EMAIL_HOST_USER = env("EMAIL_HOST_USER", default="")
EMAIL_HOST_PASSWORD = env("EMAIL_HOST_PASSWORD", default="")
EMAIL_USE_TLS = True
DEFAULT_FROM_EMAIL = env("DEFAULT_FROM_EMAIL", default="rundballen25@example.com")

# ---------------------------------------------------------------------------
# Analyse-API (Rechnungsführung: automatische Beleg-Analyse)
# ---------------------------------------------------------------------------
# API-Key unter https://platform.claude.com erstellen und in der .env
# hinterlegen. Ohne Key funktionieren Upload und manuelle Preispflege
# weiterhin -- nur die automatische Analyse meldet dann einen Fehler.
ANTHROPIC_API_KEY = env("ANTHROPIC_API_KEY", default="")
ANTHROPIC_MODEL   = env("ANTHROPIC_MODEL", default="claude-sonnet-4-6")

# ---------------------------------------------------------------------------
# rundballen25 Konfiguration
# ---------------------------------------------------------------------------
RUNDBALLEN = {
    "MAX_PARTICIPANTS": 150,
    "MAX_SUPERVISORS": 50,
    # Intoleranzen: wird in apps.recipes.models.Allergen befüllt
    # Standardmäßig aktive Allergene (EU-Pflicht)
    "DEFAULT_ALLERGENS": [
        "Gluten", "Krebstiere", "Eier", "Fisch", "Erdnüsse",
        "Soja", "Milch/Laktose", "Schalenfrüchte/Nüsse",
        "Sellerie", "Senf", "Sesam", "Schwefeldioxid/Sulfite",
        "Lupinen", "Weichtiere",
    ],
    "BREAD_PORTIONS_PER_PERSON": {
        "breakfast": 3,    # Scheiben Brot pro Person zum Frühstück
        "evening":   2,    # Scheiben Brot pro Person zum Abendbrot
        # Mittags gibt es kein warmes Essen – Brot/Brötchen nach Bedarf
    },
    "SLICES_PER_LOAF": 17,   # Standard 500g Mischbrot
    "ROLLS_PER_PERSON_BREAKFAST": 2,  # Brötchen als Alternative
}

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(hours=8),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=30),
    "ROTATE_REFRESH_TOKENS": True,
}

# Fuer Entwicklung alle Origins erlauben.
# In Produktion auf die App-Domain einschraenken:
CORS_ALLOW_ALL_ORIGINS = True
# CORS_ALLOWED_ORIGINS = ["https://deine-domain.de"]

# Ohne diese Konfiguration landen logger.exception()/logger.error()-Aufrufe
# aus apps.* NIRGENDS (Django's Default-Logging kennt nur django.request und
# django.security). Damit Fehler wie im Halbweck-Block in shopping_days.py
# ueberhaupt sichtbar werden, muss der Root-Logger auf die Konsole geroutet
# werden -- landet dann in `docker compose logs web` bzw. `docker-compose logs web`.
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
        },
    },
    "root": {
        "handlers": ["console"],
        "level": "WARNING",
    },
    "loggers": {
        "apps": {
            "handlers": ["console"],
            "level": "DEBUG" if DEBUG else "INFO",
            "propagate": False,
        },
        "django.request": {
            "handlers": ["console"],
            "level": "ERROR",
            "propagate": False,
        },
    },
}


