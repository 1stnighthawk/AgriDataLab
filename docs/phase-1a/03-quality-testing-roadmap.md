# Data quality, testing and Phase 1 roadmap

**Phase 1A.1 update:** The ZIP has been profiled; candidate-key evidence and a malformed metadata CSV note are documented in [the source profile](04-source-profile.md). The revised generation and dimension model is in [the revised design](05-finalized-design.md). The earlier requirement to obtain the ZIP has been met, but metadata parsing, storage benchmarking and owner decisions remain open. The roadmap below is refined by the additional gates at the end.


All phases below are proposals requiring owner approval; Phase 1A does not authorize implementation. Dataset profiling and decisions below are prerequisites, not implied approval.

## Quality and testing strategy

| Layer | Required checks and evidence |
| --- | --- |
| Source contract | Confirm ZIP member names/size limits, encoding, required and unexpected headers, exact metadata version, dimension structure, ref-period parsing and PID; unknown material changes block publication. |
| Row checks | Field lengths, Decimal parsing and bounds, source/coordinate/vector consistency, valid units/scales/precision and status/symbol combinations based on the matching source legend; preserve null independently from zero. |
| Dataset checks | Exact duplicate rows, candidate key duplicates and conflicting identities; count source/accepted/rejected/loaded rows and explain exclusions. Profile missing values and dimension distributions by snapshot; changes prompt investigation rather than automatic data fabrication. |
| Semantic checks | Validate measure/unit pairings and source notes, geography/crop mapping, status consistency and period applicability. Apply domain ranges only when supported by source definitions and make warning/error thresholds explicit. Do not treat all outliers or missing values as errors. |
| Unit/parser tests | Use small synthetic CSV/metadata fixtures for UTF-8/BOM, quoting, blanks, true zero, precision/scale, p/r, suppression, unknown status, malformed rows, duplicate keys, differing headers and period spans. No real source data needed. |
| PostgreSQL integration | Verify schema constraints/FKs, namespace/permissions, typed loads, no invalid cross-dataset references, migrations both directions where supported, and meaningful rollback. Use disposable isolated test database. |
| Idempotency/revisions | Ingest identical bytes twice; prove no duplicate facts and log a second run. Test modified values, flags, units and metadata, additions/removals, processing-version change and historical snapshots. |
| Atomicity/concurrency | Inject failures at fetch/archive/parse/load/publish; prove old current snapshot remains visible, rollback works and orphan recovery is deterministic. Two processes for the same dataset must not interleave; separate datasets may proceed independently. |
| Reconciliation/end-to-end | Synthetic fixture from archive through source parsing, validation, dimensions, facts, counts and publication; verify original-to-fact trace and exactly accounted rejections. Test controlled retry, restart and checksum mismatch. |
| Security/operations | Test zip-slip, symlinks, duplicate archive paths, compression/size limits, oversized fields, hostile names and sanitized logs; offline tests use fake HTTP responses. No automated test depends on live external network. |

Proposed reconciliation invariant: for each successful snapshot, every source data record is exactly one accepted fact or explicitly rejected record; if strict policy rejects any record, do not publish. Document exceptions before adopting a looser policy. Metadata rows and archive headers are counted separately. Record rule versions, source row references and counts, not sensitive environment values. Quality checks should report observation values only where safe and permitted.

## Roadmap and gates

| Phase | Scope and deliverables | Dependencies and acceptance | Risks and explicit exclusions |
| --- | --- | --- | --- |
| **1B: schema** | Approved namespaced schema, migrations, constraints, model mapping and rollback documentation. | Completed source profile and owner decisions on grain, source identity, schema permissions and snapshot semantics. Isolated PostgreSQL migration/constraint tests pass. | Django multi-schema behavior and migration ownership; excludes live data ingestion, data loads and schema changes before approval. |
| **1C: extraction and raw files** | Source-specific retrieval adapter, secure immutable ZIP archive, checksums and provenance; mock-based tests. | 1B metadata contract; licence and attribution approved, limits selected. Same bytes replay safely; errors audited and no network in tests. | Remote availability, archive abuse, terms; excludes transformations and current-data publication. |
| **1D: transform and load** | Parser, staging, dimension mapping, fact loading and reconciliation. | 1B/1C; profile confirms keys, units, decimal ranges and actual dimensions. Synthetic PostgreSQL integration tests reconcile all rows. | Incorrect semantic mappings and mutable labels; excludes unapproved normalization and new datasets. |
| **1E: quality, audit, revisions** | Versioned quality rules, rejection handling, snapshot comparison, audit and atomic publication, rerun policy. | 1D; idempotency, revision, partial-failure and concurrent-run tests pass. | Storage growth, false alerts, cannot reconstruct unobserved revisions; excludes speculative historical reconstruction. |
| **1F: operator interface** | Django management commands and minimal administrative visibility; documented safe operations and exit codes. | 1C–1E; tests cover invalid parameters, sanitized output and reruns. | Operational exposure and privilege separation; excludes public dashboard, scheduler or background infrastructure. |
| **1G: acceptance** | Offline end-to-end integration, reproducible setup, documentation and owner-reviewed acceptance evidence. | All prior gates; counts reconcile, provenance and licence visible, lock and CI checks pass; owner runs permitted real-source smoke test. | External source changes and platform differences; excludes production deployment and additional datasets. |

