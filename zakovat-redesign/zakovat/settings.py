import sys
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

DEBUG = os.environ.get("DJANGO_DEBUG", "0") == "1"  # standart: production (xavfsiz)
SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "")
if not SECRET_KEY:
    if DEBUG:
        SECRET_KEY = "dev-only-change-me"  # faqat lokal ishlab chiqish uchun
    else:
        from django.core.exceptions import ImproperlyConfigured
        raise ImproperlyConfigured("DJANGO_SECRET_KEY muhit o'zgaruvchisi o'rnatilmagan (.env faylga qo'shing).")
OUTBOX_INLINE = "test" in sys.argv  # testlarda xabar darhol yuboriladi; ishlab chiqarishda navbatni bot jarayoni yuboradi
RATELIMIT_ENABLED = "test" not in sys.argv  # rate limit faqat ishlab chiqarish/ishga tushirishda
if "test" in sys.argv:
    CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache", "LOCATION": "zakovat"}}
else:
    # Fayl keshi bitta konteynerdagi barcha gunicorn worker'lar uchun umumiy (tezlik cheklovi worker'ga bog'liq emas)
    CACHES = {"default": {"BACKEND": "django.core.cache.backends.filebased.FileBasedCache",
                          "LOCATION": os.environ.get("DJANGO_CACHE_DIR", "/tmp/zakovat-cache")}}
ALLOWED_HOSTS = os.environ.get("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1").split(",")
CSRF_TRUSTED_ORIGINS = [h for h in os.environ.get("DJANGO_CSRF_ORIGINS", "").split(",") if h]

INSTALLED_APPS = [
    "core.apps.CoreConfig",
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.humanize",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "zakovat.urls"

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
                "core.context_processors.theme",
            ],
        },
    },
]

AUTHENTICATION_BACKENDS = [
    "core.backends.FlexibleUsernameBackend",
    "django.contrib.auth.backends.ModelBackend",
]

# Kirmagan foydalanuvchi veb-panelga kirganda shu sahifaga yo'naltiriladi
LOGIN_URL = "/kirish/"

WSGI_APPLICATION = "zakovat.wsgi.application"

if os.environ.get("POSTGRES_HOST"):
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": os.environ.get("POSTGRES_DB", "zakovat"),
            "USER": os.environ.get("POSTGRES_USER", "zakovat"),
            "PASSWORD": os.environ.get("POSTGRES_PASSWORD", ""),
            "HOST": os.environ["POSTGRES_HOST"],
            "PORT": os.environ.get("POSTGRES_PORT", "5432"),
        }
    }
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
        }
    }

AUTH_USER_MODEL = "core.User"

PASSWORD_RESET_TIMEOUT = 600  # bot bergan parol tiklash havolasi 10 daqiqa yashaydi
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "uz"
TIME_ZONE = "Asia/Tashkent"
USE_I18N = True
LOCALE_PATHS = [BASE_DIR / "core" / "locale"]
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedStaticFilesStorage"},
}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

