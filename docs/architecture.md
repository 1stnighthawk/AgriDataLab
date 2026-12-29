# Architecture

AgriDataLab is a modular Django monolith. `config` holds settings and entry points; `apps/core` owns the homepage and health endpoints. Future domain applications should define clear boundaries and retain dataset provenance and quality metadata. PostgreSQL stores application state; the Compose database has no published host port and uses an internal network and persistent volume.

Liveness checks the web process; readiness executes a database query and returns 503 on database errors. Readiness does not certify that migrations have been applied. Run migrations explicitly during setup and deployment. The app container runs as an unprivileged user. The supplied Compose configuration is for development and binds the web port to loopback.

Decisions: [modular monolith](adr/0001-modular-monolith.md), [configuration and deployment](adr/0002-configuration-and-deployment.md), and [data governance](adr/0003-data-governance.md).

The local Compose deployment is a development environment, not a production deployment. A production system needs separately designed TLS termination and trusted proxy configuration, static asset delivery, secrets, backups, and monitoring. Production settings reject missing and known placeholder secret keys; this is not an entropy test. Operators must supply a unique, high-entropy secret. Container readiness checks and HTTPS redirects must be configured together for any production deployment.

Python dependencies are locked; container image indexes and CI actions are pinned to immutable digests and commits. See the README for the update procedure. This reduces dependency drift but does not make the entire build environment bit-for-bit reproducible.

Phase 1B adds SQL-first warehouse schemas and migrations, with immutable source snapshot provenance, versioned parsing and a generic generation-scoped observation table. Certification remains disabled pending complete Phase 1D reconciliation, audit and publication workflows. The [implementation report](phase-1b/04-implementation-and-operations.md) records implementation verification limits; the owner subsequently deployed the migrations to the local development database. See [ADR 0004](adr/0004-sql-warehouse.md).

Phase 1B.1 hardens identity and audit lineage and guards individual migration rollback boundaries. Publication remains fail-closed. The [updated runbook](phase-1b/06-1b1-review-and-deployment.md) describes deployment and backup requirements; see [local deployment status](phase-1b/07-1b2-deployment-status.md) for owner-reported results.
