# Compute: platform selection, Compute Engine, GKE, Cloud Run, serverless, Batch

Exam sections: 1.3 (mapping compute needs to platforms; choosing compute resources: spot VMs, custom machine types, specialized workloads), 2.3 (compute provisioning, volatility spot vs standard, serverless/container networking, orchestration and patch management), 1.2 (HA, scalability), 4.1 (deployment/canary, indirectly). Terraform/IaC detail lives in the ops notes; only referenced here. VMware Engine is in `migration.md`.

Verified against cloud.google.com / docs.cloud.google.com on 2026-11-09 (see Sources). Items I could not verify are in "Open questions".

---

## 1. Decision guide: which compute platform?

| The question says... | Choose | Why |
|---|---|---|
| Lift-and-shift, legacy app, custom kernel/OS, specific licensing, needs full OS control, stateful VM-based app | **Compute Engine** (MIG if scalable) | Full VM control; instance templates + MIGs for scale/HA |
| Containerized microservices, needs Kubernetes API (operators, CRDs, DaemonSets, service mesh), portability/multicloud/hybrid, team already knows K8s | **GKE** (Autopilot by default) | Kubernetes orchestration; fleets for multi-cluster |
| Stateless HTTP/gRPC container, scale to zero, minimal ops, pay per use, small team | **Cloud Run (service)** | No cluster to manage, autoscale incl. to zero, up to ~1,000 instances per service by default quota |
| Run-to-completion task (migration script, nightly batch, parallel data processing, up to 10,000 tasks) | **Cloud Run jobs** | Tasks run to completion; schedule or trigger; task timeout default 10 min, max 168 h (GPU tasks max 12 h) |
| Small event-driven code reacting to Pub/Sub, Cloud Storage, Firebase, Eventarc events | **Cloud Run functions** (formerly Cloud Functions) | Event-driven functions; current generation is documented inside Cloud Run |
| Always-on non-HTTP consumer (Kafka, Pub/Sub pull, RabbitMQ) without a cluster | **Cloud Run worker pools** | No load-balanced endpoint; manual scaling or CREMA on external metrics |
| Large finite HPC / ML / data-processing jobs scheduled and queued on VMs | **Batch** | Fully managed job scheduler; provisions/deletes VMs per job; no extra charge beyond resources |
| Existing App Engine app, PaaS web app on supported runtime | **App Engine** (standard preferred) | Still supported, but Google recommends Cloud Run as the preferred alternative for new work |
| Need hardware-level isolation / per-core BYOL licenses / compliance isolation on VMs | **Compute Engine sole-tenant nodes** | Dedicated physical servers |
| VMware workloads as-is | **Google Cloud VMware Engine** | See `migration.md` |

Rule of thumb ordering of "less ops -> more control": Cloud Run functions -> Cloud Run -> GKE Autopilot -> GKE Standard -> Compute Engine MIG -> sole-tenant/bare metal.
Exam heuristic: if no constraint forces a lower layer (K8s APIs, privileged pods, GPUs/special hardware, custom OS, stateful VM), pick the **more managed** option ("least operational overhead").

### App Engine: still on the exam?
Not named in guide v6.1 (1.3 names GKE, Cloud Run, Cloud Run functions). It is still a supported product. Google's docs call Cloud Run "the preferred alternative over App Engine". Know the difference only:

| | Standard | Flexible |
|---|---|---|
| Scale to zero | Yes | No (min 1 instance) |
| Runtime | Sandboxed supported language runtimes | Docker containers / custom runtimes |
| Startup | Seconds | Minutes |
| SSH / background processes / WebSockets | No (restricted background threads) | Yes |
| Billing | Instance hours | vCPU, memory, persistent disk |

---

## 2. Compute Engine

### 2.1 Machine families (pick by workload)
| Family | Series | Use for |
|---|---|---|
| General purpose | **E2** | Lowest cost; dev/test, low-traffic web servers |
| | **N2, N2D (AMD), N4** | Balanced price/performance: web/app servers, microservices, batch |
| | **C3** | High performance: high-traffic apps, databases, in-memory caches, analytics |
| | **Tau T2D** | Best per-core price-performance for scale-out (web serving, containerized microservices) |
| Compute-optimized | **C2, H3** | Compute-bound / HPC (H3: weather, CFD, financial risk) |
| Memory-optimized | **M series** | In-memory DBs (SAP HANA), Redis-type stores, memory-heavy HPC |
| Storage-optimized | **Z3** | High local-SSD throughput/IOPS: SQL/NoSQL/vector DBs, data warehouses, search, distributed file systems |
| Accelerator-optimized | **A3** (H100/H200), **G2** (1-8 NVIDIA L4) | Large-scale ML training/inference/GenAI/HPC (A3); CUDA inference/graphics (G2) |

