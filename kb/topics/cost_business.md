# Cost Optimization and Business Processes

Exam sections: 1.1 (cost optimization, KPIs/ROI, workload disposition, business continuity), 1.5 (evolution of business needs, cloud-first design), 4.2 (stakeholders, change management, skills readiness, decision-making, customer success, CapEx/OpEx, business continuity), 6.4 (support of deployed solutions), 1.2/5.1 (Gemini Cloud Assist).

## Decision guide A - which discount / pricing model?

| Situation | Choose | Why / catch |
|---|---|---|
| Steady, predictable VM usage in one region, known machine shape | **Resource-based CUD** (Compute Engine: vCPU, memory, GPUs, Local SSD, sole-tenant nodes, licenses) | Commit to resources in a region; project-scoped or shared across billing account; discount varies by product (see pricing page) |
| Steady *spend* but shape/region changes (mix of Compute Engine, GKE, Cloud Run) | **Spend-based flexible CUD** - "Compute flexible commitments" ($/hour, 1 or 3 years, billing-account scope, applies across regions and eligible services) | Flexibility vs resource-based; you pay the commitment fee for the full term regardless of use |
| Gen-AI / Gemini and other offerings | **Flexible Savings Plans** ($/month; overage billed on-demand) | New naming on the CUD page |
| Managed data services (Cloud SQL, Spanner, BigQuery, Bigtable, AlloyDB, Memorystore, Dataflow, Firestore...) | **Service-specific spend-based CUDs** | Commit by product, regionally limited for some |
| Usage 25-100% of month, no upfront | **Sustained use discount (SUD)** - automatic | N1, M1/M2 up to 30%; N2/N2D/C2 up to 20%; usage already covered by CUDs, App Engine/Dataflow VMs and unlisted newer series (E2, N4, C3 not listed as eligible) get none; credits can't be carried over |
| Fault-tolerant batch, CI, analytics, rendering, stateless | **Spot VMs** (up to 91% off; preempted any time; shutdown period best-effort up to 30 s, plus an optional 120 s preemption notice you must set (default 0 s); no SLA; availability not guaranteed; no max runtime) | Not for stateful/critical serving; design for interruption; use MIG to recreate |
| Short batch/AI jobs needing guaranteed run window | **Flex-start** (waits up to 2 h for standalone VM, runs 10 min-7 days, discounted for some accelerators) | Between Spot and reservations |
| Need guaranteed capacity at a date | **Reservations** (future reservation, reservation-bound) | Pay for reserved period |
| Bursty/unpredictable | On-demand + autoscaling/serverless (scale to zero) | Don't commit |
Notes: "Backup for GKE, Cloud Run, GKE Autopilot" spend-based CUDs no longer sold for new commitments; recommendation is Compute flexible commitments. Sources: https://docs.cloud.google.com/docs/cuds , https://docs.cloud.google.com/compute/docs/sustained-use-discounts , https://docs.cloud.google.com/compute/docs/instances/spot , https://docs.cloud.google.com/compute/docs/instances/provisioning-models

## Decision guide B - cost visibility and control tools

