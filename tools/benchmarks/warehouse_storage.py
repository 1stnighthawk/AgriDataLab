# ruff: noqa: E501
#!/usr/bin/env python3
"""Synthetic Phase 1B benchmark. Run only in a new disposable migrated database."""

import argparse
import json
import time

import psycopg


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dsn", required=True, help="Local PostgreSQL connection string")
    parser.add_argument("--confirm-disposable", action="store_true")
    parser.add_argument("--rows", type=int, default=393199)
    parser.add_argument("--series", type=int, default=5231)
    args = parser.parse_args()
    if not args.confirm_disposable or args.rows <= 0 or args.series <= 0:
        parser.error("explicit --confirm-disposable and positive fixture sizes are required")
    with psycopg.connect(args.dsn, autocommit=True) as db:
        name = db.execute("SELECT current_database()").fetchone()[0]
        if not name.startswith("phase1b_benchmark_") or not db.info.host.startswith("/"):
            parser.error("database name must start phase1b_benchmark_ and use a local Unix socket")
        if db.execute("SELECT EXISTS(SELECT 1 FROM metadata.dataset)").fetchone()[0]:
            parser.error("benchmark database must have an empty warehouse")
        db.execute("SET search_path=pg_catalog")
        start_lsn = db.execute("SELECT pg_current_wal_lsn()").fetchone()[0]
        start = time.perf_counter()
        digest = "a" * 64
        src = db.execute(
            "INSERT INTO metadata.source(source_key,name) VALUES('synthetic','synthetic') RETURNING id"
        ).fetchone()[0]
        lic = db.execute(
            "INSERT INTO metadata.licence(name,terms_url,attribution) VALUES('synthetic','local','synthetic') RETURNING id"
        ).fetchone()[0]
        ds = db.execute(
            "INSERT INTO metadata.dataset(source_id,source_product_id,title) VALUES(%s,'synthetic','synthetic') RETURNING id",
            [src],
        ).fetchone()[0]
        snapshot = db.execute(
            "INSERT INTO metadata.source_snapshot(dataset_id,archive_sha256,archive_size,archive_locator,licence_id) VALUES(%s,%s,1,'synthetic',%s) RETURNING id",
            [ds, digest, lic],
        ).fetchone()[0]
        source_file = db.execute(
            "INSERT INTO metadata.source_file(snapshot_id,member_path,role,sha256,byte_size) VALUES(%s,'synthetic.csv','data',%s,1) RETURNING id",
            [snapshot, digest],
        ).fetchone()[0]
        interp = db.execute(
            "INSERT INTO metadata.metadata_interpretation(snapshot_id,interpretation_version,config_sha256) VALUES(%s,'v1',%s) RETURNING id",
            [snapshot, digest],
        ).fetchone()[0]
        batch = db.execute(
            "INSERT INTO raw.parse_batch(snapshot_id,metadata_interpretation_id,parser_version,parser_config_sha256) VALUES(%s,%s,'v1',%s) RETURNING id",
            [snapshot, interp, digest],
        ).fetchone()[0]
        unit = db.execute(
            "INSERT INTO core.unit(snapshot_id,metadata_interpretation_id,source_unit_id,label) VALUES(%s,%s,'1','synthetic') RETURNING id",
            [snapshot, interp],
        ).fetchone()[0]
        db.execute(
            "INSERT INTO core.series_mapping(snapshot_id,metadata_interpretation_id,source_vector,source_coordinate,unit_id,scalar_id,scalar_label,published_decimals) SELECT %s,%s,'v'||n,n::text,%s,'0','units',2 FROM generate_series(1,%s) n",
            [snapshot, interp, unit, args.series],
        )
        db.execute(
            "INSERT INTO core.reference_period(dataset_id,source_label,frequency) SELECT %s,(2000+n)::text,'annual' FROM generate_series(0,(%s-1)/%s) n",
            [ds, args.rows, args.series],
        )
        db.execute(
            "INSERT INTO raw.record(parse_batch_id,snapshot_id,metadata_interpretation_id,source_file_id,source_row_number,source_vector,source_ref_label,fields) SELECT %s,%s,%s,%s,n,'v'||(((n-1) %% %s)+1),(2000+(n-1)/%s)::text,jsonb_build_object('value',n::text,'synthetic',true,'label','example data') FROM generate_series(1,%s) n",
            [batch, snapshot, interp, source_file, args.series, args.series, args.rows],
        )
        raw_seconds = time.perf_counter() - start
        size_sql = "SELECT pg_relation_size(%s::regclass), pg_indexes_size(%s::regclass), pg_total_relation_size(%s::regclass), COALESCE((SELECT pg_total_relation_size(reltoastrelid) FROM pg_class WHERE oid=%s::regclass AND reltoastrelid<>0),0)"

        def sizes():
            out = {}
            for table in ("raw.record", "core.series_mapping", "core.observation"):
                vals = db.execute(size_sql, [table] * 4).fetchone()
                out[table] = dict(
                    zip(
                        ("heap_bytes", "index_bytes", "total_bytes", "toast_total_bytes"),
                        vals,
                        strict=True,
                    )
                )
            return out

        results = []
        for nonce in ("first", "second"):
            generation = db.execute(
                "INSERT INTO metadata.processing_generation(dataset_id,snapshot_id,parse_batch_id,metadata_interpretation_id,pipeline_version,transform_config_sha256,reprocess_nonce) VALUES(%s,%s,%s,%s,'v1',%s,%s) RETURNING id",
                [ds, snapshot, batch, interp, digest, nonce],
            ).fetchone()[0]
            begin = time.perf_counter()
            db.execute(
                "INSERT INTO core.observation(generation_id,dataset_id,snapshot_id,parse_batch_id,metadata_interpretation_id,series_mapping_id,reference_period_id,raw_record_id,source_vector,source_ref_label,source_value,source_value_text,status) SELECT %s,%s,%s,%s,%s,s.id,p.id,r.id,r.source_vector,r.source_ref_label,CASE WHEN r.source_row_number %% 2=0 THEN NULL ELSE (r.source_row_number::numeric/100) END,CASE WHEN r.source_row_number %% 2=0 THEN NULL ELSE (r.source_row_number::numeric/100)::text END,CASE WHEN r.source_row_number %% 2=0 THEN '..' ELSE NULL END FROM raw.record r JOIN core.series_mapping s ON s.metadata_interpretation_id=r.metadata_interpretation_id AND s.source_vector=r.source_vector JOIN core.reference_period p ON p.dataset_id=%s AND p.source_label=r.source_ref_label WHERE r.parse_batch_id=%s",
                [generation, ds, snapshot, batch, interp, ds, batch],
            )
            db.execute("ANALYZE core.observation")
            results.append(
                {
                    "generation": nonce,
                    "load_seconds": round(time.perf_counter() - begin, 3),
                    "sizes": sizes(),
                }
            )
        wal = db.execute("SELECT pg_wal_lsn_diff(pg_current_wal_lsn(),%s)", [start_lsn]).fetchone()[
            0
        ]
        print(
            json.dumps(
                {
                    "fixture": {
                        "rows": args.rows,
                        "series": args.series,
                        "generations": 2,
                        "synthetic": True,
                    },
                    "postgres_version": db.execute("SHOW server_version").fetchone()[0],
                    "raw_and_mapping_load_seconds": round(raw_seconds, 3),
                    "generations": results,
                    "wal_bytes_approx": str(wal),
                },
                indent=2,
            )
        )


if __name__ == "__main__":
    main()