- **Custom machine types**: only in the general-purpose **N and E** series; on-demand custom types carry a **5% premium** over predefined. **Extended memory** lets you exceed the default 0.5-8 GB per vCPU (N2: up to 80 vCPUs / 864 GB total; N4: up to 640 GB; **not supported on E2 custom**). Use when no predefined shape fits (e.g., migrating an on-prem VM with 6 vCPU / 40 GB) - but if a predefined type fits, it's cheaper.
- **GPUs**: on N1 you attach T4/P4/V100 (choose count at creation); A2/A3/G2 come with the GPU bundled in the machine type (A2 = A100, A3 = H100/H200, G2 = L4). GPU VMs **cannot live migrate** - host maintenance stops the VM (GPU-attached VMs must be set to stop, optionally auto-restart).

### 2.2 Volatility: Standard vs Spot vs Preemptible
| | Standard (on-demand) | Spot VM | Preemptible VM (legacy) |
|---|---|---|---|
| Price | Full (CUD/SUD apply) | Up to **91%** discount (varies, may change once a day) | Same pricing model as Spot |
| Can be reclaimed | No | **Yes, any time** | Yes |
| Max runtime | none | **None** by default (can set a limit) | **24 h** (stop/start resets counter) |
| Shutdown | normal | Best effort, up to **30 s** (preempt notice 0 s default or 120 s) | 30 s |
| SLA | Compute Engine SLA | **No SLA** | No SLA |
| Live migration / auto-restart after host event | yes | No | No |
| Termination action | - | STOP (default) or DELETE | - |

Use Spot for **fault-tolerant, stateless, checkpointed, batch/CI/rendering/data-processing** workloads. Never for the only replica of a latency-sensitive or stateful production service. In a MIG, autohealing recreates preempted Spot VMs when capacity returns; a MIG can only add Spot VMs when capacity exists. Spot not supported on bare metal instances. Google recommends Spot over preemptible ("preemptible VMs continue to be available").
Pattern: mix a standard baseline MIG (or committed use) with Spot capacity for burst.

### 2.3 Managed instance groups (MIGs) and instance templates
- **Instance template**: **immutable** (cannot edit after creation); required to create a MIG; defines machine type, image, disks, network, metadata, startup script. To change anything -> create a new template and roll it out to the MIG. Regional templates recommended unless cross-region reuse needed (limits blast radius, data residency). Reference by ID (never reused).
- **Zonal MIG**: one zone, default limit 1,000 VMs. **Regional MIG**: spread over multiple zones in a region, survives a zone failure, default limit 2,000 VMs (both are defaults that can be raised, not hard maximums). **For HA -> regional MIG** (+ regional/global load balancer).
- **Unmanaged instance group**: heterogeneous VMs you manage; no autoscaling/autohealing/rolling updates/templates; only for load balancing existing mixed VMs.
- **Stateless MIG**: web frontends, batch workers. **Stateful MIG**: databases, legacy apps, checkpointed batch - preserves instance name, attached persistent disks, metadata across restarts/recreation/autohealing/updates.
- **Autohealing**: app-level health check on the MIG; unhealthy VMs are recreated. Make it **more conservative** than the load balancer health check (LB check only steers traffic; autohealing destroys VMs). Set an **initial delay** (0-3600 s) so slow-booting VMs aren't killed. Firewall must allow health-check probes: the autohealing how-to says `130.211.0.0/22` and `35.191.0.0/16`; the health-check concepts page (2026-12-02) lists only `35.191.0.0/16` for instance-group backends. Allowing both is safe; see Open questions. Only one autohealing policy per MIG. Repairs capped ~30% of instances per zone at a time.
- **Autoscaling signals**: average CPU utilization, HTTP load balancing serving capacity, Cloud Monitoring metrics (custom/per-instance), schedules (up to 128), queue-based (zonal MIGs only, e.g., Pub/Sub). With multiple signals the autoscaler computes a size for each and uses the **largest**. **Initialization period** (default 60 s) = time for VM to become useful; **stabilization period** (default 10 min, scale-in only) delays scale-in; **scale-in controls** cap how fast the group can shrink; **predictive autoscaling** forecasts from history and scales out ahead of demand - best for **slow-initializing apps with predictable daily/weekly patterns**. Scaling to zero needs min 0 and no blocking signals/schedules.
- **Rolling updates**: *proactive* (automatic, MIG replaces VMs) vs *opportunistic* (applied only on new/chosen instances). `maxSurge` (extra VMs above target; default 1 zonal / number of zones regional) and `maxUnavailable`. maxUnavailable=0 with maxSurge>0 keeps full capacity. **Canary**: specify two templates, the new one with a target size (fixed or % - % needs >=10 instances); commit by rolling forward, undo by updating back to old template. Replacement method SUBSTITUTE (default, new names) vs RECREATE (keep names, needs maxSurge 0). Minimal-action REFRESH/RESTART/REPLACE.
- MIGs cost nothing extra. Batch jobs run on regional MIGs under the hood.

