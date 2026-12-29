# Phase 1B.1 hardening and deployment runbook

## Implemented corrections and evidence

The warehouse migrations were untracked at the start of 1B. Recorded Phase 1B execution used only newly created disposable databases, and the prior user instructions prohibited applying them to the existing Compose database. No local Git history contains them; external deployments cannot be independently ruled out from this sandbox. On that evidence the unpublished migration files were corrected in place. They must not be edited in place after deployment; use new forward migrations thereafter.

`0003_publication` now drops its two audit indexes on reversal. Every reverse migration takes `ACCESS EXCLUSIVE` locks on existing warehouse tables in deterministic schema/table order before checking for rows and before destructive DDL; locks remain held through the migration transaction. A PostgreSQL `DO` block may still race with concurrent schema DDL or clients with schema creation privileges, and waits/deadlocks remain possible. **Maintenance quiescence is mandatory**: stop warehouse writers and DDL, verify active sessions/locks and use an operator-selected `lock_timeout`/`statement_timeout` and rollback/retry strategy. The checks are not a general concurrent-deployment protocol. The guard rejects a non-empty warehouse with `warehouse rollback refused` (SQLSTATE `P0001`) before DDL. Never use `DROP SCHEMA CASCADE`. After real data exists, restore tested backups and favor forward corrective migrations; rollback must not delete evidence.

Parse-batch, metadata-interpretation and generation identity attributes are immutable from insertion, including version/config, scope and nonce. Operational status, finished time and generation counters can follow their existing state rules. A failed-to-running retry is allowed by the DB, but verified cleanup and audit remain future service obligations.

A rejected raw row associated with an execution's generation must use that generation's parse batch, including when another batch shares its snapshot. A provided logical row number must agree with the raw record, backed by a composite FK as well as a guard. `audit.execution` context and `audit.issue` context cannot be reassigned. `audit.execution.generation_id` is the authoritative association: certification must join **all** issues via `issue.execution_id = execution.id`, including issues whose optional `issue.generation_id` is NULL. No certification workflow or assumption that existing audit rows are immutable is introduced; Phase 1D must establish immutable validation evidence, complete rule checks and safe concurrent certification before replacing the unconditional certificate guard.

SQL-only warehouse tables are not registered ORM models and ordinary Django transactional cleanup cannot be assumed to truncate them. `tests/warehouse/conftest.py` explicitly cleans them before and after `transaction=True` tests using a single ordered TRUNCATE of warehouse tables only, with no trigger-bypass mechanism. Cleanup refuses to run unless `AGRIDATALAB_DISPOSABLE_TEST_DB=1`, the connected database name starts `test_`, and the server is the dedicated `/tmp/agridatalab-1b1-...` Unix socket or the GitHub-hosted localhost test service. Do not point tests at the existing Compose server. The CI workflow supplies the explicit flag for its disposable PostgreSQL service. Non-transactional Django tests use transaction rollback. If a boundary test interrupts before restoring migrations, discard/recreate the disposable database rather than running cleanup against another database.

Verification used a new local PostgreSQL 18 instance and private socket. The complete offline suite passed twice with `--reuse-db`: **52 passed** on each run. A changed-order selection of isolation probes and rollback audit test passed **3 tests**, and the retained test database had zero rows across all 24 warehouse tables afterward. An individual boundary test compared schema, table/index/sequence, constraint, function and trigger catalog snapshots before and after `0004→0003→0004`, `0003→0002→0003`, `0002→0001→0002`, and `0001→zero→0001`; framework tables remained present. The guard's intended non-empty error was separately asserted, and an independent connection with a bounded lock timeout was unable to insert while the empty rollback guard held its table locks. At `READ COMMITTED`, independent connections with 200 ms lock timeouts verified child insertion before parent completion, completion before insertion, and rejection of a later insert into the completed batch. Other isolation levels, lock-order cycles and broader concurrent ETL/retry/publication behavior remain Phase 1D testing. The schema count after the corrections is six namespaces, 24 tables, 301 constraints (including PostgreSQL 18 NOT NULL entries), 68 indexes, 26 user triggers and 14 functions; see [catalog inventory](03-implemented-inventory.md). The full synthetic benchmark was repeated because the new raw composite unique index changes storage. It measured 159,940,608 bytes for the raw table including indexes, 23,109,632 bytes more than Phase 1B; see [the updated benchmark](05-storage-benchmark.md). No source archive or real data was loaded or changed.

