# Phase 1B.2 local deployment status

Status: **PASS for the verified local development deployment**, with limitations below. The owner executed the Docker commands in the normal WSL terminal because the Codex sandbox received permission denied connecting to the Docker daemon. The results below are owner-reported; Codex did not independently inspect the Compose containers or database. No real agricultural data was ingested.

## Owner-reported deployment evidence

- Preflight: Compose project has `db` and `app`; both healthy. Database `agridatalab`, role `agridatalab`, PostgreSQL 18.1. No warehouse schemas or migration records were present before deployment.
- Protected Git-ignored pre-migration backup: `data/backups/agridatalab-20261229T001257Z.dump`, SHA-256 `1ed6869f5928e2e5fda5791c8dd282b88a6dadec3e02474eb37e1562a6ee00a0`. An isolated network-disabled PostgreSQL restore completed; original and restored `django_migrations` counts were 18 and `auth_user` counts were 0. These checks demonstrate the reported restore and two table counts, not a comparison of every database row. Preserve the backup according to the owner's policy.
- Original source ZIP checksum was verified unchanged. The rebuilt app image had no entrypoint and its default command launched Gunicorn without an automatic migration. The plan contained only warehouse `0001_schemas` through `0004_guards`; all four were reported applied at 2026-12-29 00:16:44 UTC.
- After recreating the app service only, both services reported healthy; the app ran as UID/GID 10001, the homepage rendered, liveness and readiness returned `{"status": "ok"}`, and PostgreSQL port bindings were `{"5432/tcp":null}`. The database container remained running and its volume was not recreated according to the supplied output.
- Migration records, catalog counts (24 tables, 301 constraints, 68 indexes, 26 user triggers, 14 functions) and enabled `certification_disabled` trigger/function match the disposable reference. The owner ran the read-only catalog export and `diff -u` against the reference inventory and reported no differences. The comparison covers columns, constraints, index definitions, trigger definitions and function names; it does not contain all function bodies. Fail-closed certification was separately inspected.

## Independently executed checks

The full offline suite passed against a newly created disposable PostgreSQL 18 instance: **52 passed**. That server was stopped afterward. `docker compose config --quiet`, Ruff, Django's test-settings system check and `uv lock --check --offline` passed in the sandbox. Docker runtime, backup, deployment and post-deployment checks were carried out by the owner, not independently by Codex.

The read-only catalog export helper was independently checked against a fresh disposable database and produced an exact match to the checked-in inventory. The owner then reported no differences when running the same comparison against the deployed database. Remaining limits: all function bodies were not compared, PostgreSQL volume persistence after container recreation was not retested in Phase 1B.2, and RSSHub status was not independently inspected during this deployment. The owner-supplied restore verified successful restoration and two table counts, not every row. Production role provisioning and Phase 1C/1D workflows remain outside this deployment.
