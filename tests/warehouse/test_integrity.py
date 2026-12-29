# ruff: noqa: E501
from decimal import Decimal

import psycopg
import pytest
from django.db import DatabaseError, connection, transaction

pytestmark = pytest.mark.django_db
H = "a" * 64


def concurrent_connection():
    # libpq omits passwords from connection.info.dsn; retain Django's test DB
    # and supply its configured password for password-authenticated servers.
    return psycopg.connect(
        connection.connection.info.dsn,
        password=connection.settings_dict["PASSWORD"],
        autocommit=True,
    )


def insert(sql, params=()):
    with connection.cursor() as cursor:
        cursor.execute(sql + " RETURNING id", params)
        return cursor.fetchone()[0]


def execute(sql, params=()):
    with connection.cursor() as cursor:
        cursor.execute(sql, params if params else None)
        return cursor.fetchall() if cursor.description else None


def rejects(sql, params=()):
    with pytest.raises(DatabaseError), transaction.atomic():
        execute(sql, params)


@pytest.fixture
def graph():
    src = insert("INSERT INTO metadata.source(source_key,name) VALUES('test','Synthetic')")
    lic = insert("INSERT INTO metadata.licence(name,terms_url,attribution) VALUES('L','local','A')")
    ds = insert(
        "INSERT INTO metadata.dataset(source_id,source_product_id,title) VALUES(%s,'p','T')", [src]
    )
    snap = insert(
        "INSERT INTO metadata.source_snapshot(dataset_id,archive_sha256,archive_size,archive_locator,licence_id) VALUES(%s,%s,2,'local',%s)",
        [ds, H, lic],
    )
    file = insert(
        "INSERT INTO metadata.source_file(snapshot_id,member_path,role,sha256,byte_size) VALUES(%s,'file.csv','data',%s,1)",
        [snap, H],
    )
    interpretation = insert(
        "INSERT INTO metadata.metadata_interpretation(snapshot_id,interpretation_version,config_sha256) VALUES(%s,'v1',%s)",
        [snap, H],
    )
    batch = insert(
        "INSERT INTO raw.parse_batch(snapshot_id,metadata_interpretation_id,parser_version,parser_config_sha256) VALUES(%s,%s,'v1',%s)",
        [snap, interpretation, H],
    )
    dim = insert(
        "INSERT INTO core.dimension(snapshot_id,metadata_interpretation_id,source_dimension_id,label) VALUES(%s,%s,'1','Area')",
        [snap, interpretation],
    )
    member = insert(
        "INSERT INTO core.dimension_member(dimension_id,snapshot_id,metadata_interpretation_id,source_member_id,label) VALUES(%s,%s,%s,'1','A')",
        [dim, snap, interpretation],
    )
    unit = insert(
        "INSERT INTO core.unit(snapshot_id,metadata_interpretation_id,source_unit_id,label) VALUES(%s,%s,'1','Unit')",
        [snap, interpretation],
    )
    series = insert(
        "INSERT INTO core.series_mapping(snapshot_id,metadata_interpretation_id,source_vector,source_coordinate,unit_id,scalar_id,scalar_label,published_decimals) VALUES(%s,%s,'v1','1',%s,'0','units',2)",
        [snap, interpretation, unit],
    )
    execute(
        "INSERT INTO core.series_member(series_mapping_id,member_id,dimension_id,snapshot_id,metadata_interpretation_id) VALUES(%s,%s,%s,%s,%s)",
        [series, member, dim, snap, interpretation],
    )
    raw = insert(
        "INSERT INTO raw.record(parse_batch_id,snapshot_id,metadata_interpretation_id,source_file_id,source_row_number,source_vector,source_ref_label,fields) VALUES(%s,%s,%s,%s,1,'v1','2027','{}')",
        [batch, snap, interpretation, file],
    )
    period = insert(
        "INSERT INTO core.reference_period(dataset_id,source_label,frequency) VALUES(%s,'2027','Annual')",
        [ds],
    )
    gen = insert(
        "INSERT INTO metadata.processing_generation(dataset_id,snapshot_id,parse_batch_id,metadata_interpretation_id,pipeline_version,transform_config_sha256) VALUES(%s,%s,%s,%s,'v1',%s)",
        [ds, snap, batch, interpretation, H],
    )
    return dict(
        source=src,
        licence=lic,
        dataset=ds,
        snapshot=snap,
        file=file,
        interpretation=interpretation,
        batch=batch,
        dim=dim,
        member=member,
        unit=unit,
        series=series,
        raw=raw,
        period=period,
        generation=gen,
    )


