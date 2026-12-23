# DevOps, CI/CD, Programmatic Access, IaC, API Management

Exam sections: 4.1 (SDLC, CI/CD, testing, service catalog and provisioning), 5.1 (deployment, API management, testing frameworks, Gemini Cloud Assist), 5.2 (Cloud Shell/Editor, Cloud Code, SDKs, emulators, IaC, API best practices, client libraries), 6.3 (deployment and release management), 6.5 (quality control).

## Decision guide A - CI/CD service picker

| Need | Service |
|---|---|
| Build, test, package; triggers from Git push/PR | **Cloud Build** (each step = container; triggers from GitHub/Bitbucket/Cloud Source Repositories; default pool vs **private pools** for private-network access, scale to zero; SLSA build provenance, meets SLSA level 3 requirements) |
| Store container images / language packages (Docker, Maven, npm, Python, Go, Helm...) | **Artifact Registry** (replaces **Container Registry**, shut down 2025-03-18; remote repos cache upstream, virtual repos unify; vulnerability scanning via Artifact Analysis) |
| Promote a release across dev -> staging -> prod on GKE / Cloud Run with approvals + rollback | **Cloud Deploy** (delivery pipeline, targets, releases, rollouts, promotion; `requireApproval`; Pub/Sub notifications; Skaffold renders; rollback = roll out last good release; standard or canary strategy) |
| Declarative infra, repeatable environments | **Terraform** (+ Infrastructure Manager as managed runner) |
| In-cluster GitOps | Config Sync / Config Connector (K8s resource model) |

Typical pipeline: commit -> Cloud Build (unit tests, build image, scan) -> push to Artifact Registry -> Cloud Deploy release -> staging rollout + verification -> approval -> prod rollout (canary) -> monitor SLOs -> rollback if burn rate high.

## Decision guide B - deployment strategies

| Strategy | How | Downtime | Rollback speed | Extra cost | Use when |
|---|---|---|---|---|---|
| **Recreate** | Stop old, start new | Yes | Redeploy | None | Dev/test; can't run two versions |
| **Rolling** | Replace instances gradually (K8s default `RollingUpdate`; `maxSurge`/`maxUnavailable` default 25%) | None if configured | Moderate (roll back again) | Little | Stateless apps, routine updates |
| **Blue/green** | Two full environments, switch traffic at LB/DNS/Cloud Run traffic | None | Instant (switch back) | Double capacity during cutover | Need instant rollback, zero downtime, DB-compatible versions |
| **Canary** | Small % of real traffic to new version, increase gradually | None | Fast (shift back) | Small | Validate with real users + SLO monitoring |
| **A/B testing** | Different versions to user *segments* to compare business metrics | None | Fast | Small | Product experiments, not just safety |
| **Shadow (traffic mirroring)** | Copy traffic to new version, responses discarded | None | N/A | Extra capacity | Test with prod-like load without user impact |
| **Feature flags** | Ship code dark, toggle at runtime | None | Instant (flip flag) | None | Decouple deploy from release; trunk-based development |

Cloud Run: each deploy creates a **revision**; split traffic by percent across revisions (gradual rollout); `--no-traffic --tag NAME` gives a test URL, then `--to-tags NAME=PERCENT`; **rollback = send 100% traffic to an earlier revision** (instant; no health check rerun). Cloud Deploy canary: progressive percentages (e.g., 25/50/100), any supported runtime. Kubernetes canary via two Deployments behind one Service (ratio of replicas ~ traffic); precise percentages need Gateway API or a service mesh.
Sources: https://docs.cloud.google.com/run/docs/rollouts-rollbacks-traffic-migration , https://docs.cloud.google.com/deploy/docs/deployment-strategies , https://kubernetes.io/docs/concepts/workloads/controllers/deployment/

## Testing types (5.1, 6.5)

| Type | Purpose | Where in pipeline |
|---|---|---|
| Unit | Single function/class, fast, many | On every commit in Cloud Build |
| Integration | Components together (DB, queue; use emulators) | After unit, per PR/merge |
| End-to-end / system | Full user flows | Staging |
| Load / stress / soak | Capacity, breaking point, degradation | Pre-release, before known peaks |
| Security (SAST/dependency/vuln scan) | Shift-left; scan images in Artifact Analysis | CI |
| Infrastructure tests/policy checks | Validate Terraform plans, org policy | CI for IaC |
WAF: automate testing in CI/CD with a defined strategy (types, frequency, pass/fail). Quality-control measures: code review, automated tests, SLO-gated rollouts, DORA metrics.

