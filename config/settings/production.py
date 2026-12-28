from django.core.exceptions import ImproperlyConfigured

from .base import *  # noqa: F403

# Reject known example and development keys; provision a unique random key instead.
_insecure_secrets = {
    "replace-with-a-long-random-secret",
    "change-me",
    "changeme",
    "change-this-in-production",
    "your-secret-key",
    "your-secret-key-here",
    "password",
    "secret",
    "test-only-not-a-production-secret",
    "ci-only-not-a-production-secret",
}
if (
    not SECRET_KEY.strip()  # noqa: F405
    or SECRET_KEY.strip().lower() in _insecure_secrets  # noqa: F405
    or SECRET_KEY.strip().lower().startswith("django-insecure-")  # noqa: F405
):
    raise ImproperlyConfigured("DJANGO_SECRET_KEY must be a secure production secret")
if not ALLOWED_HOSTS:  # noqa: F405
    raise ImproperlyConfigured("DJANGO_ALLOWED_HOSTS must be set in production")
SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