### 2.4 Sole-tenant nodes
Dedicated physical servers for your project only. Use for **per-core/per-processor BYOL** (Windows Server, etc.), compliance/isolation, performance-sensitive gaming/finance/healthcare. Concepts: **node template** (regional; node type + affinity labels; immutable) -> **node group** (zone; size/autoscale; maintenance policy fixed at creation). Affinity/anti-affinity labels place VMs. Maintenance policies:
- **Default** (live migrate to any node in group): per-user/per-device licenses.
- **Restart in place** (~1 h downtime, VM must be TERMINATE): fault-tolerant, per-core licenses.
- **Migrate within node group**: fixed set of servers, one holdback node per 20 nodes, minimizes physical cores for licensing.
Billing: vCPU + memory of all nodes plus a sole-tenancy premium (not applied to GPUs/Local SSD); VMs on nodes add no charge. CPU overcommit only on N1/N2/N2D/N4 nodes. See `migration.md` for licensing.

### 2.5 Shielded VM vs Confidential VM
| | Shielded VM | Confidential VM |
|---|---|---|
| Protects against | Boot/kernel-level malware and rootkits (integrity) | Exposure of **data in use** (memory encrypted in hardware, keys out of reach of hypervisor) |
| Features | Secure Boot (signed boot components), vTPM (measured boot, key protection), **integrity monitoring** (baseline compare; alerts to Cloud Logging / Security Command Center) | AMD SEV, SEV-SNP, Intel TDX; attestation; NVIDIA confidential computing for GPUs |
| Gotchas | Not on bare metal (except A4X, C4A bare metal) | Live migration only for AMD SEV on **N2D and C3D**; Confidential GKE Nodes enforce Confidential VM on all nodes; **Confidential Space** = multi-party sharing of sensitive data |
Question cue: "encrypt data while being processed" / "even from the cloud provider" -> Confidential VM; "detect tampering with boot / rootkit" -> Shielded VM (integrity monitoring).

### 2.6 VM Manager (OS patch management)
Suite for large fleets of Windows/Linux VMs: **OS patch management** (on-demand + scheduled patch jobs/deployments, compliance reporting), **OS inventory management**, **OS configuration management** (OS policies: install/remove/auto-update packages). Answer for "patch hundreds of VMs on a schedule with reporting, minimal custom tooling." For immutable fleets: bake new image -> new instance template -> rolling update (often better for MIGs).

### 2.7 Live migration / maintenance
Host maintenance policy MIGRATE (live migrate, no reboot) vs TERMINATE. Cannot live migrate: GPU-attached VMs, most Confidential VMs (only AMD SEV on N2D/C3D can), bare metal, Cloud TPUs, Spot/preemptible (no live migration or auto restart after host event). Design apps on these for restarts.

---

## 3. GKE

### 3.1 Autopilot vs Standard
| | Autopilot (recommended default) | Standard |
|---|---|---|
| Node management | GKE manages nodes, scaling, bin-packing (always regional cluster) | You manage node pools, machine types, OS, scaling |
| Billing | Per Pod resource requests | You pay for all node resources regardless of Pod requests |
| Constraints | Blocks privileged Pods etc.; preconfigured best practices | Full flexibility incl. privileged mode, custom node config |
| Choose when | Most production workloads; least ops | Need privileged Pods / granular node control / capacity planning |
Standard clusters can also run Autopilot workloads via compute classes. Autopilot lacks a few features (e.g., in-cluster Cloud Service Mesh, Knative serving).