The phase ordering is a logical proposal: exact schema and provenance requirements must be designed together in 1B, while full audit behavior may be hardened in 1E; do not defer minimum run state, provenance or atomicity until after first real data.

## Decisions and open questions for the owner

1. Provide the downloaded ZIP or profiling outputs; what are the actual column set, encoding, periods, crop/geography/unit coverage, cardinalities, null/status distributions, duplicates, identifiers and numerical ranges? What checksum and retrieval time identify this snapshot?
2. Is `(dataset, vector, reference period)` unique and stable across versions? Are source coordinates and member IDs stable and table-scoped? How are dimension-label or unit changes versioned? Approve a fallback that does not silently merge series.
3. Which snapshot retention duration/storage budget and source-file distribution policy should apply? How should logically identical data delivered in different ZIPs be recognized without losing byte-level provenance?
4. What statuses, published-decimal and scalar transformations apply to each observed measure? Confirm source examples before selecting normalized numeric bounds or conversion rules. Should non-fatal source anomalies block publication?
5. Are full snapshots and an atomic current pointer sufficient for first consumers? Which correction details, historical comparisons and attribution must be exposed? Only retrieved snapshots are available for historical reconstruction.
6. Should namespaces be separate PostgreSQL schemas despite Django migration complexity, and what roles/backup policy apply? Decide who owns schema migrations and least-privilege grants.
7. Establish the private vulnerability reporting channel and verify Phase 0.1 image build/CI and database-volume persistence. They are independent of this proposal.
8. Approve scope and model explicitly before Phase 1B; review the source licence and notices at the time of retrieval. Confirm whether the first real-data smoke test may access the official source and where artifacts may be retained. No assumption of Statistics Canada or government affiliation.

## Phase 1A.1 roadmap refinements

- **1B:** Model immutable source snapshots, retrieval events, processing generations, attempts, snapshot-scoped mappings and a generation publication pointer. Decide and test cross-schema migrations, composite dataset constraints, reversible operations and grants. Acceptance: constraints and generation isolation pass in disposable PostgreSQL. Exclude retrieval and real loads.
- **1C:** Accept and archive ZIP bytes safely with checksum, retrieval event and replay. Resolve the real metadata file's malformed quoting with a bounded, validated strategy before trusting notes; retain exact bytes. Acceptance: corrupt/malicious archives and repeated retrieval are tested offline; no arbitrary path extraction. Exclude publication.
- **1D:** Use snapshot-scoped source mappings and generation-scoped facts; strict key validation and minimum durable provenance, audit, lock, rollback and atomic publish exist **before** a real load. Acceptance: synthetic end-to-end reconciliation and failure injection pass. Exclude normalization and additional datasets.
- **1E:** Extend revision comparison to distinguish new source snapshots from corrected processing versions; test confounded comparisons, partial failures, warning policy and retention. Acceptance: previous current generation remains valid after failures, and auditing survives rollback. Exclude invented historic revisions.
- **1F:** Add management commands for authorized local operations, bounded retries, explicit reprocessing nonce and safe diagnostics. Acceptance: no network in tests, correct exit status and no secrets in output. Exclude scheduling infrastructure.
- **1G:** Test complete offline workflow, concurrent same/different datasets, constraints, data quality, recovery, source-to-fact reconciliation and reproducible docs. Owner verifies the controlled real-source smoke test and gives acceptance. Exclude production deployment.

Remaining approval decisions: storage/retention budget; metadata quote recovery; whether raw JSONB cost is justified by a real PostgreSQL benchmark; identity-change quarantine and reconciliation thresholds; period 2027 interpretation; exact schema ownership and grants; full/reduced rejection policy; reporting channel and Phase 0 container persistence evidence. The ZIP hash alone is not an ETL generation identity. The owner must explicitly approve Phase 1B before any schema changes.

**Phase 1B implementation update:** SQL-first warehouse migrations were implemented and initially tested against disposable PostgreSQL; see [operations and remaining gates](../phase-1b/04-implementation-and-operations.md). Metadata recovery remains a Phase 1C gate; certification and real-source loads remain disabled until Phase 1D has complete validation, provenance, audit and atomic publication. The owner subsequently authorized and completed local deployment in Phase 1B.2.

**Phase 1B.2 deployment status:** The owner completed local Compose deployment, backup and isolated restoration, health checks and the catalog inventory comparison; Codex could not independently access Docker. See [deployment status](../phase-1b/07-1b2-deployment-status.md). Phase 1C has not begun.
