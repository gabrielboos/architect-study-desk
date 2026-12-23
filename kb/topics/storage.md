# Storage (object, block, file, backup, transfer)

Exam sections: 1.2 (backup and recovery), 1.3 (choosing appropriate storage types), 1.1 (movement of data), 2.2 (data storage allocation, security, transfer and latency, retention/lifecycle, growth planning, data protection), 1.4 (assess and migrate data), 5.1 (data migration tooling).

Name watch: Dataproc is now "Managed Service for Apache Spark" in current docs; Cloud Composer is "Managed Airflow (formerly Cloud Composer)"; Dataplex Universal Catalog is now "Knowledge Catalog". See data_analytics.md.

## 1. Decision guide: which storage type?

| Question says... | Choose | Why |
|---|---|---|
| Unstructured objects (media, logs, backups, data lake), HTTP access, unlimited scale | Cloud Storage | Object store, 11 nines durability in every class/location |
| Boot disk / durable block storage for a VM, default choice | Hyperdisk if the machine series supports it, else Persistent Disk | Docs decision path: Local SSD for temporary, Hyperdisk for durable, PD otherwise |
| Need IOPS/throughput independent of size | Hyperdisk (Balanced/Extreme/Throughput) | Hyperdisk IOPS and throughput are configurable independently of size; PD performance scales with size |
| Scratch/cache/tempdb, extreme IOPS, data is disposable | Local SSD | Physically attached, fastest block option, not replicated, cannot be boot, cannot be snapshotted |
| Block storage that survives a zone failure (RPO 0) | Hyperdisk Balanced High Availability or regional Persistent Disk | Synchronous replication between two zones in one region |
| Shared POSIX file system (NFS) for VMs/GKE, lift-and-shift apps needing a file share | Filestore (Zonal / Regional tiers) | Managed NFSv3/v4.1 |
| Enterprise NAS features: NFS + SMB, Windows file shares, SAP, VMware Engine datastores, ONTAP-style data mgmt | Google Cloud NetApp Volumes | NFS, SMB, iSCSI/NVMe-TCP; service levels Standard/Premium/Extreme/Flex |
| Centralised, policy-based backup of VMs, disks, Filestore, Cloud SQL, AlloyDB, VMware Engine, Oracle/SQL Server/SAP HANA on VMs, with immutable vaults | Backup and DR Service | Backup vault = WORM, indelible, min retention up to 99 years |
| Row/column/document data with queries | NOT storage: see databases.md | |

### Hyperdisk types (current)
| Type | Use | Key numbers |
|---|---|---|
| Balanced | Most enterprise apps, boot disks, PostgreSQL/MySQL | up to 160,000 IOPS, 2,400 MiB/s |
| Balanced High Availability | Mission critical, RPO 0 | sync across 2 zones; storage costs 2x Balanced; up to 100,000 IOPS |
| Extreme | SAP HANA, high-end SQL Server/Oracle | up to 350,000 IOPS, 5,000 MiB/s; not boot |
| Throughput | Scale-out analytics (Hadoop, Spark, Kafka), cold data | up to 2,400 MiB/s; 2-32 TiB; not boot |
| ML | AI/ML training/inference, read-only | up to ~2 million MiB/s, attach to up to 2,500 VMs; read-only |

### Persistent Disk / Hyperdisk HA facts
- Regional PD / Hyperdisk Balanced HA: synchronous replication between two zones of the same region; committed data not lost on failover (RPO ~0); RTO is seconds for storage but total failover also needs a standby VM, app start, fsck. About 2x the cost per byte of zonal. Does NOT protect against a regional outage or against application corruption (use snapshots/backups, async replication for cross-region).
- Local SSD: 375 GiB per disk (larger on some series); survives guest reboot and live migration but is lost on stop/terminate, Spot preemption, host error without recovery. Disks can only be added at VM creation. Not covered by snapshots. Always Google-encrypted; CMEK/CSEK not supported.

## 2. Cloud Storage