### 3.2 Availability and cluster design
- **Regional cluster**: multiple control-plane replicas across zones; node pools replicated across 3 zones by default. Zonal cluster: single control plane (workloads keep running if it's down, but no config changes). **Use regional for production.** Cannot convert zonal <-> regional after creation.
- **Private nodes**: nodes without public IPs; use Cloud NAT for egress; control-plane endpoint can be restricted (authorized networks / DNS endpoint).
- **Node pools**: group of nodes with one config; separate pools for different machine types/GPU/Spot; taints/tolerations control placement; upgrade independently. Keep one pool without custom NoSchedule/NoExecute taints for system Pods.

### 3.3 Autoscaling (know which scales what)
| Autoscaler | Scales | Based on |
|---|---|---|
| **HPA** | Pod replica count | CPU/memory/custom/external metrics (CPU/mem % requires resource requests); 10% tolerance, 300 s scale-down stabilization |
| **VPA** | Pod CPU/memory requests (modes Auto/Recreate/Initial/Off) | Observed usage; Auto evicts and recreates Pods; on by default in Autopilot |
| **Cluster autoscaler** (Standard) | Nodes in a node pool | **Pod resource requests** (pending Pods), not actual utilization; per-pool min/max; do not also enable Compute Engine autoscaling on the MIG |
| **Node auto-provisioning** | Creates/deletes whole node pools | Pending workload requirements (Autopilot relies on it) |
- **Do not use HPA and standard VPA on the same CPU/memory metric.** Alternatives: HPA rightsizing with VPA (Preview), multidimensional Pod autoscaling, or VPA with custom/external metrics.
- Autoscaling profiles: `balanced` (default, Standard) vs `optimize-utilization` (more aggressive scale-down). Location policy `BALANCED` (default for on-demand) vs `ANY` (default for Spot).
- Cluster autoscaler docs: Standard clusters never scale automatically to zero (whole cluster); Pods blocked by PodDisruptionBudgets, `safe-to-evict: false`, etc. prevent scale-down.

### 3.4 Fleets, Config Sync, multi-cluster (GKE Enterprise naming!)
- **Naming change**: Google's docs now state "GKE is a single offering, without different editions or tiers" - the **GKE Standard/Enterprise edition split is gone** (docs reference Sept 2, 2025 and Sept 23, 2025 release notes). Older material says "GKE Enterprise"/Anthos. Features still exist: fleets, Config Sync, Policy Controller, multi-cluster Services/Gateway/Ingress, Cloud Service Mesh. Billing detail of which are free vs separate SKU: see Open questions.
- **Fleet**: logical grouping of Kubernetes clusters (one fleet per host project; a cluster belongs to one fleet). Enables Config Sync, Policy Controller, Multi-cluster Services/Gateway/Ingress, Cloud Service Mesh, fleet workload identity. Fleet "sameness": same-named namespaces/services/identities are treated as one - all members must be highly trusted.
- **Config Sync**: GitOps - sync config from Git repo, OCI image, or Helm chart to many clusters; continuously reconciles to prevent drift; provision namespaces/RBAC; works with Policy Controller constraints. Cue: "consistent configuration across multiple clusters / environments" (e.g., EHR Healthcare "maintain and manage multiple container-based environments") -> fleet + Config Sync + Policy Controller.
- **Deployment options**: GKE on Google Cloud (Standard/Autopilot); on-premises = **Google Distributed Cloud** (VMware, bare metal, connected); **GKE Multi-Cloud** (GKE on AWS, GKE on Azure); **attached clusters** (third-party K8s registered to the fleet; narrowest features). Features needing fleet registration: Config Sync, Policy Controller, Multi Cluster Ingress, GKE Identity Service. Migrate to Containers and Binary Authorization do not require fleet membership.

---

## 4. Cloud Run (services, jobs, functions, networking)

- **Service**: stateless container behind HTTPS endpoint; revisions + **gradual traffic splitting** (canary/blue-green); autoscale incl. to zero; default request timeout 5 min, max 60 min.
- **Concurrency** (requests per instance): max **1,000**; default 80 (console) or 80 x vCPUs (gcloud/Terraform) at service creation. Higher concurrency -> fewer instances -> lower cost, *if* the app handles parallel requests. Set to 1 when each request needs most of the CPU/memory or the app isn't thread-safe. For a single-threaded app, lower concurrency so scaling tracks request load.
- **Minimum instances**: keeps N instances warm to avoid cold starts (latency-sensitive). Billed idle at lower rate with request-based billing; fully billed with instance-based billing. Max instances override min. Docs suggest >=3 min instances for high availability (best effort). Default revision max 100. **Maximum instances** also protects downstream systems (e.g., Cloud SQL connection limits).
- **Billing**: request-based (no charge when idle) vs instance-based (charged for instance lifetime, no per-request fee; better for steady high traffic).
- **Jobs**: up to 10,000 tasks; `CLOUD_RUN_TASK_INDEX`/`CLOUD_RUN_TASK_COUNT` for sharding; parallel by default; retries 0-10 (default 3); schedulable.
- **Cloud Run functions** (formerly Cloud Functions; "1st gen" still exists, current gen runs on Cloud Run): event-driven (Pub/Sub, Cloud Storage, Firebase, Eventarc). Altostrat uses them for video transcoding triggers/metadata extraction.
- **Networking out to a VPC**: **Direct VPC egress** (no Serverless VPC Access connector, no connector VMs/cost; supports network tags for firewall rules; ~1 Gbps cap per instance; first connections may take a minute; egress setting `private-ranges-only` vs `all-traffic`). Use it to reach private IPs (Cloud SQL private IP, Memorystore, internal services). **Serverless VPC Access connector** is the older approach; docs recommend connectors + Cloud NAT where startup latency with Direct VPC + Cloud NAT (30 s+ delays) matters. Org policy `run.allowedVPCEgress` restricts choices. Cloud Run IPs are ephemeral: for a static egress IP, use Direct VPC egress (or a connector) with egress `all-traffic` + Cloud Router + Cloud NAT using a reserved static IP (verified on the static-outbound-ip page).
- GPUs supported on services and jobs (AI inference).

---

## 5. Batch
Fully managed batch scheduler: job = task group (`group0`) of tasks, each task a sequence of runnables (script or container). Tasks run parallel or sequential; each knows its index. Batch creates and deletes VMs (regional MIG per job). No extra charge. Fits HPC, ML, data processing, rendering. Machine series supported include C4, E2, N2, H3 (check current list). Contrast: Cloud Run jobs = containerized tasks, no VM choice; Batch = when you need specific VM shapes/GPUs/HPC (MPI-style) or lots of VM-level control.

---

## 6. Common traps
1. **Spot for a stateful/prod-critical single replica** -> wrong; Spot has no SLA and can be reclaimed any time. Correct use: fault-tolerant/batch.
2. **"Preemptible has no max runtime"** -> wrong; preemptible = 24 h; Spot has none by default.
3. **Zonal MIG + "HA"** -> a zonal MIG dies with the zone; need regional MIG.
4. **Editing an instance template** -> impossible; create new + rolling update.
5. **Autohealing check as aggressive as LB check** -> causes VM thrash; make it conservative and set initial delay.
6. **HPA + VPA both on CPU** -> conflict.
7. **Cluster autoscaler reacts to CPU utilization** -> no, to unschedulable Pods / resource requests.
8. **Autopilot for privileged DaemonSet / custom node config** -> must be Standard.
9. **Zonal GKE cluster for production HA** -> regional.
10. **Cloud Run for stateful, long-lived stuff** -> jobs/worker pools/GKE/GCE instead; Cloud Run services are stateless with a 60 min max request timeout.
11. **Custom machine type is cheaper** -> it carries a 5% premium; use only when no predefined fits.
12. **Shielded VM encrypts memory** -> no, that's Confidential VM.
13. **App Engine flexible scales to zero** -> no (min 1).
14. **"GKE Enterprise edition" as a purchasable tier** -> retired per current docs; capability names persist.
15. **Cloud Run functions vs Cloud Functions** -> same family; exam uses the new name.
16. **Sole-tenant nodes needed for all BYOL** -> only per-core/per-processor (and Windows Server BYOL); SQL Server License Mobility/RHEL BYOS don't require it.

---

## Open questions
- Health-check probe ranges: on 2026-12-02 the two Google pages disagree (autohealing page: `130.211.0.0/22` + `35.191.0.0/16`; health-check concepts page: `35.191.0.0/16` only, `130.211.0.0/22` not mentioned). Practice material uses both ranges; an answer listing both is the expected one.
- Exact cloud.google.com "Choosing compute" decision page content: `/docs/choosing-a-compute-option` redirected to a marketing page; the decision table above is synthesized from the individual product pages, not one official flowchart.
- GKE: which former-Enterprise features (Config Sync, Policy Controller, Multi-cluster Gateway/Ingress, Cloud Service Mesh) are free vs separately billed after Sept 2025 - a web search summary said fleet/Config Management/Policy Controller are free with GKE and others separate SKUs, but I did not open the pricing page. Do not rely on cost details.
- GKE regional vs zonal SLA percentages and Compute Engine SLA percentages not verified.
- Cloud Run functions timeouts/limits not verified.
- Autopilot per-Pod billing inferred from "Standard: pay for all node resources regardless of Pod requests" statement in GKE docs; full Autopilot pricing page not opened.
- Whether Batch supports Spot VMs was not stated on the page I read (I believe it does; unverified).

## Sources
- https://docs.cloud.google.com/compute/docs/instance-groups/autohealing-instances-in-migs and https://docs.cloud.google.com/load-balancing/docs/health-check-concepts (probe ranges, re-checked 2026-12-02)
- https://docs.cloud.google.com/run/quotas (re-checked 2026-12-02: 1,000 concurrent requests, 60 min timeout, 168 h job task timeout or 12 h with GPUs)
- https://docs.cloud.google.com/compute/docs/machine-resource
- https://docs.cloud.google.com/compute/docs/instance-groups
- https://docs.cloud.google.com/compute/docs/autoscaler
- https://docs.cloud.google.com/compute/docs/instance-groups/rolling-out-updates-to-managed-instance-groups
- https://docs.cloud.google.com/compute/docs/instance-groups/autohealing-instances-in-migs
- https://docs.cloud.google.com/compute/docs/instance-templates
- https://docs.cloud.google.com/compute/docs/instances/spot
- https://docs.cloud.google.com/compute/docs/instances/preemptible
- https://docs.cloud.google.com/compute/docs/nodes/sole-tenant-nodes
- https://docs.cloud.google.com/compute/docs/gpus
- https://docs.cloud.google.com/compute/docs/instances/live-migration-process
- https://docs.cloud.google.com/compute/shielded-vm/docs/shielded-vm
- https://docs.cloud.google.com/confidential-computing/confidential-vm/docs/confidential-vm-overview
- https://docs.cloud.google.com/compute/docs/vm-manager
- https://docs.cloud.google.com/kubernetes-engine/docs/concepts/choose-cluster-mode
- https://docs.cloud.google.com/kubernetes-engine/docs/concepts/types-of-clusters
- https://docs.cloud.google.com/kubernetes-engine/docs/concepts/horizontalpodautoscaler
- https://docs.cloud.google.com/kubernetes-engine/docs/concepts/verticalpodautoscaler
- https://docs.cloud.google.com/kubernetes-engine/docs/concepts/cluster-autoscaler
- https://docs.cloud.google.com/kubernetes-engine/docs/concepts/node-pools
- https://docs.cloud.google.com/kubernetes-engine/docs/concepts/gke-editions
- https://docs.cloud.google.com/kubernetes-engine/enterprise/docs/deployment-options
- https://docs.cloud.google.com/kubernetes-engine/fleet-management/docs/fleet-concepts
- https://docs.cloud.google.com/kubernetes-engine/enterprise/config-sync/docs/overview
- https://docs.cloud.google.com/run/docs/overview/what-is-cloud-run
- https://docs.cloud.google.com/run/docs/about-concurrency
- https://docs.cloud.google.com/run/docs/configuring/min-instances
- https://docs.cloud.google.com/run/docs/configuring/vpc-direct-vpc
- https://docs.cloud.google.com/run/docs/configuring/request-timeout
- https://docs.cloud.google.com/run/docs/create-jobs
- https://docs.cloud.google.com/functions/docs/concepts/overview
- https://docs.cloud.google.com/appengine/docs/the-appengine-environments
- https://docs.cloud.google.com/batch/docs/get-started
- https://docs.cloud.google.com/compute/docs/instances/creating-instance-with-custom-machine-type
- https://docs.cloud.google.com/run/docs/configuring/static-outbound-ip
