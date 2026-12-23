# IAM, Resource Hierarchy, Org Policy, Identity Federation, Secure Access

Exam sections: 3.1 (IAM, resource hierarchy, separation of duties, org policy, secure remote access incl. IAP, impersonation, Chrome Enterprise Premium, Workload Identity Federation). Related: `data_security.md` (KMS, VPC-SC, supply chain), `compliance_secops.md` (audit, SCC, Assured Workloads).

## 1. Decision guide (question says X -> choose Y)

| Question says | Choose | Why |
|---|---|---|
| Stop anyone in the org granting roles to personal Gmail / outside domains | Org policy `iam.allowedPolicyMemberDomains` (Domain Restricted Sharing) or managed `iam.managed.allowedPolicyMembers` | Limits who can be *granted* roles. Enforced by default on orgs created on/after 2024-05-03 with own domain only |
| Restrict where resources may be created (data residency) | Org policy `gcp.resourceLocations` | Preventive control, set at org/folder |
| Prevent creation of SA keys everywhere | Org policy `iam.disableServiceAccountKeyCreation` (managed: `iam.managed.disableServiceAccountKeyCreation`) | Preventive; combine with WIF / attached SAs |
| No external IPs on VMs | Org policy `compute.vmExternalIpAccess` (managed: `compute.managed.vmExternalIpAccess`) | |
| SSH access via IAM, no SSH key sprawl | OS Login (`roles/compute.osLogin`, `roles/compute.osAdminLogin` for sudo); enforce with `compute.requireOsLogin` | Permissions checked per login; revoking IAM revokes access; 2FA supported |
| All new resources must use CMEK | Org policy `gcp.restrictNonCmekServices`; limit key projects with `gcp.restrictCmekCryptoKeyProjects` | |
| Block a permission even if some role grants it, org-wide | IAM **deny policy** | Deny is evaluated before allow; cannot be overridden lower in hierarchy |
| Limit which resources a principal (e.g. SAs, a workforce pool) may ever access | **Principal Access Boundary (PAB)** | Bound to principal sets, can only block, not grant |
| Temporary / time-boxed / working-hours access | IAM Condition on `request.time` | |
| Grant role only on prod-tagged resources, or deny on `env=prod` | Resource Manager **tags** + IAM Conditions / deny / conditional org policy | Tags are IAM-controlled, inherited; labels are not usable in policy |
| App on GCE/Cloud Run/GKE needs Google API access | **Attached service account** (no keys); GKE: Workload Identity Federation for GKE | Short-lived tokens via metadata server |
| Human/CI needs to act as an SA | **Impersonation** (`roles/iam.serviceAccountTokenCreator`) - short-lived credentials, logs both principal and SA | Better than keys, better audit trail |
| Workload on AWS/Azure/on-prem/GitHub/GitLab calls GCP | **Workload Identity Federation** (workload identity pool + provider + attribute condition) | No SA keys. Prefer direct resource access; impersonation if API doesn't support federated principals |
| Employees live in Entra ID/Okta, want console access without syncing accounts | **Workforce Identity Federation** (OIDC/SAML) | No Cloud Identity accounts / GCDS needed |
| On-prem AD is source of truth, users need Google accounts | Cloud Identity + **Google Cloud Directory Sync** (one-way sync of users/groups, no passwords) + SAML SSO (e.g. AD FS) | AD keeps credentials & MFA |
| Admin SSH/RDP to VMs with no external IP | **IAP TCP forwarding** (`roles/iap.tunnelResourceAccessor` on the specific VM, plus OS Login `roles/compute.osLogin`; firewall ingress from `35.235.240.0/20`) | No bastion, no VPN, IAM-controlled |
| Internal web app should be reachable only by authenticated, authorised users, no VPN | **IAP for web** (`roles/iap.httpsResourceAccessor` = IAP-secured Web App User) | Application-level auth; must block direct backend access via firewall / Cloud Run ingress |
| Access conditioned on device posture / location / corporate network | **Chrome Enterprise Premium** (formerly BeyondCorp Enterprise) context-aware access, access levels from Access Context Manager | Used with IAP, VPC-SC, IAM conditions |
| Developers must not both create keys and use them (separation of duties) | Separate projects/roles/groups; e.g. KMS admin vs. key user, Autokey | |
| Grant to individuals vs groups | **Groups**, roles at lowest scope needed | Google best practice |