### Storage classes (all: 11 nines annual durability, millisecond access, no minimum object size)
| Class | Min storage duration | Retrieval fee | Typical access | Availability SLA (region / dual / multi) |
|---|---|---|---|---|
| Standard | none | none | hot, frequent; short-lived data | 99.9 / 99.95 / 99.95 |
| Nearline | 30 days | yes | ~once a month or less | 99.0 / 99.9 / 99.9 |
| Coldline | 90 days | yes | at most once a quarter | 99.0 / 99.9 / 99.9 |
| Archive | 365 days | yes | less than once a year | 99.0 / 99.9 / 99.9 |
- Archive is NOT offline/tape-like: data is available within milliseconds. Cheapest storage, highest retrieval and early-deletion cost.
- Early deletion / early overwrite before the minimum duration is billed for the remaining days.
- Rapid Storage / zonal buckets exist (zonal, highest performance, data redundant in one zone only).

### Location types
| Type | Example | Notes |
|---|---|---|
| Region | us-central1 | Lowest price; data redundant across at least 2 zones; no replication charge |
| Dual-region | nam4, or configurable pair (same location code, e.g. two EU regions) | Active-active, one bucket namespace, async replication; higher availability than region; no egress charge reading from either region; replication charges on write |
| Multi-region | US, EU, ASIA | Cheaper than dual-region, dearer than region; geographic redundancy, regions chosen by Google (EU excludes London and Zurich); egress charged on reads |
- Default replication in dual/multi-region: 99.9% of new objects within 1 hour, 100% within 12 hours (RPO 12 h).
- **Turbo replication** (dual-region only, premium): 100% of new objects replicated within 15 minutes RPO.
- Dual/multi-region RTO is 0: serving continues from the other region with the same bucket name/paths. Objects not yet replicated are inaccessible until the failed region returns (the RPO exposure).
- Bucket location cannot simply be changed after creation (relocation needs Storage Intelligence). Choose location for residency/latency up front. The "resource locations" org policy and CMEK use the location code.

### Autoclass vs lifecycle rules
| | Autoclass | Lifecycle (SetStorageClass/Delete) |
|---|---|---|
| Use when | access pattern unknown/mixed; want hands-off cost optimisation | access pattern is predictable by age; compliance deletion; clean up noncurrent versions |
| Behavior | New objects start in Standard; 30 days no access -> Nearline (default terminal class); with Archive terminal: 90 d -> Coldline, 365 d -> Archive. Any read moves the object back to Standard | Only moves colder (Standard -> Nearline/Coldline/Archive, Nearline -> Coldline/Archive, Coldline -> Archive); runs asynchronously, config can take up to 24 h |
| Fees | Management fee (plus an enablement charge); NO retrieval fees, NO early deletion fees (except as part of enablement charges), no class-transition op charge | Normal retrieval/early-deletion rules (SetStorageClass does not rewrite, so no retrieval fee, and time in the old class counts toward the new minimum) |
| Limits | Objects under 128 KiB stay in Standard; cannot be combined with lifecycle rules using SetStorageClass/matchesStorageClass | |
- Lifecycle conditions: age, createdBefore, isLive, numNewerVersions, daysSinceNoncurrentTime, matchesStorageClass, matchesPrefix/Suffix, size, customTime. Also AbortIncompleteMultipartUpload.

### Data protection ladder (increasing strength)
1. **Soft delete** (on by default, 7 days; configurable 7-90, 0 disables): recover deleted/overwritten objects and even deleted buckets; soft-deleted data still billed. Recommended by Google to prevent permanent loss.
2. **Object versioning**: keeps noncurrent versions (billed at their class); no built-in expiry, so pair with lifecycle (numNewerVersions / daysSinceNoncurrentTime). Does NOT protect against bucket deletion.
3. **Retention policy**: objects cannot be deleted/overwritten until age reached (up to 100 years). Unlocked = can be changed/removed.
4. **Bucket Lock** (locking the retention policy): irreversible; cannot remove or shorten, only lengthen; bucket cannot be deleted until all objects meet retention; places a project lien. This is the WORM/compliance answer (SEC 17a-4 style questions). Object holds (event-based/temporary) and per-object Object Retention Lock are separate.
5. Cross-site copy: dual-region/turbo, or Storage Transfer Service event-driven replication to another bucket (also cross-project/other continent).

