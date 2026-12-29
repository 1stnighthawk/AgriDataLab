# Phase 1B implemented schema and constraint inventory

Generated from PostgreSQL 18 `pg_catalog` after clean install, empty rollback and reapplication in an isolated database. Names and definitions reflect that verified schema. Foreign keys, unique, check and NOT NULL constraints are PostgreSQL-enforced. No warehouse data was loaded into the owner database.

## metadata

### metadata.dataset

| Column | PostgreSQL type | Nullable | Default |
| --- | --- | --- | --- |
| `id` | `bigint` | no | `—` |
| `source_id` | `bigint` | no | `—` |
| `source_product_id` | `text` | no | `—` |
| `title` | `text` | no | `—` |
| `url` | `text` | yes | `—` |
| `licence_id` | `bigint` | yes | `—` |

Constraints (including PostgreSQL 18 named NOT NULL entries):

- `dataset_id_not_null`: `NOT NULL id`
- `dataset_licence_id_fkey`: `FOREIGN KEY (licence_id) REFERENCES metadata.licence(id)`
- `dataset_pkey`: `PRIMARY KEY (id)`
- `dataset_source_id_fkey`: `FOREIGN KEY (source_id) REFERENCES metadata.source(id)`
- `dataset_source_id_not_null`: `NOT NULL source_id`
- `dataset_source_id_source_product_id_key`: `UNIQUE (source_id, source_product_id)`
- `dataset_source_product_id_check`: `CHECK ((btrim(source_product_id) <> ''::text))`
- `dataset_source_product_id_not_null`: `NOT NULL source_product_id`
- `dataset_title_not_null`: `NOT NULL title`

User triggers:

- `dataset_guard`: `CREATE TRIGGER dataset_guard BEFORE DELETE OR UPDATE ON metadata.dataset FOR EACH ROW EXECUTE FUNCTION metadata.guard_parent()`

### metadata.dataset_publication

| Column | PostgreSQL type | Nullable | Default |
| --- | --- | --- | --- |
| `dataset_id` | `bigint` | no | `—` |
| `generation_id` | `bigint` | no | `—` |
| `published_at` | `timestamp with time zone` | no | `—` |

Constraints (including PostgreSQL 18 named NOT NULL entries):

- `dataset_publication_dataset_id_fkey`: `FOREIGN KEY (dataset_id) REFERENCES metadata.dataset(id)`
- `dataset_publication_dataset_id_not_null`: `NOT NULL dataset_id`
- `dataset_publication_generation_id_dataset_id_fkey`: `FOREIGN KEY (generation_id, dataset_id) REFERENCES metadata.publication_certificate(generation_id, dataset_id)`
- `dataset_publication_generation_id_not_null`: `NOT NULL generation_id`
- `dataset_publication_pkey`: `PRIMARY KEY (dataset_id)`
- `dataset_publication_published_at_not_null`: `NOT NULL published_at`

### metadata.licence

| Column | PostgreSQL type | Nullable | Default |
| --- | --- | --- | --- |
| `id` | `bigint` | no | `—` |
| `name` | `text` | no | `—` |
| `terms_url` | `text` | no | `—` |
| `attribution` | `text` | no | `—` |
| `reviewed_at` | `timestamp with time zone` | yes | `—` |
| `notes` | `text` | yes | `—` |

Constraints (including PostgreSQL 18 named NOT NULL entries):

- `licence_attribution_not_null`: `NOT NULL attribution`
- `licence_id_not_null`: `NOT NULL id`
- `licence_name_not_null`: `NOT NULL name`
- `licence_pkey`: `PRIMARY KEY (id)`
- `licence_terms_url_not_null`: `NOT NULL terms_url`

User triggers:

- `licence_guard`: `CREATE TRIGGER licence_guard BEFORE DELETE OR UPDATE ON metadata.licence FOR EACH ROW EXECUTE FUNCTION metadata.guard_parent()`

### metadata.metadata_interpretation

| Column | PostgreSQL type | Nullable | Default |
| --- | --- | --- | --- |
| `id` | `bigint` | no | `—` |
| `snapshot_id` | `bigint` | no | `—` |
| `interpretation_version` | `text` | no | `—` |
| `config_sha256` | `text` | no | `—` |
| `evidence_file_id` | `bigint` | yes | `—` |
| `created_at` | `timestamp with time zone` | no | `now()` |
| `state` | `text` | no | `'pending'::text` |

Constraints (including PostgreSQL 18 named NOT NULL entries):

- `metadata_interpretation_config_sha256_check`: `CHECK ((config_sha256 ~ '^[0-9a-f]{64}$'::text))`
- `metadata_interpretation_config_sha256_not_null`: `NOT NULL config_sha256`
- `metadata_interpretation_created_at_not_null`: `NOT NULL created_at`
- `metadata_interpretation_evidence_file_id_snapshot_id_fkey`: `FOREIGN KEY (evidence_file_id, snapshot_id) REFERENCES metadata.source_file(id, snapshot_id)`
- `metadata_interpretation_id_not_null`: `NOT NULL id`
- `metadata_interpretation_id_snapshot_id_key`: `UNIQUE (id, snapshot_id)`
- `metadata_interpretation_interpretation_version_not_null`: `NOT NULL interpretation_version`
- `metadata_interpretation_pkey`: `PRIMARY KEY (id)`
- `metadata_interpretation_snapshot_id_fkey`: `FOREIGN KEY (snapshot_id) REFERENCES metadata.source_snapshot(id)`
- `metadata_interpretation_snapshot_id_interpretation_version__key`: `UNIQUE (snapshot_id, interpretation_version, config_sha256)`
- `metadata_interpretation_snapshot_id_not_null`: `NOT NULL snapshot_id`
- `metadata_interpretation_state_check`: `CHECK ((state = ANY (ARRAY['pending'::text, 'running'::text, 'completed'::text, 'failed'::text])))`
- `metadata_interpretation_state_not_null`: `NOT NULL state`

User triggers:

- `interpretation_snapshot_lock`: `CREATE TRIGGER interpretation_snapshot_lock BEFORE INSERT OR UPDATE ON metadata.metadata_interpretation FOR EACH ROW EXECUTE FUNCTION metadata.guard_snapshot_children()`
- `interpretation_state`: `CREATE TRIGGER interpretation_state BEFORE INSERT OR DELETE OR UPDATE ON metadata.metadata_interpretation FOR EACH ROW EXECUTE FUNCTION metadata.state_guard()`

### metadata.processing_generation

| Column | PostgreSQL type | Nullable | Default |
| --- | --- | --- | --- |
| `id` | `bigint` | no | `—` |
| `dataset_id` | `bigint` | no | `—` |
| `snapshot_id` | `bigint` | no | `—` |
| `parse_batch_id` | `bigint` | no | `—` |
| `metadata_interpretation_id` | `bigint` | no | `—` |
| `pipeline_version` | `text` | no | `—` |
| `transform_config_sha256` | `text` | no | `—` |
| `reprocess_nonce` | `text` | no | `''::text` |
| `state` | `text` | no | `'pending'::text` |
| `created_at` | `timestamp with time zone` | no | `now()` |
| `finished_at` | `timestamp with time zone` | yes | `—` |
| `input_count` | `bigint` | yes | `—` |
| `accepted_count` | `bigint` | yes | `—` |
| `rejected_count` | `bigint` | yes | `—` |
| `loaded_count` | `bigint` | yes | `—` |
| `blocking_issue_count` | `bigint` | yes | `—` |
| `reconciled` | `boolean` | no | `false` |

Constraints (including PostgreSQL 18 named NOT NULL entries):

