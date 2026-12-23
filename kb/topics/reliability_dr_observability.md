# Reliability, DR, and Observability

Exam sections: 1.1 (business continuity, observability), 1.2 (HA/failover, backup and recovery), 4.1 (root cause analysis, testing, disaster recovery), 4.2 (business continuity), 6.2 (observability: monitoring, logging, profiling, alerting), 6.4 (support), 6.5 (quality control), 6.6 (reliability: chaos, penetration, load testing).

## Decision guide A - DR pattern from RTO/RPO

Google's DR planning guide: RTO = how long the app can be offline; RPO = how much data (measured in time) you can lose. Smaller RTO/RPO = more cost + complexity. HA and DR overlap only partly (HA = keep agreed uptime; DR = recover after a disruption).

| Requirement in the question | Pattern | What runs in the DR location | Typical Google Cloud building blocks |
|---|---|---|---|
| RTO > ~1 day, rarely needed/low criticality data (compliance archives) | **Cold** (backup and restore / recreate) | Nothing; rebuild from IaC + restore backups | Backups in multi-regional Cloud Storage (tiered Nearline/Coldline/Archive), IaC (Terraform) to rebuild, Backup and DR Service |
| RTO ~ 1 hour to a day, RPO hours | **Warm** (pilot-light style) | Minimal always-on core (e.g., DB replica), rest scaled out during a disaster | Cross-region read replica / async replication, MIG templates scaled up on failover, minimal Spanner nodes |
| RTO minutes to near zero, RPO ~0 for critical customer-facing | **Hot** (active-active / active-passive full) | Full capacity running; automatic failover | Global external LB + multi-region backends, multi-region Spanner, multi-region/dual-region storage |

Source guidance: "RTO measured in minutes means designing an application which recovers automatically"; hot cross-region designs are complicated and expensive, "only a very small fraction of critical services warrant" them; RPO zero typically needs synchronous replication (mostly regional products - protect against zone, not region loss by default); zone-level automatic failover (LB + MIG, Cloud SQL HA) is cheap and simple. Limit RPO-zero requirements to the data that truly needs it.

Google's example tiers (DR guide): Tier 1 RTO/RPO ~0 for zone outage; Tier 2 region outage RTO 24 h / RPO 4 h (warm); Tier 3 region outage RTO 28 days (cold, rebuilt from backups in multi-regional Cloud Storage).