## 2. Resource hierarchy and IAM

- Hierarchy: **Organization -> Folders -> Projects -> resources**. Every resource except the org has exactly one parent. Folders and the org need Cloud Identity or Google Workspace.
- Allow, deny and org policies **flow down**; a resource's effective policy = its own + inherited ancestors'. Grant at the lowest scope that works; org-level grants only if needed across all projects.
- Child cannot take away a parent's deny (org-level deny can't be overridden at project level). A conditional binding cannot restrict an unconditional grant of the same role.
- Google Workspace super admin's main GCP duty is to assign **Organization Administrator** (separates Workspace admin from GCP admin).
- Project identifiers: project ID (user-chosen, unique), project number (auto, read-only), display name (mutable).
- **Role types**: Basic (Owner/Editor/Viewer legacy; also Admin/Writer/Reader) - avoid in production; **predefined** (Google-maintained, granular) - default choice; **custom** (up to 300 per org and 300 per project, created at org or project level, **not folder**; can only be granted within the org/project where created).
- Basic legacy roles, `allUsers`, `allAuthenticatedUsers` can't take IAM Conditions.
- Use the **IAM Recommender / Policy Simulator** to right-size roles; **Service Account User** role is dangerous (access to everything the SA can access).

### IAM Conditions
CEL expressions on allow-policy role bindings (also deny `denialCondition`, PAB bindings). Attributes: resource (type, name, service, tags), request (time/date, access levels via IAP, destination IP/port for IAP TCP, host/path for IAP web). Examples: expiring access, working hours, limit to one resource type, restrict which roles an admin can grant. Cloud Storage conditional bindings need uniform bucket-level access. Deny conditions only recognise resource tag functions.

### Deny policies
Deny rule = denied principals + denied permissions (+ optional condition + exception principals/permissions). IAM **checks deny before allow**. Attach at org/folder/project, inherited, up to 500 per resource.

### Principal Access Boundary (PAB)
Limits which **resources** a principal set is eligible to access, regardless of roles. Attaches to principal sets (workforce/workload pools, Workspace domains, projects/folders/orgs), not inherited. Can only block, never grant. Additive across policies; fail-closed; max 10 policies per principal set; bindings can condition only on `principal.type` / `principal.subject`.

### Resource Manager tags vs labels
Tags: key/value *resources*, IAM-controlled, inherited by children, usable in IAM allow/deny conditions and conditional org policy. Labels: metadata on a resource, not inherited, no policy support, used for billing filtering.

## 3. Organization Policy Service
- IAM = **who** can do something; Org Policy = **what** configurations are allowed on resources (constraints).
- One policy = one constraint, set on org/folder/project, inherited by descendants.
- Evaluation: child policy supersedes parent by default; `inheritFromParent=true` merges (for list constraints `DENY` always wins); boolean constraints don't merge; managed constraints don't merge; `RestoreDefault` resets.
- Kinds: legacy constraints, **managed** constraints (`*.managed.*`, Google-maintained, simulation support), **custom** constraints (CEL).
- **Dry-run** policies log violations (audit log) without blocking.
- Tag-conditional enforcement lets a constraint apply to only tagged resources.
- Common constraints: `iam.allowedPolicyMemberDomains`, `gcp.resourceLocations`, `iam.disableServiceAccountKeyCreation`, `compute.requireOsLogin`, `compute.vmExternalIpAccess`, `gcp.restrictNonCmekServices`, `gcp.restrictCmekCryptoKeyProjects`, `compute.skipDefaultNetworkCreation`, `cloudkms.allowedProtectionLevels`.
- Domain restricted sharing allowed values: org principal set or Workspace/Cloud Identity customer ID (`is:C0...`). Caveats: service agents/system accounts; `allUsers` only via custom constraints with tag exceptions; Cloud Run public services need Invoker IAM check disabled.

