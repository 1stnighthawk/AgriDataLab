# 0002: Configuration and deployment

Status: accepted. Use separate development, test, and production settings with environment-provided secrets and database connection parameters. Lock Python dependencies with uv. Development Compose isolates PostgreSQL and persists its data; migrations are explicit. Production requires a separately designed HTTPS, static asset, backup, and secret-management deployment.

Phase 0.1: pin verified image index digests and CI action commits, and reject known insecure production secret placeholders. Operators remain responsible for generating a high-entropy secret and reviewing pin updates. These controls do not turn development Compose into a production deployment.
