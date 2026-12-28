# Agent guidance

- Keep this a modular monolith; document significant decisions in `docs/adr/`.
- Protect secrets and dataset provenance; do not commit credentials or downloaded datasets.
- Use synthetic fixtures for tests. Run relevant tests and Ruff after changes.
- Do not introduce data ingestion or analytics as part of Phase 0.
- Avoid modifying unrelated projects or infrastructure.
