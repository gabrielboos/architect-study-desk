# Data processing and analytics

Exam sections: 1.3 (choosing data processing solutions), 1.1 (movement of data, integration patterns), 1.4 and 5.1 (data migration tooling), 2.2 (data processing and compute provisioning, access management, retention), 3.1/3.2 (data security and governance in BigQuery), 4.1 (DR).

Name changes (use current names; old names still appear in practice material):
- **Dataproc** -> "Managed Service for Apache Spark" (clusters and serverless variants; docs still use /dataproc/ URLs).
- **Cloud Composer** -> "Managed Airflow (formerly Cloud Composer)". Release note 2026-12-02: no new Managed Airflow Gen 2 versions after April 2027, so pick Gen 3 for new environments.
- **Dataplex Universal Catalog** -> "Knowledge Catalog".
- **Looker Studio** -> **Data Studio** again: the docs banner (seen 2026-12-02) says "Looker Studio is now called Data Studio" (paid tier: Data Studio Pro). Older practice material says Looker Studio; same product. **Pub/Sub Lite**: shut down March 18, 2026; use Pub/Sub (default) or Managed Service for Apache Kafka.

## 1. Decision guide: pipeline building blocks

| Requirement | Choose | Notes |
|---|---|---|
| Ingest events asynchronously, decouple producers/consumers, global scale | **Pub/Sub** | ~100 ms latency, per-message parallelism, push/pull/BigQuery/Cloud Storage subscriptions, dead-letter topics, filtering |
| Serverless stream OR batch transforms (windowing, joins, enrichment), exactly-once, autoscaling, Apache Beam | **Dataflow** | Same Beam code for batch and streaming; exactly-once default per record (at-least-once mode cheaper/lower latency) |
| Existing Hadoop/Spark/Hive/Pig jobs, "lift and shift with minimal code change", need open source ecosystem | **Managed Service for Apache Spark (Dataproc) clusters** | Use ephemeral/job-scoped clusters, data in Cloud Storage not HDFS, preemptible/Spot workers |
| Spark jobs but no cluster management | Managed Service for Apache Spark serverless (batch/interactive) | Billed only while workload runs |
| Orchestrate multi-step workflows across services/clouds/on-prem (DAGs, schedules, dependencies) | **Managed Airflow (Cloud Composer)** | Apache Airflow DAGs in Python; runs on GKE under the hood; Gen 3 supports Airflow 2/3 |
| Visual, code-free ETL/ELT for integration teams | **Cloud Data Fusion** | CDAP based; editions Developer/Basic/Enterprise; provisions ephemeral Dataproc cluster per run |
| Continuous CDC replication from operational DB into BigQuery/Cloud Storage | **Datastream** | Serverless; sources MySQL, Oracle, PostgreSQL, AlloyDB, SQL Server, MongoDB, Spanner, Salesforce; destinations BigQuery, Cloud Storage; includes backfill |
| Move DB to managed DB (cutover) | Database Migration Service | See databases.md |
| Scheduled loads from SaaS/Ads/other warehouses/S3 into BigQuery without code | **BigQuery Data Transfer Service** | Recurring, backfill; one-way into BigQuery |
| Stream messages straight into BigQuery or Cloud Storage with no transform | Pub/Sub BigQuery / Cloud Storage subscription | Avoids Dataflow cost/latency; use Dataflow if transformations beyond SMTs |
| Governed BI with semantic layer | **Looker** | LookML; Data Studio (formerly Looker Studio) for lightweight self-service |
| Discover, catalog, lineage, data quality, governance | **Knowledge Catalog (Dataplex)** | Catalog metadata across BigQuery, AlloyDB, Spanner, Cloud Storage; lineage; quality scans; profiling |

Canonical streaming pattern: producers -> Pub/Sub -> Dataflow (transform/window/dedupe) -> BigQuery (analysis) and/or Bigtable (serving) and Cloud Storage (archive). Canonical batch/lake: Cloud Storage landing -> Dataflow/Spark -> BigQuery; orchestrated by Managed Airflow.

### Dataflow vs Dataproc
| Choose Dataflow | Choose Dataproc (Managed Service for Apache Spark) |
|---|---|
| New pipelines, streaming, minimal ops, autoscale to zero workers, Beam | Existing Spark/Hadoop code and skills, ecosystem tools (Hive, Pig, Spark ML), migration speed |
| Exactly-once, windowing/watermarks built in | Need specific open source versions/libs, ephemeral clusters per job |
- Hadoop migration guidance: copy HDFS data to Cloud Storage, change `hdfs://` to `gs://`; separate storage from compute with ephemeral clusters; keep HDFS only for shuffle/intermediate data; Cloud Storage is a poor fit for frequent in-place modification and directory renames, and for millions of tiny files.