- `processing_generation_accepted_count_check`: `CHECK ((accepted_count >= 0))`
- `processing_generation_blocking_issue_count_check`: `CHECK ((blocking_issue_count >= 0))`
- `processing_generation_check`: `CHECK (((finished_at IS NULL) OR (finished_at >= created_at)))`
- `processing_generation_created_at_not_null`: `NOT NULL created_at`
- `processing_generation_dataset_id_not_null`: `NOT NULL dataset_id`
- `processing_generation_id_dataset_id_key`: `UNIQUE (id, dataset_id)`
- `processing_generation_id_dataset_id_snapshot_id_key`: `UNIQUE (id, dataset_id, snapshot_id)`
- `processing_generation_id_dataset_id_snapshot_id_parse_batch_key`: `UNIQUE (id, dataset_id, snapshot_id, parse_batch_id, metadata_interpretation_id)`
- `processing_generation_id_not_null`: `NOT NULL id`
- `processing_generation_id_snapshot_id_key`: `UNIQUE (id, snapshot_id)`
- `processing_generation_input_count_check`: `CHECK ((input_count >= 0))`
- `processing_generation_loaded_count_check`: `CHECK ((loaded_count >= 0))`
- `processing_generation_metadata_interpretation_id_not_null`: `NOT NULL metadata_interpretation_id`
- `processing_generation_parse_batch_id_not_null`: `NOT NULL parse_batch_id`
- `processing_generation_parse_batch_id_snapshot_id_metadata__fkey`: `FOREIGN KEY (parse_batch_id, snapshot_id, metadata_interpretation_id) REFERENCES raw.parse_batch(id, snapshot_id, metadata_interpretation_id)`
- `processing_generation_pipeline_version_not_null`: `NOT NULL pipeline_version`
- `processing_generation_pkey`: `PRIMARY KEY (id)`
- `processing_generation_reconciled_not_null`: `NOT NULL reconciled`
- `processing_generation_rejected_count_check`: `CHECK ((rejected_count >= 0))`
- `processing_generation_reprocess_nonce_not_null`: `NOT NULL reprocess_nonce`
- `processing_generation_snapshot_id_dataset_id_fkey`: `FOREIGN KEY (snapshot_id, dataset_id) REFERENCES metadata.source_snapshot(id, dataset_id)`
- `processing_generation_snapshot_id_not_null`: `NOT NULL snapshot_id`
- `processing_generation_snapshot_id_parse_batch_id_metadata_i_key`: `UNIQUE (snapshot_id, parse_batch_id, metadata_interpretation_id, pipeline_version, transform_config_sha256, reprocess_nonce)`
- `processing_generation_state_check`: `CHECK ((state = ANY (ARRAY['pending'::text, 'running'::text, 'succeeded'::text, 'failed'::text])))`
- `processing_generation_state_not_null`: `NOT NULL state`
- `processing_generation_transform_config_sha256_check`: `CHECK ((transform_config_sha256 ~ '^[0-9a-f]{64}$'::text))`
- `processing_generation_transform_config_sha256_not_null`: `NOT NULL transform_config_sha256`

User triggers:

- `generation_state`: `CREATE TRIGGER generation_state BEFORE INSERT OR DELETE OR UPDATE ON metadata.processing_generation FOR EACH ROW EXECUTE FUNCTION metadata.state_guard()`

### metadata.publication_certificate

| Column | PostgreSQL type | Nullable | Default |
| --- | --- | --- | --- |
| `generation_id` | `bigint` | no | `—` |
| `dataset_id` | `bigint` | no | `—` |
| `certified_at` | `timestamp with time zone` | no | `—` |
| `rule_set_version` | `text` | no | `—` |
| `evidence_sha256` | `text` | no | `—` |

Constraints (including PostgreSQL 18 named NOT NULL entries):

- `publication_certificate_certified_at_not_null`: `NOT NULL certified_at`
- `publication_certificate_dataset_id_not_null`: `NOT NULL dataset_id`
- `publication_certificate_evidence_sha256_check`: `CHECK ((evidence_sha256 ~ '^[0-9a-f]{64}$'::text))`
- `publication_certificate_evidence_sha256_not_null`: `NOT NULL evidence_sha256`
- `publication_certificate_generation_id_dataset_id_fkey`: `FOREIGN KEY (generation_id, dataset_id) REFERENCES metadata.processing_generation(id, dataset_id)`
- `publication_certificate_generation_id_not_null`: `NOT NULL generation_id`
- `publication_certificate_pkey`: `PRIMARY KEY (generation_id, dataset_id)`
- `publication_certificate_rule_set_version_not_null`: `NOT NULL rule_set_version`

User triggers:

- `certification_disabled`: `CREATE TRIGGER certification_disabled BEFORE INSERT ON metadata.publication_certificate FOR EACH ROW EXECUTE FUNCTION metadata.no_certification()`
- `immutable_certificate`: `CREATE TRIGGER immutable_certificate BEFORE DELETE OR UPDATE ON metadata.publication_certificate FOR EACH ROW EXECUTE FUNCTION metadata.reject_mutation()`

### metadata.publication_history

| Column | PostgreSQL type | Nullable | Default |
| --- | --- | --- | --- |
| `id` | `bigint` | no | `—` |
| `dataset_id` | `bigint` | no | `—` |
| `generation_id` | `bigint` | no | `—` |
| `published_at` | `timestamp with time zone` | no | `—` |
| `actor` | `text` | yes | `—` |
| `reason` | `text` | yes | `—` |

Constraints (including PostgreSQL 18 named NOT NULL entries):

- `publication_history_dataset_id_not_null`: `NOT NULL dataset_id`
- `publication_history_generation_id_dataset_id_fkey`: `FOREIGN KEY (generation_id, dataset_id) REFERENCES metadata.publication_certificate(generation_id, dataset_id)`
- `publication_history_generation_id_not_null`: `NOT NULL generation_id`
- `publication_history_id_not_null`: `NOT NULL id`
- `publication_history_pkey`: `PRIMARY KEY (id)`
- `publication_history_published_at_not_null`: `NOT NULL published_at`

User triggers:

- `immutable_history`: `CREATE TRIGGER immutable_history BEFORE DELETE OR UPDATE ON metadata.publication_history FOR EACH ROW EXECUTE FUNCTION metadata.reject_mutation()`

### metadata.retrieval_event

| Column | PostgreSQL type | Nullable | Default |
| --- | --- | --- | --- |
| `id` | `bigint` | no | `—` |
| `dataset_id` | `bigint` | no | `—` |
| `snapshot_id` | `bigint` | yes | `—` |
| `source_url` | `text` | yes | `—` |
| `retrieval_started_at` | `timestamp with time zone` | yes | `—` |
| `retrieval_finished_at` | `timestamp with time zone` | yes | `—` |
| `local_acquired_at` | `timestamp with time zone` | yes | `—` |
| `registered_at` | `timestamp with time zone` | no | `now()` |
| `outcome` | `text` | no | `—` |
| `error_summary` | `text` | yes | `—` |

Constraints (including PostgreSQL 18 named NOT NULL entries):

- `retrieval_event_check`: `CHECK (((retrieval_finished_at IS NULL) OR (retrieval_started_at IS NULL) OR (retrieval_finished_at >= retrieval_started_at)))`
- `retrieval_event_dataset_id_fkey`: `FOREIGN KEY (dataset_id) REFERENCES metadata.dataset(id)`
- `retrieval_event_dataset_id_not_null`: `NOT NULL dataset_id`
- `retrieval_event_id_not_null`: `NOT NULL id`
- `retrieval_event_outcome_not_null`: `NOT NULL outcome`
- `retrieval_event_pkey`: `PRIMARY KEY (id)`
- `retrieval_event_registered_at_not_null`: `NOT NULL registered_at`
- `retrieval_event_snapshot_id_dataset_id_fkey`: `FOREIGN KEY (snapshot_id, dataset_id) REFERENCES metadata.source_snapshot(id, dataset_id)`

### metadata.source

| Column | PostgreSQL type | Nullable | Default |
| --- | --- | --- | --- |
| `id` | `bigint` | no | `—` |
| `source_key` | `text` | no | `—` |
| `name` | `text` | no | `—` |
| `url` | `text` | yes | `—` |

Constraints (including PostgreSQL 18 named NOT NULL entries):

- `source_id_not_null`: `NOT NULL id`
- `source_name_not_null`: `NOT NULL name`
- `source_pkey`: `PRIMARY KEY (id)`
- `source_source_key_check`: `CHECK ((btrim(source_key) <> ''::text))`
- `source_source_key_key`: `UNIQUE (source_key)`
- `source_source_key_not_null`: `NOT NULL source_key`

User triggers:

- `source_guard`: `CREATE TRIGGER source_guard BEFORE DELETE OR UPDATE ON metadata.source FOR EACH ROW EXECUTE FUNCTION metadata.guard_parent()`

### metadata.source_file

| Column | PostgreSQL type | Nullable | Default |
| --- | --- | --- | --- |
| `id` | `bigint` | no | `—` |
| `snapshot_id` | `bigint` | no | `—` |
| `member_path` | `text` | no | `—` |
| `role` | `text` | no | `—` |
| `sha256` | `text` | no | `—` |
| `byte_size` | `bigint` | no | `—` |
| `media_type` | `text` | yes | `—` |
| `metadata` | `jsonb` | no | `'{}'::jsonb` |

Constraints (including PostgreSQL 18 named NOT NULL entries):

