# Google Cloud Well-Architected Framework (WAF)

Exam sections: 1.2 (WAF familiarity, HA/failover, scalability, performance), 1.1 (cost optimization, business continuity, observability), 1.5 (cloud-first design), 4.2 (cost/resource optimization), 6.1 (operational excellence pillar), plus the guide preamble ("pillars are woven throughout the exam").

Framework home: https://docs.cloud.google.com/architecture/framework (old cloud.google.com/architecture/framework URLs 301-redirect here). Six pillars + two cross-pillar perspectives (AI and ML; Financial services). The recommendations apply to cloud-first workloads, migrated workloads, hybrid, and multicloud.

## Decision guide: "the question says X -> think pillar Y"

| Question wording | Pillar | Typical right answer |
|---|---|---|
| "deploy, monitor, automate, reduce manual work, incident response, postmortem" | Operational excellence | IaC + CI/CD, SLOs, blameless postmortem, runbooks, automation |
| "protect data, least privilege, shift-left, zero trust, compliance" | Security, privacy, compliance | Security by design, zero trust, org policy, CMEK, scan in CI |
| "survive zone/region failure, RTO/RPO, graceful degradation, error budget" | Reliability | Redundancy across failure domains, SLOs from user experience, tested recovery |
| "reduce spend, showback, budgets, rightsizing, commitments" | Cost optimization | Align spend to business value, labels, budgets, CUDs/Spot, FinOps |
| "latency, throughput, scale for peak, bottleneck" | Performance optimization | Define requirements early, elasticity/autoscaling, modular/stateless design, monitor + profile |
| "carbon, low-carbon region, energy" | Sustainability | Low-carbon regions, right-size, lifecycle/delete data, efficient software |
| "prefer less to operate" | Cross-pillar system design | Managed/serverless services, stateless, decoupled |

Exam heuristic: when two options both "work", Google-recommended answers favor managed services, automation (IaC/CI-CD), design for failure, measuring user-facing SLIs, blameless culture, and least privilege. Trade-offs between pillars (cost vs reliability vs performance) are decided by the stated business requirement; reliability "just reliable enough for user happiness" - 100% is the wrong target.