## 2. Pub/Sub facts
- Subscription types: **pull** (high volume, GB/s, no public endpoint), **push** (HTTPS endpoint; Cloud Run/App Engine; one message per request), **BigQuery**, **Cloud Storage** (export, up to millions msgs/s), Bigtable (Preview).
- **Exactly-once delivery**: pull (including StreamingPull) subscriptions only, within a single region; subscribers spread across regions can still see duplicates; push/export do not support it. Ordered delivery plus exactly-once limits per-client throughput (thousands msgs/s).
- Replay: enable message retention on topic or subscription, then **seek to a timestamp** or **snapshot**; snapshot lifetime max 7 days.
- Design for idempotent consumers regardless. Dead-letter topic for poison messages.
- Pub/Sub Lite is gone (shutdown March 18, 2026); questions mentioning it as a recommendation are outdated.

## 3. BigQuery
- Serverless, columnar, storage/compute separated; load (free batch) or stream via Storage Write API; BigQuery ML; BI Engine; federated/external queries to Cloud Storage, Bigtable, Spanner, Sheets.
- **Pricing/compute**: on-demand (per TiB processed) vs capacity **editions** (Standard / Enterprise / Enterprise Plus, slot-hours, autoscaling; baseline slots; 1-yr 20% / 3-yr 40% commitment on Enterprise/Plus). A project can mix both. Cost control: partition + cluster, avoid `SELECT *`, set maximum bytes billed, require partition filter, reservations to cap spend.
- **Edition feature gates** (don't rely long term, docs warn they change): Standard has no CMEK, no row/column security, no BI Engine, no BigQuery ML, no VPC Service Controls; Enterprise adds those and Omni; **Enterprise Plus** adds managed disaster recovery and Assured Workloads compliance (FedRAMP, etc.).
- **Partitioning**: time-unit column (DATE/TIMESTAMP/DATETIME; hourly/daily/monthly/yearly), ingestion time, integer range; partition expiration; gives pre-query cost estimates (dry run) and partition-level management. **Clustering**: up to 4 columns, sorts blocks, good for high-cardinality filters, partitions < ~10 GB, free automatic reclustering; cost estimates not exact. Combine both: partition by date, cluster by customer/product.
- **Time travel** default 7 days (configurable 2-7), then 7-day **fail-safe** (Customer Care recovery only). Use **table snapshots** for longer retention. **Managed DR** (Enterprise Plus): cross-region dataset replication, RPO goal 15 min, secondary compute in 5 min; hard vs soft failover.
- **Security and sharing**:
  | Need | Use |
  |---|---|
  | Share subset of columns/rows with a team without granting source access | **Authorized view** (or authorized dataset / routine) in a different dataset |
  | Different users see different rows of one table | **Row-level access policies** (also applied through views) |
  | Hide sensitive columns (PII) | **Column-level security**: policy tags from taxonomy; role `datacatalog.categoryFineGrainedReader` to read; optionally **dynamic data masking** |
  | Fine-grained control over Cloud Storage/S3/Blob data with warehouse-style governance | **BigLake tables** (service-account connection; users need no object access; row/col security, masking) |
  | Keep data in AWS/Azure, query from BigQuery | **BigQuery Omni** (runs where data sits; Enterprise edition/on-demand; 60 GB per cross-cloud transfer) |
  | Block data exfiltration | VPC Service Controls (security topic) |
  Analysts should NOT be given direct Cloud Storage read on BigLake source data (would bypass table controls).
- **BI Engine**: in-memory acceleration for BI dashboards; you reserve memory per project/region; works with Looker/Data Studio (formerly Looker Studio) and tools via the API/ODBC (preferred tables).
- **Open formats**: Iceberg, Delta, Hudi, Parquet, ORC, Avro via BigLake/external tables.

## 4. Looker, Data Studio (formerly Looker Studio), Knowledge Catalog
- **Looker** (Looker (Google Cloud core) hosted in Google Cloud; Standard/Enterprise/Embed editions): LookML modelling, centrally defined governed metrics (semantic layer), embedded analytics (private embedding all editions; signed embedding in Embed edition). **Data Studio (formerly Looker Studio)**: lighter self-service reporting. Choose Looker when one governed definition of KPIs is required across the company.
- **Knowledge Catalog (formerly Dataplex Universal Catalog)**: automatic metadata harvesting/discovery, column-level lineage, data quality rules and profiling, data products and governance workflows. Choose for "know where data is, who uses it, whether it is trustworthy" across multiple stores.

## 5. Data transfer and migration (cross-ref storage.md)
| Need | Tool |
|---|---|
| Bulk files from S3/Azure/on-prem (agents) / HTTP list to Cloud Storage, over 1 TB | Storage Transfer Service |
| < 1 TB from on-prem | `gcloud storage` |
| 10s-100s of TB, poor bandwidth, upload would take over a week | Transfer Appliance |
| SaaS/ads/warehouse (Teradata, Redshift, Snowflake, S3...) into BigQuery on a schedule | BigQuery Data Transfer Service |
| Ongoing CDC of operational DB into BigQuery | Datastream |
| DB cutover | Database Migration Service |
- Time anchors: 100 TB at 1 Gbps ~12 days ideal, > 100 days at 100 Mbps.

## 6. Retention, lifecycle, growth, RPO/RTO (analytics)
- Data lake in Cloud Storage: Autoclass or lifecycle rules for cost; retention policy/Bucket Lock for compliance; soft delete for accident recovery.
- BigQuery: table/partition expiration, time travel + snapshots, managed DR (Enterprise Plus) for regional failure; storage billing separates active/long-term.
- Pub/Sub: retention + seek for reprocessing; regional message storage.
- Dataflow: streaming job update/drain; design for idempotency; at-least-once vs exactly-once trade-off.
- Growth planning: BigQuery and Pub/Sub scale without provisioning; plan slot reservations (editions autoscaling) and quotas; partition from day one.

## Common traps
- Dataflow vs Dataproc: "reuse existing Spark jobs with minimum change" = Dataproc; "serverless streaming, no cluster management" = Dataflow.
- Exactly-once Pub/Sub applies to pull subscriptions in one region only.
- BigQuery Standard edition lacks row/column-level security, CMEK and BI Engine; Enterprise needed.
- Partitioning gives predictable cost estimates; clustering does not.
- Authorized views grant access to query results without granting source dataset access; the view must live in a different dataset and be authorized on the source.
- BigLake: give analysts access to the BigLake table, not the Cloud Storage bucket.
- BigQuery time travel is not a backup strategy for > 7 days; use snapshots/scheduled exports and DR replicas.
- Pub/Sub Lite recommendations are obsolete.
- Datastream captures changes; it is not a one-time bulk loader and not a transformation engine.
- Managed Airflow orchestrates; it does not process data itself.

## Open questions
- Date of the Looker Studio -> Data Studio rename: the banner gives no date and the release notes page was not searched to the entry; only the rename itself is verified.
- Pub/Sub topic message retention maximum (31 days in older docs) was not confirmed on the replay page; verify before using.
- Dataflow-specific features (Flex Templates, Streaming Engine, Dataflow Prime) not covered by the overview page fetched.
- BigQuery 10,000 partition limit not confirmed on the partitioned tables page (it links to quotas).
- Looker "semantic layer / governed metrics" wording from the Google Cloud core page could not be verified; LookML modelling and embedding editions were.
- Dataproc naming: docs say "Managed Service for Apache Spark"; exam wording may still say Dataproc.

## Sources
- https://docs.cloud.google.com/data-studio and https://docs.cloud.google.com/data-studio/release-notes (rename banner, opened 2026-12-02)
- https://docs.cloud.google.com/composer/docs/release-notes (2026-12-02 entry: no new Managed Airflow Gen 2 versions after April 2027)
- https://docs.cloud.google.com/pubsub/docs/overview
- https://docs.cloud.google.com/pubsub/docs/subscriber
- https://docs.cloud.google.com/pubsub/docs/exactly-once-delivery
- https://docs.cloud.google.com/pubsub/docs/replay-overview
- https://docs.cloud.google.com/dataflow/docs/overview
- https://docs.cloud.google.com/managed-spark/docs/overview
- https://docs.cloud.google.com/dataproc/docs/concepts/overview
- https://docs.cloud.google.com/composer/docs/composer-3/composer-overview
- https://docs.cloud.google.com/data-fusion/docs/concepts/overview
- https://docs.cloud.google.com/datastream/docs/overview
- https://docs.cloud.google.com/dataplex/docs/introduction
- https://docs.cloud.google.com/bigquery/docs/introduction
- https://docs.cloud.google.com/bigquery/docs/editions-intro
- https://docs.cloud.google.com/bigquery/docs/partitioned-tables
- https://docs.cloud.google.com/bigquery/docs/clustered-tables
- https://docs.cloud.google.com/bigquery/docs/biglake-intro
- https://docs.cloud.google.com/bigquery/docs/omni-introduction
- https://docs.cloud.google.com/bigquery/docs/bi-engine-intro
- https://docs.cloud.google.com/bigquery/docs/authorized-views
- https://docs.cloud.google.com/bigquery/docs/column-level-security-intro
- https://docs.cloud.google.com/bigquery/docs/dts-introduction
- https://docs.cloud.google.com/bigquery/docs/time-travel
- https://docs.cloud.google.com/bigquery/docs/managed-disaster-recovery
- https://docs.cloud.google.com/looker/docs/looker-core-overview
- https://docs.cloud.google.com/database-migration/docs/overview
- https://docs.cloud.google.com/storage-transfer/docs/transfer-options
- Web search (Hadoop migration guidance, cloud.google.com blog/docs): https://cloud.google.com/blog/products/data-analytics/best-practices-for-migrating-hadoop-to-gcp-dataproc