- `source_file_byte_size_check`: `CHECK ((byte_size >= 0))`
- `source_file_byte_size_not_null`: `NOT NULL byte_size`
- `source_file_id_not_null`: `NOT NULL id`
- `source_file_id_snapshot_id_key`: `UNIQUE (id, snapshot_id)`
- `source_file_member_path_not_null`: `NOT NULL member_path`
- `source_file_metadata_not_null`: `NOT NULL metadata`
- `source_file_pkey`: `PRIMARY KEY (id)`
- `source_file_role_not_null`: `NOT NULL role`
- `source_file_sha256_check`: `CHECK ((sha256 ~ '^[0-9a-f]{64}$'::text))`
- `source_file_sha256_not_null`: `NOT NULL sha256`
- `source_file_snapshot_id_fkey`: `FOREIGN KEY (snapshot_id) REFERENCES metadata.source_snapshot(id)`
- `source_file_snapshot_id_member_path_key`: `UNIQUE (snapshot_id, member_path)`
- `source_file_snapshot_id_not_null`: `NOT NULL snapshot_id`

User triggers:

- `immutable_source_file`: `CREATE TRIGGER immutable_source_file BEFORE DELETE OR UPDATE ON metadata.source_file FOR EACH ROW EXECUTE FUNCTION metadata.reject_mutation()`
- `source_file_guard`: `CREATE TRIGGER source_file_guard BEFORE INSERT ON metadata.source_file FOR EACH ROW EXECUTE FUNCTION metadata.guard_snapshot_children()`

### metadata.source_snapshot

| Column | PostgreSQL type | Nullable | Default |
| --- | --- | --- | --- |
| `id` | `bigint` | no | `—` |
| `dataset_id` | `bigint` | no | `—` |
| `archive_sha256` | `text` | no | `—` |
| `archive_size` | `bigint` | no | `—` |
| `archive_locator` | `text` | no | `—` |
| `licence_id` | `bigint` | no | `—` |
| `registered_at` | `timestamp with time zone` | no | `now()` |
| `source_release_date` | `date` | yes | `—` |
| `source_release_at` | `timestamp with time zone` | yes | `—` |
| `release_evidence` | `text` | yes | `—` |

Constraints (including PostgreSQL 18 named NOT NULL entries):

- `source_snapshot_archive_locator_not_null`: `NOT NULL archive_locator`
- `source_snapshot_archive_sha256_check`: `CHECK ((archive_sha256 ~ '^[0-9a-f]{64}$'::text))`
- `source_snapshot_archive_sha256_not_null`: `NOT NULL archive_sha256`
- `source_snapshot_archive_size_check`: `CHECK ((archive_size >= 0))`
- `source_snapshot_archive_size_not_null`: `NOT NULL archive_size`
- `source_snapshot_dataset_id_archive_sha256_key`: `UNIQUE (dataset_id, archive_sha256)`
- `source_snapshot_dataset_id_fkey`: `FOREIGN KEY (dataset_id) REFERENCES metadata.dataset(id)`
- `source_snapshot_dataset_id_not_null`: `NOT NULL dataset_id`
- `source_snapshot_id_dataset_id_key`: `UNIQUE (id, dataset_id)`
- `source_snapshot_id_not_null`: `NOT NULL id`
- `source_snapshot_licence_id_fkey`: `FOREIGN KEY (licence_id) REFERENCES metadata.licence(id)`
- `source_snapshot_licence_id_not_null`: `NOT NULL licence_id`
- `source_snapshot_pkey`: `PRIMARY KEY (id)`
- `source_snapshot_registered_at_not_null`: `NOT NULL registered_at`

User triggers:

- `immutable_snapshot`: `CREATE TRIGGER immutable_snapshot BEFORE DELETE OR UPDATE ON metadata.source_snapshot FOR EACH ROW EXECUTE FUNCTION metadata.reject_mutation()`
- `snapshot_parent_lock`: `CREATE TRIGGER snapshot_parent_lock BEFORE INSERT ON metadata.source_snapshot FOR EACH ROW EXECUTE FUNCTION metadata.lock_snapshot_parents()`

## raw

### raw.parse_batch

| Column | PostgreSQL type | Nullable | Default |
| --- | --- | --- | --- |
| `id` | `bigint` | no | `—` |
| `snapshot_id` | `bigint` | no | `—` |
| `metadata_interpretation_id` | `bigint` | no | `—` |
| `parser_version` | `text` | no | `—` |
| `parser_config_sha256` | `text` | no | `—` |
| `state` | `text` | no | `'pending'::text` |
| `created_at` | `timestamp with time zone` | no | `now()` |
| `finished_at` | `timestamp with time zone` | yes | `—` |

Constraints (including PostgreSQL 18 named NOT NULL entries):

- `parse_batch_check`: `CHECK (((finished_at IS NULL) OR (finished_at >= created_at)))`
- `parse_batch_created_at_not_null`: `NOT NULL created_at`
- `parse_batch_id_not_null`: `NOT NULL id`
- `parse_batch_id_snapshot_id_key`: `UNIQUE (id, snapshot_id)`
- `parse_batch_id_snapshot_id_metadata_interpretation_id_key`: `UNIQUE (id, snapshot_id, metadata_interpretation_id)`
- `parse_batch_metadata_interpretation_id_not_null`: `NOT NULL metadata_interpretation_id`
- `parse_batch_metadata_interpretation_id_snapshot_id_fkey`: `FOREIGN KEY (metadata_interpretation_id, snapshot_id) REFERENCES metadata.metadata_interpretation(id, snapshot_id)`
- `parse_batch_parser_config_sha256_check`: `CHECK ((parser_config_sha256 ~ '^[0-9a-f]{64}$'::text))`
- `parse_batch_parser_config_sha256_not_null`: `NOT NULL parser_config_sha256`
- `parse_batch_parser_version_not_null`: `NOT NULL parser_version`
- `parse_batch_pkey`: `PRIMARY KEY (id)`
- `parse_batch_snapshot_id_metadata_interpretation_id_parser_v_key`: `UNIQUE (snapshot_id, metadata_interpretation_id, parser_version, parser_config_sha256)`
- `parse_batch_snapshot_id_not_null`: `NOT NULL snapshot_id`
- `parse_batch_state_check`: `CHECK ((state = ANY (ARRAY['pending'::text, 'running'::text, 'completed'::text, 'failed'::text])))`
- `parse_batch_state_not_null`: `NOT NULL state`

User triggers:

- `batch_completion`: `CREATE TRIGGER batch_completion BEFORE UPDATE ON raw.parse_batch FOR EACH ROW EXECUTE FUNCTION raw.check_batch_completion()`
- `batch_state`: `CREATE TRIGGER batch_state BEFORE INSERT OR DELETE OR UPDATE ON raw.parse_batch FOR EACH ROW EXECUTE FUNCTION metadata.state_guard()`

### raw.record

| Column | PostgreSQL type | Nullable | Default |
| --- | --- | --- | --- |
| `id` | `bigint` | no | `—` |
| `parse_batch_id` | `bigint` | no | `—` |
| `snapshot_id` | `bigint` | no | `—` |
| `metadata_interpretation_id` | `bigint` | no | `—` |
| `source_file_id` | `bigint` | no | `—` |
| `source_row_number` | `bigint` | no | `—` |
| `source_vector` | `text` | yes | `—` |
| `source_ref_label` | `text` | yes | `—` |
| `fields` | `jsonb` | no | `—` |
| `row_sha256` | `text` | yes | `—` |

Constraints (including PostgreSQL 18 named NOT NULL entries):

- `record_fields_not_null`: `NOT NULL fields`
- `record_id_not_null`: `NOT NULL id`
- `record_id_parse_batch_id_snapshot_id_metadata_interpretatio_key`: `UNIQUE (id, parse_batch_id, snapshot_id, metadata_interpretation_id, source_vector, source_ref_label)`
- `record_id_parse_batch_id_snapshot_id_source_file_id_key`: `UNIQUE (id, parse_batch_id, snapshot_id, source_file_id)`
- `record_id_parse_batch_id_snapshot_id_source_file_id_source__key`: `UNIQUE (id, parse_batch_id, snapshot_id, source_file_id, source_row_number)`
- `record_metadata_interpretation_id_not_null`: `NOT NULL metadata_interpretation_id`
- `record_parse_batch_id_not_null`: `NOT NULL parse_batch_id`
- `record_parse_batch_id_snapshot_id_metadata_interpretation__fkey`: `FOREIGN KEY (parse_batch_id, snapshot_id, metadata_interpretation_id) REFERENCES raw.parse_batch(id, snapshot_id, metadata_interpretation_id)`
- `record_parse_batch_id_source_file_id_source_row_number_key`: `UNIQUE (parse_batch_id, source_file_id, source_row_number)`
- `record_pkey`: `PRIMARY KEY (id)`
- `record_row_sha256_check`: `CHECK ((row_sha256 ~ '^[0-9a-f]{64}$'::text))`
- `record_snapshot_id_not_null`: `NOT NULL snapshot_id`
- `record_source_file_id_not_null`: `NOT NULL source_file_id`
- `record_source_file_id_snapshot_id_fkey`: `FOREIGN KEY (source_file_id, snapshot_id) REFERENCES metadata.source_file(id, snapshot_id)`
- `record_source_row_number_check`: `CHECK ((source_row_number > 0))`
- `record_source_row_number_not_null`: `NOT NULL source_row_number`

