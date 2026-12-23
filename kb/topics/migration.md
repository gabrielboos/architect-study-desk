# Migration: strategy, tooling, VMware, licensing

Exam sections: 1.4 (migration plan; Migration Center; methodologies, workload testing, network and dependency planning; software license implications and financial impact), 1.1 (workload disposition: build, buy, modify, deprecate; ROI/KPIs), 5.1 (data and system migration tooling), 2.3 (VMware Engine networking). Data/DB/storage transfer tools (Storage Transfer Service, DMS, Transfer Appliance) belong to the storage notes; hybrid connectivity belongs to networking.

Verified against Google Cloud docs on 2026-11-09 (see Sources). Unverified items are under "Open questions".

---

## 1. Decision guide: which migration approach / tool?

| The question says... | Choose | Why |
|---|---|---|
| Data-center lease ending, minimal change, fastest | **Rehost (lift and shift)** with **Migrate to Virtual Machines** | Fastest; workload runs as-is; won't use cloud-native features |
| Move now, optimize on the way (e.g., VMs -> containers, managed DB), moderate effort | **Replatform (lift and optimize)** | Several rounds of testing |
| Modify app to use cloud features for performance/cost/UX; takes longer, needs new skills | **Refactor (move and improve)** | |
| Break monolith into microservices, change how code works | **Re-architect** | Most complex, most testing |
| Rewrite from scratch as cloud-optimized app; retire the old one | **Rebuild (remove and replace)** | Longer, new toolchain |
| Replace purchased on-prem software with SaaS | **Repurchase** | Simpler but may cost more / less control |
| Need to inventory estate, size targets, estimate TCO, map dependencies | **Migration Center** | Discovery + assessment + planning + cost estimate |
| VMware vSphere VMs, want to keep VMware tools/skills/IPs, exit DC quickly, no re-platforming | **Google Cloud VMware Engine** (HCX to migrate) | Managed VMware stack on dedicated bare metal in Google Cloud |
| VMs (VMware/AWS/Azure) -> Compute Engine VMs | **Migrate to Virtual Machines** | Replication, test-clone, cut-over |
| Linux (or Windows IIS) VM apps -> containers on GKE/Cloud Run without rewriting source | **Migrate to Containers** | Generates container images + K8s artifacts |
| Oracle databases, specialized workloads needing bare metal, low latency to Google Cloud | **Oracle Database@Google Cloud** (new) / **Bare Metal Solution** (legacy, allowlist-only) | See section 5 |
| Per-core Windows Server BYOL | **Sole-tenant nodes** | Section 6 |

---

## 2. Google's migration framework

**Phases (Google Cloud migration path)**: 1. **Assess** (inventory apps/environment, map dependencies and requirements, compute TCO, set performance benchmarks) -> 2. **Plan** (build the foundation: identity, org/project structure, networking; sort apps and prioritize migration waves) -> 3. **Deploy** (design, implement, run migration; refine infrastructure) -> 4. **Optimize** (use cloud-native capabilities for performance, scalability, DR, cost; enable ML/AI). Migration is a journey; change workloads as little as possible during the move; legacy apps often need multiple steps. Cloud maturity can be assessed with the Google Cloud Adoption Framework (themes: Learn, Lead, Scale, Secure).

