# AgriDataLab

[![CI](https://github.com/1stnighthawk/AgriDataLab/actions/workflows/ci.yml/badge.svg)](https://github.com/1stnighthawk/AgriDataLab/actions/workflows/ci.yml)

AgriDataLab is an independent open-source agricultural data engineering and scientific analytics platform. It aims to make agricultural and environmental data more accessible, integrated, reproducible, and useful for research and analysis, with an emphasis on Canadian agriculture. It is not affiliated with Agriculture and Agri-Food Canada or any government organization.

Phase 0 provides a Django foundation, homepage, and health endpoints. No datasets or ingestion pipelines are included.

## Local setup with Docker Compose

Prerequisites: Docker Engine, Compose V2, and Git. In the project directory:

```bash
cp .env.example .env
```

Edit `.env`: replace `DJANGO_SECRET_KEY` and `POSTGRES_PASSWORD` with unique random values. For example, generate separate values with `python3 -c 'import secrets; print(secrets.token_urlsafe(48))'`. Do not commit or share `.env`. The example selects development settings; it is not a production deployment configuration.

```bash
docker compose config --quiet
docker compose up -d --build
docker compose exec app python manage.py migrate --noinput
curl -f http://127.0.0.1:8000/
curl -f http://127.0.0.1:8000/health/live/
curl -f http://127.0.0.1:8000/health/ready/
docker compose ps
```

The app binds to localhost and PostgreSQL has no published port. Its named volume persists across container recreation. `docker compose down` stops this project's services; `docker compose down -v` also deletes its database volume and data.

## Local development and tests

Use Python 3.12 and [uv](https://docs.astral.sh/uv/). `uv.lock` records exact dependency versions and hashes. PostgreSQL 18 must be accessible with the database environment variables set; pytest creates a separate test database, so the database user needs `CREATEDB`. Never point tests at production. For a local process, export the variables from your edited `.env` and set `POSTGRES_HOST` to a reachable host; Compose's `db` hostname is only available inside its network.

```bash
uv sync --locked
uv run --locked ruff check .
uv run --locked python manage.py check
uv run --locked python manage.py migrate --noinput
uv run --locked pytest
```

## Production considerations

This repository does not provide a complete production deployment. Production settings require `DJANGO_SECRET_KEY`, `DJANGO_ALLOWED_HOSTS`, and PostgreSQL environment variables, enforce HTTPS redirects and secure cookies, and enable HSTS. Deploy behind an HTTPS reverse proxy with a trusted, correctly configured TLS termination strategy, database backups and secret management. Do not enable forwarded-header trust without restricting and configuring the proxy. Static assets require a separate serving strategy. Review Django's deployment checklist and run `python manage.py check --deploy` in the target environment. The supplied Compose configuration is for local development, not a production recipe.

See [architecture](docs/architecture.md), [contributing](CONTRIBUTING.md), [security](SECURITY.md), and [dataset licences](DATA_LICENSES.md).

## Supply-chain maintenance

Python packages are resolved and hashed in `uv.lock`; after reviewing dependency updates, run `uv lock` and `uv sync --locked`, then rerun the checks above. Container references pin multi-platform image index digests for Python, uv, and PostgreSQL. Verify new tags and their manifest-list digests with the publisher's registry (for example, `docker buildx imagetools inspect <image:tag>`), review the publisher's release notes, update the tag and digest together in the Dockerfile, Compose, and CI as applicable, then rebuild and test on the supported platforms. Image digest pinning does not update security fixes automatically. CI actions use full commit SHAs with release-version comments; verify new release tags against the official GitHub repositories with `git ls-remote`, update both SHA and comment, and review the workflow. Pinning does not make OS package or runner environments fully reproducible.

Phase 0 uses Compose for development only. The project owner has reported a healthy local app and PostgreSQL deployment, applied migrations, working endpoints and DNS, no host-published PostgreSQL port, and a non-root app container. Persistence after container recreation remains to be verified separately. These are environment-specific results, not a guarantee for other deployments.

## Warehouse schema status

Phase 1B adds SQL-first Django warehouse migrations and a generic observation model. Publication is intentionally disabled; no data retrieval or loading pipeline is included. The owner has applied the migrations to the local development Compose database and reported matching catalog and health checks; see [deployment status](docs/phase-1b/07-1b2-deployment-status.md). See [Phase 1B operations](docs/phase-1b/04-implementation-and-operations.md), [schema inventory](docs/phase-1b/03-implemented-inventory.md) and [benchmark](docs/phase-1b/05-storage-benchmark.md). Applying migrations to an existing deployment requires a reviewed backup, role/privilege plan and operator approval.