User triggers:

- `record_frozen`: `CREATE TRIGGER record_frozen BEFORE INSERT OR DELETE OR UPDATE ON raw.record FOR EACH ROW EXECUTE FUNCTION raw.guard_record()`

## staging

No tables.

## core

### core.dimension

| Column | PostgreSQL type | Nullable | Default |
| --- | --- | --- | --- |
| `id` | `bigint` | no | `—` |
| `snapshot_id` | `bigint` | no | `—` |
| `metadata_interpretation_id` | `bigint` | no | `—` |
| `source_dimension_id` | `text` | no | `—` |
| `label` | `text` | no | `—` |
| `notes` | `jsonb` | no | `'{}'::jsonb` |

Constraints (including PostgreSQL 18 named NOT NULL entries):

- `dimension_id_not_null`: `NOT NULL id`
- `dimension_id_snapshot_id_metadata_interpretation_id_key`: `UNIQUE (id, snapshot_id, metadata_interpretation_id)`
- `dimension_label_not_null`: `NOT NULL label`
- `dimension_metadata_interpretation_id_not_null`: `NOT NULL metadata_interpretation_id`
- `dimension_metadata_interpretation_id_snapshot_id_fkey`: `FOREIGN KEY (metadata_interpretation_id, snapshot_id) REFERENCES metadata.metadata_interpretation(id, snapshot_id)`
- `dimension_metadata_interpretation_id_source_dimension_id_key`: `UNIQUE (metadata_interpretation_id, source_dimension_id)`
- `dimension_notes_not_null`: `NOT NULL notes`
- `dimension_pkey`: `PRIMARY KEY (id)`
- `dimension_snapshot_id_not_null`: `NOT NULL snapshot_id`
- `dimension_source_dimension_id_not_null`: `NOT NULL source_dimension_id`

User triggers:

- `dimension_frozen`: `CREATE TRIGGER dimension_frozen BEFORE INSERT OR DELETE OR UPDATE ON core.dimension FOR EACH ROW EXECUTE FUNCTION metadata.guard_interpretation_child()`

### core.dimension_member

| Column | PostgreSQL type | Nullable | Default |
| --- | --- | --- | --- |
| `id` | `bigint` | no | `—` |
| `dimension_id` | `bigint` | no | `—` |
| `snapshot_id` | `bigint` | no | `—` |
| `metadata_interpretation_id` | `bigint` | no | `—` |
| `source_member_id` | `text` | no | `—` |
| `label` | `text` | no | `—` |
| `classification_code` | `text` | yes | `—` |
| `dguid` | `text` | yes | `—` |
| `parent_source_member_id` | `text` | yes | `—` |
| `notes` | `jsonb` | no | `'{}'::jsonb` |

Constraints (including PostgreSQL 18 named NOT NULL entries):

- `dimension_member_dimension_id_not_null`: `NOT NULL dimension_id`
- `dimension_member_dimension_id_snapshot_id_metadata_interpr_fkey`: `FOREIGN KEY (dimension_id, snapshot_id, metadata_interpretation_id) REFERENCES core.dimension(id, snapshot_id, metadata_interpretation_id)`
- `dimension_member_dimension_id_source_member_id_key`: `UNIQUE (dimension_id, source_member_id)`
- `dimension_member_id_dimension_id_snapshot_id_metadata_inter_key`: `UNIQUE (id, dimension_id, snapshot_id, metadata_interpretation_id)`
- `dimension_member_id_not_null`: `NOT NULL id`
- `dimension_member_label_not_null`: `NOT NULL label`
- `dimension_member_metadata_interpretation_id_not_null`: `NOT NULL metadata_interpretation_id`
- `dimension_member_notes_not_null`: `NOT NULL notes`
- `dimension_member_pkey`: `PRIMARY KEY (id)`
- `dimension_member_snapshot_id_not_null`: `NOT NULL snapshot_id`
- `dimension_member_source_member_id_not_null`: `NOT NULL source_member_id`

User triggers:

- `member_frozen`: `CREATE TRIGGER member_frozen BEFORE INSERT OR DELETE OR UPDATE ON core.dimension_member FOR EACH ROW EXECUTE FUNCTION metadata.guard_interpretation_child()`

### core.observation

| Column | PostgreSQL type | Nullable | Default |
| --- | --- | --- | --- |
| `id` | `bigint` | no | `—` |
| `generation_id` | `bigint` | no | `—` |
| `dataset_id` | `bigint` | no | `—` |
| `snapshot_id` | `bigint` | no | `—` |
| `parse_batch_id` | `bigint` | no | `—` |
| `metadata_interpretation_id` | `bigint` | no | `—` |
| `series_mapping_id` | `bigint` | no | `—` |
| `reference_period_id` | `bigint` | no | `—` |
| `raw_record_id` | `bigint` | no | `—` |
| `source_vector` | `text` | no | `—` |
| `source_ref_label` | `text` | no | `—` |
| `source_value` | `numeric` | yes | `—` |
| `source_value_text` | `text` | yes | `—` |
| `status` | `text` | yes | `—` |
| `symbol` | `text` | yes | `—` |
| `terminated` | `text` | yes | `—` |

Constraints (including PostgreSQL 18 named NOT NULL entries):

- `observation_dataset_id_not_null`: `NOT NULL dataset_id`
- `observation_generation_id_dataset_id_snapshot_id_parse_bat_fkey`: `FOREIGN KEY (generation_id, dataset_id, snapshot_id, parse_batch_id, metadata_interpretation_id) REFERENCES metadata.processing_generation(id, dataset_id, snapshot_id, parse_batch_id, metadata_interpretation_id)`
- `observation_generation_id_not_null`: `NOT NULL generation_id`
- `observation_generation_id_raw_record_id_key`: `UNIQUE (generation_id, raw_record_id)`
- `observation_generation_id_series_mapping_id_reference_perio_key`: `UNIQUE (generation_id, series_mapping_id, reference_period_id)`
- `observation_id_not_null`: `NOT NULL id`
- `observation_metadata_interpretation_id_not_null`: `NOT NULL metadata_interpretation_id`
- `observation_parse_batch_id_not_null`: `NOT NULL parse_batch_id`
- `observation_pkey`: `PRIMARY KEY (id)`
- `observation_raw_record_id_not_null`: `NOT NULL raw_record_id`
- `observation_raw_record_id_parse_batch_id_snapshot_id_metad_fkey`: `FOREIGN KEY (raw_record_id, parse_batch_id, snapshot_id, metadata_interpretation_id, source_vector, source_ref_label) REFERENCES raw.record(id, parse_batch_id, snapshot_id, metadata_interpretation_id, source_vector, source_ref_label)`
- `observation_reference_period_id_dataset_id_source_ref_labe_fkey`: `FOREIGN KEY (reference_period_id, dataset_id, source_ref_label) REFERENCES core.reference_period(id, dataset_id, source_label)`
- `observation_reference_period_id_not_null`: `NOT NULL reference_period_id`
- `observation_series_mapping_id_not_null`: `NOT NULL series_mapping_id`
- `observation_series_mapping_id_snapshot_id_metadata_interpr_fkey`: `FOREIGN KEY (series_mapping_id, snapshot_id, metadata_interpretation_id, source_vector) REFERENCES core.series_mapping(id, snapshot_id, metadata_interpretation_id, source_vector)`
- `observation_snapshot_id_not_null`: `NOT NULL snapshot_id`
- `observation_source_ref_label_not_null`: `NOT NULL source_ref_label`
- `observation_source_value_check`: `CHECK (((source_value IS NULL) OR ((source_value)::text <> ALL (ARRAY['NaN'::text, 'Infinity'::text, '-Infinity'::text]))))`
- `observation_source_vector_not_null`: `NOT NULL source_vector`

User triggers:

- `observation_frozen`: `CREATE TRIGGER observation_frozen BEFORE INSERT OR DELETE OR UPDATE ON core.observation FOR EACH ROW EXECUTE FUNCTION core.guard_observation()`

### core.reference_period