def add_observation(g, value):
    return insert(
        "INSERT INTO core.observation(generation_id,dataset_id,snapshot_id,parse_batch_id,metadata_interpretation_id,series_mapping_id,reference_period_id,raw_record_id,source_vector,source_ref_label,source_value,source_value_text,status,symbol,terminated) VALUES(%s,%s,%s,%s,%s,%s,%s,%s,'v1','2027',%s,%s,'x','r','t')",
        [
            g["generation"],
            g["dataset"],
            g["snapshot"],
            g["batch"],
            g["interpretation"],
            g["series"],
            g["period"],
            g["raw"],
            value,
            str(value) if value is not None else None,
        ],
    )


def test_catalog_and_existing_django_schema():
    result = execute(
        "SELECT nspname FROM pg_namespace WHERE nspname IN ('metadata','raw','staging','core','audit','analytics')"
    )
    assert len(result) == 6
    assert execute("SELECT to_regclass('public.django_migrations') IS NOT NULL")[0][0]
    assert (
        execute(
            "SELECT count(*) FROM pg_constraint c JOIN pg_namespace n ON n.oid=c.connamespace WHERE n.nspname IN ('metadata','raw','core','audit')"
        )[0][0]
        > 50
    )


def test_snapshot_unique_sha_and_licence_history(graph):
    g = graph
    rejects(
        "INSERT INTO metadata.source_snapshot(dataset_id,archive_sha256,archive_size,archive_locator,licence_id) VALUES(%s,%s,2,'x',%s)",
        [g["dataset"], H, g["licence"]],
    )
    rejects(
        "INSERT INTO metadata.source_snapshot(dataset_id,archive_sha256,archive_size,archive_locator,licence_id) VALUES(%s,'BAD',2,'x',%s)",
        [g["dataset"], g["licence"]],
    )
    rejects("UPDATE metadata.licence SET attribution='changed' WHERE id=%s", [g["licence"]])
    lic2 = insert(
        "INSERT INTO metadata.licence(name,terms_url,attribution) VALUES('new','local','B')"
    )
    execute("UPDATE metadata.dataset SET licence_id=%s WHERE id=%s", [lic2, g["dataset"]])
    assert (
        execute("SELECT licence_id FROM metadata.source_snapshot WHERE id=%s", [g["snapshot"]])[0][
            0
        ]
        == g["licence"]
    )
    rejects("UPDATE metadata.source_snapshot SET archive_size=3 WHERE id=%s", [g["snapshot"]])
    rejects("DELETE FROM metadata.source_file WHERE id=%s", [g["file"]])


def test_parse_and_generation_idempotency(graph):
    g = graph
    rejects(
        "INSERT INTO raw.parse_batch(snapshot_id,metadata_interpretation_id,parser_version,parser_config_sha256) VALUES(%s,%s,'v1',%s)",
        [g["snapshot"], g["interpretation"], H],
    )
    new = insert(
        "INSERT INTO raw.parse_batch(snapshot_id,metadata_interpretation_id,parser_version,parser_config_sha256) VALUES(%s,%s,'v2',%s)",
        [g["snapshot"], g["interpretation"], H],
    )
    assert new != g["batch"]
    rejects(
        "INSERT INTO metadata.processing_generation(dataset_id,snapshot_id,parse_batch_id,metadata_interpretation_id,pipeline_version,transform_config_sha256) VALUES(%s,%s,%s,%s,'v1',%s)",
        [g["dataset"], g["snapshot"], g["batch"], g["interpretation"], H],
    )
    assert (
        insert(
            "INSERT INTO metadata.processing_generation(dataset_id,snapshot_id,parse_batch_id,metadata_interpretation_id,pipeline_version,transform_config_sha256,reprocess_nonce) VALUES(%s,%s,%s,%s,'v1',%s,'again')",
            [g["dataset"], g["snapshot"], g["batch"], g["interpretation"], H],
        )
        != g["generation"]
    )


