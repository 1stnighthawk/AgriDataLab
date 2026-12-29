# ruff: noqa: E501
from django.db import migrations


class Migration(migrations.Migration):
    dependencies = []

    operations = [
        migrations.RunSQL(
            sql="""
CREATE SCHEMA metadata;
CREATE SCHEMA raw;
CREATE SCHEMA staging;
CREATE SCHEMA core;
CREATE SCHEMA audit;
CREATE SCHEMA analytics;
""",
            reverse_sql="""
DO $$
DECLARE r record; has_rows boolean;
BEGIN
 FOR r IN SELECT schemaname, tablename FROM pg_catalog.pg_tables WHERE schemaname IN ('metadata','raw','staging','core','audit','analytics') ORDER BY schemaname, tablename LOOP
  EXECUTE format('LOCK TABLE %I.%I IN ACCESS EXCLUSIVE MODE',r.schemaname,r.tablename);
 END LOOP;
 FOR r IN SELECT schemaname, tablename FROM pg_catalog.pg_tables WHERE schemaname IN ('metadata','raw','staging','core','audit','analytics') ORDER BY schemaname, tablename LOOP
  EXECUTE format('SELECT EXISTS (SELECT 1 FROM %I.%I LIMIT 1)',r.schemaname,r.tablename) INTO has_rows;
  IF has_rows THEN RAISE EXCEPTION 'warehouse rollback refused: %.% contains data',r.schemaname,r.tablename; END IF;
 END LOOP;
END $$;
DROP SCHEMA analytics RESTRICT; DROP SCHEMA audit RESTRICT; DROP SCHEMA core RESTRICT; DROP SCHEMA staging RESTRICT; DROP SCHEMA raw RESTRICT; DROP SCHEMA metadata RESTRICT;
""",
        ),
    ]