| Column | PostgreSQL type | Nullable | Default |
| --- | --- | --- | --- |
| `id` | `bigint` | no | `—` |
| `dataset_id` | `bigint` | no | `—` |
| `source_label` | `text` | no | `—` |
| `frequency` | `text` | no | `—` |
| `start_date` | `date` | yes | `—` |
| `end_date` | `date` | yes | `—` |

Constraints (including PostgreSQL 18 named NOT NULL entries):

- `reference_period_check`: `CHECK (((start_date IS NULL) OR (end_date IS NULL) OR (end_date >= start_date)))`
- `reference_period_dataset_id_fkey`: `FOREIGN KEY (dataset_id) REFERENCES metadata.dataset(id)`
- `reference_period_dataset_id_frequency_source_label_key`: `UNIQUE (dataset_id, frequency, source_label)`
- `reference_period_dataset_id_not_null`: `NOT NULL dataset_id`
- `reference_period_frequency_not_null`: `NOT NULL frequency`
- `reference_period_id_dataset_id_source_label_key`: `UNIQUE (id, dataset_id, source_label)`
- `reference_period_id_not_null`: `NOT NULL id`
- `reference_period_pkey`: `PRIMARY KEY (id)`
- `reference_period_source_label_not_null`: `NOT NULL source_label`

User triggers:

- `period_guard`: `CREATE TRIGGER period_guard BEFORE DELETE OR UPDATE ON core.reference_period FOR EACH ROW EXECUTE FUNCTION core.guard_period()`

### core.series_mapping

| Column | PostgreSQL type | Nullable | Default |
| --- | --- | --- | --- |
| `id` | `bigint` | no | `—` |
| `snapshot_id` | `bigint` | no | `—` |
| `metadata_interpretation_id` | `bigint` | no | `—` |
| `source_vector` | `text` | no | `—` |
| `source_coordinate` | `text` | no | `—` |
| `unit_id` | `bigint` | no | `—` |
| `scalar_id` | `text` | no | `—` |
| `scalar_label` | `text` | no | `—` |
| `published_decimals` | `smallint` | no | `—` |
| `metadata_refs` | `jsonb` | no | `'{}'::jsonb` |

Constraints (including PostgreSQL 18 named NOT NULL entries):

- `series_mapping_id_not_null`: `NOT NULL id`
- `series_mapping_id_snapshot_id_metadata_interpretation_id_key`: `UNIQUE (id, snapshot_id, metadata_interpretation_id)`
- `series_mapping_id_snapshot_id_metadata_interpretation_id_so_key`: `UNIQUE (id, snapshot_id, metadata_interpretation_id, source_vector)`
- `series_mapping_metadata_interpretation_id_not_null`: `NOT NULL metadata_interpretation_id`
- `series_mapping_metadata_interpretation_id_snapshot_id_fkey`: `FOREIGN KEY (metadata_interpretation_id, snapshot_id) REFERENCES metadata.metadata_interpretation(id, snapshot_id)`
- `series_mapping_metadata_interpretation_id_source_coordinate_key`: `UNIQUE (metadata_interpretation_id, source_coordinate)`
- `series_mapping_metadata_interpretation_id_source_vector_key`: `UNIQUE (metadata_interpretation_id, source_vector)`
- `series_mapping_metadata_refs_not_null`: `NOT NULL metadata_refs`
- `series_mapping_pkey`: `PRIMARY KEY (id)`
- `series_mapping_published_decimals_check`: `CHECK ((published_decimals >= 0))`
- `series_mapping_published_decimals_not_null`: `NOT NULL published_decimals`
- `series_mapping_scalar_id_not_null`: `NOT NULL scalar_id`
- `series_mapping_scalar_label_not_null`: `NOT NULL scalar_label`
- `series_mapping_snapshot_id_not_null`: `NOT NULL snapshot_id`
- `series_mapping_source_coordinate_check`: `CHECK ((btrim(source_coordinate) <> ''::text))`
- `series_mapping_source_coordinate_not_null`: `NOT NULL source_coordinate`
- `series_mapping_source_vector_check`: `CHECK ((btrim(source_vector) <> ''::text))`
- `series_mapping_source_vector_not_null`: `NOT NULL source_vector`
- `series_mapping_unit_id_not_null`: `NOT NULL unit_id`
- `series_mapping_unit_id_snapshot_id_metadata_interpretation_fkey`: `FOREIGN KEY (unit_id, snapshot_id, metadata_interpretation_id) REFERENCES core.unit(id, snapshot_id, metadata_interpretation_id)`

User triggers:

- `series_frozen`: `CREATE TRIGGER series_frozen BEFORE INSERT OR DELETE OR UPDATE ON core.series_mapping FOR EACH ROW EXECUTE FUNCTION metadata.guard_interpretation_child()`

### core.series_member

| Column | PostgreSQL type | Nullable | Default |
| --- | --- | --- | --- |
| `series_mapping_id` | `bigint` | no | `—` |
| `member_id` | `bigint` | no | `—` |
| `dimension_id` | `bigint` | no | `—` |
| `snapshot_id` | `bigint` | no | `—` |
| `metadata_interpretation_id` | `bigint` | no | `—` |

Constraints (including PostgreSQL 18 named NOT NULL entries):

- `series_member_dimension_id_not_null`: `NOT NULL dimension_id`
- `series_member_member_id_dimension_id_snapshot_id_metadata__fkey`: `FOREIGN KEY (member_id, dimension_id, snapshot_id, metadata_interpretation_id) REFERENCES core.dimension_member(id, dimension_id, snapshot_id, metadata_interpretation_id)`
- `series_member_member_id_not_null`: `NOT NULL member_id`
- `series_member_metadata_interpretation_id_not_null`: `NOT NULL metadata_interpretation_id`
- `series_member_pkey`: `PRIMARY KEY (series_mapping_id, dimension_id)`
- `series_member_series_mapping_id_not_null`: `NOT NULL series_mapping_id`
- `series_member_series_mapping_id_snapshot_id_metadata_inter_fkey`: `FOREIGN KEY (series_mapping_id, snapshot_id, metadata_interpretation_id) REFERENCES core.series_mapping(id, snapshot_id, metadata_interpretation_id)`
- `series_member_snapshot_id_not_null`: `NOT NULL snapshot_id`

User triggers:

- `series_member_frozen`: `CREATE TRIGGER series_member_frozen BEFORE INSERT OR DELETE OR UPDATE ON core.series_member FOR EACH ROW EXECUTE FUNCTION metadata.guard_interpretation_child()`

### core.unit

| Column | PostgreSQL type | Nullable | Default |
| --- | --- | --- | --- |
| `id` | `bigint` | no | `—` |
| `snapshot_id` | `bigint` | no | `—` |
| `metadata_interpretation_id` | `bigint` | no | `—` |
| `source_unit_id` | `text` | no | `—` |
| `label` | `text` | no | `—` |
| `notes` | `jsonb` | no | `'{}'::jsonb` |

Constraints (including PostgreSQL 18 named NOT NULL entries):

- `unit_id_not_null`: `NOT NULL id`
- `unit_id_snapshot_id_metadata_interpretation_id_key`: `UNIQUE (id, snapshot_id, metadata_interpretation_id)`
- `unit_label_not_null`: `NOT NULL label`
- `unit_metadata_interpretation_id_not_null`: `NOT NULL metadata_interpretation_id`
- `unit_metadata_interpretation_id_snapshot_id_fkey`: `FOREIGN KEY (metadata_interpretation_id, snapshot_id) REFERENCES metadata.metadata_interpretation(id, snapshot_id)`
- `unit_metadata_interpretation_id_source_unit_id_key`: `UNIQUE (metadata_interpretation_id, source_unit_id)`
- `unit_notes_not_null`: `NOT NULL notes`
- `unit_pkey`: `PRIMARY KEY (id)`
- `unit_snapshot_id_not_null`: `NOT NULL snapshot_id`
- `unit_source_unit_id_not_null`: `NOT NULL source_unit_id`

User triggers:

- `unit_frozen`: `CREATE TRIGGER unit_frozen BEFORE INSERT OR DELETE OR UPDATE ON core.unit FOR EACH ROW EXECUTE FUNCTION metadata.guard_interpretation_child()`

## audit

### audit.execution

| Column | PostgreSQL type | Nullable | Default |
| --- | --- | --- | --- |
| `id` | `bigint` | no | `—` |
| `dataset_id` | `bigint` | no | `—` |
| `snapshot_id` | `bigint` | yes | `—` |
| `generation_id` | `bigint` | yes | `—` |
| `started_at` | `timestamp with time zone` | no | `now()` |
| `finished_at` | `timestamp with time zone` | yes | `—` |
| `status` | `text` | no | `—` |
| `pipeline_version` | `text` | no | `—` |
| `error_summary` | `text` | yes | `—` |