def test_scope_composite_foreign_keys(graph):
    g = graph
    other = insert(
        "INSERT INTO metadata.source_snapshot(dataset_id,archive_sha256,archive_size,archive_locator,licence_id) VALUES(%s,%s,2,'x',%s)",
        [g["dataset"], "b" * 64, g["licence"]],
    )
    file = insert(
        "INSERT INTO metadata.source_file(snapshot_id,member_path,role,sha256,byte_size) VALUES(%s,'other.csv','data',%s,1)",
        [other, H],
    )
    rejects(
        "INSERT INTO raw.record(parse_batch_id,snapshot_id,metadata_interpretation_id,source_file_id,source_row_number,fields) VALUES(%s,%s,%s,%s,2,'{}')",
        [g["batch"], g["snapshot"], g["interpretation"], file],
    )
    rejects(
        "INSERT INTO metadata.retrieval_event(dataset_id,snapshot_id,outcome) VALUES(%s,%s,'ok')",
        [g["dataset"] + 999, other],
    )
    obs = add_observation(g, None)
    rejects("UPDATE core.observation SET source_vector='other' WHERE id=%s", [obs])
    rejects("UPDATE core.observation SET source_ref_label='2026' WHERE id=%s", [obs])
    rejects(
        "INSERT INTO core.observation(generation_id,dataset_id,snapshot_id,parse_batch_id,metadata_interpretation_id,series_mapping_id,reference_period_id,raw_record_id,source_vector,source_ref_label) SELECT generation_id,dataset_id,snapshot_id,parse_batch_id,metadata_interpretation_id,series_mapping_id,reference_period_id,raw_record_id,source_vector,source_ref_label FROM core.observation WHERE id=%s",
        [obs],
    )


def test_null_zero_and_decimal(graph):
    g = graph
    obs = add_observation(g, None)
    assert execute(
        "SELECT source_value,status,symbol,terminated FROM core.observation WHERE id=%s", [obs]
    )[0] == (None, "x", "r", "t")
    execute(
        "UPDATE core.observation SET source_value=%s,source_value_text='0.000' WHERE id=%s",
        [Decimal("0.000"), obs],
    )
    assert execute(
        "SELECT source_value,source_value_text FROM core.observation WHERE id=%s", [obs]
    )[0] == (Decimal("0.000"), "0.000")
    execute(
        "UPDATE core.observation SET source_value=%s WHERE id=%s",
        [Decimal("123456789.0123456789"), obs],
    )
    assert execute("SELECT source_value FROM core.observation WHERE id=%s", [obs])[0][0] == Decimal(
        "123456789.0123456789"
    )
    rejects("UPDATE core.observation SET source_value='NaN' WHERE id=%s", [obs])


def test_freezes_and_state_transitions(graph):
    g = graph
    rejects("UPDATE raw.parse_batch SET state='completed' WHERE id=%s", [g["batch"]])
    execute(
        "UPDATE metadata.metadata_interpretation SET state='running' WHERE id=%s",
        [g["interpretation"]],
    )
    execute(
        "UPDATE metadata.metadata_interpretation SET state='completed' WHERE id=%s",
        [g["interpretation"]],
    )
    rejects("UPDATE core.unit SET label='changed' WHERE id=%s", [g["unit"]])
    rejects("DELETE FROM core.dimension_member WHERE id=%s", [g["member"]])
    rejects(
        "INSERT INTO core.unit(snapshot_id,metadata_interpretation_id,source_unit_id,label) VALUES(%s,%s,'2','X')",
        [g["snapshot"], g["interpretation"]],
    )
    rejects(
        "INSERT INTO metadata.source_file(snapshot_id,member_path,role,sha256,byte_size) VALUES(%s,'new','data',%s,1)",
        [g["snapshot"], H],
    )
    execute("UPDATE raw.parse_batch SET state='running' WHERE id=%s", [g["batch"]])
    execute("UPDATE raw.parse_batch SET state='completed' WHERE id=%s", [g["batch"]])
    rejects("UPDATE raw.record SET fields='{}' WHERE id=%s", [g["raw"]])
    rejects("DELETE FROM raw.record WHERE id=%s", [g["raw"]])
    rejects(
        "INSERT INTO raw.record(parse_batch_id,snapshot_id,metadata_interpretation_id,source_file_id,source_row_number,fields) VALUES(%s,%s,%s,%s,2,'{}')",
        [g["batch"], g["snapshot"], g["interpretation"], g["file"]],
    )
    execute(
        "UPDATE metadata.processing_generation SET state='running' WHERE id=%s", [g["generation"]]
    )
    rejects(
        "UPDATE metadata.processing_generation SET state='succeeded' WHERE id=%s", [g["generation"]]
    )


