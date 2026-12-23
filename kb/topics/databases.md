# Databases: choosing and configuring

Exam sections: 1.3 (choosing appropriate storage types: databases), 1.2 (HA, fail-over, backup and recovery), 1.4 (assess and migrate data/databases), 2.2 (data protection), 4.1 (disaster recovery), 5.1 (data and system migration tooling).

Case study hooks: Cymbal Retail and EHR Healthcare both run MySQL, Microsoft SQL Server, Redis and MongoDB today (see the official case-study PDFs). Expect "modernise to managed" questions: MySQL/SQL Server -> Cloud SQL (DMS), Redis -> Memorystore, MongoDB -> Firestore (MongoDB-compatible Enterprise edition, verify) or self-managed on GKE/VMs / partner offerings. Altostrat uses BigQuery as primary warehouse.

## 1. Decision tree: "choose the database"

1. **Analytics / warehouse (OLAP, scans over TB-PB, SQL, BI)?** -> BigQuery (not an OLTP store).
2. **Transactional (OLTP) relational with SQL and joins?**
   - Fits one primary node (up to tens of TB, regional scale) and wants MySQL / PostgreSQL / SQL Server compatibility -> **Cloud SQL**.
   - PostgreSQL-compatible but needs higher performance, HTAP (fast analytics on live data), lots of read scale, or AI vectors -> **AlloyDB**.
   - Needs horizontal write scale beyond one node, OR global/multi-region with strong consistency, OR 99.999% availability -> **Spanner**.
   - Needs Oracle features unchanged (RAC, Exadata, licences) -> **Oracle Database@Google Cloud** (Exadata/Autonomous run on OCI hardware in Google data centers) or Bare Metal Solution; otherwise convert Oracle -> PostgreSQL (AlloyDB / Cloud SQL) via Database Migration Service + conversion workspace.
3. **NoSQL?**
   - Massive throughput, low-latency key/value or wide-column, time series / IoT / ad-tech / ML features, no joins, row-key access -> **Bigtable**.
   - Document model, mobile/web apps, real-time sync listeners, offline client SDKs, serverless, automatic scale -> **Firestore**.
4. **Sub-millisecond caching / session store / leaderboards** -> **Memorystore** (Redis, Redis Cluster, Valkey, Memcached). Cache, not system of record.
5. **Graph / vector / full-text**: Spanner (Graph, vector, full-text in Enterprise editions), AlloyDB (pgvector, ScaNN), BigQuery (vector index).

| Signal in the question | Pick |
|---|---|
| "Lift and shift MySQL/PostgreSQL/SQL Server with least change" | Cloud SQL |
| "PostgreSQL-compatible, better performance/HTAP, minimal app change" | AlloyDB |
| "Global users, write in multiple regions, strong consistency, relational, 99.999%" | Spanner (Enterprise Plus, multi-region) |
| "Billions of rows of sensor/time-series data, single-digit ms, high write rate" | Bigtable |
| "Mobile app, offline sync, real-time updates, document data" | Firestore |
| "Cache in front of database to cut latency" | Memorystore |
| "Ad-hoc SQL on petabytes, dashboards" | BigQuery |
| "Cost-sensitive, regional, standard relational app" | Cloud SQL (Spanner is overkill) |
| "Need cross-region DR for Cloud SQL with minutes RTO" | Cross-region read replica (promote) or Enterprise Plus advanced DR |