## Reviewed procedure for the existing Compose environment — not executed

The owner has authorized Phase 1B.2 local Compose deployment subject to the preflight, backup and isolated restore gates. Because Codex cannot access Docker, these commands are a handoff for the owner’s normal WSL terminal. Run them only in a maintenance window and stop on any failed check. Confirm the project, image and database before proceeding. Work from the repository root. Do not print `.env`, `docker compose config`'s expanded environment or secrets. Keep all commands scoped to this Compose project and do not stop or reconfigure RSSHub.

### 1. Identify the target and check conflicts

```bash
pwd
git status --short --branch
docker compose config --services
docker compose ps
docker compose exec -T db sh -c 'psql -X -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "SELECT current_database(), current_user, version();"'
```

Inspect the namespace conflicts and migration records with this read-only query. Stop if a warehouse namespace already exists without a matching, understood migration history, if the database/version/role is wrong, or if another operator may be changing the schema:

```bash
docker compose exec -T db sh -c 'psql -X -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB"' <<'SQL'
SELECT nspname FROM pg_namespace WHERE nspname IN ('metadata','raw','staging','core','audit','analytics') ORDER BY nspname;
SELECT app, name, applied FROM public.django_migrations WHERE app = 'warehouse' ORDER BY name;
SQL
```

### 2. Back up and rehearse restoration

Take a logical backup into the Git-ignored `data/` directory with restricted permissions. Ensure adequate disk and secure storage; database backup does not include the source ZIP. Record the file path and securely move a second copy according to your backup policy.

```bash
umask 077
mkdir -p data/backups
backup_file="data/backups/agridatalab-$(date -u +%Y%m%dT%H%M%SZ).dump"
docker compose exec -T db sh -c 'exec pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Fc' > "$backup_file"
test -s "$backup_file"
sha256sum "$backup_file"
docker compose exec -T db pg_restore --list < "$backup_file" > /dev/null
```

`pg_restore --list` checks the archive can be read; it is not a full restore test. Rehearse in an **independent new throwaway PostgreSQL container with no network and no host-published ports**, using a unique name and the same major version. The disposable container creates its own temporary storage; do not mount or delete any existing volume. Review database dump contents before restoring: a PostgreSQL dump can execute code chosen by its source.

```bash
restore_name="agridatalab-restore-check-$(date -u +%Y%m%d%H%M%S)"
docker run --detach --rm --network none --name "$restore_name" \
  -e POSTGRES_HOST_AUTH_METHOD=trust \
  postgres:18.1@sha256:1090bc3a8ccfb0b55f78a494d76f8d603434f7e4553543d6e807bc7bd6bbd17f
# Wait until this command succeeds; if it does not, stop and inspect this disposable container.
docker exec "$restore_name" pg_isready -U postgres
docker exec -i "$restore_name" pg_restore -U postgres -d postgres --create --exit-on-error --no-owner --no-privileges < "$backup_file"
docker exec "$restore_name" psql -U postgres -d postgres -c 'SELECT datname FROM pg_database WHERE datistemplate = false ORDER BY datname;'
```

Inspect the restored application database's expected tables and representative counts using `docker exec "$restore_name" psql -U postgres -d <restored_database> ...`, then stop **only** this specifically named throwaway container with `docker stop "$restore_name"`. The unexposed `trust` configuration is solely for the disposable, network-disabled restore check; never apply it to the real database. A successful listing without a successful restore and verification is insufficient.

### 3. Preserve source evidence