Constraints (including PostgreSQL 18 named NOT NULL entries):

- `execution_check`: `CHECK (((finished_at IS NULL) OR (finished_at >= started_at)))`
- `execution_check1`: `CHECK (((generation_id IS NULL) OR (snapshot_id IS NOT NULL)))`
- `execution_dataset_id_fkey`: `FOREIGN KEY (dataset_id) REFERENCES metadata.dataset(id)`
- `execution_dataset_id_not_null`: `NOT NULL dataset_id`
- `execution_generation_id_dataset_id_snapshot_id_fkey`: `FOREIGN KEY (generation_id, dataset_id, snapshot_id) REFERENCES metadata.processing_generation(id, dataset_id, snapshot_id)`
- `execution_id_dataset_id_key`: `UNIQUE (id, dataset_id)`
- `execution_id_dataset_id_snapshot_id_generation_id_key`: `UNIQUE (id, dataset_id, snapshot_id, generation_id)`
- `execution_id_dataset_id_snapshot_id_key`: `UNIQUE (id, dataset_id, snapshot_id)`
- `execution_id_not_null`: `NOT NULL id`
- `execution_pipeline_version_not_null`: `NOT NULL pipeline_version`
- `execution_pkey`: `PRIMARY KEY (id)`
- `execution_snapshot_id_dataset_id_fkey`: `FOREIGN KEY (snapshot_id, dataset_id) REFERENCES metadata.source_snapshot(id, dataset_id)`
- `execution_started_at_not_null`: `NOT NULL started_at`
- `execution_status_check`: `CHECK ((status = ANY (ARRAY['running'::text, 'succeeded'::text, 'failed'::text])))`
- `execution_status_not_null`: `NOT NULL status`

User triggers:

- `execution_context_immutable`: `CREATE TRIGGER execution_context_immutable BEFORE UPDATE ON audit.execution FOR EACH ROW EXECUTE FUNCTION audit.guard_execution_context()`

### audit.issue

| Column | PostgreSQL type | Nullable | Default |
| --- | --- | --- | --- |
| `id` | `bigint` | no | `—` |
| `execution_id` | `bigint` | no | `—` |
| `dataset_id` | `bigint` | no | `—` |
| `snapshot_id` | `bigint` | yes | `—` |
| `generation_id` | `bigint` | yes | `—` |
| `step_id` | `bigint` | yes | `—` |
| `rule_key` | `text` | no | `—` |
| `rule_version` | `text` | no | `—` |
| `severity` | `text` | no | `—` |
| `blocking` | `boolean` | no | `—` |
| `summary` | `text` | no | `—` |
| `safe_context` | `jsonb` | no | `'{}'::jsonb` |
| `created_at` | `timestamp with time zone` | no | `now()` |

Constraints (including PostgreSQL 18 named NOT NULL entries):

- `issue_blocking_not_null`: `NOT NULL blocking`
- `issue_check`: `CHECK (((generation_id IS NULL) OR (snapshot_id IS NOT NULL)))`
- `issue_created_at_not_null`: `NOT NULL created_at`
- `issue_dataset_id_not_null`: `NOT NULL dataset_id`
- `issue_execution_id_dataset_id_fkey`: `FOREIGN KEY (execution_id, dataset_id) REFERENCES audit.execution(id, dataset_id)`
- `issue_execution_id_dataset_id_snapshot_id_fkey`: `FOREIGN KEY (execution_id, dataset_id, snapshot_id) REFERENCES audit.execution(id, dataset_id, snapshot_id)`
- `issue_execution_id_dataset_id_snapshot_id_generation_id_fkey`: `FOREIGN KEY (execution_id, dataset_id, snapshot_id, generation_id) REFERENCES audit.execution(id, dataset_id, snapshot_id, generation_id)`
- `issue_execution_id_not_null`: `NOT NULL execution_id`
- `issue_id_execution_id_key`: `UNIQUE (id, execution_id)`
- `issue_id_not_null`: `NOT NULL id`
- `issue_pkey`: `PRIMARY KEY (id)`
- `issue_rule_key_not_null`: `NOT NULL rule_key`
- `issue_rule_version_not_null`: `NOT NULL rule_version`
- `issue_safe_context_not_null`: `NOT NULL safe_context`
- `issue_severity_check`: `CHECK ((severity = ANY (ARRAY['info'::text, 'warning'::text, 'error'::text])))`
- `issue_severity_not_null`: `NOT NULL severity`
- `issue_step_id_execution_id_fkey`: `FOREIGN KEY (step_id, execution_id) REFERENCES audit.step(id, execution_id)`
- `issue_summary_not_null`: `NOT NULL summary`

User triggers:

- `issue_context_immutable`: `CREATE TRIGGER issue_context_immutable BEFORE UPDATE ON audit.issue FOR EACH ROW EXECUTE FUNCTION audit.guard_issue_context()`

### audit.rejected_record

| Column | PostgreSQL type | Nullable | Default |
| --- | --- | --- | --- |
| `id` | `bigint` | no | `—` |
| `execution_id` | `bigint` | no | `—` |
| `issue_id` | `bigint` | no | `—` |
| `dataset_id` | `bigint` | no | `—` |
| `snapshot_id` | `bigint` | yes | `—` |
| `source_file_id` | `bigint` | yes | `—` |
| `parse_batch_id` | `bigint` | yes | `—` |
| `raw_record_id` | `bigint` | yes | `—` |
| `logical_row_number` | `bigint` | yes | `—` |
| `reason_code` | `text` | no | `—` |
| `safe_context` | `jsonb` | no | `'{}'::jsonb` |

Constraints (including PostgreSQL 18 named NOT NULL entries):

- `rejected_record_check`: `CHECK (((source_file_id IS NULL) OR (snapshot_id IS NOT NULL)))`
- `rejected_record_check1`: `CHECK (((parse_batch_id IS NULL) OR (snapshot_id IS NOT NULL)))`
- `rejected_record_check2`: `CHECK (((raw_record_id IS NULL) OR ((snapshot_id IS NOT NULL) AND (parse_batch_id IS NOT NULL) AND (source_file_id IS NOT NULL))))`
- `rejected_record_dataset_id_not_null`: `NOT NULL dataset_id`
- `rejected_record_execution_id_dataset_id_fkey`: `FOREIGN KEY (execution_id, dataset_id) REFERENCES audit.execution(id, dataset_id)`
- `rejected_record_execution_id_dataset_id_snapshot_id_fkey`: `FOREIGN KEY (execution_id, dataset_id, snapshot_id) REFERENCES audit.execution(id, dataset_id, snapshot_id)`
- `rejected_record_execution_id_not_null`: `NOT NULL execution_id`
- `rejected_record_id_not_null`: `NOT NULL id`
- `rejected_record_issue_id_execution_id_fkey`: `FOREIGN KEY (issue_id, execution_id) REFERENCES audit.issue(id, execution_id)`
- `rejected_record_issue_id_not_null`: `NOT NULL issue_id`
- `rejected_record_logical_row_number_check`: `CHECK ((logical_row_number > 0))`
- `rejected_record_parse_batch_id_snapshot_id_fkey`: `FOREIGN KEY (parse_batch_id, snapshot_id) REFERENCES raw.parse_batch(id, snapshot_id)`
- `rejected_record_pkey`: `PRIMARY KEY (id)`
- `rejected_record_raw_record_id_parse_batch_id_snapshot_id__fkey1`: `FOREIGN KEY (raw_record_id, parse_batch_id, snapshot_id, source_file_id, logical_row_number) REFERENCES raw.record(id, parse_batch_id, snapshot_id, source_file_id, source_row_number)`
- `rejected_record_raw_record_id_parse_batch_id_snapshot_id_s_fkey`: `FOREIGN KEY (raw_record_id, parse_batch_id, snapshot_id, source_file_id) REFERENCES raw.record(id, parse_batch_id, snapshot_id, source_file_id)`
- `rejected_record_reason_code_not_null`: `NOT NULL reason_code`
- `rejected_record_safe_context_not_null`: `NOT NULL safe_context`
- `rejected_record_source_file_id_snapshot_id_fkey`: `FOREIGN KEY (source_file_id, snapshot_id) REFERENCES metadata.source_file(id, snapshot_id)`

User triggers:

- `rejection_lineage`: `CREATE TRIGGER rejection_lineage BEFORE INSERT OR UPDATE ON audit.rejected_record FOR EACH ROW EXECUTE FUNCTION audit.guard_rejection_lineage()`

### audit.step