def test_audit_early_failures_and_context(graph):
    g = graph
    execute(
        "INSERT INTO metadata.retrieval_event(dataset_id,outcome) VALUES(%s,'failed')",
        [g["dataset"]],
    )
    early = insert(
        "INSERT INTO audit.execution(dataset_id,status,pipeline_version) VALUES(%s,'failed','v')",
        [g["dataset"]],
    )
    issue = insert(
        "INSERT INTO audit.issue(execution_id,dataset_id,rule_key,rule_version,severity,blocking,summary) VALUES(%s,%s,'x','1','error',true,'failed')",
        [early, g["dataset"]],
    )
    execute(
        "INSERT INTO audit.rejected_record(execution_id,issue_id,dataset_id,reason_code) VALUES(%s,%s,%s,'x')",
        [early, issue, g["dataset"]],
    )
    rejects(
        "INSERT INTO audit.rejected_record(execution_id,issue_id,dataset_id,snapshot_id,raw_record_id,reason_code) VALUES(%s,%s,%s,%s,%s,'x')",
        [early, issue, g["dataset"], g["snapshot"], g["raw"]],
    )
    execution = insert(
        "INSERT INTO audit.execution(dataset_id,snapshot_id,generation_id,status,pipeline_version) VALUES(%s,%s,%s,'running','v')",
        [g["dataset"], g["snapshot"], g["generation"]],
    )
    rejects(
        "INSERT INTO audit.issue(execution_id,dataset_id,snapshot_id,generation_id,rule_key,rule_version,severity,blocking,summary) VALUES(%s,%s,%s,%s,'x','1','error',true,'x')",
        [early, g["dataset"], g["snapshot"], g["generation"]],
    )
    rejects(
        "INSERT INTO audit.rejected_record(execution_id,issue_id,dataset_id,reason_code) VALUES(%s,%s,%s,'x')",
        [execution, issue, g["dataset"]],
    )
    rejects(
        "INSERT INTO audit.step(execution_id,name,attempt,status,input_count) VALUES(%s,'x',1,'running',-1)",
        [execution],
    )


def test_publication_is_fail_closed(graph):
    g = graph
    rejects(
        "INSERT INTO metadata.publication_certificate(generation_id,dataset_id,certified_at,rule_set_version,evidence_sha256) VALUES(%s,%s,now(),'v',%s)",
        [g["generation"], g["dataset"], H],
    )
    rejects(
        "INSERT INTO metadata.dataset_publication(dataset_id,generation_id,published_at) VALUES(%s,%s,now())",
        [g["dataset"], g["generation"]],
    )
    rejects(
        "INSERT INTO metadata.publication_history(dataset_id,generation_id,published_at) VALUES(%s,%s,now())",
        [g["dataset"], g["generation"]],
    )


def test_certification_constraints_with_test_only_trigger_override(graph):
    g = graph
    obs = add_observation(g, Decimal("1.5"))
    execute("ALTER TABLE metadata.processing_generation DISABLE TRIGGER generation_state")
    execute(
        "UPDATE metadata.processing_generation SET state='succeeded' WHERE id=%s", [g["generation"]]
    )
    execute("ALTER TABLE metadata.processing_generation ENABLE TRIGGER generation_state")
    execute("ALTER TABLE metadata.publication_certificate DISABLE TRIGGER certification_disabled")
    execute(
        "INSERT INTO metadata.publication_certificate(generation_id,dataset_id,certified_at,rule_set_version,evidence_sha256) VALUES(%s,%s,now(),'test',%s)",
        [g["generation"], g["dataset"], H],
    )
    execute("ALTER TABLE metadata.publication_certificate ENABLE TRIGGER certification_disabled")
    execute(
        "INSERT INTO metadata.dataset_publication(dataset_id,generation_id,published_at) VALUES(%s,%s,now())",
        [g["dataset"], g["generation"]],
    )
    history = insert(
        "INSERT INTO metadata.publication_history(dataset_id,generation_id,published_at) VALUES(%s,%s,now())",
        [g["dataset"], g["generation"]],
    )
    rejects("UPDATE core.observation SET source_value=2 WHERE id=%s", [obs])
    rejects("DELETE FROM core.observation WHERE id=%s", [obs])
    rejects(
        "INSERT INTO core.observation(generation_id,dataset_id,snapshot_id,parse_batch_id,metadata_interpretation_id,series_mapping_id,reference_period_id,raw_record_id,source_vector,source_ref_label) SELECT generation_id,dataset_id,snapshot_id,parse_batch_id,metadata_interpretation_id,series_mapping_id,reference_period_id,raw_record_id,source_vector,source_ref_label FROM core.observation WHERE id=%s",
        [obs],
    )
    rejects(
        "DELETE FROM metadata.publication_certificate WHERE generation_id=%s", [g["generation"]]
    )
    rejects("UPDATE metadata.publication_history SET actor='other' WHERE id=%s", [history])
    other = insert(
        "INSERT INTO metadata.dataset(source_id,source_product_id,title) VALUES(%s,'other','Other')",
        [g["source"]],
    )
    rejects(
        "INSERT INTO metadata.dataset_publication(dataset_id,generation_id,published_at) VALUES(%s,%s,now())",
        [other, g["generation"]],
    )


