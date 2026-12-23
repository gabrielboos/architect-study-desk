# Compliance, Data Residency, Audit Logging, Security Operations

Exam sections: 3.1 (security controls: auditing; shared responsibility), 3.2 (legislation/regulation, commercial data such as card data and PII, industry certifications such as SOC 2, audits incl. logs). Related: `iam_resource_hierarchy.md` (org policy, IAM), `data_security.md` (KMS, SDP, VPC-SC).

## 1. Decision guide

| Question says | Choose | Why |
|---|---|---|
| Regulated workload (FedRAMP Moderate/High, CJIS, IL2/4/5, ITAR, IRS 1075, HIPAA/HITRUST, Canada CGP) needing residency + personnel controls | **Assured Workloads** (control package on a **folder**) | Enforced via org policy constraints + support personnel/location controls |
| Data must stay in EU / a country | Assured Workloads regional data boundary (e.g. EU Data Boundary) and/or org policy `gcp.resourceLocations` | Residency guardrail; folder-level |
| Local trusted partner holds keys, justification and audit | **Sovereign Controls by Partners** | Partner-managed keys/justification/audits |
| Fully sovereign options | Google Cloud sovereign cloud: Data Boundary, Dedicated, Air-gapped, partner-operated (S3NS in France, T-Systems in Germany) | Page excerpt only; see Open questions |
| See *when Google staff* accessed our data | **Access Transparency** logs | Prerequisite for Access Approval |
| Require our approval before Google staff access | **Access Approval** (needs Access Transparency enabled; project/folder/org) | Auto-approval possible for time-sensitive outages (disabled for EUDB w/ Access Justifications and Sovereign Controls by Partners) |
| Approve/deny each use of our external key by reason | Key Access Justifications with Cloud EKM | |
| Who changed IAM / created VM? | Admin Activity audit logs (always on) | Can't be disabled |
| Who read this BigQuery table / bucket object? | **Data Access** audit logs - **disabled by default except BigQuery**; enable them | |
| Compliance requires tamper-proof, long retention of logs | Aggregated log sink (org/folder) to a **locked log bucket** (retention lock irreversible) or Cloud Storage bucket with retention policy / BigQuery | Locking prevents update/delete until retention met |
| Prevent project deletion removing locked bucket | Project **lien** | |
| Find misconfigurations/CIS/PCI/HIPAA benchmark drift | **Security Command Center Premium** (Security Health Analytics + compliance monitoring) | Standard tier doesn't include SHA for new activations |
| Detect threats from logs (e.g. leaked SA key used, brute force SSH) | **Event Threat Detection** (SCC Premium) | |
| Runtime attacks in GKE / malware in VMs | Container Threat Detection / VM Threat Detection (Premium) | |
| Scan public web app for XSS, mixed content, outdated libs | **Web Security Scanner** (App Engine, GCE, GKE; public URL/IP only) | Managed scans Premium; custom scans up to 15/project |
| Multicloud (AWS/Azure) posture + SOAR | SCC **Enterprise** (deprecated: shuts down 2027-05-21, orgs move to Premium) | Check current status in question |
| Get SOC 2 / ISO 27001 / FedRAMP evidence of Google's controls | **Compliance Reports Manager** (no cost, on demand; ISO certs, SOC reports, self-assessments) | |
| PHI on Google Cloud | Sign **BAA**; use only covered services; no PHI in labels/metadata/logs; disable non-covered services; avoid pre-GA with PHI | HHS has no HIPAA certification program |
| Card data (PCI DSS) | Use in-scope services; shared responsibility; reduce scope via tokenization and isolated CDE | Google is a PCI DSS service provider; customer owns config |
| GDPR: who is who | Customer = controller, Google = processor under Cloud Data Processing Addendum; SCCs for transfers (general knowledge from page outline) | |
| Children's data (COPPA) | Customer determines applicability, consent, collection; Google = service provider | page excerpt limited |
| "Shared fate" | Google helps via blueprints, secure-by-default, Risk Protection Program, Assured Workloads | vs shared responsibility |

## 2. Cloud Audit Logs
| Type | Default | Disable? | Stored in |
|---|---|---|---|
| Admin Activity | Always on | No | `_Required` bucket |
| System Event | Always on | No | `_Required` |
| Data Access | **Off** (except BigQuery) | Yes/configurable | `_Default` when enabled |
| Policy Denied | On | Can't disable; can exclude via exclusion filters | `_Default` |

- Retention: `_Required` **400 days**, not configurable; `_Default` **30 days** (project: configurable 1-3650 days; folder/org `_Default` fixed 30); user-defined 30 default, 1-3650 days. Shortening retention gives 7-day grace period.
- Longer retention for folder/org logs: create a sink to a bucket in a project.
- **Locking a bucket is irreversible**; locked retention can't be deleted until entries meet retention; console can't lock (gcloud `--locked` or API).
- **Sinks**: destinations log bucket, Cloud Storage, BigQuery, Pub/Sub, another project (one hop). Sink needs writer identity with destination role. **No backfill** of earlier entries. Aggregated sinks at org/folder include children.
- HIPAA guidance: export audit logs, restrict log access, keep PHI out of logs.