| Column | PostgreSQL type | Nullable | Default |
| --- | --- | --- | --- |
| `id` | `bigint` | no | `—` |
| `execution_id` | `bigint` | no | `—` |
| `name` | `text` | no | `—` |
| `attempt` | `integer` | no | `—` |
| `started_at` | `timestamp with time zone` | no | `now()` |
| `finished_at` | `timestamp with time zone` | yes | `—` |
| `status` | `text` | no | `—` |
| `input_count` | `bigint` | yes | `—` |
| `accepted_count` | `bigint` | yes | `—` |
| `rejected_count` | `bigint` | yes | `—` |
| `loaded_count` | `bigint` | yes | `—` |

Constraints (including PostgreSQL 18 named NOT NULL entries):

- `step_accepted_count_check`: `CHECK ((accepted_count >= 0))`
- `step_attempt_check`: `CHECK ((attempt > 0))`
- `step_attempt_not_null`: `NOT NULL attempt`
- `step_check`: `CHECK (((finished_at IS NULL) OR (finished_at >= started_at)))`
- `step_execution_id_fkey`: `FOREIGN KEY (execution_id) REFERENCES audit.execution(id)`
- `step_execution_id_name_attempt_key`: `UNIQUE (execution_id, name, attempt)`
- `step_execution_id_not_null`: `NOT NULL execution_id`
- `step_id_execution_id_key`: `UNIQUE (id, execution_id)`
- `step_id_not_null`: `NOT NULL id`
- `step_input_count_check`: `CHECK ((input_count >= 0))`
- `step_loaded_count_check`: `CHECK ((loaded_count >= 0))`
- `step_name_not_null`: `NOT NULL name`
- `step_pkey`: `PRIMARY KEY (id)`
- `step_rejected_count_check`: `CHECK ((rejected_count >= 0))`
- `step_started_at_not_null`: `NOT NULL started_at`
- `step_status_check`: `CHECK ((status = ANY (ARRAY['running'::text, 'succeeded'::text, 'failed'::text])))`
- `step_status_not_null`: `NOT NULL status`

## analytics

No tables.

## Indexes