## 2. Cloud SQL
- Engines: MySQL, PostgreSQL, SQL Server. SQL Server: up to 96 vCPU / 624 GB RAM and 64 TB storage; SSIS/SSRS cannot run inside; many features unsupported (no MSDTC, Log Shipping, FILESTREAM, sysadmin role, etc.). DMS for SQL Server exists, as do BAK/BACPAC imports.
- **Editions**: Enterprise (99.95% SLA excluding maintenance, maintenance downtime under 60 s, PITR log retention up to 7 days) vs Enterprise Plus (99.99% SLA including maintenance, near-zero maintenance downtime under 1 s, data cache, up to 35 days PITR log retention, advanced DR).
- **HA (regional instance)**: primary + standby in different zones of one region; synchronous replication so committed transactions are on both; automatic failover through the same static IP; expected unavailability about 60 s; standby cannot serve reads; HA costs 2x. Requires automated backups + PITR enabled. HA is zone-level only.
- **Read replicas**: asynchronous, read-only, for read scaling/analytics offload; NOT automatic failover (manual promotion). Cross-region read replicas = DR (promote) + low-latency reads in other regions + region migration; incur cross-region transfer charges; RPO non-zero. Cascading replicas up to four levels including the primary; up to 10 direct replicas recommended. External read replicas supported for MySQL.
- **Cross-region DR**: promote replica (manual, split-brain caution, fallback needs new replica). **Enterprise Plus advanced DR**: designate a DR replica; replica failover (possible data loss), switchover (zero data loss, also for drills); write endpoint (global DNS name follows the primary).
- **Backups**: automated (retention 1-365 days standard; enhanced up to 10 years), on-demand (kept until deleted), PITR; final backup on delete (default 30 days). Can restore into a new instance in another region/zone for DR. Backup and DR Service also protects Cloud SQL.
- Scale limits: scales up vertically; reads scale out with replicas; writes do not scale out. That limit is the usual reason to move to Spanner/AlloyDB.

## 3. AlloyDB
- Fully managed PostgreSQL-compatible; separate compute and storage, intelligent caching, columnar engine (in-memory columnar for analytics, HTAP), index advisor, adaptive autovacuum.
- Default HA: primary with two nodes in different zones, automatic failover; maintenance usually under 1 s primary downtime. **Read pool** instances for read scale (2+ nodes = multi-zonal).
- Continuous backup + PITR; on-demand/scheduled backups; **cross-region secondary clusters** (async; promote; cross-region failover in Preview).
- AI: pgvector `vector`, ScaNN index, `google_ml_integration` (call models from SQL), natural-language to SQL.
- **AlloyDB Omni**: downloadable AlloyDB engine for your own Linux/other clouds/on-prem.
- Targets of Database Migration Service for PostgreSQL and (heterogeneous) Oracle / SQL Server.
- Choose AlloyDB over Cloud SQL when: PostgreSQL workload outgrows Cloud SQL performance, needs HTAP, many read replicas, vector/AI in DB. Choose Cloud SQL when simpler/cheaper or MySQL/SQL Server.

## 4. Spanner
- Relational, SQL (GoogleSQL and PostgreSQL interface), horizontally scalable (add nodes/processing units), **externally consistent** distributed transactions (TrueTime), automatic sharding, synchronous replication.
- **Instance configs**: Regional (3 read-write replicas in 3 zones, 99.99%), Dual-region (Enterprise Plus, 99.999%, one country, 2 regions), Multi-region (Enterprise Plus, 99.999%, e.g. nam3/nam6/eur3/nam-eur-asia1; two read-write regions + witness). Read-only replicas optional (low-latency stale reads) but not DR by themselves.
- **Editions**: Standard (regional only, 99.99%), Enterprise (adds Graph, full-text/vector search, autoscaler, tiered storage, columnar engine, incremental backups; regional), Enterprise Plus (dual/multi-region, 99.999%, geo-partitioning). Committed use discounts 20% (1 yr) / 40% (3 yr).
- **Backups**: full + incremental, scheduled; cross-region backup copy; retention up to 1 year; PITR window 7 days (editions page). RPO depends on schedule; multi-region config gives zero RPO for zone/region failure via synchronous replication.
- **When cost justifies it**: global footprint with strong consistency, relational scale beyond a single node, 99.999% requirement, hot-hot multi-region writes, sharded MySQL being outgrown. When NOT: small regional workloads (Cloud SQL), analytics (BigQuery), key-value time series at massive throughput (Bigtable), document/mobile (Firestore).
- Migration: DMS does not target Spanner in the sources I verified; Datastream lists Spanner as a source; Spanner migration tooling is separate (see Open questions).

