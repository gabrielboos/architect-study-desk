# Cymbal Retail (case study v6.1)

Exam sections touched: 1.1, 1.3, 1.4, 2.2, 2.4, 2.5, 3.1 (Securing AI), 3.2, 4.2, 5.1, 6.2. Source text: [official PDF](https://services.google.com/fh/files/misc/v6.1_pca_cymbal_retail_case_study_english.pdf).

Product-name note: "Discovery AI" in the case = today's **AI Commerce Search** (formerly Vertex AI Search for commerce; Retail API) - verified in Google's Vertex AI name-changes table; the full current name is "AI Commerce Search on Gemini Enterprise for Customer Experience" (GECX, formerly Customer Engagement Suite / Contact Center AI, per Google's service summary). The exam text may still say Discovery AI, Retail API or Vertex AI Search for commerce: same product. Vertex AI = "Gemini Enterprise Agent Platform" in guide v6.1. Conversational Agents come in two types: Flows (formerly Dialogflow CX) and Playbooks (generative).

## Company snapshot (5 lines)
1. Fast-growing online retailer with a very large, multi-sub-vertical product catalog that is hard to manage.
2. Three initiatives: (a) catalog and content enrichment with gen AI, (b) conversational commerce with product discovery, (c) technical-stack modernisation.
3. Today: hybrid on-prem + cloud, 4 database engines, K8s, SFTP/ETL batch integrations, basic SQL-name search, IVR + manual call-centre order entry.
4. Pain: manual error-prone processes, data silos (no unified customer view), hard to integrate new tech.
5. Goals: automate catalog, better discoverability, engagement, conversion, and cut call-centre staffing + data-centre hosting costs.

## Existing environment (faithful to the case text)
- A mix of on-premises and cloud-based systems.
- Databases: **MySQL, Microsoft SQL Server, Redis, MongoDB** (product catalog + customer data).
- **Kubernetes clusters** for containerised applications.
- Legacy **file-based integrations** with on-prem systems: **SFTP** transfers, **ETL batch processing**.
- Custom web application: customers browse the catalog by **querying the relational databases for names and categories**.
- **IVR** handles initial calls and routes to departments/agents.
- **Call-centre agents** take transferred calls and **manually enter orders** when customers cannot complete a transaction.
- Open-source monitoring: **Grafana, Nagios, Elastic**.
- Challenges: manual time-consuming/error-prone processes, **data silos**, difficulty integrating new technologies.

## Business requirements -> solutions
| Business requirement | Likely Google Cloud solution(s) | Why | Alternatives that lose |
|---|---|---|---|
| Automate catalog enrichment (less manual effort, fewer errors, consistent) | Gemini multimodal models on Agent Platform: read supplier title/description/image -> output attributes in the catalog schema; orchestrate with Cloud Run + Workflows/Pub/Sub; BigQuery as staging | One multimodal model handles text + images; structured/schema-constrained output matches "existing catalog structure" | Training custom classifiers per category (slow, cost); regex/ETL rules (the current error-prone approach) |
| Improve product discoverability | **AI Commerce Search** (the case's "Discovery AI"; formerly Vertex AI Search for commerce / Retail API): search + recommendations from catalog + user events | Purpose-built retail relevance, same catalog/events feed search and recs; case explicitly names Discovery AI | SQL `LIKE` over names/categories (current weakness); Elasticsearch self-managed (ops, no retail ML); generic Agent Search (formerly Vertex AI Search) over documents (not commerce-tuned) |
| Increase engagement (personalised, conversational, maybe fewer returns) | **Conversational Commerce agent** (part of AI Commerce Search) embedded in web/app: follow-up questions, multimodal (voice, image, text) input, switches between search and conversation | Docs: the Conversational API (conversationalSearch) returns the text response, refined queries and follow-up questions and keeps context through `conversation_id`; products come from the core Search API called in parallel | Custom chatbot on GKE with an LLM (ops, no retail ranking); Dialogflow CX alone (no catalog-aware ranking) |
| Drive sales conversion | Same + serving controls / A-B experiments in AI Commerce Search | Docs list A/B experiments + serving control rules as integration components | Static merchandising rules |
| Reduce costs: call-centre staffing and data-centre hosting | Conversational Agents (Dialogflow CX) voice/chat agent replacing IVR menus and absorbing order entry; migrate workloads off data centres (GKE, Cloud SQL, Memorystore, etc.) | Containment of calls by virtual agent lowers staffing; exit data-centre leases/hardware | Keeping IVR + hiring more agents; lift-and-shift VMs 1:1 without right-sizing |

## Technical requirements -> solutions
| Technical requirement | Likely Google Cloud solution(s) | Why | Alternatives that lose |
|---|---|---|---|
| Attribute generation from titles, descriptions, images aligned to category + catalog structure | Gemini multimodal (image + text input) with prompt including category taxonomy / few-shot, schema-constrained output, grounded in existing catalog | Aligns to structure; no training data prep | Fine-tune first (only if prompting fails); Vision API labels only (generic, not catalog attributes) |
| Image generation + enhancement (variations/colours, background change, colour adjust, text overlays) | **Imagen / Gemini image models** on Agent Platform (generate, mask-based edit, upscale) | Docs: Imagen generates, edits with a mask, upscales. NB: docs list several older Imagen endpoints as discontinued with `gemini-2.5-flash-image` as the replacement | Manual Photoshop work (cost); Vision API (analysis, not generation) |
| Automate product discovery from natural language | AI Commerce Search + Conversational Commerce agent | See above | Keyword search; vector DB built in-house |
| Scalability + performance with growth | GKE (autoscaling) / Cloud Run, Cloud SQL/AlloyDB/Spanner for catalog, Memorystore for cache; managed search scales without self-hosting | Managed, elastic; Memorystore for Redis Cluster 99.99% SLA, shards across zones | Fixed-size VMs; scaling the single relational DB vertically |
| HITL review UI (approve / reject / modify before catalog update) | Custom web app on Cloud Run (or GKE) behind **IAP**, state in Firestore/Cloud SQL, Pub/Sub + Workflows to apply approved changes; audit via Cloud Logging | Associates approve before the catalog changes; IAP gives identity-based access | Writing model output straight to the catalog (violates HITL); email-based review |
| Data security and compliance (customer data, product info, virtual-agent interactions) | IAM least privilege, CMEK (Cloud KMS), **Sensitive Data Protection** to inspect/redact, **Model Armor** on prompts/responses (PII, card numbers, prompt injection), VPC Service Controls, Cloud Audit Logs, Secret Manager | Covers data at rest, in agent conversations, and exfiltration | Relying on default encryption alone; logging raw conversations unredacted |

## Modernisation of the technical stack (third initiative)
| Legacy item | Target | Why / alternatives that lose |
|---|---|---|
| MySQL, SQL Server | Cloud SQL (HA = regional standby, ~60 s failover) via **Database Migration Service** (continuous replication, minimal downtime); AlloyDB/Spanner if scale demands | DMS supports MySQL/SQL Server sources (homogeneous) with CDC. Self-managed DBs on VMs keep the admin burden |
| Redis | Memorystore for Redis Cluster | Managed, 99.99% SLA, auto failover |
| MongoDB | Options: **Firestore with MongoDB compatibility** (Enterprise edition; GA per Google's 2025 blog post cited in question cs-cym-009) or MongoDB Atlas via Marketplace (partner offering - not verified here) | Keeps MongoDB drivers; a full rewrite to relational is the risky answer |
| SFTP + ETL batch | Land files in Cloud Storage; **Datastream** (CDC into BigQuery) and Dataflow/Cloud Composer/Cloud Data Fusion for pipelines; Pub/Sub for event-driven | Reduces manual data transfer/error handling; Datastream sources include MySQL, SQL Server, MongoDB |
| Data silos | BigQuery as unified customer + catalog warehouse | Single customer-journey view |
| K8s clusters | GKE (Autopilot for less ops) | Same API, managed |
| Grafana/Nagios/Elastic | Cloud Monitoring + Logging (+ alerting channels PagerDuty/Slack/Pub/Sub) | "Proactive monitoring and security" requirement |
| IVR + manual order entry | Conversational Agents with telephony integration; order-placement via API tool | Removes manual keying |

## Key constraints / keywords to spot fast
- "Discovery AI", "conversational commerce" -> AI Commerce Search + Conversational Commerce agent (not a hand-rolled chatbot).
- "Human-in-the-loop" -> approval UI before catalog write; never auto-publish gen-AI content.
- "Align with existing catalog structure" -> constrain model output to schema/taxonomy.
- "Images: colours, background, text overlays" -> Imagen / Gemini image editing.
- "Reduce call-centre staffing and data-centre hosting costs" -> virtual agent + migration off data centres.
- "Relevant industry regulations" (unspecified) -> likely PCI DSS if card data; PII; handle via Sensitive Data Protection/Model Armor; data residency unknown.
- Mix of four DB engines -> use DMS/Datastream; keep engines where compatibility matters, else managed equivalents.

## Proposed reference architecture
```mermaid
flowchart LR
  SUP[Supplier feeds: SFTP / files] --> GCS[(Cloud Storage landing)]
  GCS --> PS[Pub/Sub] --> WF[Workflows + Cloud Run]
  WF --> GEM[Gemini: attributes + descriptions]
  WF --> IMG[Imagen / Gemini image: variations]
  GEM --> STG[(Staging: BigQuery / Firestore)]
  IMG --> STG
  STG --> UI[HITL review UI - Cloud Run + IAP]
  UI -->|approved| CAT[(Catalog DB: Cloud SQL / AlloyDB)]
  CAT --> VSC[AI Commerce Search<br/>catalog + user events]
  WEB[Web / mobile app on GKE] --> CCA[Conversational Commerce agent]
  CCA --> VSC
  IVR[Voice calls] --> CXA[Conversational Agents - telephony] --> ORD[Order API - Cloud Run]
  WEB --> MA[Model Armor + Sensitive Data Protection]
  MA --> CCA
  CAT -. CDC Datastream .-> BQ[(BigQuery unified customer + catalog)]
  MON[Cloud Monitoring / Logging / Audit] --- WEB
```
Narrative: supplier files land in Cloud Storage and trigger a Workflow that calls Gemini (attributes) and image models (variants) into a staging area; associates approve/reject/modify in an IAP-protected Cloud Run app before approved items update the catalog database. The catalog and user events feed AI Commerce Search, which powers on-site search and the Conversational Commerce agent. A separate Conversational Agent replaces IVR menus and creates orders via an API. Model Armor/Sensitive Data Protection and VPC Service Controls protect conversations and data; BigQuery unifies data for analytics.

## Migration plan outline
1. Discover/assess dependencies (Migration Center), classify databases and the SFTP/ETL flows.
2. Connectivity (Interconnect/HA VPN) and landing zone; Cloud Monitoring in place early.
3. Migrate databases with DMS (continuous replication, cut over after sync); Redis to Memorystore; decide MongoDB path.
4. Replace batch ETL stepwise: keep SFTP endpoints for suppliers at first, land into Cloud Storage; add Datastream/Dataflow.
5. Launch catalog enrichment (HITL first), then AI Commerce Search on web, then conversational agent and voice; retire IVR and data-centre footprint last.

## Open questions (case does not say)
- Which "relevant industry regulations" (PCI DSS? GDPR/CCPA? regions?) and any data-residency limits.
- Catalog size, SKU growth rate, traffic peaks, target latency.
- Whether Imagen/Gemini image models can add text overlays to the required quality (verify; docs I read list generate/edit/upscale only).
- Whether SFTP counterparties can change; how SFTP endpoints are hosted post-migration (no first-party managed SFTP service was verified).
- MongoDB Atlas suitability (partner offering, not verified).
- Whether there is existing user-event (clickstream) data, which AI Commerce Search needs for recommendations/ranking quality.

## Requirements in the case text these notes under-covered (added in the 2026-12-02 review)
| Case text | What the exam could ask | Likely answer |
|---|---|---|
| "3rd party integrations" (stack modernisation) and "integrating new technologies is difficult" | How suppliers/partners/apps integrate once SFTP file drops go | Apigee as the managed API layer (security, quotas, analytics) + Pub/Sub for events. Application Integration / Integration Connectors exist for SaaS connectors but were NOT verified in this review |
| "Call center agents ... manually enter orders" + "Reduce call center staffing costs" | What helps the remaining human agents | Agent Assist (Google's service summary: "augments human support representatives") next to the Conversational Agents voice bot; Conversational Insights for call analytics |
| "ensure information is consistent across all their sales channels" | Single source of truth | One approved catalog record (after HITL) feeding web, app and AI Commerce Search; not per-channel copies |
| "error handling and remediation", "proactive monitoring and security" | Pipeline reliability | Pub/Sub dead-letter topics + retries, Cloud Monitoring alerting, Security Command Center (standard product knowledge, not re-verified) |
| "align with ... Cymbal's existing catalog structure" | How to keep model output valid | Schema-constrained (structured) output with the category taxonomy in the prompt; fine-tune only if prompting fails |
| "potentially reduce product returns" | Why richer attributes/images matter | Business justification only: more accurate product information -> fewer wrong purchases. No product maps to it |
| "comply with relevant industry regulations" (never named) | Card data in agent conversations | Do not assume PCI DSS or GDPR is stated. Answers that redact/tokenise (Sensitive Data Protection, Model Armor SDP filters) and limit access win over answers that name a specific regulation |

## Sources
- https://docs.cloud.google.com/retail/docs/overview (AI Commerce Search integration overview)
- https://docs.cloud.google.com/retail/conversational_search_backup/conversational-commerce-dev-guide (Conversational agent developer guide; the two older URLs listed here before returned 404 on 2026-12-02)
- https://docs.cloud.google.com/retail/docs/conversational-filtering-dev-guide
- https://cloud.google.com/terms/services (current product names: GECX, Conversational Agents, Agent Assist, AI Commerce Search)
- https://cloud.google.com/blog/products/ai-machine-learning/introducing-conversational-commerce-agent-on-vertex-ai
- https://www.googlecloudpresscorner.com/2024-01-11-Google-Cloud-Debuts-New-Generative-AI-Technologies-for-Retailers-Worldwide
- https://docs.cloud.google.com/vertex-ai/generative-ai/docs/image/overview
- https://docs.cloud.google.com/vertex-ai/generative-ai/docs/multimodal/image-understanding
- https://docs.cloud.google.com/dialogflow/cx/docs
- https://docs.cloud.google.com/model-armor/overview
- https://docs.cloud.google.com/database-migration/docs/overview
- https://docs.cloud.google.com/datastream/docs/overview
- https://docs.cloud.google.com/sql/docs/sqlserver/high-availability
- https://docs.cloud.google.com/memorystore/docs/cluster/overview
- https://docs.cloud.google.com/firestore/mongodb-compatibility/docs/overview
- https://docs.cloud.google.com/vpc-service-controls/docs/overview
- https://docs.cloud.google.com/bigquery/docs/generative-ai-overview
- https://docs.cloud.google.com/architecture/framework
