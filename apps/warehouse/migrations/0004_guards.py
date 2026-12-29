# ruff: noqa: E501
from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [("warehouse", "0003_publication")]

    operations = [
        migrations.RunSQL(
            sql="""
CREATE FUNCTION metadata.reject_mutation() RETURNS trigger LANGUAGE plpgsql SET search_path = pg_catalog AS $$
BEGIN RAISE EXCEPTION 'immutable historical record' USING ERRCODE='55000'; END $$;
CREATE TRIGGER immutable_snapshot BEFORE UPDATE OR DELETE ON metadata.source_snapshot FOR EACH ROW EXECUTE FUNCTION metadata.reject_mutation();
CREATE TRIGGER immutable_source_file BEFORE UPDATE OR DELETE ON metadata.source_file FOR EACH ROW EXECUTE FUNCTION metadata.reject_mutation();
CREATE TRIGGER immutable_history BEFORE UPDATE OR DELETE ON metadata.publication_history FOR EACH ROW EXECUTE FUNCTION metadata.reject_mutation();
CREATE TRIGGER immutable_certificate BEFORE UPDATE OR DELETE ON metadata.publication_certificate FOR EACH ROW EXECUTE FUNCTION metadata.reject_mutation();
CREATE FUNCTION metadata.no_certification() RETURNS trigger LANGUAGE plpgsql SET search_path = pg_catalog AS $$
BEGIN RAISE EXCEPTION 'certification unavailable in Phase 1B' USING ERRCODE='55000'; END $$;
CREATE TRIGGER certification_disabled BEFORE INSERT ON metadata.publication_certificate FOR EACH ROW EXECUTE FUNCTION metadata.no_certification();
CREATE FUNCTION metadata.state_guard() RETURNS trigger LANGUAGE plpgsql SET search_path = pg_catalog AS $$
BEGIN
 IF TG_OP='INSERT' THEN
  IF NEW.state <> 'pending' THEN RAISE EXCEPTION 'initial state must be pending' USING ERRCODE='55000'; END IF;
  RETURN NEW;
 END IF;
 IF TG_OP='DELETE' THEN
  IF OLD.state IN ('completed','succeeded') THEN RAISE EXCEPTION 'completed state immutable' USING ERRCODE='55000'; END IF;
  RETURN OLD;
 END IF;
 IF OLD.state IN ('completed','succeeded') THEN RAISE EXCEPTION 'completed state immutable' USING ERRCODE='55000'; END IF;
 IF TG_TABLE_SCHEMA='metadata' AND TG_TABLE_NAME='metadata_interpretation' AND
    (to_jsonb(NEW) - ARRAY['state']) IS DISTINCT FROM (to_jsonb(OLD) - ARRAY['state']) THEN
  RAISE EXCEPTION 'interpretation identity immutable' USING ERRCODE='55000';
 END IF;
 IF TG_TABLE_SCHEMA='raw' AND TG_TABLE_NAME='parse_batch' AND
    (to_jsonb(NEW) - ARRAY['state','finished_at']) IS DISTINCT FROM (to_jsonb(OLD) - ARRAY['state','finished_at']) THEN
  RAISE EXCEPTION 'parse batch identity immutable' USING ERRCODE='55000';
 END IF;
 IF TG_TABLE_SCHEMA='metadata' AND TG_TABLE_NAME='processing_generation' AND
    (to_jsonb(NEW) - ARRAY['state','finished_at','input_count','accepted_count','rejected_count','loaded_count','blocking_issue_count','reconciled']) IS DISTINCT FROM
    (to_jsonb(OLD) - ARRAY['state','finished_at','input_count','accepted_count','rejected_count','loaded_count','blocking_issue_count','reconciled']) THEN
  RAISE EXCEPTION 'generation identity immutable' USING ERRCODE='55000';
 END IF;
 IF NEW.state <> OLD.state AND NOT ((OLD.state='pending' AND NEW.state IN ('running','failed')) OR (OLD.state='running' AND NEW.state IN ('completed','succeeded','failed')) OR (OLD.state='failed' AND NEW.state='running')) THEN
  RAISE EXCEPTION 'invalid state transition' USING ERRCODE='55000';
 END IF;
 IF TG_TABLE_NAME='processing_generation' AND NEW.state='succeeded' THEN
  RAISE EXCEPTION 'generation success unavailable in Phase 1B' USING ERRCODE='55000';
 END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER interpretation_state BEFORE INSERT OR UPDATE OR DELETE ON metadata.metadata_interpretation FOR EACH ROW EXECUTE FUNCTION metadata.state_guard();
CREATE TRIGGER batch_state BEFORE INSERT OR UPDATE OR DELETE ON raw.parse_batch FOR EACH ROW EXECUTE FUNCTION metadata.state_guard();
CREATE TRIGGER generation_state BEFORE INSERT OR UPDATE OR DELETE ON metadata.processing_generation FOR EACH ROW EXECUTE FUNCTION metadata.state_guard();
CREATE FUNCTION metadata.guard_interpretation_child() RETURNS trigger LANGUAGE plpgsql SET search_path = pg_catalog AS $$
DECLARE target bigint; st text;
BEGIN
 target := CASE WHEN TG_OP='DELETE' THEN OLD.metadata_interpretation_id ELSE NEW.metadata_interpretation_id END;
 IF TG_OP='UPDATE' AND NEW.metadata_interpretation_id <> OLD.metadata_interpretation_id THEN RAISE EXCEPTION 'cannot move semantic record' USING ERRCODE='55000'; END IF;
 SELECT state INTO st FROM metadata.metadata_interpretation WHERE id=target FOR UPDATE;
 IF st='completed' THEN RAISE EXCEPTION 'completed interpretation is immutable' USING ERRCODE='55000'; END IF;
 IF TG_OP='DELETE' THEN RETURN OLD; END IF; RETURN NEW;
END $$;
CREATE TRIGGER dimension_frozen BEFORE INSERT OR UPDATE OR DELETE ON core.dimension FOR EACH ROW EXECUTE FUNCTION metadata.guard_interpretation_child();
CREATE TRIGGER member_frozen BEFORE INSERT OR UPDATE OR DELETE ON core.dimension_member FOR EACH ROW EXECUTE FUNCTION metadata.guard_interpretation_child();
CREATE TRIGGER unit_frozen BEFORE INSERT OR UPDATE OR DELETE ON core.unit FOR EACH ROW EXECUTE FUNCTION metadata.guard_interpretation_child();
CREATE TRIGGER series_frozen BEFORE INSERT OR UPDATE OR DELETE ON core.series_mapping FOR EACH ROW EXECUTE FUNCTION metadata.guard_interpretation_child();
CREATE TRIGGER series_member_frozen BEFORE INSERT OR UPDATE OR DELETE ON core.series_member FOR EACH ROW EXECUTE FUNCTION metadata.guard_interpretation_child();
CREATE FUNCTION raw.guard_record() RETURNS trigger LANGUAGE plpgsql SET search_path = pg_catalog AS $$
DECLARE target bigint; st text;
BEGIN
 target := CASE WHEN TG_OP='DELETE' THEN OLD.parse_batch_id ELSE NEW.parse_batch_id END;
 IF TG_OP='UPDATE' AND NEW.parse_batch_id <> OLD.parse_batch_id THEN RAISE EXCEPTION 'cannot move raw record' USING ERRCODE='55000'; END IF;
 SELECT state INTO st FROM raw.parse_batch WHERE id=target FOR UPDATE;
 IF st='completed' THEN RAISE EXCEPTION 'completed raw batch immutable' USING ERRCODE='55000'; END IF;
 IF TG_OP='DELETE' THEN RETURN OLD; END IF; RETURN NEW;
END $$;
CREATE TRIGGER record_frozen BEFORE INSERT OR UPDATE OR DELETE ON raw.record FOR EACH ROW EXECUTE FUNCTION raw.guard_record();
CREATE FUNCTION core.guard_observation() RETURNS trigger LANGUAGE plpgsql SET search_path = pg_catalog AS $$
DECLARE target bigint; st text;
BEGIN
 target := CASE WHEN TG_OP='DELETE' THEN OLD.generation_id ELSE NEW.generation_id END;
 IF TG_OP='UPDATE' AND NEW.generation_id <> OLD.generation_id THEN RAISE EXCEPTION 'cannot move observation' USING ERRCODE='55000'; END IF;
 SELECT state INTO st FROM metadata.processing_generation WHERE id=target FOR UPDATE;
 IF TG_OP <> 'DELETE' THEN PERFORM 1 FROM core.reference_period WHERE id=NEW.reference_period_id FOR UPDATE; END IF;
 IF st='succeeded' THEN RAISE EXCEPTION 'successful generation immutable' USING ERRCODE='55000'; END IF;
 IF TG_OP='DELETE' THEN RETURN OLD; END IF; RETURN NEW;
END $$;
CREATE TRIGGER observation_frozen BEFORE INSERT OR UPDATE OR DELETE ON core.observation FOR EACH ROW EXECUTE FUNCTION core.guard_observation();
CREATE FUNCTION metadata.guard_snapshot_children() RETURNS trigger LANGUAGE plpgsql SET search_path = pg_catalog AS $$
DECLARE target bigint;
BEGIN
 target := CASE WHEN TG_OP='DELETE' THEN OLD.snapshot_id ELSE NEW.snapshot_id END;
 PERFORM 1 FROM metadata.source_snapshot WHERE id=target FOR UPDATE;
 IF TG_TABLE_NAME='source_file' AND EXISTS(SELECT 1 FROM metadata.metadata_interpretation WHERE snapshot_id=target AND state='completed') THEN RAISE EXCEPTION 'snapshot files frozen' USING ERRCODE='55000'; END IF;
 IF TG_OP='DELETE' THEN RETURN OLD; END IF; RETURN NEW;
END $$;
CREATE TRIGGER source_file_guard BEFORE INSERT ON metadata.source_file FOR EACH ROW EXECUTE FUNCTION metadata.guard_snapshot_children();
CREATE TRIGGER interpretation_snapshot_lock BEFORE INSERT OR UPDATE ON metadata.metadata_interpretation FOR EACH ROW EXECUTE FUNCTION metadata.guard_snapshot_children();
CREATE FUNCTION metadata.guard_parent() RETURNS trigger LANGUAGE plpgsql SET search_path = pg_catalog AS $$
BEGIN
 IF TG_TABLE_NAME='licence' AND EXISTS(SELECT 1 FROM metadata.source_snapshot WHERE licence_id=OLD.id) THEN RAISE EXCEPTION 'referenced licence immutable' USING ERRCODE='55000'; END IF;
 IF TG_TABLE_NAME='dataset' AND EXISTS(SELECT 1 FROM metadata.source_snapshot WHERE dataset_id=OLD.id) THEN
  IF TG_OP='DELETE' THEN RAISE EXCEPTION 'referenced dataset immutable' USING ERRCODE='55000'; END IF;
  IF (to_jsonb(NEW) - 'licence_id') IS DISTINCT FROM (to_jsonb(OLD) - 'licence_id') THEN RAISE EXCEPTION 'referenced dataset identity immutable' USING ERRCODE='55000'; END IF;
 END IF;
 IF TG_TABLE_NAME='source' AND EXISTS(SELECT 1 FROM metadata.dataset d JOIN metadata.source_snapshot s ON s.dataset_id=d.id WHERE d.source_id=OLD.id) THEN RAISE EXCEPTION 'referenced source immutable' USING ERRCODE='55000'; END IF;
 IF TG_OP='DELETE' THEN RETURN OLD; END IF; RETURN NEW;
END $$;
CREATE TRIGGER licence_guard BEFORE UPDATE OR DELETE ON metadata.licence FOR EACH ROW EXECUTE FUNCTION metadata.guard_parent();
CREATE TRIGGER dataset_guard BEFORE UPDATE OR DELETE ON metadata.dataset FOR EACH ROW EXECUTE FUNCTION metadata.guard_parent();
CREATE TRIGGER source_guard BEFORE UPDATE OR DELETE ON metadata.source FOR EACH ROW EXECUTE FUNCTION metadata.guard_parent();
CREATE FUNCTION metadata.lock_snapshot_parents() RETURNS trigger LANGUAGE plpgsql SET search_path = pg_catalog AS $$
DECLARE v_source_id bigint;
BEGIN
 SELECT source_id INTO v_source_id FROM metadata.dataset WHERE id=NEW.dataset_id FOR UPDATE;
 PERFORM 1 FROM metadata.source WHERE id=v_source_id FOR UPDATE;
 PERFORM 1 FROM metadata.licence WHERE id=NEW.licence_id FOR UPDATE;
 RETURN NEW;
END $$;
CREATE TRIGGER snapshot_parent_lock BEFORE INSERT ON metadata.source_snapshot FOR EACH ROW EXECUTE FUNCTION metadata.lock_snapshot_parents();
CREATE FUNCTION core.guard_period() RETURNS trigger LANGUAGE plpgsql SET search_path=pg_catalog AS $$
BEGIN
 IF EXISTS(SELECT 1 FROM core.observation o WHERE o.reference_period_id=OLD.id) THEN RAISE EXCEPTION 'published period immutable' USING ERRCODE='55000'; END IF;
 IF TG_OP='DELETE' THEN RETURN OLD; END IF; RETURN NEW;
END $$;
CREATE TRIGGER period_guard BEFORE UPDATE OR DELETE ON core.reference_period FOR EACH ROW EXECUTE FUNCTION core.guard_period();
REVOKE ALL ON ALL FUNCTIONS IN SCHEMA metadata,raw,core FROM PUBLIC;

CREATE FUNCTION raw.check_batch_completion() RETURNS trigger LANGUAGE plpgsql SET search_path=pg_catalog AS $$
DECLARE st text;
BEGIN
 IF NEW.state='completed' AND OLD.state <> 'completed' THEN
  SELECT state INTO st FROM metadata.metadata_interpretation WHERE id=NEW.metadata_interpretation_id FOR UPDATE;
  IF st IS DISTINCT FROM 'completed' THEN RAISE EXCEPTION 'metadata interpretation not completed' USING ERRCODE='55000'; END IF;
 END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER batch_completion BEFORE UPDATE ON raw.parse_batch FOR EACH ROW EXECUTE FUNCTION raw.check_batch_completion();
REVOKE ALL ON ALL FUNCTIONS IN SCHEMA metadata,raw,core FROM PUBLIC;
CREATE FUNCTION audit.guard_execution_context() RETURNS trigger LANGUAGE plpgsql SET search_path=pg_catalog AS $$
BEGIN
 IF (NEW.dataset_id,NEW.snapshot_id,NEW.generation_id) IS DISTINCT FROM (OLD.dataset_id,OLD.snapshot_id,OLD.generation_id) THEN
  RAISE EXCEPTION 'execution context immutable' USING ERRCODE='55000';
 END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER execution_context_immutable BEFORE UPDATE ON audit.execution FOR EACH ROW EXECUTE FUNCTION audit.guard_execution_context();
CREATE FUNCTION audit.guard_issue_context() RETURNS trigger LANGUAGE plpgsql SET search_path=pg_catalog AS $$
BEGIN
 IF (NEW.execution_id,NEW.dataset_id,NEW.snapshot_id,NEW.generation_id) IS DISTINCT FROM (OLD.execution_id,OLD.dataset_id,OLD.snapshot_id,OLD.generation_id) THEN
  RAISE EXCEPTION 'issue context immutable' USING ERRCODE='55000';
 END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER issue_context_immutable BEFORE UPDATE ON audit.issue FOR EACH ROW EXECUTE FUNCTION audit.guard_issue_context();
CREATE FUNCTION audit.guard_rejection_lineage() RETURNS trigger LANGUAGE plpgsql SET search_path=pg_catalog AS $$
DECLARE expected_batch bigint; actual_row bigint;
BEGIN
 SELECT g.parse_batch_id INTO expected_batch FROM audit.execution e
 LEFT JOIN metadata.processing_generation g ON g.id=e.generation_id AND g.dataset_id=e.dataset_id
 WHERE e.id=NEW.execution_id FOR KEY SHARE OF e;
 IF expected_batch IS NOT NULL AND NEW.parse_batch_id IS NOT NULL AND expected_batch <> NEW.parse_batch_id THEN
  RAISE EXCEPTION 'rejection parse batch conflicts with execution generation' USING ERRCODE='23514';
 END IF;
 IF NEW.raw_record_id IS NOT NULL AND NEW.logical_row_number IS NOT NULL THEN
  SELECT source_row_number INTO actual_row FROM raw.record WHERE id=NEW.raw_record_id;
  IF actual_row IS DISTINCT FROM NEW.logical_row_number THEN
   RAISE EXCEPTION 'rejection logical row conflicts with raw record' USING ERRCODE='23514';
  END IF;
 END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER rejection_lineage BEFORE INSERT OR UPDATE ON audit.rejected_record FOR EACH ROW EXECUTE FUNCTION audit.guard_rejection_lineage();
REVOKE ALL ON ALL FUNCTIONS IN SCHEMA audit FROM PUBLIC;

""",
            reverse_sql="""
DO $$
DECLARE r record; has_rows boolean;
BEGIN
 FOR r IN SELECT schemaname, tablename FROM pg_catalog.pg_tables WHERE schemaname IN ('metadata','raw','staging','core','audit','analytics') ORDER BY schemaname, tablename LOOP
  EXECUTE format('LOCK TABLE %I.%I IN ACCESS EXCLUSIVE MODE',r.schemaname,r.tablename);
 END LOOP;
 FOR r IN SELECT schemaname, tablename FROM pg_catalog.pg_tables WHERE schemaname IN ('metadata','raw','staging','core','audit','analytics') ORDER BY schemaname, tablename LOOP
  EXECUTE format('SELECT EXISTS (SELECT 1 FROM %I.%I LIMIT 1)',r.schemaname,r.tablename) INTO has_rows;
  IF has_rows THEN RAISE EXCEPTION 'warehouse rollback refused: %.% contains data',r.schemaname,r.tablename; END IF;
 END LOOP;
END $$;
DROP TRIGGER issue_context_immutable ON audit.issue;
DROP FUNCTION audit.guard_issue_context() RESTRICT;
DROP TRIGGER rejection_lineage ON audit.rejected_record;
DROP TRIGGER execution_context_immutable ON audit.execution;
DROP FUNCTION audit.guard_rejection_lineage(), audit.guard_execution_context() RESTRICT;
DROP TRIGGER batch_completion ON raw.parse_batch;
DROP FUNCTION raw.check_batch_completion() RESTRICT;
DROP TRIGGER period_guard ON core.reference_period;
DROP TRIGGER snapshot_parent_lock ON metadata.source_snapshot;
DROP TRIGGER source_guard ON metadata.source; DROP TRIGGER dataset_guard ON metadata.dataset; DROP TRIGGER licence_guard ON metadata.licence;
DROP TRIGGER interpretation_snapshot_lock ON metadata.metadata_interpretation; DROP TRIGGER source_file_guard ON metadata.source_file;
DROP TRIGGER observation_frozen ON core.observation; DROP TRIGGER record_frozen ON raw.record;
DROP TRIGGER series_member_frozen ON core.series_member; DROP TRIGGER series_frozen ON core.series_mapping; DROP TRIGGER unit_frozen ON core.unit; DROP TRIGGER member_frozen ON core.dimension_member; DROP TRIGGER dimension_frozen ON core.dimension;
DROP TRIGGER generation_state ON metadata.processing_generation; DROP TRIGGER batch_state ON raw.parse_batch; DROP TRIGGER interpretation_state ON metadata.metadata_interpretation;
DROP TRIGGER certification_disabled ON metadata.publication_certificate; DROP TRIGGER immutable_certificate ON metadata.publication_certificate; DROP TRIGGER immutable_history ON metadata.publication_history; DROP TRIGGER immutable_source_file ON metadata.source_file; DROP TRIGGER immutable_snapshot ON metadata.source_snapshot;
DROP FUNCTION core.guard_period(), metadata.lock_snapshot_parents(), metadata.guard_parent(), metadata.guard_snapshot_children(), core.guard_observation(), raw.guard_record(), metadata.guard_interpretation_child(), metadata.state_guard(), metadata.no_certification(), metadata.reject_mutation() RESTRICT;
""",
        ),
    ]