## 4. Service accounts (SAs)
Preference order (Google): (1) attached SA to the resource (VM, Cloud Run, GKE via WIF for GKE) -> (2) Workload Identity Federation for external workloads -> (3) impersonation for humans/pipelines -> (4) keys only if unavoidable.
- Keys: anyone holding the file can use it; no reliable way to tell who used it (attached SA and key log only the SA; impersonation logs both principal and SA). Prevent with org policy; ETD flags "Service Account Key Created" and "Leaked Service Account Key Used".
- Don't use default SAs; one dedicated SA per app; avoid domain-wide delegation; disable unused SAs before deleting (recreated SA with same name = new identity).
- Impersonation needs `iam.serviceAccounts.getAccessToken` (Service Account Token Creator role). Short-lived credentials via Service Account Credentials API; gcloud `--impersonate-service-account`.
- Credential Access Boundaries downscope tokens (Cloud Storage only).

## 5. Federation
| Feature | For | Notes |
|---|---|---|
| **Workload Identity Federation** | Non-Google workloads (AWS, Azure, on-prem AD, GitHub, GitLab, any OIDC/SAML 2.0, X.509 certs, K8s clusters, Terraform) | Workload identity pool (one per non-GCP environment) + provider; attribute mapping (`google.subject` required, CEL); **attribute condition** to block confused-deputy; STS exchanges credential for short-lived token. Direct resource access (recommended) vs SA impersonation (`roles/iam.workloadIdentityUser`) |
| **Workforce Identity Federation** | Humans from external IdP (Entra ID, Okta, AD FS) | No sync into Cloud Identity; workforce pool at org level; console access |
| **Workload Identity Federation for GKE** | Pods | Google-managed pool `PROJECT_ID.svc.id.goog`; principal `principal://.../subject/ns/NS/sa/KSA`; replaces node SA sharing and key files in Secrets; `hostNetwork: true` pods don't use it |
| Cloud Identity / Workspace + GCDS + SAML SSO | Human accounts mastered in AD | GCDS one-way; passwords not synced; user must be provisioned before SSO; OUs don't map to folders automatically |

## 6. Secure remote access
- **IAP TCP forwarding**: SSH 22 / RDP 3389 / other TCP to VMs without external IP; encrypted tunnel; least-privilege grant set for SSH: `roles/iap.tunnelResourceAccessor` on the **specific VM** (optionally with an IAM Condition / access level) + OS Login `roles/compute.osLogin` (`roles/compute.osAdminLogin` only if sudo is needed; project or instance level) + `roles/iam.serviceAccountUser` on the **VM's service account only** if it has one. The IAP how-to page lists `roles/compute.instanceAdmin.v1` at project level for "SSH access"; that role can also create, delete and modify VMs, so treat it as over-broad when an answer offers the OS Login roles; firewall ingress from `35.235.240.0/20` (IPv6 `2600:2d00:1:7::/64`).
- **IAP for web**: central authorisation layer for HTTPS apps (Cloud Run, App Engine, GCE, GKE, on-prem). Auth via Google account, Workforce Identity Federation or Identity Platform. Role: IAP-secured Web App User. **Bypass risk**: block direct access to backends (firewall; disable run.app URL / ingress controls); do not enable IAP on both LB and Cloud Run service.
- **Access Context Manager (ACM)**: access policy (org-wide container; scoped policies for folders/projects), **access levels** (basic = attribute conditions ANDed/ORed: IP CIDR, device policy via Endpoint Verification, members; custom = CEL). ACM doesn't enforce - VPC-SC, IAP, IAM Conditions, Workspace CAA enforce.
- **Chrome Enterprise Premium**: context-aware access (identity, device posture, location), DLP in Chrome (copy/paste/download/print), phishing/malware protection.
- **OS Login**: IAM-based SSH, ignores metadata SSH keys when enabled, audit logs, 2FA.