def test_disposable_role_cannot_certify_or_create_schema(graph):
    execute("CREATE ROLE phase1b_test_runtime NOLOGIN")
    execute("GRANT USAGE ON SCHEMA metadata TO phase1b_test_runtime")
    execute("GRANT SELECT ON metadata.processing_generation TO phase1b_test_runtime")
    execute("SET LOCAL ROLE phase1b_test_runtime")
    try:
        assert execute("SELECT count(*) FROM metadata.processing_generation")[0][0] == 1
        rejects(
            "INSERT INTO metadata.publication_certificate(generation_id,dataset_id,certified_at,rule_set_version,evidence_sha256) VALUES(%s,%s,now(),'v',%s)",
            [graph["generation"], graph["dataset"], H],
        )
        rejects("CREATE TABLE metadata.unauthorized(id integer)")
        rejects("SELECT * FROM raw.record")
    finally:
        execute("RESET ROLE")


def test_nonempty_rollback_guard(graph):
    from importlib import import_module

    migration = import_module("apps.warehouse.migrations.0004_guards").Migration
    reverse_sql = migration.operations[0].reverse_sql
    with pytest.raises(DatabaseError) as failure, transaction.atomic():
        execute(reverse_sql)
    assert "warehouse rollback refused" in str(failure.value)
    assert failure.value.__cause__.sqlstate == "P0001"
    assert execute("SELECT to_regclass('core.observation') IS NOT NULL")[0][0]


@pytest.mark.django_db(transaction=True)
def test_freeze_blocks_concurrent_child_insert(graph):
    g = graph
    with transaction.atomic():
        execute("SELECT id FROM raw.parse_batch WHERE id=%s FOR UPDATE", [g["batch"]])
        with concurrent_connection() as other:
            other.execute("SET lock_timeout='200ms'")
            with pytest.raises(psycopg.errors.LockNotAvailable):
                other.execute(
                    "INSERT INTO raw.record(parse_batch_id,snapshot_id,metadata_interpretation_id,source_file_id,source_row_number,fields) VALUES(%s,%s,%s,%s,7,'{}')",
                    [g["batch"], g["snapshot"], g["interpretation"], g["file"]],
                )


def test_constraint_and_permission_failures_have_distinct_sqlstates(graph):
    with pytest.raises(DatabaseError) as invalid, transaction.atomic():
        execute(
            "INSERT INTO metadata.dataset_publication(dataset_id,generation_id,published_at) VALUES(%s,%s,now())",
            [graph["dataset"], graph["generation"]],
        )
    assert invalid.value.__cause__.sqlstate == "23503"
    execute("CREATE ROLE phase1b_test_denied NOLOGIN")
    execute("GRANT USAGE ON SCHEMA metadata TO phase1b_test_denied")
    execute("SET LOCAL ROLE phase1b_test_denied")
    try:
        with pytest.raises(DatabaseError) as denied, transaction.atomic():
            execute(
                "INSERT INTO metadata.publication_certificate(generation_id,dataset_id,certified_at,rule_set_version,evidence_sha256) VALUES(%s,%s,now(),'v',%s)",
                [graph["generation"], graph["dataset"], H],
            )
        assert denied.value.__cause__.sqlstate == "42501"
    finally:
        execute("RESET ROLE")


def test_referenced_period_cannot_be_reinterpreted(graph):
    add_observation(graph, Decimal("0"))
    rejects("UPDATE core.reference_period SET frequency='changed' WHERE id=%s", [graph["period"]])


