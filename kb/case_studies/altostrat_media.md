# Altostrat Media (case study v6.1)

Exam sections touched: 1.1, 1.3, 1.4, 2.1, 2.2, 2.3, 2.5, 3.1 (Securing AI), 4.1, 5.1, 6.2. Source text: [official PDF](https://services.google.com/fh/files/misc/v6.1_pca_altostrat_media_case_study_english.pdf).

Product-name note: guide v6.1 says "Gemini Enterprise Agent Platform" (formerly Vertex AI, rebranded at Next '26). Older practice material says Vertex AI. Dialogflow CX appears as "Conversational Agents (Dialogflow CX)". Both names are used below.

GKE naming (checked 2026-12-02): Google's docs now say the features that were part of GKE Enterprise (earlier Anthos) are part of standard GKE, "a single offering, without different editions or tiers". The exam was written earlier and may still say **GKE Enterprise** or Anthos; read "GKE Enterprise fleet" and "GKE fleet" as the same answer. On-prem clusters = Google Distributed Cloud software only (formerly Anthos clusters on VMware/bare metal) or GKE attached clusters.

## Company snapshot (5 lines)
1. Media company with a huge audio/video library (podcasts, interviews, news broadcasts, documentaries).
2. Already on Google Cloud: GKE + Cloud Storage + BigQuery + Cloud Run functions. Some legacy on-prem (content ingestion and archival) is "slated for modernization and migration to Google Cloud in the near future".
3. Wants generative AI for: personalised recommendations, natural-language interaction, 24/7 self-service support, summaries, metadata, harmful-content filtering, trend insight.
4. Revenue goals: dynamic pricing, targeted marketing, personalised product suggestions.
5. Executive statement: "Reliability and cost management are our top priorities." Decide ties on these two.

## Existing environment (faithful to the case text)
- Content management and delivery platform runs on **GKE** (scalability + high availability).
- Media library (documents, audio, video) stored in **Cloud Storage**.
- **BigQuery** is the primary data warehouse (user behaviour, consumption patterns, demographics).
- **Cloud Run functions** for event-driven tasks: video transcoding, metadata extraction, personalised content recommendations.
- Some **legacy on-premises systems** for content ingestion and archival; slated for modernisation and migration to Google Cloud in the near future.
- User management/authentication: **Google Identity + third-party identity providers**.
- Monitoring: **Cloud Monitoring + open-source (Prometheus)**; alerts mainly by **email**.

## Business requirements -> solutions
| Business requirement (case text) | Likely Google Cloud solution(s) | Why | Alternatives the exam may offer and why they lose |
|---|---|---|---|
| Accelerate and enhance reliability of operational workflows across all environments [Google Cloud + on-prem] | GKE fleet (exam: "GKE Enterprise"/Anthos; consistent clusters + Config Sync/Policy Controller) + Cloud Build/Cloud Deploy pipeline; Cloud Monitoring alerting with on-call channels; Managed Service for Prometheus so the existing Prometheus metrics land in Cloud Monitoring | One control plane and GitOps config removes env drift; Cloud Deploy targets GKE and attached clusters, Config Sync keeps config consistent | Separate per-environment tooling (drift, ops overhead); manual scripts (not reliable) |
| Simplify infrastructure management for rapid app deployment | GKE Autopilot for new/standard workloads; Cloud Run (functions) for event-driven | Autopilot: Google manages nodes, scaling, upgrades, hardened defaults | GKE Standard (you manage nodes); self-managed K8s on VMs |
| Optimise storage cost while keeping HA + scalability for media | Cloud Storage with **Autoclass** (or lifecycle rules if access pattern is known) | Autoclass moves each object between classes by access pattern; no retrieval fees; objects start in Standard, move to Nearline after 30 days w/o access; objects <128 KiB stay Standard | Always Standard (cost); manual lifecycle to Archive when reads are unpredictable (early-delete/retrieval costs); Filestore/Persistent Disk (far more expensive for media) |
| Natural-language interaction + 24/7 support | Conversational Agents (Dialogflow CX) with generative playbooks / data-store grounding on Altostrat content; Model Armor in front | Managed, 24/7, grounded in own data (reduces hallucination); no model hosting | Self-hosted open LLM on GKE (high ops cost); rule-based Cloud Run bot (no NLU) |
| Auto-generate concise summaries of media | Gemini multimodal models (video/audio from Cloud Storage `gs://` URIs) via Agent Platform; Cloud Run functions/Workflows to orchestrate | Gemini accepts video with audio and can summarise with timestamped chapters | Video Intelligence API (labels/shots/transcription; not a summariser); training a custom model (cost/time) |
| Extract rich metadata (NLP + computer vision) | Video Intelligence API (labels, objects, shot changes, text, speech transcription; whole API deprecated 2026-09-14, shutdown 2027-09-14, so prefer Gemini) + Vision API (labels, OCR) + Natural Language API / Gemini on transcripts; BigQuery to store | Pre-trained APIs fit "NLP and CV" directly; Gemini for custom schema extraction | Custom-trained CV models (needless effort); Dataflow alone (no ML) |
| Detect and filter inappropriate content | Video Intelligence explicit content detection (API deprecated, shutdown 2027-09-14) + Vision SafeSearch for assets; Gemini safety settings/Model Armor for chatbot prompts and responses | Pre-trained, auditable APIs for media; Model Armor screens LLM prompts/responses (hate, harassment, sexual, dangerous, prompt injection, PII) | Model Armor for video (it does not support audio/video input); manual moderation only (not scalable) |
| Analyse media content for trends/insights; inform content strategy with data | BigQuery (existing) + BigQuery AI functions (remote Gemini models) over transcripts/metadata; Looker | Data already in BigQuery; AI functions run Gemini in SQL | Exporting to another warehouse (cost, silos) |

## Technical requirements -> solutions
| Technical requirement | Likely Google Cloud solution(s) | Why | Alternatives that lose |
|---|---|---|---|
| Modernise CI/CD for containers with a centralised management platform | Cloud Build + Artifact Registry + **Cloud Deploy** (delivery pipelines, approvals, rollback) targeting GKE and attached/on-prem clusters; Config Sync for config | Managed, centralised promotion across targets including attached clusters (cloud and on-prem) | Jenkins on VMs (ops overhead); `kubectl` scripts (no promotion/rollback) |
| Secure, high-performance hybrid connectivity for data ingestion | **Dedicated Interconnect** (or Partner if no colocation presence) with redundant links, MACsec or HA VPN over Interconnect for encryption; HA VPN as backup | Interconnect = private, high bandwidth, lower egress cost; docs: not encrypted by default -> MACsec / HA VPN over Interconnect; 99.99% SLA is for critical production topologies | HA VPN alone (IPsec over the public internet; fine as backup, weaker for sustained high-throughput ingestion); public internet + TLS (not high-performance) |
| Scalable, performant Kubernetes both on-prem and in cloud | **GKE fleet** (exam: "GKE Enterprise"/Anthos): GKE + Google Distributed Cloud / attached clusters on-prem, Cloud Service Mesh, Config Sync | Fleets group clusters across cloud/on-prem with uniform policy and config | Unmanaged OSS Kubernetes on-prem (inconsistent, no central mgmt); Cloud Run only (not on-prem K8s) |
| Optimise storage cost for growing volumes | Autoclass / lifecycle policies; Storage Transfer Service to move legacy archive | See above | Duplicating data across regions "just in case" |
| AI-powered detection of harmful content | See business table; add human review queue for borderline items | Combines API scoring with human supervision (Google responsible-AI guidance) | Fully automated delete with no review |
| AI systems auditable and decisions explainable | Cloud Audit Logs (Data Access logs) for AI APIs, Model Armor findings to Cloud Logging/SCC, log sink to retained bucket; feature-based explanations (Explainable AI) for any custom classifier | Audit trail + explanation of each decision; XRAI gives region attributions for image models | Relying on LLM self-explanation; disabling logging for cost. NB: docs state Vertex Explainable AI is deprecated as of 2026-03-16 (access ends on/after 2027-03-16) - still understand the concept |
| LLMs + conversational AI for personalised experiences and virality | Gemini on Agent Platform grounded in BigQuery/Cloud Storage data; Conversational Agents | Managed models, grounding, enterprise controls | Fine-tuning from scratch (cost) |
| Advanced chatbots with NLU for personalised assistance | Conversational Agents (Dialogflow CX) playbooks + data stores, tool calls to recommendation backend (Cloud Run functions) | Purpose-built, channels/telephony integrations | Custom NLU on GKE |
| Automated summarisation for diverse media (audio, video, documents) | Gemini multimodal (video/audio/PDF) | One model across modalities | Separate pipeline per modality |

## Key constraints / keywords to spot fast
- **"Reliability and cost management are top priorities"** -> managed services, Autoclass, multi-zone/regional, no over-provisioning; avoid answers that add self-managed ops.
- **"across all environments [Google Cloud + On-premises]"**, "both on-premises and in the cloud" -> GKE fleets (exam: GKE Enterprise/Anthos) / Config Sync / Cloud Deploy to attached clusters.
- **"Secure, high-performance hybrid connectivity for data ingestion"** -> Interconnect (+MACsec/HA VPN over it), not plain VPN.
- **"Auditable ... explained"** -> audit logs + explainability, human oversight; Model Armor for prompt/response safety (text, documents such as PDF/DOCX, and images; docs: "doesn't support audio or video").
- **"Inappropriate content"** -> Video Intelligence explicit content (deprecated, shutdown 2027-09-14) / Vision SafeSearch (media) vs Model Armor (LLM traffic).
- **Existing**: GKE, Cloud Storage, BigQuery, Cloud Run functions, Prometheus, third-party IdPs -> extend, don't replace.
- **Alerts via email** = weakness -> Cloud Monitoring alerting policies to PagerDuty/Slack/Pub/Sub channels.
- **Prometheus already in use** -> Google Cloud Managed Service for Prometheus (keeps PromQL and exporters, stores metrics in Cloud Monitoring, works for on-prem Kubernetes too) instead of self-run Prometheus/Alertmanager or dropping Prometheus.
- **Video Intelligence API is deprecated (2026-09-14, shutdown 2027-09-14)** but the exam text predates that: if it is the only pre-trained video option offered (explicit content, labels, shot changes), pick it; if a Gemini multimodal option is offered for summaries, pick Gemini.
- GenAI use cases: summarisation, metadata extraction, chatbot, moderation, recommendation, dynamic pricing/targeting (BigQuery + ML).

## Proposed reference architecture
```mermaid
flowchart LR
  subgraph OnPrem[On-premises]
    ING[Legacy ingestion + archive] --- K8S1[On-prem K8s cluster]
  end
  ING ==Dedicated Interconnect x2 + MACsec / HA VPN backup==> VPC
  subgraph GCP[Google Cloud]
    VPC[Shared VPC] --> GCS[(Cloud Storage - Autoclass)]
    GCS -->|object finalize event| CRF[Cloud Run functions / Workflows]
    CRF --> VI[Video Intelligence / Vision SafeSearch]
    CRF --> GEM[Gemini on Agent Platform: summaries + metadata]
    VI --> BQ[(BigQuery)]
    GEM --> BQ
    BQ --> REC[Recommendation / pricing models]
    GKE[GKE platform apps] --> CA[Conversational Agents + data store]
    CA --> MA[Model Armor]
    MA --> GEM
    CB[Cloud Build + Artifact Registry] --> CD[Cloud Deploy]
    CD --> GKE
    CD --> K8S1
    FLEET[GKE fleet + Config Sync] --- GKE
    FLEET --- K8S1
    MON[Cloud Monitoring / Logging / Audit Logs] --> ALERT[PagerDuty / Slack / Pub/Sub]
  end
```
Narrative: on-prem ingestion lands over redundant Interconnect into Cloud Storage (Autoclass). Object-finalize events trigger Cloud Run functions/Workflows that call Video Intelligence/Vision (safety, labels) and Gemini (summaries, metadata), writing results to BigQuery. A grounded Conversational Agent fronted by Model Armor serves 24/7 chat. A single Cloud Build -> Cloud Deploy pipeline promotes images to GKE and on-prem clusters in one fleet governed by Config Sync. Audit logs + Monitoring give auditability and actionable alerts.

## Migration plan outline (legacy ingestion/archive)
1. Assess (Migration Center / inventory), classify workflows, set cutover order; keep the library available throughout.
2. Build connectivity first (Interconnect + HA VPN backup), IAM/identity federation with existing third-party IdPs.
3. Bulk-move archive with Storage Transfer Service (agent-based file-system -> Cloud Storage); keep ingestion running on-prem until parity.
4. Rehost ingestion to GKE/Cloud Run; register remaining on-prem K8s in the fleet; shift CI/CD to Cloud Deploy.
5. Dual-run, validate, cut over, decommission; apply Autoclass/lifecycle to the migrated archive.

## Open questions (case does not say)
- Library size, growth rate, object-size distribution (Autoclass keeps objects <128 KiB permanently in Standard and does not count them for its management fee, so splitting them into a separate bucket gains nothing), access pattern.
- Target SLA/RTO/RPO; single vs multi-region; any regulatory/data-residency or minors' content rules.
- Which third-party IdPs; whether on-prem K8s exists today (case says environments "both on-premises and in the cloud" are required).
- Whether "dynamic pricing" needs real-time serving or batch (BigQuery ML vs online endpoint).
- Whether Vertex Explainable AI (deprecated 2026-03-16) or an alternative is expected for "explainable".

## Requirements in the case text these notes under-covered (added in the 2026-12-02 review)
| Case text | What the exam could ask | Likely answer |
|---|---|---|
| "personalized recommendations" (solution concept; today done in Cloud Run functions) | Managed way to serve media recommendations | Agent Search (formerly Vertex AI Search) for media: media search and recommendations built from a media catalog + user events. Verified the product page exists; quality/fit not assessed. Alternative: BigQuery ML models on the existing warehouse |
| "dynamic pricing, targeted marketing" | Where to build the models | BigQuery ML / Agent Platform on the existing BigQuery data (the case names no product; do not expect a dedicated pricing service) |
| "Cloud Run functions for ... video transcoding" | A managed transcoding service | Transcoder API exists and is not deprecated (docs checked). The case does not ask to replace the functions; only choose it if the question states a transcoding scale/ops problem |
| "Google Identity and third-party identity providers" | Sign-in for staff vs customers | Staff: federate the third-party IdP (Workforce Identity Federation, or Cloud Identity SSO). Customers: Identity Platform. NOT verified against docs in this review: treat as standard product knowledge |
| "Cloud Monitoring and ... Prometheus, with alerts primarily delivered via email" | Unify monitoring across cloud + on-prem | Managed Service for Prometheus + Cloud Monitoring alerting policies with paging channels |
| "legacy on-premises systems for ... content ingestion and archival ... slated for modernization and migration" | Moving the archive | Storage Transfer Service (agent-based, file system -> Cloud Storage) over the Interconnect; Transfer Appliance only if the link cannot carry the volume in time (case gives no size; Transfer Appliance not re-verified in this review) |
| "Ensure that AI systems are auditable and their decisions can be explained" | Explainability wording | Audit logs + stored model inputs/outputs + human review. "Vertex Explainable AI" (feature attributions) is the product the exam authors had in mind for custom models; it is deprecated since 2026-03-16 but may still be the keyed answer |

## Sources
- https://docs.cloud.google.com/storage/docs/autoclass
- https://docs.cloud.google.com/network-connectivity/docs/interconnect/concepts/overview
- https://docs.cloud.google.com/kubernetes-engine/fleet-management/docs/fleet-concepts
- https://docs.cloud.google.com/kubernetes-engine/enterprise/config-sync/docs/overview
- https://docs.cloud.google.com/deploy/docs/overview
- https://docs.cloud.google.com/kubernetes-engine/docs/concepts/autopilot-overview
- https://docs.cloud.google.com/model-armor/overview
- https://docs.cloud.google.com/vertex-ai/docs/explainable-ai/overview
- https://docs.cloud.google.com/video-intelligence/docs/features
- https://docs.cloud.google.com/vision/docs/features-list
- https://docs.cloud.google.com/vertex-ai/generative-ai/docs/multimodal/video-understanding
- https://docs.cloud.google.com/vertex-ai/generative-ai/docs/learn/responsible-ai
- https://docs.cloud.google.com/bigquery/docs/generative-ai-overview
- https://docs.cloud.google.com/dialogflow/cx/docs
- https://docs.cloud.google.com/vpc-service-controls/docs/overview
- https://docs.cloud.google.com/architecture/framework
- https://gcpstudyhub.com/blog/altostrat-media-case-study-for-the-pca-exam-a-closer-look (community, secondary)
- https://open-exam-prep.com/study-guides/gcp-cloud-architect/well-architected-case-studies/case-studies-altostrat-knightmotives (community, secondary)
- https://docs.cloud.google.com/kubernetes-engine/enterprise/docs/release-notes (GKE Enterprise features now part of GKE)
- https://docs.cloud.google.com/kubernetes-engine/distributed-cloud/vmware/docs/overview
- https://docs.cloud.google.com/deploy/docs/anthos-targets (attached clusters: AWS, Azure, on-premises)
- https://docs.cloud.google.com/video-intelligence/docs/deprecations
- https://docs.cloud.google.com/stackdriver/docs/managed-prometheus
- https://docs.cloud.google.com/generative-ai-app-builder/docs/about-media
- https://docs.cloud.google.com/transcoder/docs/concepts/overview