**Migration types (6 Rs per Google's page; "7 Rs" variants add retire/retain)**:
| Type | Also called | Effort | Typical fit |
|---|---|---|---|
| Rehost | lift and shift | lowest | Run as-is, speed (lease expiring) |
| Replatform | lift and optimize | low-mid | Move to containers/managed services with small changes |
| Refactor | move and improve | mid-high | Cloud-native features, needs new skills |
| Re-architect | | highest | Monolith -> microservices |
| Rebuild | remove and replace | high | Too costly to migrate otherwise; rewrite |
| Repurchase | | varies | Replace with SaaS |

**Workload disposition (guide 1.1: build, buy, modify, deprecate)**: I did not find a Google doc defining these four verbatim. Practical mapping used for questions: *build* = rebuild/re-architect (write new cloud-native), *buy* = repurchase (SaaS/COTS), *modify* = rehost/replatform/refactor (adapt existing), *deprecate* = retire/decommission (and "retain" = leave on-prem for now, e.g., EHR's legacy insurance integrations with "no plan to upgrade or move"). Use assessment data (usage, dependencies, TCO, KPIs/ROI) to decide.

**Migration planning checklist** (guide 1.4): integrate with existing systems; assess dependencies (application and network); network planning (hybrid connectivity, IP ranges, bandwidth for replication); workload testing (test-clone, UAT, performance baselines) before cut-over; rollback plan; license and financial impact (TCO, CapEx -> OpEx, committed use discounts).

---

## 3. Migration Center
Unified platform: **cost estimates** (quick estimate from current resource size/config; Preview), **discovery** (scan on-prem estates: servers and SQL Server/MySQL/PostgreSQL databases; or manual asset import/upload), **assessment** (TCO reports tied to business objectives; application and network dependency mapping; recommended Google Cloud product per asset with costs), **planning** (prescriptive recommendations on what to migrate and how), **execution** with supported tools. Supports rehost, replatform, refactor. Analysis phases do not change your workloads.

**Migration preferences (server assessments)** drive the TCO:
- **Target**: Compute Engine multi-tenant (default) or sole-tenant (isolation/compliance, Windows BYOL per-core); VMware Engine (clusters, min 3 nodes); or no preference.
- **Commitment**: on demand, 1/3-year resource-based CUD (default 3-year), 1/3-year flexible CUD; VMware Engine has its own CUD options.
- **Licensing**: Windows Server multi-tenant = pay-as-you-go only; sole-tenant = BYOL or PAYG. RHEL/SUSE = BYOL or PAYG. SMT setting influences license cost vs performance. VMware Engine service type: fully licensed or Portable License (bring VCF subscription).
- **Sizing**: *As-is* (no rightsizing) vs *performance-based*: Moderate (default; 95th-percentile baseline, 70% CPU / 85% memory targets, 1.25x storage), Aggressive (90% CPU, 100% memory, 1.10x storage; cheaper but risky), Custom. Assets without performance data use default utilization assumptions (CPU 70%, memory 75%, disk 75%).
- Network: assumed share of traffic leaving Google Cloud (default 5%).
Cue: "right-size to reduce cost based on actual utilization" -> performance-based sizing; "unknown dependencies between servers" -> Migration Center discovery/dependency mapping.

---

## 4. Migration tools

### Migrate to Virtual Machines
- Source: VMware vSphere (on-prem), AWS, Azure, Google Cloud VMware Engine. Target: Compute Engine VMs or Persistent Disk volumes. (Also import virtual disk images / machine images.)
- **Lifecycle**: *Replication* (initial full copy, then incremental every 2 h by default via Change Block Tracking; source keeps running; pause/resume) -> *Test-clone* (instance from latest replicated data; a static snapshot; test in an isolated sandbox) -> *Cut-over* (source shut down, final replication, replication stops, production instance created; **downtime only during cut-over** - short) -> *Finalize* (delete replication data/storage; storage billed until finalize; test-clones deleted manually).
- **Rollback is manual**: delete new instance, restart source VM, redirect traffic; data written on the new instance is **not** copied back.

### Migrate to Containers
Converts VM-based apps (Linux apps, e.g., WebSphere, JBoss, Apache, Tomcat, WordPress; Windows IIS apps - IIS needs the CLI on Windows) into containers for **GKE, GKE Autopilot, Cloud Run, or fleet clusters** - **without rewriting or access to source code** (this is replatform / modernize). Offered at no charge; you pay for underlying resources. Doesn't require fleet membership.

### Google Cloud VMware Engine (GCVE)
- Fully managed VMware platform (vSphere, vCenter, vSAN, NSX, HCX) on dedicated, physically isolated bare-metal infrastructure in Google Cloud. Same tools/processes, IPs, no VM conversion -> **rehost with minimal change**. Use cases: retire/migrate data centers, burst capacity, DR/VDI, demanding databases, unify DevOps.
- **Private cloud**: first cluster and each additional cluster need **>= 3 nodes**; single-node private clouds are for PoC/testing, limited, **not SLA-eligible** (SLA requires >=3 nodes and finished vSAN replication). Node types: ve1-standard-72 (72 vCPU, 768 GiB, 19.2 TB raw), ve1-standard-so (storage-only), ve2-standard-128 (select regions); one node type per cluster.
- **Migration**: VMware **HCX** (included) migrates VMs, incl. Replication Assisted vMotion (bulk, no downtime).
- **Licensing changed (important - older material says "licenses included")**: VCF license-included node sales ended after Oct 15, 2025; from Nov 1, 2025 nodes must use **VCF Portable licenses** (bring your own VMware Cloud Foundation subscription from Broadcom; CUD types may also include licenses per Google's blog/pricing summary - not verified, see Open questions). Per-node core count can be reduced (multiple of 4, min 8, fixed at cluster creation) to meet application licensing; node price doesn't change.
- Often the stepping stone: lift VMware to GCVE first, modernize later (replatform to GCE/GKE).

### Choosing among the VM paths
| Need | GCVE | Migrate to VMs | Migrate to Containers |
|---|---|---|---|
| Keep VMware tooling/ops, fastest, lowest risk | yes | no | no |
| End state: native Compute Engine VMs | no | yes | no |
| End state: containers, no source code changes | no | no | yes |
| Native cloud features / cost optimization | partial | yes (then rightsize) | yes |

---

## 5. Specialized databases / workloads
- **Bare Metal Solution**: dedicated, sole-tenancy bare-metal servers with local SAN in **regional extensions** colocated with a Google Cloud data center; low-latency Partner Interconnect link to Google Cloud; **BYOL** for all software (OS, hypervisor, DB); customer manages OS/hypervisor patching, data protection, DR/HA design; Google manages infrastructure, physical security, hardware monitoring. For specialized workloads (e.g., Oracle) that cannot run on VMs. Current API docs state it is moving to an **allowlist-only** model with existing customers pointed to Oracle-on-Google offerings.
- **Oracle Database@Google Cloud**: OCI database services (Exadata Database Service, Autonomous AI Database, Base Database Service, Exascale, GoldenGate) running on OCI hardware inside Google Cloud data centers; low latency to Google Cloud apps; managed via Google Cloud console/CLI/API, but **Exadata databases are created in OCI**. Connectivity via ODB Network. Choose for "Oracle workload, want managed Exadata close to apps on Google Cloud."
- Alternatives for Oracle: rehost on Compute Engine (BYOL, possibly sole-tenant/large memory machine types) or replatform to Cloud SQL/AlloyDB/Spanner (database notes).

---

## 6. Licensing and financial impact

| Software | License-included (on-demand / PAYG) | BYOL | Notes |
|---|---|---|---|
| **Windows Server** | One core license charged **per vCPU** enabled; Google handles reporting/compliance | **Per-core BYOL only on sole-tenant nodes**; core licenses = physical cores of the server, min 8 per processor / 16 per server (2-packs); Standard = 2 instances per host, Datacenter = unlimited; need CALs | Eligibility under Outsourcing Software Management Rights: licenses acquired / versions released before Oct 1, 2019; **Windows Server 2022 is not eligible**; must be on sole-tenant (Microsoft disallows in multi-tenant) |
| **SQL Server** | One core license per vCPU presented to guest OS, **minimum 4 core licenses** always charged | **License Mobility** via Software Assurance - can run on **multi-tenant** hosts if the underlying OS doesn't need sole-tenancy (Google-provided Windows OK; BYOL Windows is not); verification needed; one HA/DR failover instance included | Disabling SMT/cores lowers license charges (but 4-license minimum) |
| **Windows Desktop OS** | - | Needs Windows Enterprise VDA E3/E5 + sole-tenant node | |
| **RHEL / SLES** | PAYG | BYOS/BYOL (no sole-tenant needed); Migration Center: BYOL shown at no charge | |
| **VMware (GCVE)** | (ended for new nodes Oct 15, 2025) | VCF Portable license | See section 4 |
| **Oracle** | Oracle Database@Google Cloud: see Open questions; Bare Metal Solution: BYOL | | Oracle licensing is per-core; core-count control on GCVE helps |

**Sole-tenant host maintenance policies for licensing**: per-physical-core / per-processor licenses -> **restart-in-place** or **migrate-within-node-group** (minimizes physical servers used); per-user/per-device (VDI) -> **default**. No extra Google charge for BYOL; you still pay vendors. Import BYOL images with `gcloud compute images import --byol`; activate via MAK/KMS (Compute Engine license server can't activate existing licenses).

**Financial impact**: compare TCO (Migration Center), CapEx -> OpEx, CUDs (resource-based vs flexible; 1 or 3 year), sustained use, Spot for tolerant workloads, license cost shifts (license-included PAYG vs BYOL on sole-tenant premium), rightsizing, egress. Sole-tenant adds a premium on node vCPU/memory.

---

## 7. Common traps
1. **"Fastest with no app changes" -> Rehost**, not replatform. "Containers without source changes" -> replatform via Migrate to Containers (not refactor).
2. **GCVE for cloud-native modernization** - GCVE keeps VMware as is; it is a rehost stepping stone.
3. **GCVE "licenses included"** - outdated; new nodes use VCF portable (BYOL) since Nov 1, 2025.
4. **Single-node GCVE private cloud for production** - no SLA; min 3 nodes.
5. **Per-core Windows BYOL on shared tenancy** - not allowed; needs sole-tenant. **SQL Server with Software Assurance** does NOT need sole-tenant if run on license-included Windows.
6. **Windows Server 2022 BYOL under OSMR** - not eligible.
7. **Cut-over then expecting automatic rollback** in Migrate to VMs - rollback is manual, new data isn't copied back.
8. **Skipping test-clone** - always test-clone before cut-over; downtime is only at cut-over.
9. **Migration Center "performs the migration"** - it assesses/plans/estimates; it doesn't replicate VMs (Migrate to VMs does).
10. **Aggressive rightsizing as the safe default** - Moderate is the default; Aggressive risks performance.
11. **Forgetting dependencies** - moving app tiers separately across a slow link; use dependency mapping and move in waves/groups.
12. **Bare Metal Solution as the default for any new Oracle migration** - now allowlist-only; Oracle Database@Google Cloud is the current offering.

---

## Open questions
- Build/buy/modify/deprecate: no Google doc found that defines these four terms; mapping to the Rs is my own. The Cloud Architecture Center "assess and discover" page returned 404 and was not read.
- "7 Rs": Google's page I read lists six types (rehost, replatform, refactor, re-architect, rebuild, repurchase). Third-party material adds retire and retain.
- GCVE: CUD types that include licenses (a search summary said you can choose CUDs that include VMware licenses); I verified only the Oct 15 / Nov 1, 2025 announcements. Confirm on the pricing page before relying on it.
- Oracle Database@Google Cloud billing/licensing (BYOL vs license-included) not stated on the overview page.
- Migrate to VMs: whether AWS/Azure sources are supported in the current "5.0" docs is stated only on the overview page (it listed vSphere, AWS, Azure, VMware Engine); exact feature set per source not verified. Physical-server migration not verified.
- Transfer/data-migration tools are covered elsewhere.

## Sources
- https://docs.cloud.google.com/architecture/migration-to-gcp-getting-started
- https://docs.cloud.google.com/migration-center/docs/migration-center-overview
- https://docs.cloud.google.com/migration-center/docs/server-preferences
- https://docs.cloud.google.com/migrate/virtual-machines/docs/5.0/concepts/overview
- https://docs.cloud.google.com/migrate/virtual-machines/docs/5.0/concepts/lifecycle
- https://docs.cloud.google.com/migrate/containers/docs/getting-started (via search result summary)
- https://docs.cloud.google.com/vmware-engine/docs/overview
- https://docs.cloud.google.com/vmware-engine/docs/concepts-private-cloud
- https://docs.cloud.google.com/vmware-engine/docs/service-announcements
- https://docs.cloud.google.com/vmware-engine/docs/workloads/howto-migrate-vms-using-hcx (via search summary)
- https://docs.cloud.google.com/bare-metal/docs/bms-overview
- https://docs.cloud.google.com/bare-metal/docs/reference/rest (allowlist note, via search summary)
- https://docs.cloud.google.com/oracle/database/docs/overview
- https://docs.cloud.google.com/compute/docs/nodes/bringing-your-own-licenses
- https://docs.cloud.google.com/compute/docs/instances/windows/ms-licensing-faq
- https://docs.cloud.google.com/compute/docs/nodes/sole-tenant-nodes
