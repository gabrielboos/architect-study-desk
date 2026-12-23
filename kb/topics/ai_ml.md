# AI / ML on Google Cloud (Gemini Enterprise Agent Platform, AI Hypercomputer, AI APIs, Gemini Enterprise, Model Armor)

Exam sections: 1.2 and 5.1 (Gemini Cloud Assist), 1.3 (AI/ML solutions bullet), 2.4 (Agent Platform for end-to-end ML, Pipelines, data integration, AI Hypercomputer), 2.5 (prebuilt APIs, Gemini Enterprise, Model Garden), 3.1 ("Securing AI": Model Armor, Sensitive Data Protection, secure model deployment). Case studies that use gen AI: Altostrat Media, Cymbal Retail, KnightMotives (EHR Healthcare uses "predictions and reports" only).

Verified against cloud.google.com / docs.cloud.google.com pages on 2026-11-09 (see Sources). Product names in this area changed repeatedly during 2024-2026; older practice material and ExamTopics-style dumps will use the OLD names.

## Name map (old -> new)

| Old name (what practice material says) | Current name (exam guide v6.1 / docs 2026-11) | When / note |
|---|---|---|
| **Vertex AI** (platform) | **Gemini Enterprise Agent Platform** (short form "Agent Platform"; marketing pages also say "Gemini platform") | Announced 2026-04-22 at Next '26. Docs: Agent Platform is "an evolution of Vertex AI". Launch post: all Vertex AI services and roadmap are delivered "exclusively through the Agent Platform", not as a standalone service. Old doc links redirect. The API endpoint host is still `aiplatform.googleapis.com` and the legacy SDK package is `google-cloud-aiplatform` (agent surface moved to `google-cloud-agentplatform` on 2026-09-18). |
| Vertex AI Studio | **Agent Studio** (low-code visual canvas) | 2026-04-22 |
| Vertex AI Model Garden | **Model Garden** (on Agent Platform) | 200+ models: first-party (Gemini, Imagen, Veo, Chirp), open (Gemma, Llama, Mistral...), third-party (Anthropic Claude...) |
| Vertex AI Pipelines | **Agent Platform Pipelines** (Kubeflow Pipelines SDK or TFX; serverless) | the exam guide 2.4 term |
| Vertex AI Feature Store / Model Registry / Endpoints / Experiments / Model Monitoring / AutoML / Training / Workbench / Colab Enterprise | **Agent Platform** Feature Store / Model Registry / Endpoints / Experiments (and Model Monitoring) / AutoML / Managed Training / Workbench / Colab Enterprise | pure prefix rename, same function |
| Vertex AI Prediction / Online / Batch Prediction | **Agent Platform Inference** (Online Inference, Batch Inference) | |
| Vertex AI Search | **Agent Search** (on Agent Platform) | grounded search + RAG, website search widget |
| Vertex AI Search for Commerce ("Discovery AI" / Retail Search in Cymbal case) | **AI Commerce Search** on Gemini Enterprise for Customer Experience | |
| Vertex AI RAG Engine / Vector Search | **RAG Engine** / **Vector Search**; Vector Search 2.0 = **Agent Retrieval** | |
| Vertex AI Agent Engine | **Agent Runtime** (Agent Engine Sessions / Memory Bank / Code Execution -> Agent Platform Sessions / Memory Bank / Code Execution) | sub-second cold starts, runs up to 7 days |
| **Agent Builder** (2024 umbrella: Agent Builder, Vertex AI Search, Vertex AI Conversation -> Vertex AI Agents) | **Agent Builder is now part of Gemini Enterprise Agent Platform**: Agent Studio (low-code) + Agent Development Kit (ADK, code) + Agent Garden + Agent Runtime. "Vertex AI Conversation" -> "Agent Conversation". | Guide v6.1 still lists "Agent Builder" in 1.3. Treat as the agent-building capability of Agent Platform. |
| Generative AI on Vertex AI / Gemini on Vertex AI | Generative AI on Agent Platform / Gemini on Agent Platform | |
| Gen AI evaluation service | **Gen AI evals** (plus agent evaluation under the "Optimize" pillar) | |
| Customer Engagement Suite (with Google AI), Contact Center AI (CCAI) | **Gemini Enterprise for Customer Experience (GECX / "Gemini Enterprise for CX")** | per Google Cloud Services Summary. Components: CX Agent Studio, Conversational Agents, Agent Assist, CX Insights, CCaaS. |
| Dialogflow CX | **Conversational Agents** ("Flows" = deterministic, formerly Dialogflow CX; "Playbooks" = generative). Dialogflow CX console retired 2025-10-31 in favor of Conversational Agents console. | Dialogflow ES is a separate older product. |
| Conversational Insights (and Quality AI) | **CX Insights** (Customer Experience Insights) | 2026-01-12 |
| **Google Agentspace** | **Gemini Enterprise** (Agentspace "is now part of Gemini Enterprise" - no longer a standalone service) | 2025-10-09 |
| Agent Designer (in Agentspace / Gemini Enterprise) | **Workflow Builder** | GA in Gemini Enterprise |
| **NotebookLM Enterprise** | **Gemini Notebook for business** (guide v6.1 still says "NotebookLM") | renamed to Gemini Notebook Enterprise 2026-07-16, then to Gemini Notebook for business 2026-11-12; same features/API endpoints; billing page still shows the old name |
| Duet AI for Google Cloud / Duet AI for Developers | **Gemini for Google Cloud** (includes **Gemini Cloud Assist**) / **Gemini Code Assist** | Code Assist Standard/Enterprise: new subscriptions can't be bought from 2026-10-09 (Antigravity is the stated alternative). Low exam weight (not in guide). |
| Cloud DLP | **Sensitive Data Protection** (security lane) | |
| (no old name) **AI Hypercomputer** | AI Hypercomputer = Google's unified AI infrastructure portfolio (GPUs + TPUs + networking/storage + open software + consumption options). | not a rename |
| Dynamic Workload Scheduler (DWS) | Still used as the name for atomic block provisioning; the "Flex-start" provisioning model and "Future reservations (calendar mode)" are its consumption options in current docs. | |
| (no old name) **Model Armor** | Model Armor = runtime screening of LLM prompts/responses | exam guide 3.1 |

