from unittest.mock import patch

import pytest
from django.db import OperationalError
from django.urls import reverse


def test_homepage(client):
    response = client.get(reverse("home"))
    assert response.status_code == 200
    assert b"AgriDataLab" in response.content
    assert b"independent" in response.content


def test_liveness_does_not_require_database(client):
    with patch("apps.core.views.connection.cursor", side_effect=OperationalError):
        assert client.get(reverse("live")).json() == {"status": "ok"}


@pytest.mark.django_db
def test_readiness_checks_postgresql(client):
    response = client.get(reverse("ready"))
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_readiness_reports_database_failure(client):
    with patch("apps.core.views.connection.cursor", side_effect=OperationalError):
        response = client.get(reverse("ready"))
    assert response.status_code == 503
    assert response.json() == {"status": "unavailable"}


@pytest.mark.parametrize("name", ["home", "live", "ready"])
def test_endpoints_reject_post(client, name):
    assert client.post(reverse(name)).status_code == 405
