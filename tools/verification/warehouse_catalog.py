# ruff: noqa: E501
import os
import sys

import psycopg

schemas = ("metadata", "raw", "staging", "core", "audit", "analytics")
with psycopg.connect(
    host=os.environ["POSTGRES_HOST"],
    port=os.environ["POSTGRES_PORT"],
    dbname=os.environ["POSTGRES_DB"],
    user=os.environ["POSTGRES_USER"],
    password=os.environ.get("POSTGRES_PASSWORD"),
) as db:
    db.execute("SET TRANSACTION READ ONLY")
    result = [
        "# Phase 1B implemented schema and constraint inventory\n\nGenerated from PostgreSQL 18 `pg_catalog` after clean install, empty rollback and reapplication in an isolated database. Names and definitions reflect that verified schema. Foreign keys, unique, check and NOT NULL constraints are PostgreSQL-enforced. No warehouse data was loaded into the owner database.\n\n"
    ]
    for schema in schemas:
        result.append(f"## {schema}\n\n")
        tables = db.execute(
            "SELECT tablename FROM pg_catalog.pg_tables WHERE schemaname=%s ORDER BY tablename",
            [schema],
        ).fetchall()
        if not tables:
            result.append("No tables.\n\n")
        for (table,) in tables:
            result.append(
                f"### {schema}.{table}\n\n| Column | PostgreSQL type | Nullable | Default |\n| --- | --- | --- | --- |\n"
            )
            cols = db.execute(
                """SELECT a.attname,pg_catalog.format_type(a.atttypid,a.atttypmod),NOT a.attnotnull,coalesce(pg_get_expr(d.adbin,d.adrelid),'') FROM pg_attribute a JOIN pg_class c ON c.oid=a.attrelid JOIN pg_namespace n ON n.oid=c.relnamespace LEFT JOIN pg_attrdef d ON d.adrelid=a.attrelid AND d.adnum=a.attnum WHERE n.nspname=%s AND c.relname=%s AND a.attnum>0 AND NOT a.attisdropped ORDER BY a.attnum""",
                [schema, table],
            ).fetchall()
            for col, typ, null, default in cols:
                result.append(
                    f"| `{col}` | `{typ}` | {'yes' if null else 'no'} | `{default or '—'}` |\n"
                )
            result.append("\nConstraints (including PostgreSQL 18 named NOT NULL entries):\n\n")
            for name, definition in db.execute(
                """SELECT conname,pg_get_constraintdef(k.oid) FROM pg_constraint k JOIN pg_class c ON c.oid=k.conrelid JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname=%s AND c.relname=%s ORDER BY conname""",
                [schema, table],
            ):
                result.append(f"- `{name}`: `{definition}`\n")
            result.append("\n")
            triggers = db.execute(
                """SELECT t.tgname,pg_get_triggerdef(t.oid) FROM pg_trigger t JOIN pg_class c ON c.oid=t.tgrelid JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname=%s AND c.relname=%s AND NOT t.tgisinternal ORDER BY t.tgname""",
                [schema, table],
            ).fetchall()
            if triggers:
                result.append("User triggers:\n\n")
                for name, definition in triggers:
                    result.append(f"- `{name}`: `{definition}`\n")
                result.append("\n")
    result.append("## Indexes\n\n")
    for schema, table, name, definition in db.execute(
        "SELECT schemaname,tablename,indexname,indexdef FROM pg_indexes WHERE schemaname = ANY(%s) ORDER BY schemaname,tablename,indexname",
        [list(schemas)],
    ):
        result.append(f"- `{schema}.{name}` on `{table}`: `{definition}`\n")
    result.append("\n## Trigger functions\n\n")
    for schema, name in db.execute(
        "SELECT n.nspname,p.proname FROM pg_proc p JOIN pg_namespace n ON n.oid=p.pronamespace WHERE n.nspname = ANY(%s) ORDER BY 1,2",
        [list(schemas)],
    ):
        result.append(f"- `{schema}.{name}()`\n")
    sys.stdout.write("".join(result))