DORA metrics (https://dora.dev/guides/dora-metrics/): throughput = change lead time, deployment frequency, failed deployment recovery time; instability = change fail rate, deployment rework rate.

## Decision guide C - API management picker

| Requirement | Product |
|---|---|
| Enterprise/partner-facing APIs, developer portal, monetization/productization, analytics, advanced security, quotas/policies, hybrid or multi-cloud backends, very high volume | **Apigee** (Google: consider first for complex/high-scale; runs in cloud, hybrid, on-prem options; rate limiting/throttling) |
| Simple, serverless, low-cost API front for Cloud Run / Cloud Run functions / App Engine; OpenAPI 2.0, 3.0.x or 3.1.x spec; API keys/ID-token auth; no developer portal | **API Gateway** (fully managed) |
| You host the gateway yourself (ESPv2/Envoy), private networking, gRPC services, local testing | **Cloud Endpoints** |
| Just load balance/route traffic | Cloud Load Balancing, not API management |
Note: the comparison blog is from Nov 2022; "Google's ongoing investment is in Apigee". Endpoints APIs using OpenAPI can be deployed on API Gateway.
Sources: https://cloud.google.com/blog/products/application-modernization/choosing-between-apigee-api-gateway-and-cloud-endpoints , https://docs.cloud.google.com/api-gateway/docs/about-api-gateway , https://docs.cloud.google.com/endpoints/docs/openapi/about-cloud-endpoints , https://docs.cloud.google.com/apigee/docs/api-platform/get-started/what-apigee

## Decision guide D - programmatic access (5.2)

| Need | Tool |
|---|---|
| Quick admin, nothing to install, preauthenticated gcloud | **Cloud Shell** (ephemeral Debian VM, 5 GB persistent `$HOME`, session ends after 1 h inactivity; gcloud, Docker, Git, Helm, Maven, Gradle, npm, pip preinstalled; Ephemeral mode has no persistent disk) |
| Edit code in browser | **Cloud Shell Editor** (built-in editor with Cloud Code) |
| IDE integration for GKE/Cloud Run dev: samples, debugging, run configs, YAML support, Skaffold, Gemini Code Assist | **Cloud Code** (VS Code, IntelliJ, Cloud Shell) |
| Scripts/CLI automation | **gcloud** (all services), **`gcloud storage`** for Cloud Storage - `gsutil` is legacy/minimally maintained; after March 2027 it won't ship with the gcloud CLI (standalone PyPI package only); **bq** for BigQuery, `kubectl` for K8s, `cbt` for Bigtable |
| App code calling APIs | **Cloud Client Libraries** (recommended: idiomatic, handle auth, some gRPC); older Google API Client Libraries (REST only) if no Cloud lib exists; raw REST/gRPC only if libraries don't fit (gRPC up to ~10x throughput/CPU vs JSON) |
| Local development without cloud costs | **Emulators**: `gcloud beta emulators` -> bigtable, datastore, firestore, pubsub, spanner |

Emulator facts (Pub/Sub): `gcloud beta emulators pubsub start --project=ID`, set `PUBSUB_EMULATOR_HOST` (via `env-init`); console and `gcloud pubsub` don't work against it - use client libraries; data lives only for the session; IAM and some features unsupported -> emulators suit unit/integration tests, not validation of IAM, quotas, or performance. Source: https://docs.cloud.google.com/pubsub/docs/emulator

### API access best practices
- **Authentication choice**: *service account (attached to the resource) + ADC* for workloads on Google Cloud (preferred; no key files); *user credentials/OAuth* for acting on behalf of a human; *Workload Identity Federation* for external workloads; **API keys** only identify the project (billing/quota) not the caller - always restrict (API + application restrictions); service account keys are discouraged (security risk).
- **ADC lookup order**: `GOOGLE_APPLICATION_CREDENTIALS` env var -> local ADC file from `gcloud auth application-default login` -> attached service account via metadata server.
- **Retries**: use **truncated exponential backoff with jitter** for 408/429/5xx and transient errors; only retry **idempotent** operations (or add preconditions like `ifGenerationMatch`); retry without backoff can cause cascading failure. Source: https://docs.cloud.google.com/storage/docs/retry-strategy
- **Quotas**: rate quotas (per time period, reset automatically) vs allocation quotas (resources held); set quota alerts; quota adjuster; request increases early (a paid support plan is not required). Source: https://docs.cloud.google.com/docs/quotas/overview

## Decision guide E - IaC and provisioning

| Need | Choice |
|---|---|
| Multi-cloud, big community, declarative IaC | **Terraform** (state in **Cloud Storage** remote backend; pin provider versions + commit `.terraform.lock.hcl`; modules; separate dirs `environments/dev|qa|prod`; small root modules - "don't include more than 100 resources (ideally a few dozen)" per state; use only default workspace; `prevent_destroy` for stateful resources) |
| Run Terraform as a managed Google service (state, logs, Cloud Build runner, preview) | **Infrastructure Manager** - the recommended replacement for **Deployment Manager** (Deployment Manager support discontinued 2026-04-01; new users blocked from 2026-06-30; max extended support ends 2027-03-31; turned down 2027-06-30; **DM Convert** converts DM configs to Terraform, then import into Infra Manager and abandon the DM deployment) |
| Manage cloud resources as Kubernetes objects (K8s teams, reconciliation loop, RBAC) | **Config Connector** |
| Configure software/OS on VMs | Ansible/Chef/Puppet, **VM Manager** (OS patch/config) |
| Enforce standard approved templates for teams | **Service Catalog** (see below) |
| Natural-language design of architectures, generate Terraform | Gemini Cloud Assist / Application Design Center (Code Assist Enterprise) |
IaC practices (WAF): declarative, version control (Git), review via PR, CI/CD apply, automated tests, labels enforced through Terraform, no manual console drift.

### Service catalog / provisioning (4.1)
- **Service Catalog** (formerly **Private Catalog**, renamed March 2022) lets admins create catalogs under an organization, curate approved solutions and share them at folder/project level; supports Terraform solutions (release notes: added Feb 2021, own service account option Aug 2024; rename confirmed by a Google blog editor's note, March 2022); no deprecation notice found as of 2026-11-09. The overview page lists only Deployment Manager templates and reference links as solution types (it does not mention Terraform), so rely on the release notes for Terraform and prefer **Terraform solutions** since Deployment Manager is being retired.
- Related provisioning governance: organization policies (restrict locations/products), Terraform modules/blueprints, Infrastructure Manager.
Sources: https://docs.cloud.google.com/service-catalog/docs/overview , https://docs.cloud.google.com/service-catalog/docs/release-notes , https://docs.cloud.google.com/deployment-manager/docs/deprecations

## Gemini Cloud Assist (5.1, 1.2)
AI assistant in the console/IDE/CLI. Design and build (Application Design Center, generate gcloud/kubectl/Terraform, IAM help), operate/troubleshoot (**investigations** - ingest logs, metrics, configs, test hypotheses, root cause; alert-triggered), optimize (cost analysis, FinOps hub insights, anomaly analysis). Currently listed as **Preview**; many features for all users, advanced ones (Application Design Center, cost anomaly analysis) require **Gemini Code Assist Enterprise**; creating, running or editing **investigations** has required a **Premium Support contract or access requested through the account team** since 2026-04-10, and the feature is still **Preview** (https://docs.cloud.google.com/cloud-assist/investigations); outputs can be plausible but wrong - validate. Source: https://docs.cloud.google.com/cloud-assist/overview

## Common traps
- Blue/green vs canary: blue/green = whole-environment switch (instant rollback, double capacity); canary = gradual % exposure.
- Cloud Run rollback is a traffic change to a prior revision, not a redeploy.
- Cloud Deploy does not build images (Cloud Build does); it delivers.
- Container Registry is shut down - answer Artifact Registry.
- API Gateway vs Apigee: need a developer portal/monetization/partner programs -> Apigee.
- Cloud Endpoints is not fully managed - you run ESPv2.
- gsutil: older answers say gsutil; current recommendation is `gcloud storage`.
- Storing Terraform state locally/in Git - wrong; GCS remote backend with versioning (and locking supported by the backend).
- Emulator = local test double; not a replacement for testing IAM/quotas in a real project.
- Retrying non-idempotent calls blindly or without jitter.
- Config Controller/Deployment Manager recommended for new IaC - Deployment Manager is being retired.

## Sources
- https://docs.cloud.google.com/api-gateway/docs/openapi-overview (supported OpenAPI versions, opened 2026-12-02)
- https://docs.cloud.google.com/cloud-assist/investigations (opened 2026-12-02)
(see inline links above, plus)
- https://docs.cloud.google.com/build/docs/overview , https://docs.cloud.google.com/deploy/docs/overview , https://docs.cloud.google.com/artifact-registry/docs/overview , https://docs.cloud.google.com/container-registry/docs/deprecations/container-registry-deprecation
- https://docs.cloud.google.com/docs/terraform/best-practices/general-style-structure , .../root-modules , https://docs.cloud.google.com/infrastructure-manager/docs/overview , https://docs.cloud.google.com/config-connector/docs/overview
- https://docs.cloud.google.com/shell/docs/how-cloud-shell-works , https://docs.cloud.google.com/code/docs , https://docs.cloud.google.com/storage/docs/gsutil
- https://docs.cloud.google.com/docs/authentication/application-default-credentials , /docs/authentication/api-keys , https://docs.cloud.google.com/apis/docs/client-libraries-explained
- https://docs.cloud.google.com/sdk/gcloud/reference/beta/emulators

## Open questions
- Resource-based CUD "terms up to six years" on current CUD page vs the classic 1/3-year; see cost note.
- Cloud Shell weekly usage quota page (docs.cloud.google.com/shell/docs/quotas) returned 404; the "50 hours/week" figure from memory is NOT asserted here.
- Kubernetes deployment details came from kubernetes.io (partially truncated read); `maxSurge`/`maxUnavailable` defaults are standard K8s defaults.
- Whether Cloud Deploy's canary supports "custom canary"/verify wasn't confirmed on the strategies page.
- Service Catalog's current solution types: overview lists Deployment Manager templates; release notes show Terraform support. No official successor announced - verify in console if tested.