## 7. Common traps
- "Org policy" to give someone access - wrong; org policy restricts config, IAM grants access.
- Deny policy vs PAB: deny = blocks *permissions* for principals; PAB = blocks *resources* a principal set can access. Neither grants.
- Using Owner/Editor "for simplicity" - violates least privilege; pick predefined/custom roles.
- Custom roles can't be created at folder level.
- Storing SA keys in Secret Manager/KMS is still a key; the right answer is usually remove keys.
- WIF without attribute condition -> any identity from that IdP (e.g. any AWS account/any GitHub repo) could authenticate. Restrict by condition.
- IAP for web protects only if the backend can't be reached around IAP.
- GCDS syncs from AD to Google, never the other way, and never passwords.
- Labels can't be used in IAM Conditions; **tags** can.

## Open questions
- The Resource Hierarchy page fetched did not explicitly state "allow policies are the union of inherited and direct" or the Resource Manager tag inheritance details; the "additive inheritance" statement relies on IAM deny/conditions docs wording plus standard exam knowledge.
- "Chrome Enterprise Premium (formerly BeyondCorp Enterprise)" rename is stated in CONTRIBUTING.md; the Chrome Enterprise Premium overview page itself did not mention the former name.
- IAP-secured Web App User role id (`roles/iap.httpsResourceAccessor`) is from general knowledge, not from a page I opened.
- Tag-based conditional org policy and org-policy role name (`roles/orgpolicy.policyAdmin`) were not confirmed on the pages fetched.

## Sources
- https://docs.cloud.google.com/iap/docs/using-tcp-forwarding (re-checked 2026-12-02: role table, per-VM grant, 35.235.240.0/20)
- https://docs.cloud.google.com/compute/docs/oslogin/set-up-oslogin (re-checked 2026-12-02: OS Login role table and grant levels)
- https://docs.cloud.google.com/resource-manager/docs/cloud-platform-resource-hierarchy
- https://docs.cloud.google.com/iam/docs/roles-overview
- https://docs.cloud.google.com/iam/docs/using-iam-securely
- https://docs.cloud.google.com/iam/docs/conditions-overview
- https://docs.cloud.google.com/iam/docs/deny-overview
- https://docs.cloud.google.com/iam/docs/principal-access-boundary-policies
- https://docs.cloud.google.com/resource-manager/docs/tags/tags-overview
- https://docs.cloud.google.com/resource-manager/docs/organization-policy/overview
- https://docs.cloud.google.com/resource-manager/docs/organization-policy/understanding-hierarchy
- https://docs.cloud.google.com/resource-manager/docs/organization-policy/org-policy-constraints
- https://docs.cloud.google.com/resource-manager/docs/organization-policy/restricting-domains
- https://docs.cloud.google.com/iam/docs/best-practices-for-using-and-managing-service-accounts
- https://docs.cloud.google.com/iam/docs/impersonating-service-accounts
- https://docs.cloud.google.com/iam/docs/workload-identity-federation
- https://docs.cloud.google.com/iam/docs/workforce-identity-federation
- https://docs.cloud.google.com/kubernetes-engine/docs/concepts/workload-identity
- https://docs.cloud.google.com/architecture/identity/federating-gcp-with-active-directory-introduction
- https://docs.cloud.google.com/iap/docs/concepts-overview
- https://docs.cloud.google.com/iap/docs/using-tcp-forwarding
- https://docs.cloud.google.com/access-context-manager/docs/overview
- https://docs.cloud.google.com/chrome-enterprise-premium/docs/overview
- https://docs.cloud.google.com/compute/docs/oslogin
