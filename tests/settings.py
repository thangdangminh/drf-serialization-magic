SECRET_KEY = "drf-serialization-magic-tests"

INSTALLED_APPS = [
    "django.contrib.contenttypes",
    "django.contrib.auth",
    "rest_framework",
    "tests",
]

DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}}

ROOT_URLCONF = "tests.urls"

DEFAULT_AUTO_FIELD = "django.db.models.AutoField"

USE_TZ = True

# Pagination is left at DRF's default (disabled) on purpose,
# tests enable it with `override_settings` where needed
REST_FRAMEWORK = {}