BOT_TOKEN = os.environ.get("BOT_TOKEN", "")
BOT_USERNAME = os.environ.get("BOT_USERNAME", "")  # ixtiyoriy; bo'lmasa getMe orqali olinadi
# SMS (ixtiyoriy). SMS_PROVIDER bo'sh bo'lsa SMS umuman yuborilmaydi. Hozircha qo'llab-quvvatlanadi: "eskiz".
SMS_PROVIDER = os.environ.get("SMS_PROVIDER", "").strip().lower()
ESKIZ_EMAIL = os.environ.get("ESKIZ_EMAIL", "")
ESKIZ_PASSWORD = os.environ.get("ESKIZ_PASSWORD", "")
SMS_SENDER = os.environ.get("SMS_SENDER", "4546")
# Onlayn to'lov havolalari (ixtiyoriy): ota-ona botdan Payme yoki Click sahifasini ochadi. Bo'sh bo'lsa tugmalar chiqmaydi.
PAYME_MERCHANT_ID = os.environ.get("PAYME_MERCHANT_ID", "").strip()
PAYME_ACCOUNT_FIELD = os.environ.get("PAYME_ACCOUNT_FIELD", "enrollment_id").strip()
CLICK_SERVICE_ID = os.environ.get("CLICK_SERVICE_ID", "").strip()
CLICK_MERCHANT_ID = os.environ.get("CLICK_MERCHANT_ID", "").strip()
# Webhook (v108): kalit bo'sh bo'lsa tegishli endpoint yopiq (404). Kalitlar hech qachon logga yozilmaydi.
PAYME_SECRET_KEY = os.environ.get("PAYME_SECRET_KEY", "").strip()
CLICK_SECRET_KEY = os.environ.get("CLICK_SECRET_KEY", "").strip()
# Oy hisobi shu kungacha (keyingi oyning shu kunigacha) ochiq: hisobot, to'lov holati va to'lov formasi shu vaqtgacha o'tgan oyni ko'rsatadi
MONTH_CLOSE_DAY = int(os.environ.get("MONTH_CLOSE_DAY", "10") or 10)
# Tanishtiruv sahifasi (/) aloqa ma'lumotlari. .env da bo'sh qiymat berilsa sahifada ko'rinmaydi.
SITE_ADDRESS = os.environ.get("SITE_ADDRESS", "Sang shaharchasi").strip()
SITE_LANDMARK = os.environ.get("SITE_LANDMARK", "Muqimiy MFY idorasi oldida").strip()
SITE_MAP_URL = os.environ.get("SITE_MAP_URL", "https://goo.gl/maps/hpn9MrR8Qh83jx5z8").strip()
SITE_PHONE = os.environ.get("SITE_PHONE", "+998941516566").strip()          # +998901234567
SITE_TELEGRAM = os.environ.get("SITE_TELEGRAM", "https://t.me/zakovatilm_maskani").strip()    # https://t.me/...
SITE_INSTAGRAM = os.environ.get("SITE_INSTAGRAM", "https://www.instagram.com/zakovat_ilm_maskani").strip()  # https://instagram.com/...
PORTAL_URL = os.environ.get("PORTAL_URL", "")  # Mini App manzili, masalan https://zakovat.duckdns.org/portal/

if not DEBUG:
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    # Telegram Mini App sahifasi iframe ichida ochiladi: cookie uchun SameSite=None kerak
    SESSION_COOKIE_SAMESITE = "None"
    CSRF_COOKIE_SAMESITE = "None"
    # HSTS ixtiyoriy (muhit o'zgaruvchisi bilan yoqiladi): noto'g'ri yoqilsa sayt brauzerlarda uzoq vaqt HTTPS'ga qulflanadi
    SECURE_HSTS_SECONDS = int(os.environ.get("DJANGO_HSTS_SECONDS", "0") or 0)

# Moliya hisobi (v78). BILLING_ENGINE=v1 — tez qaytarish: v77.1 hisobi (kod qaytarilmasdan).
# BILLING_V2_FROM=YYYY-MM — shu oydan yangi qoidalar (muddatsiz obuna, birinchi oy darslar bo'yicha).
# Bo'sh bo'lsa, barcha ochiq oylar eski qoida bilan hisoblanadi (v77.1 bilan bir xil summa).
from django.core.exceptions import ImproperlyConfigured  # noqa: E402
BILLING_ENGINE = os.environ.get("BILLING_ENGINE", "v2").strip().lower() or "v2"
if BILLING_ENGINE not in ("v1", "v2"):
    raise ImproperlyConfigured("BILLING_ENGINE faqat v1 yoki v2 bo'lishi mumkin.")
BILLING_V2_FROM = os.environ.get("BILLING_V2_FROM", "").strip() or None
if BILLING_V2_FROM:
    import re as _re
    if not _re.fullmatch(r"\d{4}-\d{2}", BILLING_V2_FROM):
        raise ImproperlyConfigured("BILLING_V2_FROM formati: YYYY-MM (masalan 2027-01).")

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {"plain": {"format": "%(asctime)s %(levelname)s %(name)s %(message)s"}},
    "handlers": {"console": {"class": "logging.StreamHandler", "formatter": "plain"}},
    "loggers": {
        "core": {"handlers": ["console"], "level": "ERROR" if "test" in sys.argv else "INFO", "propagate": False},
        "zakovat": {"handlers": ["console"], "level": "ERROR" if "test" in sys.argv else "INFO", "propagate": False},
        "django.request": {"handlers": ["console"], "level": "ERROR" if "test" in sys.argv else "WARNING",
                           "propagate": False},
    },
}