| Need | Tool |
|---|---|
| Get alerted when spend nears a threshold | **Budget + alerts** (defaults 50/90/100% of actual; add forecast triggers; scope = billing account, projects, folders, services, one label). Alerts-only budgets **do not cap spending** |
| Automatically react to overspend (disable billing, scale down, Slack) | Budget **Pub/Sub notifications** + Cloud Run functions/automation (spend cap budgets exist but are narrow: one project + one eligible service per budget - e.g. Cloud Run, Cloud Run functions, Gemini API; paused for the rest of the month; enforcement not instant, persistent resources keep accruing; https://docs.cloud.google.com/billing/docs/how-to/budgets-spend-caps) |
| Slice spend by team/app/environment | **Labels** (consistent, enforced by Terraform/org policy) + billing export labels; separate projects/folders |
| Deep analysis, custom dashboards, anomaly queries | **Cloud Billing export to BigQuery** (standard usage cost incl. labels; detailed usage cost = resource-level; pricing; CUD metadata Preview). Export is **not retroactive** beyond limited backfill (US/EU multi-region datasets: back to start of previous month; regional datasets: from enable date) -> enable early |
| One screen of savings + score + recommendations | **FinOps hub** (optimization summary, FinOps score, potential savings, CUD optimization rate, top recommendations, potential wasted usage Preview, carbon footprint Preview) |
| Find idle/oversized resources and unused commitments | **Active Assist / Recommender** (cost, security, performance, manageability recommendations; IAM recommender; VM rightsizing, idle resources, unattended project, CUD recommendations via FinOps hub) - review before applying; keep rollback |
| Prevent runaway usage / limit blast radius | **Quotas** + quota alerts; **org policy** to restrict locations/products |
| Natural-language cost questions, anomaly root cause | **Gemini Cloud Assist** (cost insights; anomaly analysis needs Gemini Code Assist Enterprise; Preview. Root-cause **investigations** need a Premium Support contract or account-team access since 2026-04-10: https://docs.cloud.google.com/cloud-assist/investigations) |
| Estimate before building | **Pricing calculator**; include cost estimates in architecture blueprints |
Sources: https://docs.cloud.google.com/billing/docs/how-to/budgets , .../export-data-bigquery , .../finops-hub , https://docs.cloud.google.com/recommender/docs/whatis-activeassist , https://docs.cloud.google.com/architecture/framework/cost-optimization/*

## Cost levers by service type (WAF cost pillar)
- Compute: rightsize, autoscale (MIG/GKE/Cloud Run), custom machine types, Spot for non-critical, stop idle dev VMs, serverless for event-driven; GKE Autopilot/Cloud SQL/managed Spark reduce ops effort.
- Storage: lifecycle policies and colder classes (retrieval fees/minimum durations apply); delete unneeded data.
- Data: BigQuery partitioning/clustering, capacity commitments for steady load.
- Observability: sampling, retention by role, exclusion filters (storage cost only), delete unneeded data.
- Regions: cheapest may violate latency, residency, or sustainability goals - deliberate trade-off.
- Environments: prod = stability; dev/test = ephemeral and shared; sandboxes with spend limits.

## CapEx vs OpEx, TCO, FinOps
- **CapEx** = upfront purchase of hardware/data center (depreciated); **OpEx** = pay-as-you-go consumption. Cloud shifts spend toward OpEx (no big upfront; scale with demand). Committed use is still an OpEx-type commitment (fixed monthly commitment fee for term) - saves money but reduces flexibility.
- **TCO** includes hardware, facilities, power, licenses, people, downtime risk, opportunity cost - not only VM price. Migration "Assess" phase includes TCO calculation. Use unit economics (cost per transaction/customer) to tie spend to value (WAF).
- **FinOps** (WAF: "adopt FinOps") = collaboration of finance, business and engineering to make shared cost/value decisions: visibility -> allocation -> optimization -> governance; self-service optimization tools for teams; chargeback/showback via labels, projects, budgets.
- Cost vs agility: don't overprovision as a safety net - use SRE practices and DORA metrics; the cheapest option that meets SLOs wins.

## Support plans (6.4) - Cloud Customer Care
| Plan | P1 first meaningful response | Notes |
|---|---|---|
| **Standard** | Only a P2 target is documented: first meaningful response within 4 h, in local business hours (Mon-Fri); no 24/7 | Small to medium organizations needing help during local business hours (docs.cloud.google.com/support/docs/standard). Earlier note's "no P1 target / P3-P4 8 h" was unverified and is removed |
| **Enhanced** | 1 h (24/7 for high-impact priorities) | Medium-large orgs with production workloads; third-party technology support; Recommender; Cloud Support API; **Technical Account Advisor service** is a Value-Add Service (separate fee, 1-yr min) |
| **Premium** | 15 min | Priority/mission-critical enterprises; **Technical Account Manager included**; Operational Health Reviews; Event Management Service; training credits; third-party tech support |
Sources: https://docs.cloud.google.com/support/docs/enhanced , .../premium , https://cloud.google.com/support/standard (search result summary; Standard page itself not opened). Also Assured Support exists for regulated workloads (not verified here). Gemini Cloud Assist support handoff requires a support package.

## Business processes (4.2) - decision guide
> Source note: this part of the exam guide is general business/consulting practice; Google's own relevant source is the **Google Cloud Adoption Framework** and the WAF operational-excellence "continuously improve" principle. Items marked (general) are common professional practice, not quotes from Google docs.

| Topic | What the exam wants |
|---|---|
| **Cloud Adoption Framework** (Google whitepaper) | Four themes: **Learn** (upskilling programs, partner augmentation), **Lead** (leadership mandate, cross-functional teams, sponsorship, budgeting/governance), **Scale** (cloud-native services, automation), **Secure** (identity-centric multilayer security). Three maturity phases: **Tactical** (individual workloads, quick wins, cost reduction, short-term), **Strategic** (broader vision, efficiency, mid-term), **Transformational** (data/ML insights, IT as partner to the business, long-term). Source: https://services.google.com/fh/files/misc/google_cloud_adoption_framework_whitepaper.pdf |
| **Stakeholder management** (general) | Identify stakeholders, map interest/influence, align on business outcomes/KPIs, communicate in their language (CFO: TCO/ROI; CISO: risk; ops: runbooks), facilitate workshops, secure executive sponsorship, resolve conflicts through documented decision criteria |
| **Change management** (general + WAF) | Phased rollout/pilots, champions, training, communication plan, feedback loops, retrospectives (Start-Stop-Continue), minimize disruption; automation of change with IaC/CI-CD |
| **Skills readiness / team assessment** | Assess current skills vs target (Learn theme), certifications/training, hands-on labs, partners for gaps, choose managed services when team lacks ops skills ("existing skills" is a frequent tiebreaker) |
| **Decision-making** (general) | Document decision criteria and trade-offs (cost, risk, time, skills), architecture decision records, reversible vs irreversible decisions, proof of concept, WAF "document your architecture" |
| **Customer success management** | Ongoing partnership: onboarding, adoption metrics, health reviews (Premium: TAM + Operational Health Reviews), roadmap alignment, escalation; measure customer outcomes |
| **Business continuity** | Business continuity plan = people, process, tech to keep critical functions during disruption; DR is the technical recovery part; set RTO/RPO from business impact analysis; test the plan |
| **Success measurements** | KPIs (business outcomes: revenue, conversion, time-to-market) vs metrics (technical data: latency, utilization); ROI = (benefit - cost) / cost; TCO; SLO attainment; DORA; cost per unit |
| **Workload disposition** (1.1: build / buy / modify / deprecate) (general) | **Build** custom for differentiating capability; **Buy** (SaaS/COTS, "repurchase") for commodity capability; **Modify** (refactor/replatform/rehost/re-architect) existing apps to meet new needs; **Deprecate/retire** low-value or duplicate apps to save cost. Google's migration approaches: rehost, replatform, refactor, re-architect, rebuild (remove and replace), repurchase; phases assess -> plan -> deploy -> optimize (https://docs.cloud.google.com/architecture/migration-to-gcp-getting-started) |
| **Cloud-first design / future improvements** (1.5) | New workloads designed for cloud (managed, serverless, stateless, decoupled, IaC) rather than copy of on-prem; WAF applies to cloud-first, migrated, hybrid, multicloud; stay current with new services (e.g., adopt managed AI/Gemini features), revisit architecture as business needs evolve; design for change |
| **Observability as a business need** | Tie monitoring to business metrics and SLOs, not only infrastructure |

## Common traps
- "Budget will stop spending" - no; alerts-only budgets don't cap spend.
- Buying CUDs for spiky workloads (wasted commitment) - use autoscaling/on-demand; Spot for fault-tolerant only.
- Resource-based CUD for a workload that changes machine families/regions - spend-based flexible fits better.
- Assuming SUD applies to every machine family.
- Using Spot VMs for stateful critical database - wrong.
- Billing export enabled late - no full history.
- Treating CapEx -> OpEx as always cheaper - TCO/steady-state analysis decides; commitments reduce flexibility.
- Chargeback needs labels/projects - enforce labeling policy via IaC and org policy.
- TAM is a Premium Support feature; Enhanced offers a separately sold Technical Account Advisor service.
- In business questions, pick the answer that aligns to stated business goals/KPIs and includes stakeholder buy-in, pilots and training rather than a big-bang technical change.

## Sources
- https://docs.cloud.google.com/architecture/framework/cost-optimization (+ subpages)
- https://docs.cloud.google.com/docs/cuds , /compute/docs/sustained-use-discounts , /compute/docs/instances/spot , /compute/docs/instances/provisioning-models
- https://docs.cloud.google.com/billing/docs/how-to/budgets , /export-data-bigquery , /finops-hub
- https://docs.cloud.google.com/recommender/docs/whatis-activeassist
- https://docs.cloud.google.com/cloud-assist/overview
- https://docs.cloud.google.com/support/docs/enhanced , /support/docs/premium
- https://services.google.com/fh/files/misc/google_cloud_adoption_framework_whitepaper.pdf (read via local PDF text extraction)
- https://docs.cloud.google.com/architecture/migration-to-gcp-getting-started
- https://docs.cloud.google.com/docs/quotas/overview

## Open questions
- Resource-based CUD page says terms "up to six years" - classic exam knowledge is 1- or 3-year; confirm current terms in the console before asserting either on a test.
- CUD discount percentages not stated on the page; not asserted.
- Standard Support: only the P2 4 h target is documented on the page; P1/P3/P4 targets not asserted. Assured Support not verified.
- Service Catalog (formerly Private Catalog): no formal deprecation found; see devops note. Replacement for Deployment Manager is Infrastructure Manager.
- "Build/buy/modify/deprecate" and stakeholder/change-management frameworks are general practice, no Google doc found defining them.
- Cloud Adoption Framework: the whitepaper is dated; Google's newer adoption guidance (docs.cloud.google.com/docs/cloud-adoption-framework) returned 404.