```bash
printf '%s  %s\n' f5a4d710ea7dc788ec8b23244334b0cfc807925004b87f6620a4a051de2ef80e data/statcan/32100359/32100359-eng.zip | sha256sum -c -
git check-ignore -v "$backup_file" data/statcan/32100359/32100359-eng.zip
```

Back up the original ZIP and its licence/provenance separately in protected storage; verify the copied checksum. A PostgreSQL backup does not protect source files. If the ZIP hash differs, stop and investigate; do not overwrite it.

### 4. Build and review the migration plan

`docker compose build app` builds an image without starting the application or applying migrations. The Dockerfile's default command starts Gunicorn and contains no migration command; confirm the resulting image configuration and any local Compose overrides before using it. `docker compose run --rm --no-deps` below creates a temporary app container for read-only plan inspection; it does not recreate the running app.

```bash
docker compose build app
docker compose run --rm --no-deps app python manage.py showmigrations warehouse
docker compose run --rm --no-deps app python manage.py migrate warehouse --plan
```

Verify exactly `0001_schemas` through `0004_guards` are pending, inspect SQL/roles and confirm a tested backup. If framework or other migrations appear unexpectedly, or schema conflicts exist, stop and investigate. Building is not a database migration; starting/recreating the app is a separate deployment action. Reconfirm the actual image entrypoint and command when using overrides.

### 5. Apply only after all approved Phase 1B.2 gates pass

```bash
docker compose run --rm --no-deps app python manage.py migrate warehouse --noinput
docker compose run --rm --no-deps app python manage.py showmigrations warehouse
```

Do not use unrestricted rollback. On any failure, stop further commands, preserve the error and migration records, inspect transaction state and schema, and use the tested backup and a reviewed forward correction. Django applies each migration transactionally on PostgreSQL, but previous migrations in the sequence may already have committed; do not assume the entire sequence rolled back. Obtain authorization before any restoration to the existing database. Do not delete volumes.

### 6. Verify schema and application

Use a DBA-approved read-only connection to list schemas, tables, constraints, indexes, non-internal triggers and functions, and compare names and definitions with [the catalog inventory](03-implemented-inventory.md). Check that all four warehouse migration records are applied. Inspect the `certification_disabled` trigger and its function definition rather than inserting a fake certificate into the real database. Confirm it remains enabled. Example read-only inspection:

```bash
docker compose exec -T db sh -c 'psql -X -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB"' <<'SQL'
SELECT app, name, applied FROM public.django_migrations WHERE app = 'warehouse' ORDER BY name;
SELECT n.nspname, c.relname, c.relkind FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname IN ('metadata','raw','staging','core','audit','analytics') AND c.relkind IN ('r','i','S') ORDER BY 1,2;
SELECT n.nspname, c.relname, k.conname, pg_get_constraintdef(k.oid) FROM pg_constraint k JOIN pg_class c ON c.oid=k.conrelid JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname IN ('metadata','raw','staging','core','audit','analytics') ORDER BY 1,2,3;
SELECT n.nspname, c.relname, t.tgname, t.tgenabled, pg_get_triggerdef(t.oid) FROM pg_trigger t JOIN pg_class c ON c.oid=t.tgrelid JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname IN ('metadata','raw','staging','core','audit','analytics') AND NOT t.tgisinternal ORDER BY 1,2,3;
SELECT n.nspname, p.proname, pg_get_functiondef(p.oid) FROM pg_proc p JOIN pg_namespace n ON n.oid=p.pronamespace WHERE n.nspname IN ('metadata','raw','staging','core','audit','analytics') ORDER BY 1,2;
SQL
curl -f http://127.0.0.1:8000/
curl -f http://127.0.0.1:8000/health/live/
curl -f http://127.0.0.1:8000/health/ready/
docker compose ps
```

To complete the owner-approved local deployment, run `docker compose up -d --no-deps app`, then repeat the health checks. Before and after, inspect RSSHub read-only using your known container identifier, e.g. `docker inspect --format '{{.State.Status}} {{.State.StartedAt}}' <rsshub-container>`; do not stop it. Compare its state and start time. This verification is owner-run and was not executed by Codex.