### Access control
- **Uniform bucket-level access (UBLA)**: disables ACLs, IAM only. Google-recommended. Can revert within 90 days only; org policy "Require uniform bucket-level access" enforces it. Required for managed folders, IAM conditions on buckets, WIF principals.
- **Public access prevention** to block allUsers/allAuthenticatedUsers (not fetched in detail; see Open questions).
- **Signed URLs**: time-limited access for anyone holding the URL, no Google account needed. V4 max 7 days (604800 s). Signed by a service account (or user with HMAC key); stops working if signing key rotated. Works with XML API. Use for user uploads/downloads from an app. For authenticated Google users, use IAM.
- CMEK (Cloud KMS) per bucket; location of key must match bucket location type rules (see security topic).

## 3. File and backup services
- **Filestore tiers**: Zonal (1-100 TiB, HPC), Regional (resilient to zone outage, 100 GiB-100 TiB), Enterprise/Multishares for GKE (1-10 TiB), legacy Basic HDD/SSD (zonal, NFSv3, up to 63.9 TiB, can only grow). Backups on all tiers; cross-region backup supported (network charges); backups are regional resources addressable globally; restore to new instance on any tier (to existing instance only on Basic tiers); CMEK on Zonal/Regional/Enterprise.
- **NetApp Volumes**: NFSv3/v4.1/v4.2, SMB 2.1/3.0/3.1.1, iSCSI, NVMe/TCP; Standard (to 16 KiBps/GiB), Premium (64), Extreme (128); async cross-region volume replication; manual and scheduled backups. Pick over Filestore when SMB/Windows or NetApp features are required.
- **Snapshots (Compute Engine)**: incremental by default (first full). Types: standard (geo-redundant, survive disk deletion, schedulable), archive (cheaper long retention, cannot be scheduled, deletion irreversible), instant (same zone/region only, deleted with disk, fast restore). Stored multi-regional by default. Snapshot schedules recommended. Machine images for whole-VM/multi-disk backup. Deleted standard snapshots can sit in recycle bin (Preview, default 3 days).
- **Backup and DR Service**: centralized, policy-based, application-consistent; backup plans (frequency, window, retention) bound to a backup vault; vault gives WORM immutable and indelible storage with enforced minimum retention up to 99 years. Legacy appliance console deprecated Sept 30, 2026.
- Per-database backup facts: see databases.md.

## 4. Data transfer decision rules
| Situation | Tool |
|---|---|
| From another cloud (S3, Azure Blob), any size | Storage Transfer Service (STS) |
| On-premises, under ~1 TB | `gcloud storage` (cp/rsync) |
| On-premises, over ~1 TB, good connectivity | STS with agents (self-hosted agents give bandwidth/network control), or Transfer Appliance online mode |
| On-premises, poor/no connectivity or network upload would take more than ~1 week | Transfer Appliance (ship Google hardware) |
| Between Cloud Storage buckets/regions, over 1 TB | STS; under 1 TB `gcloud storage` |
| Keep buckets in sync continuously / replicate within minutes | STS event-driven transfers (S3 via SQS, Azure queues, GCS via Pub/Sub); deletions are NOT propagated |
| Recurring SaaS/warehouse -> BigQuery | BigQuery Data Transfer Service |
| Live DB migration | Database Migration Service (see databases.md) |
- Arithmetic anchors from Google docs: 100 TB over 1 Gbps ~ 12 days ideal; over 100 Mbps > 100 days. 300 TB at 100 Mbps ~ 9 months online vs under 25 days to capture on an appliance plus about 10 business days to ingest. Google's own rule: Transfer Appliance when the upload "would take more than one week"; suggests offline at 100 Mbps or worse. Caveats: appliance only in certain countries; higher latency than online; you must handle shipping.
- STS is "optimized for transfers involving more than 1 TiB". Transfer Appliance encrypts with AES-256, wiped to NIST 800-88, keys can be in Cloud KMS.
- Improve effective bandwidth first when the real constraint is the link: Dedicated/Partner Interconnect (networking topic).