def test_incompatible_mapping_and_audit_raw_references(graph):
    g = graph
    other_snapshot = insert(
        "INSERT INTO metadata.source_snapshot(dataset_id,archive_sha256,archive_size,archive_locator,licence_id) VALUES(%s,%s,2,'other',%s)",
        [g["dataset"], "b" * 64, g["licence"]],
    )
    other_interpretation = insert(
        "INSERT INTO metadata.metadata_interpretation(snapshot_id,interpretation_version,config_sha256) VALUES(%s,'v1',%s)",
        [other_snapshot, H],
    )
    other_unit = insert(
        "INSERT INTO core.unit(snapshot_id,metadata_interpretation_id,source_unit_id,label) VALUES(%s,%s,'1','U')",
        [other_snapshot, other_interpretation],
    )
    other_series = insert(
        "INSERT INTO core.series_mapping(snapshot_id,metadata_interpretation_id,source_vector,source_coordinate,unit_id,scalar_id,scalar_label,published_decimals) VALUES(%s,%s,'v1','1',%s,'0','units',2)",
        [other_snapshot, other_interpretation, other_unit],
    )
    obs = add_observation(g, None)
    rejects("UPDATE core.observation SET series_mapping_id=%s WHERE id=%s", [other_series, obs])
    other_file = insert(
        "INSERT INTO metadata.source_file(snapshot_id,member_path,role,sha256,byte_size) VALUES(%s,'other','data',%s,1)",
        [g["snapshot"], H],
    )
    execution = insert(
        "INSERT INTO audit.execution(dataset_id,snapshot_id,generation_id,status,pipeline_version) VALUES(%s,%s,%s,'running','v')",
        [g["dataset"], g["snapshot"], g["generation"]],
    )
    issue = insert(
        "INSERT INTO audit.issue(execution_id,dataset_id,snapshot_id,generation_id,rule_key,rule_version,severity,blocking,summary) VALUES(%s,%s,%s,%s,'x','1','error',true,'x')",
        [execution, g["dataset"], g["snapshot"], g["generation"]],
    )
    rejects(
        "INSERT INTO audit.rejected_record(execution_id,issue_id,dataset_id,snapshot_id,source_file_id,parse_batch_id,raw_record_id,reason_code) VALUES(%s,%s,%s,%s,%s,%s,%s,'x')",
        [execution, issue, g["dataset"], g["snapshot"], other_file, g["batch"], g["raw"]],
    )
    rejects(
        "INSERT INTO audit.issue(execution_id,dataset_id,snapshot_id,generation_id,rule_key,rule_version,severity,blocking,summary) VALUES(%s,%s,%s,%s,'x','1','error',true,'x')",
        [execution, g["dataset"], other_snapshot, g["generation"]],
    )


def test_limited_ingest_role_can_insert_unfrozen_raw(graph):
    execute("CREATE ROLE phase1b_test_ingest NOLOGIN")
    execute("GRANT USAGE ON SCHEMA raw TO phase1b_test_ingest")
    execute("GRANT SELECT, UPDATE ON raw.parse_batch TO phase1b_test_ingest")
    execute("GRANT INSERT ON raw.record TO phase1b_test_ingest")
    execute("GRANT USAGE ON SEQUENCE raw.record_id_seq TO phase1b_test_ingest")
    execute("SET LOCAL ROLE phase1b_test_ingest")
    try:
        execute(
            "INSERT INTO raw.record(parse_batch_id,snapshot_id,metadata_interpretation_id,source_file_id,source_row_number,fields) VALUES(%s,%s,%s,%s,5,'{}')",
            [graph["batch"], graph["snapshot"], graph["interpretation"], graph["file"]],
        )
        rejects("CREATE TABLE raw.not_allowed(id integer)")
    finally:
        execute("RESET ROLE")


@pytest.mark.django_db(transaction=True)
def test_audit_can_commit_independently_after_warehouse_rollback():
    src = insert(
        "INSERT INTO metadata.source(source_key,name) VALUES('audit-independent','synthetic')"
    )
    ds = insert(
        "INSERT INTO metadata.dataset(source_id,source_product_id,title) VALUES(%s,'audit','synthetic')",
        [src],
    )
    execution = insert(
        "INSERT INTO audit.execution(dataset_id,status,pipeline_version) VALUES(%s,'running','synthetic')",
        [ds],
    )
    with pytest.raises(RuntimeError), transaction.atomic():
        execute(
            "INSERT INTO audit.step(execution_id,name,attempt,status) VALUES(%s,'temporary',1,'running')",
            [execution],
        )
        raise RuntimeError("simulate failed warehouse transaction")
    execute(
        "INSERT INTO audit.issue(execution_id,dataset_id,rule_key,rule_version,severity,blocking,summary) VALUES(%s,%s,'rollback','1','error',true,'synthetic failure')",
        [execution, ds],
    )
    assert execute("SELECT count(*) FROM audit.step WHERE execution_id=%s", [execution])[0][0] == 0
    assert execute("SELECT count(*) FROM audit.issue WHERE execution_id=%s", [execution])[0][0] == 1