If a question uses an old name, map it with this table; the capability is what the question tests.

## Decision guide 1: which AI approach? (prebuilt API vs prompt vs RAG vs tune vs custom)

Official guidance in the tuning doc: start with prompting; move to fine-tuning only if needed (typically ~100+ labeled examples) to fix recurring errors, enforce a custom format/style, or shorten prompts. RAG/grounding fixes "model doesn't know my private/current data".

| Scenario wording | Choose | Why |
|---|---|---|
| Standard, well-defined task (OCR, translate, transcribe, sentiment) with no custom logic, fastest time to value | **Pre-trained API** (Vision, Speech-to-Text, Translation, Natural Language, Document AI ...) | No ML skills, pay per call, lowest ops |
| Summarize, generate, classify, extract with flexible/natural-language instructions; small team | **Gemini model + good prompt (Agent Studio / API)** | Cheapest and fastest iteration; no training data needed |
| Answers must use **company's private/changing documents**, must cite sources, reduce hallucination | **RAG / grounding**: Agent Search (out-of-box search+RAG), **RAG Engine** (configurable managed RAG), Vector Search (build-your-own), or **Grounding with Google Search** for public world knowledge | Data stays current without retraining; auditability via grounding support links |
| Need zero data retention + grounding on the web | **Web Grounding for Enterprise** (not Grounding with Google Search, which stores logs up to 3 days and can't be disabled) | |
| Consistent tone/format/domain terminology, prompts too long/costly, have labeled data | **Tune Gemini** (supervised tuning; parameter-efficient is cheaper/faster than full fine-tune) | Lower latency/cost at inference by removing few-shot examples |
| Open model, need custom weights/own infra control | **Model Garden open model**, deploy to endpoint (GPU/TPU) or tune with LoRA | Compute billed like custom training |
| Tabular/image/video prediction, no ML expertise | **AutoML** (codeless, limited to predefined objectives) | |
| Data already in BigQuery, SQL skills, batch scoring | **BigQuery ML** (train in place, batch predictions; register to Model Registry + deploy to endpoint for **online** prediction) | |
| Custom algorithm/loss/architecture, distributed training | **Custom training** (serverless training for experimentation; **training clusters** = reserved GPUs for guaranteed capacity; Ray on Agent Platform) | Full control, needs ML engineers |
| Need to automate retrain/evaluate/deploy repeatedly | **Agent Platform Pipelines** (Kubeflow Pipelines SDK or TFX DAG; serverless; ML Metadata lineage) | MLOps |

Cost/latency/skills heuristic: prebuilt API < prompt < RAG < tuning < custom model in effort and cost; do not jump right unless a stated constraint forces it. Grounding/RAG does not change model weights; tuning does. Tuned Gemini models can only be deployed to **shared public endpoints** (docs note).

## Decision guide 2: which prebuilt API / service?

| Need | Service (current name) |
|---|---|
| Labels, objects, faces, OCR in images | Cloud Vision API (or Gemini multimodal for flexible questions about images) |
| Extract metadata/shot changes/labels from video | Video Intelligence API (pre-trained labels, shots, explicit content, text, speech), or Gemini multimodal video understanding for custom/summarised output. ⚠️ whole API deprecated 2026-09-14, shutdown 2027-09-14 (migrate to Gemini); see Open questions |
| Audio -> text | Speech-to-Text (Chirp models) |
| Text -> audio | Text-to-Speech |
| Translate text/docs | Cloud Translation API; Translation Hub for document translation |
| Entities, sentiment, syntax of text | Cloud Natural Language API (or Gemini for custom extraction) |
| Forms, invoices, contracts, structured extraction from documents | **Document AI** (pre-trained processors, Document Workbench for custom classify/extract/split) |
| Generate **images** (catalog variants, background change, text overlay - Cymbal) | Gemini image models and Imagen on Agent Platform (Agent Media Studio / Agent Studio) |
| Generate **video** | Veo (and newer Gemini Omni) on Agent Platform |
| Semantic search / Q&A over website, documents, structured data; out-of-box widget | **Agent Search** |
| Retail product search & recommendations ("Discovery AI") | **AI Commerce Search** (GECX) / Agent Search for Commerce |
| Customer-facing chat/voice agents (Cymbal conversational commerce, Altostrat 24/7 support) | **Gemini Enterprise for CX**: **Conversational Agents** (Flows = deterministic; Playbooks = generative), CX Agent Studio |
| Help human call-center agents live (suggested replies, summaries) | Agent Assist (GECX) |
| Analyze call transcripts for topics/sentiment | CX Insights (formerly Conversational Insights) |
| Employee-facing enterprise search, agents, research over company data | **Gemini Enterprise** |
| Build custom agents in code with tools, memory | **Agent Development Kit + Agent Runtime**; low-code: Agent Studio |
| Time-series forecasting/anomaly detection | Timeseries Insights API; or Forecasting on Agent Platform / BigQuery ML |
| Moderate/filter inappropriate content (Altostrat) | Gemini safety filters / "Gemini as a filter" prompts; Model Armor for LLM app prompts/responses; Vision SafeSearch for images (check current Vision docs) |

## Gemini Enterprise Agent Platform: what is in it

Four pillars (Agent Platform overview): **Build** (ADK, Agent Studio, Agent Garden, Model Garden, RAG Engine, Vector Search, Managed Agents API), **Scale** (Agent Runtime, Sessions, Memory Bank, Code Execution), **Govern** (Agent Registry, Agent Identity, Agent Gateway + Model Armor, governance policies, AI Content Detection API), **Optimize** (agent evaluation, simulation, observability). Classic ML lifecycle features retained: datasets, AutoML, custom training, Experiments, Pipelines, Feature Store, Model Registry, Endpoints, Model Monitoring, Workbench / Colab Enterprise.

### Model access
- **Model Garden**: single place to discover, test, customize, deploy. Categories: foundation, fine-tunable, task-specific. Collections: Google, partner, open. **Model Garden organization policy** (org/folder/project) limits which models can be used - the control for "only vetted models" (3.1 secure model deployment). Third-party Hugging Face models are scanned; suspicious ones are flagged but deployable - review before deploying.
- Gemini API consumption options (Agent Platform docs): **Provisioned Throughput** (guaranteed, commitment 1 week/1/3 months/1 year; steady critical traffic), **Standard PayGo** (default), **Priority PayGo** (premium price, higher reliability), **Flex PayGo** (discounted, latency tolerant), **Batch inference** (discounted, async, cheapest for bulk, e.g. millions of documents). Pattern: cover baseline with PT, spillover to PayGo.
- **Endpoints** for self-deployed models: dedicated public endpoint (recommended; not VPC-SC compatible), shared public (60 s timeout, 1.5 MB payload, VPC-SC supported), **dedicated private endpoint via Private Service Connect** (recommended for enterprise/private; VPC-SC supported), private endpoint via private services access/VPC peering. Online = low-latency endpoint; batch = async over BigQuery/Cloud Storage data.

### Grounding vs RAG vs tuning (details)
- Grounding types: Google Search, Google Maps, Agent Search, RAG Engine, Elasticsearch, your own search API, Web Grounding for Enterprise.
- **RAG Engine**: ingest (local, Cloud Storage, Drive) -> chunk -> embed -> index -> retrieve -> generate. Supports **VPC-SC and CMEK**; data residency not supported (docs, as of fetch). Can use Agent Search or Vector Search / managed Spanner as backend.
- **Agent Search**: out-of-the-box semantic search + RAG + summarization + search widget; specialised for commerce, media, healthcare.

### MLOps / data integration (2.4)
- **Agent Platform Pipelines**: serverless orchestration of containerised tasks defined as a DAG with Kubeflow Pipelines SDK (or TFX), compiled to YAML; ML Metadata tracks lineage; BigQuery operators let BigQuery/BQML jobs be pipeline steps; continuous retraining. Exam cue: "automate and orchestrate ML lifecycle / retrain on schedule" -> Pipelines.
- **Feature Store**: now BigQuery-based - features live in BigQuery tables/views (offline store); online store/feature view serves latest values at low latency directly from BigQuery. Cue: "consistent features for training and serving, low-latency lookup".
- **Model Registry**: versions; AutoML models auto-registered; custom and BigQuery ML models can be registered/imported; deploy to endpoints.
- Data: BigQuery (training data, Feature Store, BQML remote models over Gemini), Cloud Storage (datasets, artifacts, RAG ingestion). BigQuery ML supports only batch prediction natively.
- **Choose a training method**: AutoML (no code, predefined objectives) / serverless training (no assured capacity) / training clusters (reserved, guaranteed, large jobs) / Ray / BigQuery ML (SQL, in place).

## AI Hypercomputer (2.4)

Unified portfolio: performance-optimised **infrastructure** (NVIDIA GPUs + Google TPUs, networking, storage), **open software** (PyTorch, JAX, TensorFlow; orchestration via **GKE**, Slurm/Cluster Director, Cluster Toolkit), and **consumption options**. Goal: maximize **goodput**. Storage: Managed Lustre, Cloud Storage Rapid.

| Need | Choose |
|---|---|
| Large matrix-heavy models, weeks-long training, huge embeddings (recsys), TF/JAX with XLA | **TPUs** (connected as slices; code compiled by XLA) |
| Custom PyTorch/JAX ops in training loop, ops not on TPU, broad framework flexibility, medium-large models | **GPUs** |
| Quick prototyping, simple/small models | CPUs |
| Small-scale inference/dev/fine-tune | **General GPUs** (independent VMs, asynchronous maintenance) |
| Large tightly coupled training/inference | **Clustered GPUs** (managed as one system, health monitoring, dense placement) |
| Serverless GPU inference, scale to zero, no cluster management | **Cloud Run with GPUs** (NVIDIA L4 24 GB, RTX PRO 6000 Blackwell 96 GB; one GPU per instance; ~5 s start; on-demand, no reservation) |
| Orchestrate training + inference at scale with accelerators, TPUs, Ray | **GKE** (AI/ML orchestration) |
| Managed model serving/training without infra | Agent Platform endpoints / managed training |

Consumption options (AI Hypercomputer docs):

| Option | Best for | Capacity | Lifespan | Discount |
|---|---|---|---|---|
| On-demand VMs | General GPU, no specific duration | best-effort | unlimited | none |
| **Spot VMs** | Fault-tolerant, short | best-effort, preemptible | - | up to 91% |
| **Flex-start** (DWS) | Short jobs (fine-tuning, batch inference, small pre-training) that can wait | best-effort | up to 7 days | up to 53% on supported series; not preemptible |
| Standard reservations | Critical general GPU workloads needing assured capacity | very high | unlimited | CUDs |
| **Future reservations for capacity blocks** | Large long-running clustered-GPU training | very high | reservation period | up to 53% with CUDs |
| **Future reservations in calendar mode** | Clustered GPU work up to **90 days** needing reserved capacity | very high | up to 90 days | up to 53% |

Rule of thumb: assured capacity + long -> reservations; can wait/short and want cheaper without preemption -> Flex-start; interruptible/checkpointed and cheapest -> Spot; unpredictable inference traffic on serverless -> Cloud Run GPU. For Gemini API (not raw GPUs) the options are Provisioned Throughput / PayGo tiers above.

## Gemini Enterprise (2.5)

- "An intranet search, AI assistant, and agentic platform" over enterprise data: permission-aware multimodal search, prebuilt connectors (Confluence, Jira, SharePoint, ServiceNow ...), Agent Gallery (prebuilt agents, e.g. Deep Research), custom agents, **Workflow Builder** (no-code multi-step workflows, formerly Agent Designer), **Gemini Notebook Enterprise** (formerly NotebookLM Enterprise: research notebooks, summaries).
- Editions: Business (separate docs), Standard, Plus, Frontline, Pay-as-you-go. Gemini Notebook for business (formerly Gemini Notebook Enterprise / NotebookLM Enterprise) can be bought separately (up to 5,000 licenses).
- Security (FAQ): prompts/outputs/data are not used to train Google models or other customers' models; CMEK, VPC-SC, data residency, audit logging (Standard/Plus); **Model Armor included in all editions**.
- Exam cue: "employees need to search across Drive, Jira, SharePoint and build no-code agents" -> Gemini Enterprise. "Developers need to build/deploy custom agent in code" -> Agent Platform (ADK + Agent Runtime). Agents built on Agent Platform can be delivered to employees via the Gemini Enterprise app.

## Gemini Cloud Assist (1.2, 5.1) and Gemini Code Assist

Gemini Cloud Assist = AI collaborator inside Google Cloud console (Cloud Assist panel, Cloud Hub, mobile app). Docs overview page carries a Preview note; features split between "all Google Cloud users" and "Gemini Code Assist Enterprise" - check pricing page before asserting GA/paid status. **Investigations are gated separately:** creating, running or editing **investigations** has required a **Premium Support contract or access requested through the account team** since 2026-04-10, and the feature is still **Preview** (https://docs.cloud.google.com/cloud-assist/investigations, opened 2026-12-02).
- **Design & build**: natural-language architecture design in Application Design Center, generate Terraform / gcloud / kubectl, IAM role selection/policy help.
- **Troubleshoot**: **Investigations** (ingest logs, metrics, config; parallel hypotheses; root cause across tiers; hand off to Support), proactive investigations triggered by Cloud Alerting, DB/analytics performance troubleshooting, Cloud Run code-level root cause, Security worker (triage Security Command Center findings).
- **Optimize**: cost questions in natural language, FinOps Hub, proactive cost-anomaly analysis (who/what caused spike), database optimization, flow analyzer (network), Storage Insights.
- Uses a dedicated **agent identity** service account for background work (least privilege, audit-logged). MCP support. Supported inside **VPC-SC perimeters** since 2026-08-04.
- Exam cue: "quickly find root cause of outage across services / explain cost spike / generate Terraform from description" -> Gemini Cloud Assist (not a custom Gemini app).
- **Gemini Code Assist**: coding assistant in IDE; Enterprise edition adds code customization on private repos. Subscriptions no longer sold to new customers since 2026-10-09 (existing renew through 2026).

## Securing AI (3.1)

| Control | What it does / exam cue |
|---|---|
| **Model Armor** | Fully managed screening of **prompts and responses** for LLM apps (any cloud/model). Filters: responsible-AI (hate, harassment, sexually explicit, dangerous), **prompt injection and jailbreak**, malicious URLs, CSAM, **Sensitive Data Protection** (basic: card, US SSN, ITIN, account number, GCP creds/API key; advanced: SDP templates, can de-identify), document screening (PDF, Office; 4 MB), image screening (preview, us/eu). **Templates** per app (confidence HIGH / MEDIUM_AND_ABOVE / LOW_AND_ABOVE); **floor settings** = minimum baseline for all templates in project/folder/org. Enforcement: **Inspect only** (log to Cloud Logging, no blocking - start here to tune) vs **Inspect and block**. Best practice: separate input and output templates. Stateless; does not store content unless Cloud Logging enabled. |
| Model Armor integration limits | Integrates with Gemini on Agent Platform (`generateContent`, via floor settings or templates) and Gemini Enterprise; also callable via REST API for any model/cloud. Needs `roles/modelarmor.user` for the Agent Platform service agent. **Fail-open**: if Model Armor is unavailable/errors, Agent Platform skips sanitization and continues. Per-prompt: single-turn only, no audio/video, doesn't decode Base64. Regional endpoints in a VPC need a Private Service Connect endpoint. |
| Gemini safety filters / system instructions | Configurable harm-category thresholds (independent of model, robust to jailbreaks); non-configurable CSAM/recitation layer; "Gemini as a filter" for nuanced policy |
| **Sensitive Data Protection** | Discover/classify/de-identify PII; used inside Model Armor or to scrub training/RAG data |
| **VPC Service Controls** | Perimeter around Agent Platform: training data, models, online/batch inference requests/results, Gemini models can't leave. Putting Agent Platform in a perimeter blocks public internet access unless allowlisted (ingress rules). Pair with PSC for Google APIs / restricted VIP for private on-prem access. Gemini Cloud Assist and RAG Engine are VPC-SC supported; security controls are **not supported for preview models**. |
| **CMEK** (Cloud KMS) | Encrypts training VM boot disks, AutoML models, datasets/media, endpoint model files; metadata (job names, display names) stays Google-default encrypted. Need full key control/rotation/revocation -> CMEK. Data residency + VPC-SC + CMEK + AXT availability varies by model (see security controls table). |
| Data governance | Google won't use your data to train/fine-tune models without permission (Service Terms "Training Restriction"; all managed models on Agent Platform). **Zero data retention** requires specific actions: do NOT enable request-response logging (off by default; writes to BigQuery); abuse-monitoring prompt logging applies to customers under Cloud Platform Terms of Service; some advanced AI features may not allow ZDR; Grounding with Google Search logs (<= 3 days, can't disable; use Web Grounding for Enterprise), Grounding with Google Maps (30 days), Interactions API `store=false`. |
| Model Garden org policy / secure model deployment | Restrict allowed models; scan third-party model artifacts; private endpoints (PSC), IAM, audit logs |
| IAM / agent security | Agent Identity (per-agent identity), Agent Gateway (policy enforcement on tool calls), Agent Registry (catalog of agents/tools/MCP servers) |
| Responsible AI / explainability (Altostrat "auditable, explainable") | Grounding with source links, Model Evaluation / Explainable AI, Cloud Logging/audit logs, Content Credentials (C2PA metadata on generated images), AI Content Detection API |

## Case-study mappings (guide v6.1)

| Case | Requirement | Fit |
|---|---|---|
| Altostrat | Summaries of media; metadata from audio/video | Gemini multimodal (video/audio understanding), batch inference for the library (cost); Video Intelligence API (deprecated, shutdown 2027-09-14) for pre-trained labels/explicit content |
| Altostrat | Chatbots, 24/7 support, NL interaction | Conversational Agents (GECX) grounded on content via Agent Search / RAG |
| Altostrat | Detect/filter inappropriate content; auditable and explainable AI | Safety filters + Model Armor; grounding citations, audit logs, Cloud Logging |
| Altostrat | Reliability + cost | Provisioned Throughput for steady, Flex/Batch for backlog; Cloud Run functions for event processing |
| Cymbal | Attribute generation from supplier text+images | Gemini multimodal with structured output (+ optionally tuning if style/taxonomy must match) |
| Cymbal | Image variants, background change | Gemini image models / Imagen on Agent Platform |
| Cymbal | Conversational commerce + product discovery ("Discovery AI") | GECX commerce agents + AI Commerce Search (formerly Vertex AI Search for Commerce) |
| Cymbal | HITL review UI | Application layer; review gen AI output before catalog write (Cloud Run + Gemini outputs) |
| Cymbal | Data security | Model Armor, SDP, VPC-SC, CMEK |
| KnightMotives | Data monetization, obsolete AI infra, EU data | Agent Platform (Pipelines, Feature Store, BigQuery), AI Hypercomputer (TPU/GPU reservations), data residency / VPC-SC / CMEK |
| EHR Healthcare | Predictions/reports on provider data | BigQuery ML or AutoML; Sensitive Data Protection; no gen AI required |

## Common traps
- Choosing **fine-tuning** when the problem is missing/changing knowledge - use RAG/grounding. Choosing RAG when the problem is output style/format on stable data - consider tuning (after prompting).
- Choosing **custom training/TPU cluster** for a standard task (OCR, translate) - use the pre-trained API.
- Picking a custom-trained model when a pre-trained API (Vision; Video Intelligence is deprecated) or Gemini multimodal prompt already covers the need.
- Confusing **Gemini Enterprise** (employee-facing product: search, agents, notebooks) with **Gemini Enterprise Agent Platform** (developer/ML platform) and **Gemini Enterprise for Customer Experience** (customer-facing CX agents). Three different products with similar names.
- **Model Armor** vs Gemini safety filters: Model Armor is separate, model-agnostic, adds prompt injection/jailbreak and SDP/URL detection and org-wide floor settings; safety filters are per-request model settings only. Model Armor "Inspect only" does not block.
- Believing Model Armor is **fail-closed** on Agent Platform integration - docs say sanitization is skipped on outage/unsupported region.
- **Spot VMs** for must-finish large training with assured capacity -> use reservations (future reservations / calendar mode); Flex-start for short (<= 7 days) jobs that can wait.
- **Dedicated public endpoint** does not support VPC-SC; for VPC-SC + private traffic use dedicated private endpoint (PSC).
- Expecting **BigQuery ML** to serve online predictions directly - register/deploy to an endpoint.
- Grounding with Google Search for zero-data-retention requirement - it stores logs up to 3 days; use Web Grounding for Enterprise.
- Old names in answers (Vertex AI Pipelines, Agentspace, Dialogflow CX, Customer Engagement Suite) are the same capability, not different products.

## Open questions
- **Video Intelligence API deprecation (re-checked 2026-11-09, resolved):** the English release notes (https://docs.cloud.google.com/video-intelligence/docs/release-notes), the English deprecations page (https://docs.cloud.google.com/video-intelligence/docs/deprecations) and the features page all carry a banner: the WHOLE API is officially deprecated from September 14, 2026, still usable until its shutdown on September 14, 2027, and Google recommends migrating to Gemini models. The deprecations table itself still lists only Celebrity Recognition (deprecated 2024-09-16, shut down 2025-09-16); the table was not updated, the banner is the whole-API notice (an earlier note here wrongly said the English page lacked it). Exam guide v6.1 §2.5 still lists 'Video' among Google AI APIs, so it may still appear as an answer, but prefer Gemini multimodal video understanding for new designs.
- Whether the exam (written against guide v6.1) will use "Vertex AI" legacy names alongside the new ones - unknown; this note maps both.
- Gemini Cloud Assist GA status / pricing: the overview page still shows a Preview note while the release notes show Private Preview features (MCP, proactive agents). Not verified which features are GA.
- Whether "Dynamic Workload Scheduler" is still the official product label or fully folded into "Flex-start"/"calendar mode"; AI Hypercomputer overview still names DWS for atomic block provisioning.
- Image/video model names (Imagen vs Gemini image "Nano Banana", Veo vs Gemini Omni) change fast; model version numbers deliberately omitted.
- Agent Platform data-residency/CMEK/VPC-SC support per Gemini model varies (security controls table); not enumerated here.
- Vision API: no 2026 deprecation found, but only the Video Intelligence deprecation was explicitly verified; check Vision/Speech/NL pages for deprecation banners before relying on them.

## Sources
- https://docs.cloud.google.com/cloud-assist/investigations (investigations access rule and Preview status, opened 2026-12-02)
- https://docs.cloud.google.com/gemini-enterprise-agent-platform/release-notes (2026-04-22 "Vertex AI to Gemini Enterprise Agent Platform naming changes" full table; Initial release entry)
- https://docs.cloud.google.com/gemini-enterprise-agent-platform/vertex-ai-name-changes
- https://cloud.google.com/blog/products/ai-machine-learning/introducing-gemini-enterprise-agent-platform
- https://docs.cloud.google.com/agent-builder/overview (Agent Platform overview, four pillars)
- https://cloud.google.com/terms/services (Google Cloud Services Summary: GECX formerly Customer Engagement Suite/CCAI, Flows formerly Dialogflow CX, CX Insights, Agent Search, Agentspace statement, Model Armor, Gemini Code Assist)
- https://docs.cloud.google.com/gemini/enterprise/docs/release-notes (Agentspace 2025-10-09; NotebookLM Enterprise -> Gemini Notebook Enterprise 2026-07-16 -> Gemini Notebook for business 2026-11-12; Workflow Builder)
- https://docs.cloud.google.com/gemini/enterprise/docs/overview
- https://cloud.google.com/gemini-enterprise/faq
- https://docs.cloud.google.com/customer-engagement-ai (Gemini Enterprise for CX) and https://cloud.google.com/products/gemini-enterprise-for-customer-experience
- https://docs.cloud.google.com/dialogflow/docs/release-notes
- https://docs.cloud.google.com/ai-hypercomputer/docs/overview
- https://docs.cloud.google.com/ai-hypercomputer/docs/consumption-models
- https://docs.cloud.google.com/tpu/docs/intro-to-tpu
- https://docs.cloud.google.com/run/docs/configuring/services/gpu
- https://docs.cloud.google.com/kubernetes-engine/docs/integrations/ai-infra
- https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/grounding/overview
- https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/tuning
- https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/model-garden/explore-models and https://cloud.google.com/model-garden
- https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/deploy/consumption-options
- https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/vertex-ai-search (About Agent Search)
- https://docs.cloud.google.com/gemini-enterprise-agent-platform/build/rag-engine/rag-overview
- https://docs.cloud.google.com/gemini-enterprise-agent-platform/machine-learning/start/training-methods
- https://docs.cloud.google.com/gemini-enterprise-agent-platform/machine-learning/beginner/bqml
- https://docs.cloud.google.com/gemini-enterprise-agent-platform/machine-learning/featurestore/latest/overview
- https://docs.cloud.google.com/gemini-enterprise-agent-platform/machine-learning/pipelines/introduction
- https://docs.cloud.google.com/gemini-enterprise-agent-platform/machine-learning/predictions/choose-endpoint-type
- https://docs.cloud.google.com/gemini-enterprise-agent-platform/machine-learning/general/vpc-service-controls
- https://docs.cloud.google.com/gemini-enterprise-agent-platform/machine-learning/general/cmek
- https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/security-controls and /models/safety-overview
- https://docs.cloud.google.com/gemini-enterprise-agent-platform/generative-ai data governance / zero data retention page (docs.cloud.google.com/vertex-ai/generative-ai/docs/data-governance)
- https://docs.cloud.google.com/model-armor/overview and https://docs.cloud.google.com/model-armor/model-armor-vertex-integration
- https://docs.cloud.google.com/cloud-assist/overview and https://docs.cloud.google.com/cloud-assist/release-notes
- https://docs.cloud.google.com/gemini/docs/codeassist/release-notes
- https://docs.cloud.google.com/video-intelligence/docs/deprecations
