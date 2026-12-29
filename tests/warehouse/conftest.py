"""Isolation for SQL-only warehouse tables not registered as Django models."""

import os

import pytest
from django.db import connection

WAREHOUSE_SCHEMAS = ("metadata", "raw", "staging", "core", "audit", "analytics")


def empty_warehouse():
    """Truncate only a positively identified disposable PostgreSQL test database."""
    with connection.cursor() as cursor:
        cursor.execute("SELECT current_database(), inet_server_addr() IS NULL")
        name, is_unix_socket = cursor.fetchone()
        host = str(connection.settings_dict.get("HOST") or "")
        local_disposable = is_unix_socket and host.startswith("/tmp/agridatalab-1b1-")
        github_runner = os.environ.get("GITHUB_ACTIONS") == "true" and host in (
            "localhost",
            "127.0.0.1",
            "::1",
        )
        if not (
            os.environ.get("AGRIDATALAB_DISPOSABLE_TEST_DB") == "1"
            and name.startswith("test_")
            and (local_disposable or github_runner)
        ):
            raise RuntimeError(
                "Warehouse cleanup requires explicit disposable test database authorization "
                "and a dedicated Phase 1B.1 socket or GitHub-hosted test service."
            )
        cursor.execute(
            "SELECT schemaname, tablename FROM pg_catalog.pg_tables "
            "WHERE schemaname = ANY(%s) ORDER BY schemaname, tablename",
            [list(WAREHOUSE_SCHEMAS)],
        )
        tables = cursor.fetchall()
        if tables:
            names = ", ".join(
                f"{connection.ops.quote_name(schema)}.{connection.ops.quote_name(table)}"
                for schema, table in tables
            )
            cursor.execute(f"TRUNCATE TABLE {names} RESTART IDENTITY RESTRICT")


@pytest.fixture(autouse=True)
def isolate_sql_warehouse(request):
    if not any(mark.kwargs.get("transaction") for mark in request.node.iter_markers("django_db")):
        yield
        return
    request.getfixturevalue("transactional_db")
    empty_warehouse()
    try:
        yield
    finally:
        empty_warehouse()
