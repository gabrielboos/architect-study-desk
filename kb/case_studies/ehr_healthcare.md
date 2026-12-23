# EHR Healthcare (case study v6.1)

Exam sections touched: 1.2, 1.3, 1.4, 2.1, 2.2, 2.3, 3.1, 3.2, 4.1 (DR, CI/CD), 6.2. Source text: [official PDF](https://services.google.com/fh/files/misc/v6.1_pca_ehr_healthcare_case_study_english.pdf).

Note: this is the carry-over case from the previous exam generation (it has no GenAI requirement; focus is migration, hybrid, availability, compliance, observability). Cymbal's environment is almost identical in its database list (MySQL, SQL Server, Redis, MongoDB), so answers rhyme.

GKE naming (checked 2026-12-02): Google's docs now say the features that were part of GKE Enterprise (earlier Anthos) are part of standard GKE, "a single offering, without different editions or tiers". The exam was written earlier and may still say **GKE Enterprise** or Anthos; read "GKE Enterprise fleet" and "GKE fleet" as the same answer. On-prem clusters = Google Distributed Cloud software only (formerly Anthos clusters on VMware/bare metal) or GKE attached clusters.

## Company snapshot (5 lines)
1. SaaS provider of electronic health record software to multi-national medical offices, hospitals and insurance providers.
2. Business growing exponentially year over year; needs to scale, adapt its DR plan and roll out continuous deployment.
3. Google Cloud chosen to **replace colocation facilities**; the lease on one data centre is about to expire (deadline pressure).
4. Customer-facing apps are web-based, many recently containerised on Kubernetes clusters.
5. Pain: outages from misconfiguration, inadequate capacity for spikes, inconsistent monitoring; alerts by email are often ignored; team trained on "distinctly different systems".

## Existing environment (faithful to the case text)
- Software hosted in **multiple colocation facilities**; **lease on one data centre is about to expire**.
- Customer-facing apps are **web-based**; many recently **containerised on a group of Kubernetes clusters**.
- Data: **MySQL, MS SQL Server, Redis, MongoDB** (relational + NoSQL).
- **Legacy file- and API-based integrations with insurance providers, hosted on-premises**; scheduled to be replaced over **the next several years**; **no plan to upgrade or move these systems at the current time**.
- Users managed via **Microsoft Active Directory**.
- Monitoring via **various open-source tools**; **alerts sent by email and often ignored**.

## Business requirements -> solutions
| Business requirement | Likely Google Cloud solution(s) | Why | Alternatives that lose |
|---|---|---|---|
| On-board new insurance providers as quickly as possible | **Apigee** (API proxies, security policies, analytics) as the partner-facing layer; Pub/Sub + Dataflow/Cloud Run ingestion; Cloud Healthcare API if HL7v2/FHIR | Proxy layer lets you change backends without breaking consumers, reusable security policies/quotas speed onboarding | Bespoke point-to-point integration per insurer (slow); exposing raw backends directly |
| Minimum 99.9% availability for all customer-facing systems | Regional GKE (multi-zone) behind global external Application Load Balancer; Cloud SQL **regional HA** (primary + standby in 2 zones, synchronous, ~60 s failover) or Spanner (regional 99.99%, multi-region 99.999%); Memorystore HA; multi-region DR | Zonal redundancy gives 3-nines; a single-zone VM/DB can't meet it | Single-zone deployment; read replica as "HA" (replicas are for read scale / manual promotion) |
| Centralised visibility and proactive action on performance/usage | Cloud Monitoring (dashboards, SLOs, alerting policies) + Cloud Logging, metrics scope across projects; notification channels to PagerDuty/Slack/Pub/Sub; Gemini Cloud Assist for troubleshooting | Replaces ignored email alerts with actionable routing; one pane for all environments | Keep OSS tools per environment (inconsistent); email-only alerts |
| Increase insight into healthcare trends; predictions and reports on industry trends from provider data | BigQuery (+ Looker), BigQuery ML / Agent Platform for models; de-identify first (Cloud Healthcare API de-identification, Sensitive Data Protection) | Warehouse scale + built-in ML; privacy by de-identification | Analytics on the OLTP databases (hurts availability); exporting PHI to unmanaged tools |
| Reduce latency to all customers | Global external Application Load Balancer + Cloud CDN for static; regional deployments close to multi-national customers; Spanner multi-region if global writes | Anycast edge + proximity | Single-region hosting; DNS-only geo routing without health-aware LB |
| Maintain regulatory compliance | Sign Google's **BAA** (HIPAA is shared responsibility), use only BAA-covered products, no PHI in labels/metadata, Assured Workloads / org policy for data location, CMEK, VPC Service Controls, Cloud Audit Logs exported to long-term storage | Docs: customer must configure and secure its environment; export audit logs; avoid pre-GA services with PHI | Assuming "Google is HIPAA certified" (HHS has no certification program) |
| Decrease infrastructure administration costs | Managed services: GKE Autopilot, Cloud SQL, Memorystore, Managed Microsoft AD; IaC | Fewer ops hours; case says misconfiguration caused outages | Rehost everything on Compute Engine VMs |

## Technical requirements -> solutions
| Technical requirement | Likely Google Cloud solution(s) | Why | Alternatives that lose |
|---|---|---|---|
| Maintain legacy interfaces to insurers with connectivity to on-prem systems **and cloud providers** | Hybrid network: Interconnect (or HA VPN) to on-prem; Cross-Cloud Interconnect or HA VPN to the other cloud providers; Network Connectivity Center hub for multiple sites/spokes; keep the legacy systems where they are | Case: no plan to move them; connectivity, not migration, is the requirement | Re-platforming the legacy integrations now (out of scope) |
| Consistent way to manage container-based customer-facing apps | **GKE fleet** (exam: "GKE Enterprise"/Anthos): Config Sync (GitOps), Policy Controller, Cloud Service Mesh | Fleets group clusters across cloud/on-prem with uniform policy; Config Sync prevents config drift | Per-cluster manual `kubectl` (misconfiguration = past outages) |
| Secure, high-performance connection on-prem <-> Google Cloud | **Dedicated or Partner Interconnect** with redundancy; encrypt with MACsec or HA VPN over Interconnect | Docs: Interconnect is private but not encrypted by default; 99.99% SLA for critical production topology | HA VPN only (internet path) |
| Consistent logging, retention, monitoring, alerting | Org-level **aggregated log sinks** to log buckets / Cloud Storage / BigQuery with explicit retention; Cloud Monitoring alerting | Aggregated sinks route all child projects' logs; retention set on destination buckets | Project-by-project ad-hoc sinks (inconsistent retention) |
| Maintain and manage multiple container-based environments | Fleet + team scopes, separate dev/stage/prod projects/clusters; Cloud Deploy for promotion | Same config, controlled promotion | One giant shared cluster |
| Dynamically scale and provision new environments | Terraform/IaC + GKE autoscaling (cluster autoscaler/HPA) or Autopilot; Config Sync bootstraps new clusters | Repeatable, handles spikes (cause of past outages) | Manual provisioning; over-provisioned fixed capacity |
| Create interfaces to ingest and process data from new providers | Pub/Sub + Dataflow, Cloud Storage landing, Cloud Run adapters, Apigee, Cloud Healthcare API (HL7v2/FHIR stores) | Decoupled, elastic ingestion | Cron/SFTP scripts on VMs |
| (Environment fact, not a listed requirement) Users managed in Active Directory | For access to Google Cloud: **Google Cloud Directory Sync** provisions AD users/groups to Cloud Identity and **AD FS** federates single sign-on, so AD stays the source of truth (Google's "Federating Google Cloud with Active Directory" guide). For domain-joined Windows/SQL Server workloads in the cloud: **Managed Service for Microsoft AD** with a forest trust to on-prem AD | Docs: GCDS + AD FS is the documented federation pattern; Managed AD runs real domain controllers, supports trusts, reachable via VPN/Interconnect | Re-creating users by hand in Cloud Identity; syncing passwords out of AD; pointing Windows servers at Cloud Identity (not a domain controller) |

## Key constraints / keywords to spot fast
- **"Lease ... about to expire"** -> time-boxed migration; prefer fast, low-risk rehost/replatform for the data centre being exited; modernise later.
- **"No plan to upgrade or move"** legacy insurer systems -> keep on-prem, connect with Interconnect; wrong answers try to migrate them now.
- **99.9%** -> multi-zone design (regional GKE, Cloud SQL HA). Don't over-engineer multi-region unless DR/latency demands it.
- **"Regulatory compliance" + healthcare** -> HIPAA BAA, PHI handling rules, audit logs, CMEK, VPC SC, data location.
- **"Alerts ... often ignored"** -> routable, SLO-based alerts (PagerDuty/Slack), not more email.
- **"Multi-national"**, "reduce latency to all customers" -> global LB, regional presence, data residency.
- **"Active Directory"** -> GCDS + AD FS federation for user access to Google Cloud; Managed Microsoft AD only when workloads need domain controllers.
- **"Consistent ... multiple environments"** -> fleets/Config Sync/IaC.

## Proposed reference architecture
```mermaid
flowchart LR
  subgraph COLO[Colo / on-prem remaining]
    INS[Legacy insurer file + API integrations]
    AD[Active Directory]
  end
  INS == "Interconnect x2 + MACsec" === NCC
  AD --- MAD[Managed Microsoft AD / Cloud Identity federation]
  subgraph GCP[Google Cloud - org with folders per env]
    NCC[Network Connectivity Center / Shared VPC]
    GLB[Global external Application LB + Cloud CDN]
    GLB --> GKE1[GKE region A - multi-zone]
    GLB --> GKE2[GKE region B - multi-zone]
    FLEET[GKE fleet: Config Sync + Policy Controller] --- GKE1
    FLEET --- GKE2
    GKE1 --> SQL[(Cloud SQL regional HA / Spanner)]
    GKE1 --> MEM[(Memorystore)]
    APIG[Apigee] --> PS[Pub/Sub] --> DF[Dataflow] --> HC[Cloud Healthcare API]
    HC --> BQ[(BigQuery de-identified)] --> ML[BigQuery ML / Looker]
    LOG[Org aggregated sinks + retention] --> MON[Cloud Monitoring SLO alerts -> PagerDuty/Slack]
    VPCSC[VPC Service Controls + CMEK + Audit Logs] -.- BQ
  end
  NCC --> APIG
```
Narrative: workloads move to regional multi-zone GKE behind a global load balancer. A fleet with Config Sync/Policy Controller enforces one configuration across environments. Databases are managed (Cloud SQL HA, Memorystore). Legacy insurer interfaces stay on-prem, reached over redundant Interconnect; new insurers come through Apigee into a Pub/Sub/Dataflow pipeline (Healthcare API where data is HL7/FHIR). De-identified data lands in BigQuery for trend reporting. Org-level log sinks and SLO-based alerting give consistent visibility; VPC SC, CMEK and audit logs support compliance.

## Migration plan outline
1. Inventory and dependency mapping (Migration Center); prioritise the data centre whose lease is expiring.
2. Landing zone: org/folders/projects, IAM + AD federation, Interconnect + HA VPN backup, logging/monitoring baseline, BAA signed and HIPAA-scoped services only.
3. Containers: stand up GKE (fleet, Config Sync), move already-containerised apps first.
4. Data: Cloud SQL via Database Migration Service (MySQL/SQL Server: continuous replication then cutover); Redis -> Memorystore; MongoDB -> Firestore (MongoDB compatibility) or partner Atlas (verify). Rehearse failover.
5. Cut over per application with rollback; decommission the expiring facility; later waves for remaining colos.
6. Leave insurer legacy systems on-prem; plan replacement as the insurer systems retire.

## Open questions (case does not say)
- Customer geographies and data-residency obligations ("multi-national"); which regulations beyond HIPAA (GDPR?).
- Current RTO/RPO for the "adapt DR plan" requirement; DR region(s).
- Where insurer connectivity terminates and the "cloud providers" the legacy interfaces must reach.
- Whether message formats are HL7/FHIR/X12 (affects Healthcare API vs custom parsing).
- Expiry date of the lease (drives rehost vs replatform).

## Requirements in the case text these notes under-covered (added in the 2026-12-02 review)
| Case text | What the exam could ask | Likely answer |
|---|---|---|
| Solution concept: "adapt their disaster recovery plan" | DR pattern per workload | Set RTO/RPO per tier, then cold / warm / hot (Google DR planning guide); customer-facing systems warm or hot in a second region, archives cold. Cloud SQL cross-region read replica for DR promotion (standard product knowledge, not re-verified); regional HA alone covers zones, not a region loss |
| Solution concept: "roll out new continuous deployment capabilities to update their software at a fast pace" | CD design | Cloud Build + Artifact Registry + Cloud Deploy (ordered targets, approvals, canary with verify, rollback); Binary Authorization if the question adds "only trusted images" (not verified in this review) |
| "connectivity to both on-premises systems and cloud providers" | Reaching insurers hosted in other clouds | Cross-Cloud Interconnect (dedicated link to another cloud) or HA VPN; the legacy systems themselves stay on-prem |
| "Provide ... log retention" | Where retention is set | On the destination log bucket in a project (docs: user-defined log buckets cannot be created in folders/organizations); an organization-level aggregated sink routes every project's logs there |
| "Alerts are sent via email and are often ignored" | Fixing alert fatigue | Fewer, SLO/burn-rate based alerts routed to paging channels, not more recipients |
| Executive statement: outages from "misconfigured systems" | Preventing drift | IaC + Config Sync + Policy Controller; changes through reviewed pipelines, not console edits |
| Executive statement: "inadequate capacity to manage spikes in traffic" | Scaling | GKE autoscaling (HPA + cluster autoscaler) or Autopilot; managed instance group autoscaling for anything left on VMs |
| "The lease on one of the data centers is about to expire" | What to move first | The already-containerised customer-facing apps and their databases from that facility; nothing in the case gives a date, so answers needing long rewrites lose |

## Sources
- https://docs.cloud.google.com/security/compliance/hipaa
- https://docs.cloud.google.com/healthcare-api/docs/introduction
- https://docs.cloud.google.com/managed-microsoft-ad/docs/overview
- https://docs.cloud.google.com/identity/docs/overview
- https://docs.cloud.google.com/sql/docs/sqlserver/high-availability
- https://docs.cloud.google.com/spanner/docs/instance-configurations
- https://docs.cloud.google.com/database-migration/docs/overview
- https://docs.cloud.google.com/kubernetes-engine/fleet-management/docs/fleet-concepts
- https://docs.cloud.google.com/kubernetes-engine/enterprise/config-sync/docs/overview
- https://docs.cloud.google.com/network-connectivity/docs/interconnect/concepts/overview
- https://docs.cloud.google.com/network-connectivity/docs/network-connectivity-center/concepts/overview
- https://docs.cloud.google.com/logging/docs/routing/overview
- https://docs.cloud.google.com/apigee/docs/api-platform/get-started/what-apigee
- https://docs.cloud.google.com/pubsub/docs/overview
- https://docs.cloud.google.com/assured-workloads/docs/overview
- https://docs.cloud.google.com/vpc-service-controls/docs/overview
- https://docs.cloud.google.com/firestore/mongodb-compatibility/docs/overview
- https://docs.cloud.google.com/architecture/framework
- https://docs.cloud.google.com/architecture/identity/federating-gcp-with-active-directory-introduction
- https://docs.cloud.google.com/network-connectivity/docs/interconnect/concepts/cci-overview
- https://docs.cloud.google.com/kubernetes-engine/enterprise/docs/release-notes
- https://docs.cloud.google.com/architecture/dr-scenarios-planning-guide
- https://docs.cloud.google.com/deploy/docs/deployment-strategies/canary

Note: general architecture claims without a URL above (global external Application Load Balancer, Cloud CDN, Terraform/IaC, autoscalers) are standard product knowledge not re-fetched in this session.
