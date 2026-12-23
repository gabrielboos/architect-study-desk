# KnightMotives Automotive (case study v6.1)

Exam sections touched: 1.1 (build/buy/modify/deprecate), 1.3, 1.4, 2.1, 2.4, 3.1, 3.2 (EU data protection), 4.2 (upskilling, stakeholder comms), 5.1. Source text: [official PDF](https://services.google.com/fh/files/misc/v6.1_pca_knightmotives_automotive_case_study_english.pdf).

Product-name note: Vertex AI = "Gemini Enterprise Agent Platform" in guide v6.1. BigQuery sharing = formerly Analytics Hub. Cloud IoT Core is retired (per a community source; Google docs not re-checked), so telemetry goes via an MQTT broker/partner or directly to Pub/Sub.

GKE naming (checked 2026-12-02): Google's docs now say the features that were part of GKE Enterprise (earlier Anthos) are part of standard GKE, "a single offering, without different editions or tiers". The exam was written earlier and may still say **GKE Enterprise** or Anthos; read "GKE Enterprise fleet" and "GKE fleet" as the same answer. On-prem clusters = Google Distributed Cloud software only (formerly Anthos clusters on VMware/bare metal) or GKE attached clusters.

## Company snapshot (5 lines)
1. Car maker (autonomous/self-driving focus; BEV, hybrid, ICE). BEVs have a good in-vehicle experience; hybrid/ICE lack it -> declining sales and satisfaction.
2. Wants to modernise the consumer experience across ALL vehicles **within five years** and shift from manufacturing to a complete "automotive experience" (AI features, data monetisation, digital focus, better dealer tools).
3. Online order/build-to-order system is unreliable; dealers lack data and reliability; dealers have **no budget for new equipment**.
4. IT is mostly on-prem, some apps on major clouds; **outdated mainframe supply chain + outdated ERP**; multiple vehicle code bases and technical debt; plant and rural-vehicle connectivity is poor.
5. Security is paramount (past breaches); **EU data-protection** adherence critical (esp. autonomous platforms); AI infrastructure obsolete, data siloed.

## Existing environment (faithful to the case text)
- IT is **largely on-premises with some applications on major cloud platforms**.
- **Supply chain on an outdated mainframe**; **ERP outdated**, making new promotions and dealer discounts difficult.
- **Dealers have no budget for new equipment.**
- **Fragmentation across vehicles**: multiple code bases; significant technical debt from backwards compatibility.
- **Network connectivity to manufacturing plants and vehicle connectivity in rural areas are challenges.**
- (Business section) current **AI infrastructure obsolete**; **corporate data siloed**; online build-your-vehicle systems **unreliable** and not delivering the data/reliability dealers need.

## Business requirements -> solutions
| Business requirement | Likely Google Cloud solution(s) | Why | Alternatives that lose |
|---|---|---|---|
| Personalised relationship with the driver; cohesive experience across all models | Gemini models + Conversational Agents on Agent Platform, driven by a unified customer/vehicle profile in BigQuery; Apigee-managed APIs consumed identically by every model's head unit | One cloud service layer = consistent UX regardless of vehicle generation | Per-model custom stacks (the current fragmentation) |
| Better build-to-order: less time on lot, transparency for dealers and customers | Re-platform ordering on Cloud Run/GKE with Cloud SQL/Spanner, Pub/Sub for order events, Apigee dealer/ERP APIs; order-status dashboard (BigQuery/Looker) | Reliability + data feed to dealers; event-driven status transparency | Patching the existing system; web tier calling the mainframe directly |
| Monetise corporate data to fund new tech; obsolete AI infra; siloed data | BigQuery as the central platform; **BigQuery sharing (Analytics Hub)** exchanges/listings with egress restrictions and Marketplace commercial listings; Apigee for data-as-an-API; Agent Platform + TPUs/GPUs for ML | Docs: share without copying; subscribers get read-only linked datasets; can block export; can monetise via Marketplace | Selling raw extracts (loss of control, privacy risk); bespoke sharing portal |
| Security paramount (past breaches) | Org hierarchy + org policies, least-privilege IAM, CMEK/Cloud KMS, **VPC Service Controls**, Security Command Center, Cloud Audit Logs, Sensitive Data Protection, supply-chain controls, incident response plan, awareness training | Defence in depth; VPC SC blocks exfiltration even with stolen credentials or IAM mistakes | Perimeter firewall only; IAM alone |
| EU data protection (esp. autonomous platforms) | **Assured Workloads** folder with an EU data boundary (docs list "EU Data Boundary", "EU Data Boundary and Support", "EU Data Boundary with Access Justifications"; formerly "control packages"), org policy `gcp.resourceLocations` with `in:eu-locations`, EU regions for storage/processing, CMEK/EKM, de-identification of telemetry | Docs: Assured Workloads restricts data location and Google-personnel access and applies org-policy guardrails; the location constraint only controls where resources are created (not a residency commitment alone) | Picking an EU region once and nothing else; multi-region/global resources outside the EU |
| Autonomous investment in favourable regulatory regions first | Region-scoped landing zones/projects and data boundaries, expandable region by region | Regulatory regimes differ per region | One global dataset with no boundaries |
| Upskilling, talent, business-technology communication | Training programmes, platform-team model, shared KPIs/FinOps dashboards | Team assessment/skills readiness (guide 4.2) | Big-bang tool rollout with no training |

## Technical requirements -> solutions
| Technical requirement | Likely Google Cloud solution(s) | Why | Alternatives that lose |
|---|---|---|---|
| Consistent UX with AI across all models; update legacy-model hardware/software | Thin in-vehicle client + cloud AI services via Apigee APIs; backend CI/CD (Cloud Build, Artifact Registry, Cloud Deploy). Vehicle OTA delivery itself is outside the docs I verified | Intelligence lives in one updatable service layer | Re-implementing AI per vehicle code base |
| Reliable connectivity, esp. rural, for real-time AI/data | Design for intermittent links: on-vehicle buffering/offline fallback, asynchronous sync to **Pub/Sub**; carrier/satellite coverage is a network (not a GCP-product) problem | Pub/Sub decouples producers and consumers (~100 ms typical latency) so vehicles upload when connected | Assuming always-on streaming; cloud-only inference for safety-critical functions |
| Network upgrades: more traffic, plants <-> HQ | **Network Connectivity Center** hub with Interconnect / HA VPN / SD-WAN router-appliance spokes; site-to-site data transfer | Docs: hybrid spokes connect on-prem sites; site-to-site transfer lets Google's network act as WAN | Full mesh of point-to-point VPNs |
| Hybrid cloud strategy; gradually modernise/replace legacy | GKE fleet (exam: "GKE Enterprise"/Anthos) for consistent K8s across on-prem/cloud; **Apigee** facade in front of mainframe/ERP so consumers move first (strangler pattern); migrate in waves | Avoids big-bang risk; stable APIs for dealers and vehicles | Lift-and-shift the mainframe unchanged; replace ERP in one go |
| Autonomous vehicle dev/testing: advanced AI/ML, robust simulation, regulation compliance | Agent Platform (ML pipelines), **AI Hypercomputer** (TPUs/GPUs) for training, simulation on GKE/Compute Engine (Spot VMs for fault-tolerant batch), Cloud Storage/BigQuery for sensor data | Guide 2.4: pipelines, GPUs/TPUs, consumption models; Spot suits interruptible sim runs | On-prem GPU farm (obsolete AI infra) |
| Data monetisation + insights: robust data platform, strict security/privacy, scalable AI/ML | BigQuery + Dataflow + Pub/Sub; sharing via BigQuery sharing; Sensitive Data Protection to de-identify | See above | Multiple siloed marts |
| Security framework, incident response plan, security training | Security Command Center, Cloud Logging/Audit Logs, org policies; documented IR runbooks; training | Case requires framework + IR plan + training (process as well as tech) | Tools-only answer with no IR plan |
| Better online build-to-order, modern dealer tools (sales, service, inventory), full CRM | Web apps on Cloud Run behind IAP; **no dealer-side hardware**; CRM = **buy** (SaaS) integrated through Apigee | Dealers have no equipment budget -> browser-based, cloud-hosted; guide 1.1 build/buy trade-off | Dealer-site servers/kiosks (capex dealers can't fund); custom CRM build |

## Key constraints / keywords to spot fast
- **Five-year horizon** -> phased roadmap, not big bang; quick wins first (ordering reliability, dealer API).
- **"Dealers have no budget for new equipment"** -> zero on-site footprint; SaaS/web-based.
- **Mainframe + outdated ERP** -> Apigee facade, incremental migration.
- **Rural/poor connectivity** -> async/buffered/offline-capable designs (Pub/Sub, edge), not "stream everything".
- **EU data protection / sovereignty** -> Assured Workloads, resource-location org policy, EU regions, CMEK.
- **Past breaches** -> VPC Service Controls, SCC, least privilege, IR plan, training.
- **Monetise data** -> BigQuery sharing/Analytics Hub, Apigee; de-identified data products.
- **Autonomous testing/simulation** -> AI Hypercomputer (TPU/GPU), Spot for batch.
- **Hybrid** explicitly required -> GKE fleets (exam: GKE Enterprise/Anthos), Interconnect/NCC.
- Culture items (upskilling, business-IT communication) -> section 4.2 stakeholder/change-management answers.

## Proposed reference architecture
```mermaid
flowchart LR
  subgraph VEH[Vehicles - all models]
    HU[Head unit client + local buffer/offline fallback]
  end
  subgraph PLANTS[Plants + HQ on-prem]
    MF[Mainframe supply chain]
    ERP[Legacy ERP]
  end
  HU -->|async, when connected| PS[Pub/Sub]
  PS --> DF[Dataflow] --> BQ[(BigQuery - EU region)]
  DF --> BT[(Bigtable - time series)]
  PLANTS == "Interconnect / HA VPN / SD-WAN via NCC hub" === NCC[Network Connectivity Center]
  NCC --> APG[Apigee - facade APIs]
  APG --> MF
  APG --> ERP
  DEAL[Dealers - browser only] --> IAP[IAP] --> CR[Cloud Run: build-to-order, dealer tools] --> SP[(Spanner / Cloud SQL)]
  CR --> APG
  CR --> PS
  BQ --> AGP[Agent Platform: TPU/GPU training, Gemini features]
  AGP --> APG
  BQ --> SHARE[BigQuery sharing exchange -> partners]
  subgraph GUARD[Guardrails]
    AW[Assured Workloads EU + org policies]
    VSC[VPC Service Controls + CMEK]
    SCC[Security Command Center + Audit Logs]
  end
  SIM[Simulation on GKE / Spot VMs + TPUs] --> AGP
```
Narrative: a thin consistent client in every vehicle talks to cloud APIs (Apigee). Telemetry is buffered and sent asynchronously through Pub/Sub into Dataflow, Bigtable and EU-region BigQuery. Plants connect to HQ and Google Cloud via an NCC hub. Apigee fronts the mainframe and ERP so dealer and vehicle apps (Cloud Run behind IAP) no longer depend on legacy internals, enabling later replacement. ML training and simulation use TPUs/GPUs; Gemini-powered features are served from Agent Platform. Data products are shared through BigQuery sharing. EU boundaries, VPC SC and SCC are the guardrails.

## Migration / roadmap outline (5 years)
1. Year 0-1: security baseline (org policies, SCC, VPC SC, IR plan, training), landing zone, hybrid connectivity (NCC/Interconnect), EU data boundary.
2. Year 0-2: quick win - replace the unreliable online ordering; Apigee facade over ERP/mainframe; dealer web tooling; CRM (buy).
3. Year 1-3: central data platform (BigQuery), telemetry ingestion, data-sharing products; ML/AI platform; first AI features on BEV, then back-port to hybrid/ICE via the common service layer.
4. Year 2-5: modernise supply chain/ERP behind the facade; simulation environment and autonomous testing in favourable regions first; update legacy-vehicle hardware.

## Open questions (case does not say)
- Which EU regulations specifically (GDPR, Data Act, vehicle-type-approval rules) and which regions are "favourable regulatory environments".
- How vehicle-side OTA updates and any on-vehicle inference work (not a Google Cloud product question in the case).
- Which major cloud platforms already host apps (multicloud integration).
- Mainframe workload specifics (batch vs online, language) - decides rehost vs refactor.
- Which CRM product, and whether "buy" is acceptable to leadership.
- Telemetry volume/rate, retention, and which telemetry is personal data.

## Requirements in the case text these notes under-covered (added in the 2026-12-02 review)
| Case text | What the exam could ask | Likely answer |
|---|---|---|
| "supply chain runs on an outdated mainframe" | Google tooling for mainframe modernisation | Google's mainframe modernisation page lists: Mainframe Assessment Tool (assess/analyse code), gen-AI assisted code rewrite, **Dual Run** (replay live mainframe traffic against the modernised app and compare outputs before go-live), **Mainframe Connector** (make mainframe data usable in Google Cloud services such as BigQuery). Pattern: assess -> expose/augment (Apigee facade, Mainframe Connector) -> rewrite/refactor -> Dual Run -> cut over |
| "some applications on major cloud platforms" | Connecting/using data in other clouds | Cross-Cloud Interconnect or HA VPN, as NCC hybrid spokes; BigQuery Omni for data that must stay in another cloud (Omni not verified in this review) |
| "initial implementation targeting regions with favorable regulatory environments" | Rollout design | Per-region folders/projects with their own data boundary and location policy; add regions one at a time. Not "one global project" |
| "updating in-vehicle hardware and software in legacy models" | Edge vs cloud | Not a Google Cloud product decision in the case. Safety-critical inference stays on the vehicle; cloud trains models and serves non-critical features. Distrust options that make driving functions depend on connectivity |
| "developing an incident response plan" + "security awareness training" | Process answers (guide 3.1 / 4.x) | Documented, rehearsed IR runbooks with Security Command Center findings and audit logs as inputs; training programme. A tools-only option is incomplete |
| "fostering better communication between business and technical teams" | Stakeholder management (4.2) | Cross-functional teams, shared KPIs, regular two-way reviews |
| "monetize corporate data to finance new technology investments" | Who pays for AI | Data products via BigQuery sharing / Cloud Marketplace listings; cost control with committed use discounts for steady load and Spot VMs for fault-tolerant simulation |
| Executive statement: "driving, road conditions, behavioral studies, and crash safety statistics" | Personal data in telemetry | De-identify before sharing or analytics (Sensitive Data Protection); EU data stays inside the EU boundary |

## Sources
- https://docs.cloud.google.com/network-connectivity/docs/network-connectivity-center/concepts/overview
- https://docs.cloud.google.com/assured-workloads/docs/overview
- https://docs.cloud.google.com/resource-manager/docs/organization-policy/defining-locations
- https://docs.cloud.google.com/vpc-service-controls/docs/overview
- https://docs.cloud.google.com/bigquery/docs/analytics-hub-introduction
- https://docs.cloud.google.com/apigee/docs/api-platform/get-started/what-apigee
- https://docs.cloud.google.com/pubsub/docs/overview
- https://docs.cloud.google.com/kubernetes-engine/fleet-management/docs/fleet-concepts
- https://docs.cloud.google.com/network-connectivity/docs/interconnect/concepts/overview
- https://docs.cloud.google.com/architecture/framework
- https://cloud.google.com/solutions/mainframe-modernization
- https://docs.cloud.google.com/mainframe-assessment-tool/docs/overview
- https://docs.cloud.google.com/assured-workloads/docs/control-packages
- https://docs.cloud.google.com/network-connectivity/docs/interconnect/concepts/cci-overview
- https://docs.cloud.google.com/kubernetes-engine/enterprise/docs/release-notes
- Exam guide v6.1 sections 1.1, 2.4, 3.1, 3.2 (https://services.google.com/fh/files/misc/professional_cloud_architect_exam_guide_english.pdf)
- https://open-exam-prep.com/study-guides/gcp-cloud-architect/well-architected-case-studies/case-studies-altostrat-knightmotives (community, secondary; IoT Core retired / MQTT claim comes from here)

Note: general claims without a URL (Spot VMs, Bigtable, Cloud Run, IAP, SCC) are standard product knowledge not re-fetched in this session.