## 5. Retention, growth, RPO/RTO cheat sheet (storage)
| Service | Protection | RPO / RTO notes |
|---|---|---|
| Cloud Storage regional | multi-zone durability | zone loss tolerated; region loss = outage/data at risk |
| Cloud Storage dual/multi-region | async geo-replication | RPO up to 12 h default, 15 min with turbo (dual-region only); RTO 0 |
| Regional PD / Hyperdisk HA | sync 2-zone | RPO ~0 (committed), RTO seconds for storage, minutes with VM restart |
| Zonal disk + snapshots | snapshot schedule | RPO = snapshot interval; restore to any region from multi-regional snapshot |
| Filestore Regional | multi-zone | zone-failure resilient; cross-region only via backup |
| Backup and DR | policy backups to vault | RPO = backup frequency; immutable for ransomware |
- Growth planning: Cloud Storage scales without provisioning; zonal Filestore/PD capacity must be provisioned (Basic Filestore can only grow); Autoclass + lifecycle control cost as data grows; Hyperdisk lets you raise IOPS without enlarging disks.

## Common traps
- Archive class is not "offline": it has millisecond access; the trap is early-deletion (365 days) and retrieval cost, not latency.
- Multi-region is not the same as dual-region: only dual-region offers turbo replication; multi-region always has egress charges on reads.
- Object versioning does not stop an admin deleting the bucket; retention policy + Bucket Lock (or soft delete for recovery) does.
- Locking a retention policy is irreversible; a locked policy cannot be shortened or removed.
- Autoclass cannot be used with lifecycle SetStorageClass rules; use one or the other.
- Lifecycle rules cannot move objects to a warmer class.
- Signed URL max lifetime is 7 days (V4) and anyone with the URL can use it.
- Local SSD is not durable and cannot be snapshotted; don't pick it for database data without replication.
- Regional PD protects zone failure only; regional outage needs cross-region copies/async replication/snapshots.
- For migrating "50 TB over a 100 Mbps link with a deadline in 2 weeks", compute: 50 TB at 100 Mbps is about 46 days theoretical, so Transfer Appliance (or first buy more bandwidth).
- Instant snapshots live with the source disk; they are not DR.

## Open questions
- Public access prevention details were not fetched from docs in this pass (stated from general knowledge only where mentioned; verify before relying).
- Filestore "Enterprise" vs "Regional" tier naming: the service-tiers page lists them as distinct rows (Enterprise = Multishares for GKE); older material uses Enterprise for what is now Regional. Treat as possibly overlapping on the exam.
- Transfer Appliance capacities (TA40/TA300 naming) not confirmed from the specifications page.
- The Cloud Storage location docs say bucket relocation requires Storage Intelligence; exact details not verified.

## Sources
- https://docs.cloud.google.com/storage/docs/storage-classes
- https://docs.cloud.google.com/storage/docs/availability-durability
- https://docs.cloud.google.com/storage/docs/locations
- https://docs.cloud.google.com/storage/docs/autoclass
- https://docs.cloud.google.com/storage/docs/lifecycle
- https://docs.cloud.google.com/storage/docs/soft-delete
- https://docs.cloud.google.com/storage/docs/object-versioning
- https://docs.cloud.google.com/storage/docs/bucket-lock
- https://docs.cloud.google.com/storage/docs/uniform-bucket-level-access
- https://docs.cloud.google.com/storage/docs/access-control/signed-urls
- https://docs.cloud.google.com/compute/docs/disks
- https://docs.cloud.google.com/compute/docs/disks/hyperdisks
- https://docs.cloud.google.com/compute/docs/disks/local-ssd
- https://docs.cloud.google.com/compute/docs/disks/snapshots
- https://docs.cloud.google.com/compute/docs/disks/high-availability-regional-persistent-disk
- https://docs.cloud.google.com/filestore/docs/service-tiers
- https://docs.cloud.google.com/filestore/docs/backups
- https://docs.cloud.google.com/netapp/volumes/docs/discover/overview
- https://docs.cloud.google.com/backup-disaster-recovery/docs/concepts/backup-dr
- https://docs.cloud.google.com/storage-transfer/docs/overview
- https://docs.cloud.google.com/storage-transfer/docs/transfer-options
- https://docs.cloud.google.com/storage-transfer/docs/event-driven-transfers
- https://docs.cloud.google.com/transfer-appliance/docs/4.0/overview
- https://docs.cloud.google.com/architecture/migration-to-google-cloud-transferring-your-large-datasets