## 5. Bigtable
- Wide-column NoSQL, HBase API compatible, very high throughput and low latency, scales by adding nodes (resize without downtime, autoscaling on CPU). Use cases: time series, IoT, financial, ML features, batch/stream analytics store.
- **Row key design**: reads/writes must spread across the key space. Never lead with a timestamp or sequential ID (hotspot on a single node). Time series: high-cardinality id (device/machine) first, then timestamp, e.g. `machine_4223421#1425330757685`; reverse timestamp for newest-first; use reverse-domain names; pad numbers; hashed keys lose readability and Key Visualizer usefulness. Row key <= 4 KB; row < 256 MB hard limit (keep < 100 MB); cell <= 10 MB. Don't repeatedly update one row; write a new row per reading.
- Instance -> clusters (one per zone, up to 8 regions) -> nodes. SSD vs HDD choice is permanent and uniform for the instance.
- **Replication**: adding a cluster starts replication; eventually consistent by default. App profiles: single-cluster routing (read-your-writes; enables single-row transactions), multi-cluster routing (any cluster / cluster group / row affinity; auto failover). Conflicts: last write wins. Replication is not a backup (corruption replicates).
- **Backups**: table backups per cluster, retention up to 90 days automated; on-demand up to 90 (Enterprise) / 365 (Enterprise Plus) days; copy to another region/project; hot backups for fast restore (SSD only). Backups are not a consistent snapshot across clusters.
- No SQL joins/secondary indexes (limited); not for relational OLTP; analytics via BigQuery federation/export.

## 6. Firestore
- Serverless document database (collections/documents), strongly consistent, ACID transactions, automatic scaling, real-time listeners and mobile/web client SDKs. **Datastore mode** (Datastore API compatibility) only for legacy apps (e.g. old App Engine); lacks real-time features and mobile/web client SDK features.
- Choose for mobile/web backends, user profiles, catalogs, real-time sync, serverless apps with spiky load. Not for heavy analytics or large relational joins.
- Multi-region locations offer higher availability than regional (SLA figures not verified here; see Open questions).

## 7. Memorystore
- **Memorystore for Redis**: Basic (standalone, no replication, no failover) and Standard (HA via cross-zone replication, automatic failover, up to 5 replicas, 99.9% SLA, up to 300 GB). **Memorystore for Redis Cluster**: sharded, 0-5 replicas per shard spread across zones, discovery endpoint. **Memorystore for Valkey**: managed Valkey (versions 7.2-9.x), cluster-mode enabled/disabled, 0-5 replicas per shard. Memcached also exists.
- Use cases: caching in front of Cloud SQL/Spanner, session store, leaderboards, Dataflow intermediate state. Sub-millisecond reads. Data is in memory; durability depends on config, so not the system of record.
- Cymbal/EHR already use Redis -> Memorystore is the like-for-like managed target.

## 8. BigQuery as the warehouse (details in data_analytics.md)
Serverless columnar OLAP, separate storage/compute; not for high-rate row-level OLTP. Use Datastream/federation to bring operational DB data in.