## 3. Security Command Center tiers (per service-tier comparison page)
| Feature | Standard | Premium | Enterprise (deprecated) |
|---|---|---|---|
| Security Health Analytics | no (legacy orgs subset) | yes | yes |
| Event Threat Detection | no | yes | yes |
| Container Threat Detection / VM Threat Detection | no | yes | yes |
| WSS managed scans, custom scans, extra OWASP detectors | no | yes | yes |
| Compliance monitoring (NIST, HIPAA, PCI-DSS, CIS) | no | yes | yes |
| CIEM | yes | yes | yes |
| Attack path simulation | no | yes (org-level activation) | yes |
| Multicloud (AWS, Azure) | no | no | yes |
| SOAR | no | no | yes |
ETD log sources: Cloud Audit Logs, Workspace logs (org-level), VPC flow, firewall, NAT, DNS, LB, IDS, GKE audit etc. Findings export via Pub/Sub; custom rules from templates.

## 4. Assured Workloads / residency / sovereignty
- Folder-based control packages; controls enforced via org policy and other features. Regulatory boundaries: CJIS, FedRAMP Moderate/High, HIPAA & HITRUST, IL2/IL4/IL5, ITAR, IRS Pub 1075, Canada CGP. Regional: EU, US, UK, Canada, Australia, Japan.
- **Assured Support** (needs Enhanced or Premium Support): support personnel meet location/background criteria; FedRAMP High: US-located personnel and subprocessors.
- Related: CMEK, EKM, key import, Access Approval, Access Transparency, Key Access Justifications, violation monitoring.
- Data residency alone (resource locations) doesn't cover personnel access or key control - combine with Assured Workloads + EKM + Access Approval for *sovereignty*.

## 5. Shared responsibility vs shared fate
IaaS: customer handles most (OS, network config, IAM, data); PaaS: Google takes more, customer keeps app-level controls, IAM, data; SaaS: Google owns most, customer manages access and data. Under every model customer is responsible for data classification, identity/access, and configuration. Compliance certifications from Google cover its infrastructure only; customer must configure services compliantly (HIPAA, PCI explicit).

## 6. Common traps
- Data Access logs are NOT on by default (except BigQuery) - "enable audit of reads" requires configuration, and they cost money.
- Admin Activity logs can't be turned off, even by Org Admin.
- Locked bucket is irreversible - don't lock without confirmed retention requirement.
- Access Approval requires Access Transparency; Access Transparency is a log, Access Approval is a gate.
- Assured Workloads is not a magic compliance certificate; customer still configures.
- BAA required before PHI; some services not covered; HHS has no HIPAA certification.
- Compliance Reports Manager provides reports, not controls.
- SCC Standard doesn't give threat detection or SHA (new activations).
- Residency != sovereignty: sovereignty adds key control, operator/personnel controls.

## Open questions
- Sovereign Cloud page fetch was truncated; offering names (Data Boundary, Dedicated, Air-gapped, partner-operated) are from the page outline only. Verify details before relying on them.
- COPPA, PCI DSS and GDPR pages returned truncated content; statements about controller/processor roles, SCCs, and COPPA customer duties are standard background, not confirmed excerpts.
- Admin Activity retention: logging quotas page didn't state it; the audit page states Admin Activity & System Event go to `_Required`, and the buckets table gives 400 days for `_Required`.
- SCC Enterprise shutdown date (2027-05-21) is from current docs; older practice material treats Enterprise as the top tier.
- FedRAMP/ISO 27001/SOC 2 specifics not fetched beyond Compliance Reports Manager.

## Sources
- https://docs.cloud.google.com/logging/docs/audit
- https://docs.cloud.google.com/logging/docs/buckets
- https://docs.cloud.google.com/logging/quotas
- https://docs.cloud.google.com/logging/docs/export/configure_export_v2
- https://docs.cloud.google.com/security-command-center/docs/security-command-center-overview
- https://docs.cloud.google.com/security-command-center/docs/service-tiers
- https://docs.cloud.google.com/security-command-center/docs/concepts-event-threat-detection-overview
- https://docs.cloud.google.com/security-command-center/docs/concepts-web-security-scanner-overview
- https://docs.cloud.google.com/assured-workloads/docs/overview
- https://docs.cloud.google.com/assured-workloads/access-approval/docs/overview
- https://docs.cloud.google.com/security/compliance/hipaa
- https://cloud.google.com/security/compliance/pci-dss
- https://cloud.google.com/security/compliance/coppa
- https://cloud.google.com/security/gdpr/resource-center
- https://cloud.google.com/security/compliance/compliance-reports-manager
- https://cloud.google.com/sovereign-cloud
- https://docs.cloud.google.com/architecture/framework/security/shared-responsibility-shared-fate