def test_public_has_no_warehouse_schema_or_function_privileges():
    assert (
        execute(
            "SELECT count(*) FROM pg_proc p JOIN pg_namespace n ON n.oid=p.pronamespace CROSS JOIN LATERAL aclexplode(coalesce(p.proacl,acldefault('f',p.proowner))) a WHERE n.nspname IN ('metadata','raw','core','audit') AND a.grantee=0 AND a.privilege_type='EXECUTE'"
        )[0][0]
        == 0
    )
    assert (
        execute(
            "SELECT count(*) FROM pg_namespace n CROSS JOIN LATERAL aclexplode(coalesce(n.nspacl,acldefault('n',n.nspowner))) a WHERE n.nspname IN ('metadata','raw','staging','core','audit','analytics') AND a.grantee=0 AND a.privilege_type='USAGE'"
        )[0][0]
        == 0
    )


@pytest.mark.parametrize(
    ("table", "key", "column", "new_value"),
    [
        ("metadata.metadata_interpretation", "interpretation", "interpretation_version", "v2"),
        ("metadata.metadata_interpretation", "interpretation", "config_sha256", "b" * 64),
        ("raw.parse_batch", "batch", "parser_version", "v2"),
        ("raw.parse_batch", "batch", "parser_config_sha256", "b" * 64),
        ("metadata.processing_generation", "generation", "pipeline_version", "v2"),
        ("metadata.processing_generation", "generation", "transform_config_sha256", "b" * 64),
        ("metadata.processing_generation", "generation", "reprocess_nonce", "other"),
    ],
)
def test_artifact_identity_immutable_before_completion(graph, table, key, column, new_value):
    with pytest.raises(DatabaseError) as error, transaction.atomic():
        execute(f"UPDATE {table} SET {column}=%s WHERE id=%s", [new_value, graph[key]])
    assert error.value.__cause__.sqlstate == "55000"


def test_rejection_requires_generation_batch_and_actual_row(graph):
    g = graph
    alternate_batch = insert(
        "INSERT INTO raw.parse_batch(snapshot_id,metadata_interpretation_id,parser_version,parser_config_sha256) VALUES(%s,%s,'v2',%s)",
        [g["snapshot"], g["interpretation"], H],
    )
    alternate_record = insert(
        "INSERT INTO raw.record(parse_batch_id,snapshot_id,metadata_interpretation_id,source_file_id,source_row_number,fields) VALUES(%s,%s,%s,%s,9,'{}')",
        [alternate_batch, g["snapshot"], g["interpretation"], g["file"]],
    )
    execution = insert(
        "INSERT INTO audit.execution(dataset_id,snapshot_id,generation_id,status,pipeline_version) VALUES(%s,%s,%s,'running','v')",
        [g["dataset"], g["snapshot"], g["generation"]],
    )
    # A null issue.generation_id still belongs to the execution's generation.
    issue = insert(
        "INSERT INTO audit.issue(execution_id,dataset_id,rule_key,rule_version,severity,blocking,summary) VALUES(%s,%s,'x','1','error',true,'x')",
        [execution, g["dataset"]],
    )
    sql = "INSERT INTO audit.rejected_record(execution_id,issue_id,dataset_id,snapshot_id,source_file_id,parse_batch_id,raw_record_id,logical_row_number,reason_code) VALUES(%s,%s,%s,%s,%s,%s,%s,%s,'x')"
    with pytest.raises(DatabaseError) as wrong_batch, transaction.atomic():
        execute(
            sql,
            [
                execution,
                issue,
                g["dataset"],
                g["snapshot"],
                g["file"],
                alternate_batch,
                alternate_record,
                9,
            ],
        )
    assert wrong_batch.value.__cause__.sqlstate == "23514"
    with pytest.raises(DatabaseError) as wrong_row, transaction.atomic():
        execute(
            sql, [execution, issue, g["dataset"], g["snapshot"], g["file"], g["batch"], g["raw"], 2]
        )
    assert wrong_row.value.__cause__.sqlstate in {"23514", "23503"}
    execute(
        sql, [execution, issue, g["dataset"], g["snapshot"], g["file"], g["batch"], g["raw"], 1]
    )
    rejects("UPDATE raw.record SET source_row_number=2 WHERE id=%s", [g["raw"]])
    rejects("UPDATE audit.execution SET generation_id=NULL WHERE id=%s", [execution])
    rejects("UPDATE audit.issue SET execution_id=%s WHERE id=%s", [execution + 1000, issue])
    assert (
        execute(
            "SELECT count(*) FROM audit.issue i JOIN audit.execution e ON e.id=i.execution_id WHERE e.generation_id=%s AND i.blocking",
            [g["generation"]],
        )[0][0]
        == 1
    )