## 9. Migration to managed databases
| Source | Target | Tool / note |
|---|---|---|
| MySQL / PostgreSQL / SQL Server | Cloud SQL | Database Migration Service (homogeneous, continuous = initial dump + CDC, minimal downtime) |
| PostgreSQL | AlloyDB | DMS homogeneous |
| Oracle / SQL Server | Cloud SQL for PostgreSQL or AlloyDB | DMS heterogeneous with conversion workspace (automatic schema conversion, Gemini-assisted editing) |
| Oracle keeping Oracle | Oracle Database@Google Cloud (Exadata) | no re-architecture |
| Any DB -> BigQuery for analytics (continuous) | BigQuery | Datastream CDC (MySQL, Oracle, PostgreSQL, SQL Server, AlloyDB, MongoDB, Spanner sources) |
| Redis | Memorystore | Export/import RDB or replication (check docs for method) |
- DMS modes: one-time (downtime; source can't take writes) vs continuous (stay online, finalise at cutover). Always rehearse, plan cutover, test.

## 10. RPO/RTO cheat sheet (databases)
| Service | HA / DR mechanism | RPO | RTO |
|---|---|---|---|
| Cloud SQL HA | sync standby, other zone | ~0 for committed tx | ~60 s failover |
| Cloud SQL cross-region replica | async replica, promote | > 0 (replication lag) | minutes (manual) |
| Cloud SQL Ent Plus advanced DR | DR replica, switchover | 0 with switchover; > 0 with replica failover | minutes; global write endpoint avoids reconfig |
| Cloud SQL PITR | WAL/binlog | typically <= 5 min (standalone PITR) | restore time |
| AlloyDB | 2-zone HA; cross-region secondary (async) | ~0 in-region; > 0 cross-region | automatic in-region |
| Spanner regional | sync 3 zones | 0 | automatic (99.99%) |
| Spanner dual/multi-region | sync quorum across regions | 0 | automatic (99.999%) |
| Bigtable multi-cluster | async replication | small lag, eventual | automatic with multi-cluster routing |
| BigQuery managed DR (Enterprise Plus) | cross-region replication | goal 15 min | secondary compute within 5 min |

## Common traps
- Read replicas are not HA. HA standby is not a read replica. Cloud SQL HA does not protect against a regional outage.
- Spanner is correct only when scale/global consistency/99.999% justify cost; "regional MySQL app with 500 GB" is Cloud SQL.
- Bigtable is not relational and not for ad-hoc joins; timestamp-first row keys cause hotspots. Bigtable replication does not replace backups.
- Memorystore Basic tier has no failover; use Standard (or Cluster/Valkey with replicas) for HA.
- BigQuery is not a transactional database.
- Firestore Datastore mode loses real-time/mobile SDK features.
- Oracle with proprietary features and a deadline: Oracle Database@Google Cloud or BMS; do not assume DMS conversion is lossless (conversion workspace needs review).
- "Minimal downtime migration" -> DMS continuous (CDC) not one-time dump/restore.
- Multi-region Cloud Storage-style thinking does not apply to Cloud SQL: its DR is replicas/backups.

## Open questions
- Firestore availability SLAs (99.999% multi-region / 99.99% regional) were not verifiable on cloud.google.com in this pass; omit from answers unless re-checked.
- Firestore Enterprise edition / MongoDB compatibility: not confirmed from an official page.
- Bigtable SLA: the current SLA page text was not retrieved; search snippets suggest 99.999% for multi-cluster routing across 3+ regions and 99.9% for single-cluster/zonal, with the middle tier (99.95% vs older 99.99%) inconsistent. Verify at cloud.google.com/bigtable/sla.
- Whether DMS supports Spanner as a destination was not confirmed.
- Cloud SQL replica count: replication page gives both "up to 10 direct replicas" and "up to eight siblings"; check current limits.
- Memorystore Redis Cluster/Valkey SLA not retrievable from the pages fetched.

## Sources
- https://docs.cloud.google.com/sql/docs/mysql/high-availability
- https://docs.cloud.google.com/sql/docs/mysql/replication
- https://docs.cloud.google.com/sql/docs/editions-intro
- https://docs.cloud.google.com/sql/docs/mysql/intro-to-cloud-sql-disaster-recovery
- https://docs.cloud.google.com/sql/docs/postgres/backup-recovery/backups
- https://docs.cloud.google.com/sql/docs/sqlserver/features
- https://docs.cloud.google.com/alloydb/docs/overview
- https://docs.cloud.google.com/spanner/docs/instance-configurations
- https://docs.cloud.google.com/spanner/docs/editions-overview
- https://docs.cloud.google.com/spanner/docs/backup
- https://docs.cloud.google.com/spanner/docs/whitepapers/life-of-reads-and-writes
- https://docs.cloud.google.com/bigtable/docs/overview
- https://docs.cloud.google.com/bigtable/docs/schema-design
- https://docs.cloud.google.com/bigtable/docs/replication-overview
- https://docs.cloud.google.com/bigtable/docs/backups
- https://docs.cloud.google.com/bigtable/docs/instances-clusters-nodes
- https://docs.cloud.google.com/firestore/native/docs/firestore-or-datastore
- https://docs.cloud.google.com/memorystore/docs/redis/redis-overview
- https://docs.cloud.google.com/memorystore/docs/valkey/product-overview
- https://docs.cloud.google.com/memorystore/docs/cluster/memorystore-for-redis-cluster-overview
- https://docs.cloud.google.com/database-migration/docs/overview
- https://docs.cloud.google.com/datastream/docs/overview
- https://docs.cloud.google.com/oracle/database/docs/overview
- https://docs.cloud.google.com/bigquery/docs/managed-disaster-recovery