Data-DR facts (https://docs.cloud.google.com/architecture/dr-scenarios-for-data): RPO is bounded by backup/snapshot frequency and log shipping; RTO depends on restore method (mounting managed backups is faster than export/re-import); small RTO needs standby replica/warm standby/HA; BigQuery time travel ~7 days; Spanner PITR up to 7 days, backups up to one year; Cloud SQL PITR via automated backups + binary logs, cross-region replicas; tiered storage cuts backup cost (retrieval fees and minimum durations apply). On-prem to cloud DR: `gcloud storage rsync`/Storage Transfer for backups; standby replica in Google Cloud for tiny RTO/RPO.

Backup/recovery guidance: plan whole recovery (backup + restore + cleanup); unambiguous steps; more than one recovery path; know where backups live and who can restore (auditable); same permissions/encryption on recovered data; automate provisioning with IaC; test regularly.

## Decision guide B - deployment archetype (regional vs multi-regional)
(https://docs.cloud.google.com/architecture/deployment-archetypes)

| Archetype | Tolerates | Choose when |
|---|---|---|
| Zonal | Nothing (passive replica in another zone can restore) | Dev/test, no-HA apps, low-latency component links |
| Regional (>= 2 zones) | Zone failure | HA for one geography; data residency/sovereignty |
| Multi-regional | Region failure | Geographically dispersed users, low latency, DNS-routed regional LBs; costs: cross-region transfer/replication + complexity |
| Global (anycast LB, global resources) | Region failure | Worldwide users; fewer regional copies to manage |
| Hybrid / multicloud | Depends | On-prem DR, progressive migration; another cloud as DR |

## Decision guide C - SRE vocabulary

| Term | Meaning | Memory hook |
|---|---|---|
| **SLI** | Quantitative measure of service level (good events / valid events: success ratio, latency under threshold) | measurement |
| **SLO** | Target for an SLI over a window (e.g., 99.9% over 30 days); internal | target |
| **SLA** | Contract with consequences (refund/credit) if missed; looser than internal SLO (e.g., 99.9% SLA vs 99.95% SLO) | promise with penalty |
| **Error budget** | 100% - SLO = allowed unreliability; 99.9% over 30 days ~ 43 min of downtime; spend on releases/risk, freeze risky launches when exhausted | budget for change |
| **Toil** | Manual, repetitive, automatable, tactical, no lasting value, scales linearly with service; Google SRE target: < 50% of an SRE's time | automate it |
| **Blameless postmortem** | Written after predefined triggers (user-visible downtime, data loss, rollback, long resolution, monitoring failure); fix systems, not people; share widely | learn, don't blame |

SLO choice rules (SRE book): don't base on current performance; start loose and tighten; few SLOs; keep internal margin tighter than the SLA; avoid 100%. Measure user-centric SLIs as close to the user as possible. Dependencies' SLOs cap your own achievable availability.

Cloud Monitoring SLO monitoring: services (auto-detected for Cloud Service Mesh / Istio on GKE / App Engine, or custom); **request-based SLI** (good/total requests) vs **windows-based SLI** (good time windows); compliance period **calendar** (resets) vs **rolling** (1-30 days); error budget = (1 - goal) x eligible events; **burn-rate alerting** warns when budget is consumed too fast (alert before the SLO is breached). Source: https://docs.cloud.google.com/stackdriver/docs/solutions/slo-monitoring

## Decision guide D - testing for reliability (6.6)

| Goal | Practice | Notes |
|---|---|---|
| Does failover/recovery work? | **Chaos engineering / fault injection** (kill nodes, disable DB instances, simulate regional outage with firewall rules, misconfigured DNS/IAM) | Staging env mirroring prod preferred; if in prod have rollback + monitoring ready; escalate gradually; verify against RTO/RPO; repeat periodically and automate in CI/CD |
| Can restore from backup? | Data-loss recovery test | Restore into non-prod; check integrity + RTO + RPO; alert if backup interval > RPO |
| Does it hold under traffic? | **Load test** (expected peaks) and **stress test** (find breaking point) | Part of operational readiness; also test graceful degradation/overload |
| Is it secure? | **Penetration test** | Google does **not** require notifying Google to pen-test your own Google Cloud resources; you must follow the Acceptable Use Policy / Terms of Service and only affect your own projects (not other customers or Google infra); report discovered Google vulnerabilities via Vulnerability Reward Program. Source: https://support.google.com/cloud/answer/6262505 . (Apigee SaaS support asks for advance notice for stress/load/pen tests - product-specific: https://cloud.google.com/apigee/docs/support/service-requests/stress-load-req .) |
| Do releases stay safe? | Canary + SLO-gated rollout, rollback | See devops note |

## Decision guide E - observability product picker (6.2)

| Need | Product |
|---|---|
| Metrics, dashboards, alerting, uptime checks, SLOs | **Cloud Monitoring** |
| Log storage, search, routing | **Cloud Logging** (Logs Explorer for entries; **Log Analytics** (the current docs call it **Observability Analytics**; same feature, upgrade of a project-level, unlocked log bucket is irreversible) for SQL aggregation + joins with trace; linked BigQuery dataset) |
| Latency across services / which hop is slow | **Cloud Trace** (OpenTelemetry recommended; auto for Cloud Run, Cloud Run functions, App Engine; GCE/GKE need instrumentation) |
| Which function burns CPU/heap in production | **Cloud Profiler** (continuous, < 5% overhead per collection, commonly < 0.5% overall; Go, Java, Node.js, Python; profiles retained 30 days) |
| Group/aggregate application exceptions | **Error Reporting** |
| Collect VM logs/metrics/traces | **Ops Agent** (Compute Engine; Fluent Bit for logs + OpenTelemetry Collector for metrics/traces; not for GKE nodes, App Engine, Dataflow - managed services have their own collection; not supported on EC2/on-prem) |
| Prometheus metrics at scale, PromQL, Grafana | **Google Cloud Managed Service for Prometheus** (Monarch backend; managed collection recommended on Kubernetes; OTel Collector anywhere incl. Cloud Run; Ops Agent on VMs; 24 months retention at no extra storage cost; global queries) |
| Network latency paths | Network Intelligence Center |
| AI-assisted troubleshooting | Gemini Cloud Assist investigations (Preview; since 2026-04-10 only with Premium Support or account-team access: https://docs.cloud.google.com/cloud-assist/investigations) |

### Cloud Monitoring facts
- **Uptime checks**: public (internet-reachable or Google Cloud resources) or private (private network); HTTP/HTTPS/TCP; success = status 2xx by default + optional content match; need >= 3 check locations; default alert when >= 2 regions fail for >= 1 min; can warn on SSL certificate expiry (`time_until_ssl_cert_expires`); doesn't run JavaScript/load assets; public checks cannot run inside VPC Service Controls perimeters (private ones can).
- **Alerting policy condition types**: metric threshold, metric absence, forecasted metric value (forecast window 1 h-7 d), PromQL, log-based (fires on matching log entry), SQL-based (Preview). Notification channels (email, Slack, ...); document playbooks in the alert; use **snoozes** (not disabling) for planned windows; filter on monitored-resource labels.
- **Alerting strategy**: alert on symptoms users feel (SLO burn rate, error rate, latency), not causes (CPU); few high-signal pages; separate urgent from non-urgent channels; tune thresholds/durations to ignore transient self-healing issues; avoid alert fatigue.

### Cloud Logging facts
- Log Router per project/folder/org/billing account; **sinks** = one inclusion filter + optional exclusion filters; destinations: log bucket, BigQuery dataset, Cloud Storage bucket, Pub/Sub topic, another project. Sinks don't route entries received before they were created.
- **`_Required` bucket**: audit logs (Admin Activity, System Event, Access Transparency); **400 days**, not configurable, sink can't be changed. **`_Default` bucket**: everything else, **30 days** default; user-defined/`_Default` retention 1-3650 days (folder/org-level default not configurable). Retention beyond default costs. **Locked bucket**: irreversible; locks retention; set via gcloud/API (not console).
- **Exclusion filters** save storage but are applied after receipt so don't reduce `entries.write` quota usage.
- **Aggregated sinks** at org/folder level collect from children (intercepting vs non-intercepting).
- Pick destination: search/troubleshoot -> log bucket; SQL analytics -> Log Analytics (upgrade bucket; irreversible) or BigQuery; long-term cheap archive/compliance -> Cloud Storage (lifecycle classes); real-time stream to SIEM/other systems -> Pub/Sub.
- Bucket region can't change after creation. Log-based metrics (counter/distribution) turn logs into alertable metrics (concept; page not fetched).

## Common traps
- "Cold/warm/hot" confusion: warm = *some* components always running (e.g., DB replica); cold = nothing running. Don't pay for hot when RTO is 24 h.
- RPO zero with async cross-region replication - impossible; needs synchronous replication/multi-region Spanner.
- Backups in the same region as production do not meet a region-loss DR requirement.
- HA (multi-zone) is not DR for region failure.
- SLA = external contract; SLO = internal target (stricter). 100% SLO is wrong.
- Uptime check inside a VPC Service Controls perimeter: only private uptime checks.
- Ops Agent on GKE nodes - not supported/needed (managed collection).
- Exclusion filters don't stop the API quota use; `_Required` logs can't be excluded or retention-changed.
- Pen test "needs Google approval" - not required for your own resources.
- Postmortem naming the engineer at fault - violates blameless principle.

## Sources
- https://docs.cloud.google.com/architecture/dr-scenarios-planning-guide
- https://docs.cloud.google.com/architecture/disaster-recovery
- https://docs.cloud.google.com/architecture/dr-scenarios-for-data
- https://docs.cloud.google.com/architecture/deployment-archetypes
- https://sre.google/sre-book/service-level-objectives/ , https://sre.google/sre-book/eliminating-toil/ , https://sre.google/sre-book/postmortem-culture/
- https://cloud.google.com/blog/products/devops-sre/sre-fundamentals-slis-slas-and-slos
- https://docs.cloud.google.com/architecture/framework/reliability/* (see WAF note)
- https://support.google.com/cloud/answer/6262505 (pen-test policy)
- https://docs.cloud.google.com/monitoring/uptime-checks , /monitoring/alerts , /stackdriver/docs/solutions/slo-monitoring , /stackdriver/docs/managed-prometheus , /stackdriver/docs/solutions/agents/ops-agent
- https://docs.cloud.google.com/logging/docs/routing/overview , /logging/docs/buckets , /logging/quotas , /logging/docs/log-analytics
- https://docs.cloud.google.com/trace/docs/overview , /profiler/docs/about-profiler , /error-reporting/docs/

## Open questions
- Cloud Monitoring docs page states SLO targets "99.9% highest allowed" - this contradicts my memory of 99.999%; not asserted here. Verify in console if it matters.
- DR guide cold/warm/hot labels: the planning guide labels cold/warm/hot; the newer "disaster-recovery" page uses RTO bands instead. Both say the same thing; exam wording may use "pilot light" for warm.
- Log-based metrics page returned 404; behavior described from general knowledge only.