def prepare_running_batch(graph):
    execute(
        "UPDATE metadata.metadata_interpretation SET state='running' WHERE id=%s",
        [graph["interpretation"]],
    )
    execute(
        "UPDATE metadata.metadata_interpretation SET state='completed' WHERE id=%s",
        [graph["interpretation"]],
    )
    execute("UPDATE raw.parse_batch SET state='running' WHERE id=%s", [graph["batch"]])


@pytest.mark.django_db(transaction=True)
@pytest.mark.parametrize("first", ["child", "parent"])
def test_completion_serializes_against_inserts(graph, first):
    g = graph
    prepare_running_batch(g)
    insert_sql = "INSERT INTO raw.record(parse_batch_id,snapshot_id,metadata_interpretation_id,source_file_id,source_row_number,fields) VALUES(%s,%s,%s,%s,77,'{}')"
    params = [g["batch"], g["snapshot"], g["interpretation"], g["file"]]
    with (
        concurrent_connection() as first_db,
        concurrent_connection() as second_db,
    ):
        assert first_db.execute("SHOW transaction_isolation").fetchone()[0] == "read committed"
        second_db.execute("SET lock_timeout='200ms'")
        with first_db.transaction():
            if first == "child":
                first_db.execute(insert_sql, params)
                with pytest.raises(psycopg.errors.LockNotAvailable):
                    second_db.execute(
                        "UPDATE raw.parse_batch SET state='completed' WHERE id=%s", [g["batch"]]
                    )
            else:
                first_db.execute(
                    "UPDATE raw.parse_batch SET state='completed' WHERE id=%s", [g["batch"]]
                )
                with pytest.raises(psycopg.errors.LockNotAvailable):
                    second_db.execute(insert_sql, params)
        if first == "child":
            second_db.execute(
                "UPDATE raw.parse_batch SET state='completed' WHERE id=%s", [g["batch"]]
            )
            assert (
                second_db.execute(
                    "SELECT count(*) FROM raw.record WHERE parse_batch_id=%s AND source_row_number=77",
                    [g["batch"]],
                ).fetchone()[0]
                == 1
            )
        with pytest.raises(psycopg.errors.ObjectNotInPrerequisiteState):
            second_db.execute(insert_sql, [*params])


@pytest.mark.django_db(transaction=True)
def test_isolation_probe_write():
    execute("INSERT INTO metadata.source(source_key,name) VALUES('isolation-probe','synthetic')")
    assert (
        execute("SELECT count(*) FROM metadata.source WHERE source_key='isolation-probe'")[0][0]
        == 1
    )


@pytest.mark.django_db(transaction=True)
def test_isolation_probe_absent():
    assert (
        execute("SELECT count(*) FROM metadata.source WHERE source_key='isolation-probe'")[0][0]
        == 0
    )


@pytest.mark.django_db(transaction=True)
def test_rollback_guard_locks_out_concurrent_writer():
    from importlib import import_module

    migration = import_module("apps.warehouse.migrations.0004_guards").Migration
    guard_only = migration.operations[0].reverse_sql.split("DROP TRIGGER", 1)[0]
    with transaction.atomic():
        execute(guard_only)
        with concurrent_connection() as other:
            other.execute("SET lock_timeout='200ms'")
            with pytest.raises(psycopg.errors.LockNotAvailable):
                other.execute(
                    "INSERT INTO metadata.source(source_key,name) VALUES('blocked','test')"
                )
