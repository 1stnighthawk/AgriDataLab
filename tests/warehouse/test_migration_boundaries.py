# ruff: noqa: E501
"""Compare catalog state at each adjacent SQL migration boundary."""

import pytest
from django.db import connection
from django.db.migrations.executor import MigrationExecutor

NAMES = [None, "0001_schemas", "0002_tables", "0003_publication", "0004_guards"]
SCHEMAS = ["metadata", "raw", "staging", "core", "audit", "analytics"]


def migrate(target):
    MigrationExecutor(connection).migrate([("warehouse", target)])


def catalog():
    queries = [
        "SELECT nspname FROM pg_namespace WHERE nspname=ANY(%s) ORDER BY 1",
        "SELECT n.nspname,c.relname,c.relkind::text FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname=ANY(%s) AND c.relkind IN ('r','i','S') ORDER BY 1,2,3",
        "SELECT n.nspname,c.relname,k.conname,pg_get_constraintdef(k.oid) FROM pg_constraint k JOIN pg_class c ON c.oid=k.conrelid JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname=ANY(%s) ORDER BY 1,2,3",
        "SELECT n.nspname,p.proname,pg_get_functiondef(p.oid) FROM pg_proc p JOIN pg_namespace n ON n.oid=p.pronamespace WHERE n.nspname=ANY(%s) ORDER BY 1,2",
        "SELECT n.nspname,c.relname,t.tgname,pg_get_triggerdef(t.oid) FROM pg_trigger t JOIN pg_class c ON c.oid=t.tgrelid JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname=ANY(%s) AND NOT t.tgisinternal ORDER BY 1,2,3",
    ]
    with connection.cursor() as cursor:
        results = []
        for query in queries:
            cursor.execute(query, [SCHEMAS])
            results.append(cursor.fetchall())
        return results


@pytest.mark.django_db(transaction=True)
def test_each_adjacent_migration_boundary():
    expected = {}
    try:
        migrate(None)
        expected[None] = catalog()
        for target in NAMES[1:]:
            migrate(target)
            expected[target] = catalog()
        for i in range(4, 0, -1):
            lower, upper = NAMES[i - 1], NAMES[i]
            migrate(lower)
            assert catalog() == expected[lower], f"wrong catalog after {upper} -> {lower}"
            migrate(upper)
            assert catalog() == expected[upper], f"wrong catalog after {lower} -> {upper}"
            migrate(lower)
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT to_regclass('public.auth_user'), to_regclass('public.django_migrations')"
            )
            assert all(cursor.fetchone())
    finally:
        migrate(NAMES[-1])
