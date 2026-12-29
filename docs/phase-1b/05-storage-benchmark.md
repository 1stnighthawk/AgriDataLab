# Synthetic storage benchmark

Performed on a newly created disposable PostgreSQL 18.7 local instance, private Unix socket, temporary tmpfs. Before starting, `/tmp` had 9.7 GiB available. Script: `tools/benchmarks/warehouse_storage.py` requires an explicit disposable confirmation, local Unix socket and a database name beginning `phase1b_benchmark_`. It did not access the real source file.

Fixture: 5,231 synthetic series mappings, 393,199 synthetic raw JSONB records and 393,199 synthetic observations per generation, two generations using the same raw batch; approximately half the values NULL, with synthetic labels and simple records. No real source records, metadata notes or crop attributes were used. Synthetic shape is simpler than a full source: no full dimensional member matrix or long note/text payloads, so results are not a projection guarantee. Measured wall time: raw/mapping setup and load 3.681 s; first generation 7.516 s; second 8.043 s. These include local database and hardware characteristics and are not throughput promises.

| Table, checkpoint | Heap bytes | Index bytes | Total bytes | TOAST total bytes |
| --- | ---: | ---: | ---: | ---: |
| raw.record, first | 65,740,800 | 71,049,216 | 136,830,976 | 8,192 |
| core.series_mapping, first | 491,520 | 1,269,760 | 1,794,048 | 8,192 |
| core.observation, first | 53,690,368 | 61,956,096 | 115,687,424 | 8,192 |
| core.observation, second | 107,372,544 | 112,525,312 | 219,963,392 | 8,192 |

Observation growth for the additional generation was **104,275,968 bytes**, about 265 bytes/observation including indexes; raw data were reused. First raw table was about 348 bytes/row total; the first fact table about 294 bytes/row. TOAST total includes its relation and index, and is already included in total, not additive. Approximate WAL generated during the test was 822,253,416 bytes (`pg_wal_lsn_diff`); temp and peak WAL disk usage were not separately measured. No separate JSONB-vs-lean-raw comparison or smaller-fixture scaling study was performed. Measurements include actual indexes and table layout but omit real source metadata, archive bytes, backup copies, future rules, operational audit, different text distributions, long-term bloat and staging/WAL retention.

The proposed **10 GiB** development budget with a **60% warning** and **80% halt-and-review** remains a provisional operational planning suggestion, not an enforced quota. These measurements indicate the small synthetic two-generation fixture fits within it, but cannot establish multi-snapshot retention capacity or production headroom; measure realistic datasets, WAL/checkpoint and backup requirements before committing a retention target. Preserve original ZIPs and successful generations initially, and do not delete historical evidence without approval.

## Phase 1B.1 remeasurement

The full synthetic fixture was rerun against a new disposable PostgreSQL 18.7 database after adding the lineage index. The initial disk check showed 8.0 GiB free under `/tmp`. The fixture again had 5,231 mappings, 393,199 raw records and two generations of 393,199 observations; results remain limited by the synthetic payload described above.

| Table, checkpoint | Heap bytes | Index bytes | Total bytes | TOAST total bytes |
| --- | ---: | ---: | ---: | ---: |
| raw.record, first | 65,740,800 | 94,158,848 | 159,940,608 | 8,192 |
| core.series_mapping, first | 491,520 | 1,269,760 | 1,794,048 | 8,192 |
| core.observation, first | 53,690,368 | 61,956,096 | 115,687,424 | 8,192 |
| core.observation, second | 107,372,544 | 112,525,312 | 219,963,392 | 8,192 |

The additional raw index increased raw total by **23,109,632 bytes** relative to the earlier fixture. Raw and mapping load took 4.010 s, the first generation 7.645 s and the second 7.877 s. Approximate WAL generated was 864,026,600 bytes. These are relation and WAL measurements, not retained disk peaks or forecasts. The 10 GiB provisional budget still needs realistic text, metadata, backup and WAL-retention measurements before operational use.