- `audit.execution_dataset_started_idx` on `execution`: `CREATE INDEX execution_dataset_started_idx ON audit.execution USING btree (dataset_id, started_at DESC)`
- `audit.execution_id_dataset_id_key` on `execution`: `CREATE UNIQUE INDEX execution_id_dataset_id_key ON audit.execution USING btree (id, dataset_id)`
- `audit.execution_id_dataset_id_snapshot_id_generation_id_key` on `execution`: `CREATE UNIQUE INDEX execution_id_dataset_id_snapshot_id_generation_id_key ON audit.execution USING btree (id, dataset_id, snapshot_id, generation_id)`
- `audit.execution_id_dataset_id_snapshot_id_key` on `execution`: `CREATE UNIQUE INDEX execution_id_dataset_id_snapshot_id_key ON audit.execution USING btree (id, dataset_id, snapshot_id)`
- `audit.execution_pkey` on `execution`: `CREATE UNIQUE INDEX execution_pkey ON audit.execution USING btree (id)`
- `audit.issue_generation_blocking_idx` on `issue`: `CREATE INDEX issue_generation_blocking_idx ON audit.issue USING btree (generation_id, blocking) WHERE (generation_id IS NOT NULL)`
- `audit.issue_id_execution_id_key` on `issue`: `CREATE UNIQUE INDEX issue_id_execution_id_key ON audit.issue USING btree (id, execution_id)`
- `audit.issue_pkey` on `issue`: `CREATE UNIQUE INDEX issue_pkey ON audit.issue USING btree (id)`
- `audit.rejected_record_pkey` on `rejected_record`: `CREATE UNIQUE INDEX rejected_record_pkey ON audit.rejected_record USING btree (id)`
- `audit.step_execution_id_name_attempt_key` on `step`: `CREATE UNIQUE INDEX step_execution_id_name_attempt_key ON audit.step USING btree (execution_id, name, attempt)`
- `audit.step_id_execution_id_key` on `step`: `CREATE UNIQUE INDEX step_id_execution_id_key ON audit.step USING btree (id, execution_id)`
- `audit.step_pkey` on `step`: `CREATE UNIQUE INDEX step_pkey ON audit.step USING btree (id)`
- `core.dimension_id_snapshot_id_metadata_interpretation_id_key` on `dimension`: `CREATE UNIQUE INDEX dimension_id_snapshot_id_metadata_interpretation_id_key ON core.dimension USING btree (id, snapshot_id, metadata_interpretation_id)`
- `core.dimension_metadata_interpretation_id_source_dimension_id_key` on `dimension`: `CREATE UNIQUE INDEX dimension_metadata_interpretation_id_source_dimension_id_key ON core.dimension USING btree (metadata_interpretation_id, source_dimension_id)`
- `core.dimension_pkey` on `dimension`: `CREATE UNIQUE INDEX dimension_pkey ON core.dimension USING btree (id)`
- `core.dimension_member_dimension_id_source_member_id_key` on `dimension_member`: `CREATE UNIQUE INDEX dimension_member_dimension_id_source_member_id_key ON core.dimension_member USING btree (dimension_id, source_member_id)`
- `core.dimension_member_id_dimension_id_snapshot_id_metadata_inter_key` on `dimension_member`: `CREATE UNIQUE INDEX dimension_member_id_dimension_id_snapshot_id_metadata_inter_key ON core.dimension_member USING btree (id, dimension_id, snapshot_id, metadata_interpretation_id)`
- `core.dimension_member_pkey` on `dimension_member`: `CREATE UNIQUE INDEX dimension_member_pkey ON core.dimension_member USING btree (id)`
- `core.observation_generation_id_raw_record_id_key` on `observation`: `CREATE UNIQUE INDEX observation_generation_id_raw_record_id_key ON core.observation USING btree (generation_id, raw_record_id)`
- `core.observation_generation_id_series_mapping_id_reference_perio_key` on `observation`: `CREATE UNIQUE INDEX observation_generation_id_series_mapping_id_reference_perio_key ON core.observation USING btree (generation_id, series_mapping_id, reference_period_id)`
- `core.observation_pkey` on `observation`: `CREATE UNIQUE INDEX observation_pkey ON core.observation USING btree (id)`
- `core.observation_series_period_idx` on `observation`: `CREATE INDEX observation_series_period_idx ON core.observation USING btree (series_mapping_id, reference_period_id)`
- `core.reference_period_dataset_id_frequency_source_label_key` on `reference_period`: `CREATE UNIQUE INDEX reference_period_dataset_id_frequency_source_label_key ON core.reference_period USING btree (dataset_id, frequency, source_label)`
- `core.reference_period_id_dataset_id_source_label_key` on `reference_period`: `CREATE UNIQUE INDEX reference_period_id_dataset_id_source_label_key ON core.reference_period USING btree (id, dataset_id, source_label)`
- `core.reference_period_pkey` on `reference_period`: `CREATE UNIQUE INDEX reference_period_pkey ON core.reference_period USING btree (id)`
- `core.series_mapping_id_snapshot_id_metadata_interpretation_id_key` on `series_mapping`: `CREATE UNIQUE INDEX series_mapping_id_snapshot_id_metadata_interpretation_id_key ON core.series_mapping USING btree (id, snapshot_id, metadata_interpretation_id)`
- `core.series_mapping_id_snapshot_id_metadata_interpretation_id_so_key` on `series_mapping`: `CREATE UNIQUE INDEX series_mapping_id_snapshot_id_metadata_interpretation_id_so_key ON core.series_mapping USING btree (id, snapshot_id, metadata_interpretation_id, source_vector)`
- `core.series_mapping_metadata_interpretation_id_source_coordinate_key` on `series_mapping`: `CREATE UNIQUE INDEX series_mapping_metadata_interpretation_id_source_coordinate_key ON core.series_mapping USING btree (metadata_interpretation_id, source_coordinate)`
- `core.series_mapping_metadata_interpretation_id_source_vector_key` on `series_mapping`: `CREATE UNIQUE INDEX series_mapping_metadata_interpretation_id_source_vector_key ON core.series_mapping USING btree (metadata_interpretation_id, source_vector)`
- `core.series_mapping_pkey` on `series_mapping`: `CREATE UNIQUE INDEX series_mapping_pkey ON core.series_mapping USING btree (id)`
- `core.series_member_pkey` on `series_member`: `CREATE UNIQUE INDEX series_member_pkey ON core.series_member USING btree (series_mapping_id, dimension_id)`
- `core.unit_id_snapshot_id_metadata_interpretation_id_key` on `unit`: `CREATE UNIQUE INDEX unit_id_snapshot_id_metadata_interpretation_id_key ON core.unit USING btree (id, snapshot_id, metadata_interpretation_id)`
- `core.unit_metadata_interpretation_id_source_unit_id_key` on `unit`: `CREATE UNIQUE INDEX unit_metadata_interpretation_id_source_unit_id_key ON core.unit USING btree (metadata_interpretation_id, source_unit_id)`
- `core.unit_pkey` on `unit`: `CREATE UNIQUE INDEX unit_pkey ON core.unit USING btree (id)`
- `metadata.dataset_pkey` on `dataset`: `CREATE UNIQUE INDEX dataset_pkey ON metadata.dataset USING btree (id)`
- `metadata.dataset_source_id_source_product_id_key` on `dataset`: `CREATE UNIQUE INDEX dataset_source_id_source_product_id_key ON metadata.dataset USING btree (source_id, source_product_id)`
- `metadata.dataset_publication_pkey` on `dataset_publication`: `CREATE UNIQUE INDEX dataset_publication_pkey ON metadata.dataset_publication USING btree (dataset_id)`
- `metadata.licence_pkey` on `licence`: `CREATE UNIQUE INDEX licence_pkey ON metadata.licence USING btree (id)`
- `metadata.metadata_interpretation_id_snapshot_id_key` on `metadata_interpretation`: `CREATE UNIQUE INDEX metadata_interpretation_id_snapshot_id_key ON metadata.metadata_interpretation USING btree (id, snapshot_id)`
- `metadata.metadata_interpretation_pkey` on `metadata_interpretation`: `CREATE UNIQUE INDEX metadata_interpretation_pkey ON metadata.metadata_interpretation USING btree (id)`
- `metadata.metadata_interpretation_snapshot_id_interpretation_version__key` on `metadata_interpretation`: `CREATE UNIQUE INDEX metadata_interpretation_snapshot_id_interpretation_version__key ON metadata.metadata_interpretation USING btree (snapshot_id, interpretation_version, config_sha256)`
- `metadata.generation_dataset_created_idx` on `processing_generation`: `CREATE INDEX generation_dataset_created_idx ON metadata.processing_generation USING btree (dataset_id, created_at DESC)`
- `metadata.processing_generation_id_dataset_id_key` on `processing_generation`: `CREATE UNIQUE INDEX processing_generation_id_dataset_id_key ON metadata.processing_generation USING btree (id, dataset_id)`
- `metadata.processing_generation_id_dataset_id_snapshot_id_key` on `processing_generation`: `CREATE UNIQUE INDEX processing_generation_id_dataset_id_snapshot_id_key ON metadata.processing_generation USING btree (id, dataset_id, snapshot_id)`
- `metadata.processing_generation_id_dataset_id_snapshot_id_parse_batch_key` on `processing_generation`: `CREATE UNIQUE INDEX processing_generation_id_dataset_id_snapshot_id_parse_batch_key ON metadata.processing_generation USING btree (id, dataset_id, snapshot_id, parse_batch_id, metadata_interpretation_id)`
- `metadata.processing_generation_id_snapshot_id_key` on `processing_generation`: `CREATE UNIQUE INDEX processing_generation_id_snapshot_id_key ON metadata.processing_generation USING btree (id, snapshot_id)`
- `metadata.processing_generation_pkey` on `processing_generation`: `CREATE UNIQUE INDEX processing_generation_pkey ON metadata.processing_generation USING btree (id)`
- `metadata.processing_generation_snapshot_id_parse_batch_id_metadata_i_key` on `processing_generation`: `CREATE UNIQUE INDEX processing_generation_snapshot_id_parse_batch_id_metadata_i_key ON metadata.processing_generation USING btree (snapshot_id, parse_batch_id, metadata_interpretation_id, pipeline_version, transform_config_sha256, reprocess_nonce)`
- `metadata.publication_certificate_pkey` on `publication_certificate`: `CREATE UNIQUE INDEX publication_certificate_pkey ON metadata.publication_certificate USING btree (generation_id, dataset_id)`
- `metadata.publication_history_pkey` on `publication_history`: `CREATE UNIQUE INDEX publication_history_pkey ON metadata.publication_history USING btree (id)`
- `metadata.retrieval_event_pkey` on `retrieval_event`: `CREATE UNIQUE INDEX retrieval_event_pkey ON metadata.retrieval_event USING btree (id)`
- `metadata.source_pkey` on `source`: `CREATE UNIQUE INDEX source_pkey ON metadata.source USING btree (id)`
- `metadata.source_source_key_key` on `source`: `CREATE UNIQUE INDEX source_source_key_key ON metadata.source USING btree (source_key)`
- `metadata.source_file_id_snapshot_id_key` on `source_file`: `CREATE UNIQUE INDEX source_file_id_snapshot_id_key ON metadata.source_file USING btree (id, snapshot_id)`
- `metadata.source_file_pkey` on `source_file`: `CREATE UNIQUE INDEX source_file_pkey ON metadata.source_file USING btree (id)`
- `metadata.source_file_snapshot_id_member_path_key` on `source_file`: `CREATE UNIQUE INDEX source_file_snapshot_id_member_path_key ON metadata.source_file USING btree (snapshot_id, member_path)`
- `metadata.source_snapshot_dataset_id_archive_sha256_key` on `source_snapshot`: `CREATE UNIQUE INDEX source_snapshot_dataset_id_archive_sha256_key ON metadata.source_snapshot USING btree (dataset_id, archive_sha256)`
- `metadata.source_snapshot_id_dataset_id_key` on `source_snapshot`: `CREATE UNIQUE INDEX source_snapshot_id_dataset_id_key ON metadata.source_snapshot USING btree (id, dataset_id)`
- `metadata.source_snapshot_pkey` on `source_snapshot`: `CREATE UNIQUE INDEX source_snapshot_pkey ON metadata.source_snapshot USING btree (id)`
- `raw.parse_batch_id_snapshot_id_key` on `parse_batch`: `CREATE UNIQUE INDEX parse_batch_id_snapshot_id_key ON raw.parse_batch USING btree (id, snapshot_id)`
- `raw.parse_batch_id_snapshot_id_metadata_interpretation_id_key` on `parse_batch`: `CREATE UNIQUE INDEX parse_batch_id_snapshot_id_metadata_interpretation_id_key ON raw.parse_batch USING btree (id, snapshot_id, metadata_interpretation_id)`
- `raw.parse_batch_pkey` on `parse_batch`: `CREATE UNIQUE INDEX parse_batch_pkey ON raw.parse_batch USING btree (id)`
- `raw.parse_batch_snapshot_id_metadata_interpretation_id_parser_v_key` on `parse_batch`: `CREATE UNIQUE INDEX parse_batch_snapshot_id_metadata_interpretation_id_parser_v_key ON raw.parse_batch USING btree (snapshot_id, metadata_interpretation_id, parser_version, parser_config_sha256)`
- `raw.record_id_parse_batch_id_snapshot_id_metadata_interpretatio_key` on `record`: `CREATE UNIQUE INDEX record_id_parse_batch_id_snapshot_id_metadata_interpretatio_key ON raw.record USING btree (id, parse_batch_id, snapshot_id, metadata_interpretation_id, source_vector, source_ref_label)`
- `raw.record_id_parse_batch_id_snapshot_id_source_file_id_key` on `record`: `CREATE UNIQUE INDEX record_id_parse_batch_id_snapshot_id_source_file_id_key ON raw.record USING btree (id, parse_batch_id, snapshot_id, source_file_id)`
- `raw.record_id_parse_batch_id_snapshot_id_source_file_id_source__key` on `record`: `CREATE UNIQUE INDEX record_id_parse_batch_id_snapshot_id_source_file_id_source__key ON raw.record USING btree (id, parse_batch_id, snapshot_id, source_file_id, source_row_number)`
- `raw.record_parse_batch_id_source_file_id_source_row_number_key` on `record`: `CREATE UNIQUE INDEX record_parse_batch_id_source_file_id_source_row_number_key ON raw.record USING btree (parse_batch_id, source_file_id, source_row_number)`
- `raw.record_pkey` on `record`: `CREATE UNIQUE INDEX record_pkey ON raw.record USING btree (id)`

## Trigger functions

- `audit.guard_execution_context()`
- `audit.guard_issue_context()`
- `audit.guard_rejection_lineage()`
- `core.guard_observation()`
- `core.guard_period()`
- `metadata.guard_interpretation_child()`
- `metadata.guard_parent()`
- `metadata.guard_snapshot_children()`
- `metadata.lock_snapshot_parents()`
- `metadata.no_certification()`
- `metadata.reject_mutation()`
- `metadata.state_guard()`
- `raw.check_batch_completion()`
- `raw.guard_record()`
