import os
import subprocess
import sys

import pytest


def check_production_settings(secret, hosts="example.test"):
    env = os.environ.copy()
    env.update(
        DJANGO_SETTINGS_MODULE="config.settings.production",
        DJANGO_ALLOWED_HOSTS=hosts,
        POSTGRES_DB="synthetic",
        POSTGRES_USER="synthetic",
        POSTGRES_PASSWORD="synthetic",
        POSTGRES_HOST="localhost",
    )
    if secret is None:
        env.pop("DJANGO_SECRET_KEY", None)
    else:
        env["DJANGO_SECRET_KEY"] = secret
    return subprocess.run(
        [sys.executable, "manage.py", "check"], env=env, capture_output=True, text=True, check=False
    )


@pytest.mark.parametrize(
    "secret",
    [
        None,
        "",
        "  ",
        "replace-with-a-long-random-secret",
        " CHANGE-ME ",
        "your-secret-key-here",
        "django-insecure-test",
    ],
)
def test_production_rejects_missing_or_insecure_secret(secret):
    result = check_production_settings(secret)
    assert result.returncode != 0
    assert "DJANGO_SECRET_KEY" in result.stderr


def test_production_requires_allowed_hosts():
    result = check_production_settings("a-synthetic-key-for-testing-only", hosts="  , ")
    assert result.returncode != 0
    assert "DJANGO_ALLOWED_HOSTS" in result.stderr


def test_production_accepts_configured_settings():
    result = check_production_settings("a-synthetic-key-for-testing-only")
    assert result.returncode == 0, result.stderr