## Cross-pillar "system design" core principles
(https://docs.cloud.google.com/architecture/framework/system-design)
1. **Design for change** - small frequent changes, fast feedback; DORA metrics track speed/safety of delivery.
2. **Document your architecture** - current docs, design decisions and change history.
3. **Simplify and use fully managed services** - avoid over-engineering; start with a minimum viable product.
4. **Decouple your architecture** - independent components -> independent upgrades, per-subsystem reliability goals, targeted security, finer cost/perf control.
5. **Use a stateless architecture** - state in shared storage/cache; easier to scale, restart, recover.

## Pillar 1 - Operational excellence (exam section 6.1 targets this pillar)
Five core principles (https://docs.cloud.google.com/architecture/framework/operational-excellence):

| Principle | Key recommendations |
|---|---|
| **Ensure operational readiness and performance using CloudOps** | Define SLOs (SMART; e.g., 99.9%) and SLAs; comprehensive observability (Cloud Monitoring/Logging + system and business metrics) with early alerts; performance and load tests (realistic load + stress tests to find limits); capacity planning (know hard limits, request quota increases early, forecast demand, don't pin to one machine type, reserve scarce hardware, plan secondary-region capacity for DR, autoscale on CPU/memory/queue depth with MIGs); continuous tuning (caching, indexing, profiling) |
| **Manage incidents and problems** | Defined incident roles (commander, communicator, investigators), channels, escalation paths and runbooks/playbooks; centralize incident management in one system integrated with monitoring/ticketing; blameless post-incident reviews (timeline, root cause, corrective actions); knowledge base; automate incident response (alerting, diagnostics, rollback/isolation) |
| **Manage and optimize cloud resources** | Right-size (Cloud Monitoring + Recommender); autoscale (MIG, GKE CA/HPA/VPA/NAP, Cloud Run); use discounts (CUD, SUD, Spot); track usage and costs with labels/tags; cost allocation, chargeback, budgets + alerts |
| **Automate and manage change** | IaC (Terraform); version control for IaC; CI/CD pipelines (Cloud Build, Cloud Deploy; blue-green, traffic splitting, rollback); configuration management (Puppet/Chef/Ansible/VM Manager); automated testing (unit, integration, end-to-end) with defined strategy and pass/fail criteria |
| **Continuously improve and innovate** | Culture of learning/blameless; regular retrospectives (Start-Stop-Continue); stay current on cloud tech, certifications and training; collect feedback; measure with KPIs + metrics, dashboards (Cloud Monitoring, BigQuery) |

## Pillar 2 - Security, privacy, and compliance
Seven principles: (1) security by design (secure components, defense in depth, hardened/attested infra, encrypt at rest/in transit, CMEK/EKM, Confidential Computing for data in use), (2) zero trust (verify continuously), (3) shift-left security (controls early in SDLC), (4) preemptive cyber defense (threat intel), (5) use AI securely and responsibly, (6) use AI for security, (7) meet regulatory, compliance and privacy needs.
Sources: https://docs.cloud.google.com/architecture/framework/security , .../security/implement-security-by-design . Details belong to the Security notes (stay in lane).

## Pillar 3 - Reliability
Nine principles (https://docs.cloud.google.com/architecture/framework/reliability):
1. **Define reliability based on user-experience goals** - SLIs on what users feel (success ratio, latency, error rate), measured as close to the user as possible (browser > load balancer > frontend); CPU/crashed-task metrics alone mislead; use Cloud Trace for user-journey bottlenecks.
2. **Set realistic targets** - don't aim for 100%; error budget = 100% - target and funds risk/innovation; stricter goals for critical components; cost-benefit analysis; set RTO/RPO as part of DR.
3. **Build highly available systems through resource redundancy** - eliminate single points of failure; redundancy across zones and regions; map failure domains; automatic failover with load balancers + health checks; test zone/region failure.
4. **Take advantage of horizontal scalability** - scale out not up; managed services (MIGs, Cloud Run), modular, stateless.
5. **Detect potential failures by using observability** - Cloud Monitoring/Logging metrics, proactive troubleshooting, prioritize alerts to avoid alert fatigue.
6. **Design for graceful degradation** - throttle, shed load early at the frontend, handle partial errors/retries, test overload (Apigee can rate-limit).
7. **Test recovery from failures** - chaos engineering/fault injection, in a staging env mirroring prod (or prod with rollback ready), verify against RTO/RPO, repeat (e.g., quarterly) and add to CI/CD.
8. **Test recovery from data loss** - judge by data integrity + RTO + RPO; restore backups into non-prod regularly; backup frequency <= RPO; alert when backup interval exceeds RPO; Backup and DR Service; replicate across regions.
9. **Conduct thorough postmortems** - predefined triggers, blameless, audience-focused, share widely.

## Pillar 4 - Cost optimization
Four principles (https://docs.cloud.google.com/architecture/framework/cost-optimization):
1. **Align cloud spending with business value** - managed/serverless, balance cost vs agility (DORA, SRE), self-service optimization, FinOps, think TCO/unit economics.
2. **Foster a culture of cost awareness** - cost visibility for everyone, consistent costing method, learn how each resource is billed, include cost in architecture blueprints, consistent **labels** (enforce via Terraform), reports/alerts/anomaly detection, FinOps hub or BigQuery dashboards.
3. **Optimize resource usage** - match resources to environment (prod = stability, dev = ephemeral/cheap), to workload (Spot for non-critical, serverless for event-driven), choose regions deliberately, use built-in features (autoscaling, custom machine types, lifecycle, BigQuery partitioning), share non-prod infra, reference architectures, **org policies to restrict products/locations**, budgets, quotas, quota alerts.
4. **Optimize continuously** - track business metrics (not just CPU), find waste with utilization + Active Assist, balance logging/tracing depth vs cost (sampling, retention by role), smart alerting.

## Pillar 5 - Performance optimization
Four principles (https://docs.cloud.google.com/architecture/framework/performance-optimization):
1. **Plan resource allocation** - define performance requirements early per layer; plan for growth; region placement vs latency/data-locality; manage quotas; load test to find breaking points; monitor, Active Assist.
2. **Take advantage of elasticity** - manual scale-up before known peaks; autoscaling for surprises (CPU, LB capacity, latency, custom metrics); predictive autoscaling (Compute Engine); serverless (Cloud Run, BigQuery, Spanner, Pub/Sub) scale to zero; GKE Autopilot; scale components independently.
3. **Promote modular design** - loose coupling, concurrency/parallelism, balanced allocation, well-defined interfaces (APIs/queues), stateless; weigh modularity vs added latency.
4. **Continuously monitor and improve performance** - measurable SMART goals tied to business; logs/traces/metrics/alerts + profiling; Network Intelligence Center for latency paths; HEART framework (Happiness, Engagement, Adoption, Retention, Task success) for UX.

## Pillar 6 - Sustainability
Eight principles (https://docs.cloud.google.com/architecture/framework/sustainability): low-carbon-energy regions; optimize AI/ML for energy efficiency; optimize resource usage (right-size, autoscale, remove idle); energy-efficient software; optimize data/storage (lifecycle, delete/archive); continuously measure and improve; culture of sustainability; align with industry guidelines. (FinOps hub also has a Carbon footprint dashboard - Preview.)
Note: the principle descriptions on the sustainability landing page are terse; the one-line meanings above are the page's titles with obvious meaning - subpages not individually verified.

## Perspectives
- **AI and ML perspective** - AI-specific recommendations for each of the pillars (operational excellence, security, reliability, cost, performance).
- **Financial services (FS) perspective** - recommendations for banks, payments, insurers; keep consistent security/reliability/resilience across cloud and on-prem; applies to cloud, hybrid, multicloud.

## Common traps
- "Aim for 99.999% on everything" - wrong; the WAF says set realistic, tiered targets; error budget enables change velocity.
- Measuring reliability with server CPU/crash counts - wrong; use user-centric SLIs.
- Putting blame on the engineer in a postmortem - wrong; blameless, fix systems.
- Treating DR test as one-off - wrong; test regularly and after changes; automate in CI/CD.
- Manual console changes for "quick fixes" - against IaC/automate-change principle.
- Picking the cheapest region ignoring latency/data residency/sustainability - trade-off must be deliberate.
- Giving every team separate everything in non-prod: WAF says share non-prod infra where safe; keep prod separate.

## Sources
- https://docs.cloud.google.com/architecture/framework
- https://docs.cloud.google.com/docs/get-started/well-architected-framework
- https://docs.cloud.google.com/architecture/framework/system-design
- https://docs.cloud.google.com/architecture/framework/operational-excellence (+ /manage-incidents-and-problems, /automate-and-manage-change, /manage-and-optimize-cloud-resources, /continuously-improve-and-innovate, /operational-readiness-and-performance-using-cloudops)
- https://docs.cloud.google.com/architecture/framework/reliability (+ /define-reliability-based-on-user-experience-goals, /set-targets, /build-highly-available-systems, /horizontal-scalability, /graceful-degradation, /perform-testing-for-recovery-from-failures, /perform-testing-for-recovery-from-data-loss, /conduct-postmortems, /observability)
- https://docs.cloud.google.com/architecture/framework/cost-optimization (+ /align-cloud-spending-business-value, /foster-culture-cost-awareness, /optimize-resource-usage, /optimize-continuously)
- https://docs.cloud.google.com/architecture/framework/performance-optimization (+ /plan-resource-allocation, /elasticity, /promote-modular-design, /continuously-monitor-and-improve-performance)
- https://docs.cloud.google.com/architecture/framework/security , .../sustainability , .../perspectives/ai-ml , .../perspectives/fsi

## Open questions
- Sustainability subpages (e.g., region carbon data / Carbon Footprint) returned 404 on the guessed URL; only the principle titles are confirmed.
- AI/ML perspective per-pillar recommendations were not read (landing page only).
