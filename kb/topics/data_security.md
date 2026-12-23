# Data Security: Encryption, KMS, Secrets, SDP, VPC Service Controls, Supply Chain, AI Security

Exam sections: 3.1 (data security, key management/CMEK, VPC Service Controls, software supply chain, securing AI), 3.2 (PII/PCI handling). Related: `iam_resource_hierarchy.md`, `compliance_secops.md`.

## 1. Decision guide

| Question says | Choose | Why |
|---|---|---|
| Encrypt at rest, no special requirement | Default Google encryption | Always on, AES-256 DEKs wrapped by KEKs in Keystore, free, no action |
| Customer must control key lifecycle (rotate, disable, destroy), audit key use | **CMEK** (Cloud KMS) | Customer-owned keys; org policy can require it |
| CMEK but minimal operational overhead / devs shouldn't pre-create keys | **Cloud KMS Autokey** | Creates key rings, keys (HSM), SAs on demand during resource creation |
| FIPS 140-2 Level 3 hardware-protected keys | **Cloud HSM** (protection level HSM) | Google-managed HSM clusters; front-ended by Cloud KMS |
| Key material must stay outside Google, regulator/contract says so | **Cloud EKM** (Fortanix, Futurex, Thales) + Key Access Justifications | Key never leaves external manager; availability depends on it |
| Customer supplies raw key per request | CSEK (Compute Engine disks: **deprecated** - use CMEK) | Lose key = lose data |
| Data must be protected while *in use* (memory) | **Confidential Computing** (Confidential VMs, Confidential GKE nodes) | Hardware TEE: AMD SEV/SEV-SNP, Intel TDX, NVIDIA GPUs |
| Multiple parties analyse combined sensitive data without exposing it | **Confidential Space** | Attested workload, each party keeps data ownership |
| Store API keys, passwords, certs for apps | **Secret Manager** | Versions, IAM, audit, CMEK, rotation; not env vars / code / images |
| Find PII in buckets/BigQuery at scale | **Sensitive Data Protection** discovery (data profiles) | Org/folder/project profiling |
| Exact location of each match | SDP **inspection** job / `content.inspect` | infoTypes |
| Remove/obscure PII but keep analytics joins | **De-identification**: tokenization (deterministic encryption or FPE) | Preserves referential integrity; reversible with key |
| Irreversible, need joins | Crypto hash / bucketing / masking / redaction | Not reversible |
| Keep date sequence without real dates | Date shifting | Not reversible, preserves order/duration |
| Reduce PCI scope | Tokenize PANs (SDP FPE/deterministic) so downstream systems never see card numbers; isolate CDE in own projects/perimeter | |
| Stop exfiltration of BigQuery/GCS data even with stolen creds or mistaken IAM | **VPC Service Controls** perimeter | Context-based; complements IAM |
| Roll out VPC-SC safely | **Dry-run mode** first, then enforce | Logs would-be violations |
| Two perimeters must talk | Ingress/egress rules (preferred); perimeter bridge is legacy-ish, bidirectional | Google recommends rules for granularity |
| Only deploy signed/verified container images | **Binary Authorization** (+ attestors, Cloud Build provenance) | GKE, Cloud Run, GDC, Cloud Service Mesh |
| Find CVEs in images | **Artifact Analysis** (scan on push to Artifact Registry, continuous updates) | Findings also aggregated in SCC |
| Trusted OSS dependencies with provenance/SBOM | **Assured Open Source Software** | Google-built, SLSA L3, SBOM (SPDX), VEX |
| Screen prompts/responses for injection, jailbreak, PII, harmful content | **Model Armor** | Templates + floor settings; inspect-only or inspect-and-block |
| Protect PII in LLM prompts/training data | SDP inspect/de-identify (also via Model Armor advanced SDP templates) | |

## 2. Encryption and Cloud KMS facts
- Default at rest: data chunked, each chunk own DEK (AES-256), DEKs wrapped by KEKs (Keystore), KEKs rotated automatically; customer has no control over Google-owned default keys. Envelope encryption = wrapping DEKs with KEKs.
- **Protection levels**: Software (FIPS 140-3 L1, all locations), HSM (FIPS 140-2 L3; $/key-version/month higher), External/EKM (FIPS 140-2 L2 or L3 depending on provider, higher still; symmetric supported for CMEK).
- **Rotation**: symmetric keys -> automatic rotation schedule is supported (recommended); asymmetric keys -> NOT auto-rotated by Cloud KMS (new version needs public-key distribution), rotate manually. Imported and EKM key rotation behaviour: not verified from the key-rotation page (see Open questions).
- **Destroy**: key version destroy schedule default **30 days** (configurable; org policy can enforce minimum); restorable during window (restored version is disabled); after destruction data is "crypto-shredded". Key rings can't be moved between locations; key names can't be reused after deletion.
- **Location rule for CMEK**: key location must match the service's resource location (e.g., Cloud HSM key locations must exactly match). Cloud HSM message size 8 KiB vs 64 KiB for software.
- **EKM**: Google doesn't cache the external key; every operation needs both the Cloud KMS EKM key version and the external key; if external key unavailable -> `FAILED_PRECONDITION`. Via VPC (`EXTERNAL_VPC`) can be coordinated (Cloud KMS creates/rotates/destroys in EKM); via internet is manually managed and less reliable. Key Access Justifications gives a reason code per request that partner policy can allow/deny.
- **Autokey**: HSM keys; enabled on a folder; key stored in dedicated key project (needs org with folder) or same project; developers need only minimal permission to request keys; default rotation period is one year and a Cloud KMS admin can change it after creation; use plain CMEK if you need a protection level other than HSM.
- **CSEK**: customer-supplied 256-bit base64 key; Google doesn't store it; only new persistent disks, no local SSD; snapshots always full; recommend CMEK instead.
- Org policy: `gcp.restrictNonCmekServices`, `gcp.restrictCmekCryptoKeyProjects`, `cloudkms.allowedProtectionLevels`.

## 3. Secret Manager
Secrets with versions (pin, disable, destroy, aliases, roll back), IAM + conditions (separate accessing/managing/auditing/rotating duties), CMEK (generated or imported), TLS in transit / AES-256 at rest, **global** secrets vs **regional** secrets (data residency), automatic vs user-managed replication, audit history. Parameter Manager for app config.

## 4. Sensitive Data Protection (formerly Cloud DLP)
- Services: **discovery** (data profiles at scale), **inspection** (jobs for BigQuery/Cloud Storage/Datastore, hybrid jobs, synchronous `content.inspect`), **de-identification** (`content.deidentify`; image redaction `image.redact`), **risk analysis** (k-anonymity etc. on BigQuery).
- Transformations: reversible = deterministic encryption (AES-SIV; any input type; same input -> same token), **FPE-FFX** (keeps length/format; limited alphabet 2-95 chars; can be slow); irreversible = crypto hash, redaction, replacement, masking, bucketing, time extraction; date shifting (irreversible, preserves sequence). Only reversible ones work with `content.reidentify`.
- Event Threat Detection can use SDP metadata to raise severity.

## 5. Confidential Computing
Confidential VMs encrypt memory with keys held in hardware the hypervisor can't access (TEE). Tech: AMD SEV (live migration on N2D/C3D), SEV-SNP (protects against hypervisor attacks), Intel TDX, NVIDIA confidential GPUs (AI/ML). Attestation via vTPM / AMD secure processor. Overhead negligible to minimal. Confidential GKE nodes require Confidential VM for all nodes.

## 6. VPC Service Controls
- Perimeter around Google-managed services (Cloud Storage, BigQuery...) to reduce exfiltration; free communication inside, blocked across by default. Covers internet -> API, VM -> API, service-to-service. **Does not** block third-party internet services. **Doesn't replace IAM** (use both). Metadata (e.g. bucket names) not fully covered.
- **Access levels** (Access Context Manager) let internet requests in by IP/device/geo; **ingress rules** (outside -> inside by identity/network), **egress rules** (inside -> outside resources); **bridges** connect projects across perimeters bidirectionally (rules preferred); **dry run** to monitor before enforcing (honeypot perimeters possible).
- Hybrid: on-prem via authorised VPN/Interconnect + Private Google Access can be inside; private-IP VMs inside can't reach managed resources outside.
- Unsupported services: run outside perimeters, allow via access levels if needed. Policies org-wide or **scoped** (folder/project).

## 7. Software supply chain
- **Artifact Registry + Artifact Analysis** (formerly Container Analysis): auto-scan on push, language packages, continuous update as new CVEs found, on-demand scan (results 48 h), findings in SCC, notes/occurrences metadata used by Binary Authorization.
- **Binary Authorization**: policy + attestors verify signed attestations by image digest at deploy; blocks non-compliant and logs to Cloud Audit Logs; continuous validation (preview) re-checks running Pods. Build verification: Cloud Build provenance.
- **Cloud Build provenance**: SLSA L3 assurance (v0.1 and v1.0), signed, stored in Artifact Registry; need `images` field (no manual docker push); `requestedVerifyOption: VERIFIED` fails build if no provenance; verify with `slsa-verifier`.
- **Assured OSS**: Google-built packages in Artifact Registry (Python, Go, Java free; NPM premium needs SCC Premium/Enterprise), SLSA L3, SBOM, VEX.

## 8. Securing AI (brief)
- **Model Armor**: screens prompts and responses: prompt injection, jailbreak, malicious URLs (256/prompt), PII/secrets (basic or SDP templates), responsible-AI categories, CSAM. Templates (separate for input vs output), **floor settings** (org-wide minimum), inspect-only vs inspect-and-block. Works for AI on Google Cloud or other clouds. Limits: each prompt independent (no conversation history), no audio/video.
- Use SDP to find/de-identify PII before training; CMEK on model/data stores; VPC-SC around Vertex AI/Agent Platform and BigQuery; IAM least privilege on endpoints/service accounts; Confidential GPUs for protected inference.

## 9. Common traps
- CMEK != customer holds key outside Google; that is EKM.
- EKM adds availability dependency; for low tolerance use Cloud HSM or EKM via VPC.
- Cloud HSM is not available in every multi-region; CMEK key location must match resource location.
- Rotating a key doesn't re-encrypt old data automatically (old versions remain for decrypt) - exam may ask what rotation does; new versions used for new encryption.
- VPC-SC doesn't stop access by an authorised insider *inside* the perimeter, and doesn't replace IAM.
- Tokenization/FPE keeps format for downstream apps; masking/redaction can't be reversed.
- Secret Manager for secrets, not Cloud KMS (KMS manages keys, doesn't store arbitrary secrets) and not env vars baked in images.
- Confidential Computing protects data *in use*; CMEK protects *at rest*; TLS in transit.
- Vulnerability scanning != enforcement; Binary Authorization enforces.

## Open questions
- Automatic rotation for imported keys and Cloud EKM keys: the key-rotation page only addresses symmetric (supported) vs asymmetric (not supported); EKM/imported not confirmed.
- Key rotation default period / minimum rotation frequency not verified.
- Cloud Storage CSEK status and Compute Engine CSEK deprecation scope: only Compute Engine page opened (says deprecated).
- Binary Authorization breakglass and dry-run behaviour not on page fetched; omitted.
- SDP is the current name for Cloud DLP (former name noted by caller's conventions; page fetched used "Sensitive Data Protection").
- Model Armor GKE integration and "any model" claim not confirmed on page (page says works for AI on GCP or other clouds).

## Sources
- https://docs.cloud.google.com/security/encryption/default-encryption
- https://docs.cloud.google.com/kms/docs/key-management-service
- https://docs.cloud.google.com/kms/docs/resource-hierarchy
- https://docs.cloud.google.com/kms/docs/destroy-restore
- https://docs.cloud.google.com/kms/docs/hsm
- https://docs.cloud.google.com/kms/docs/ekm
- https://docs.cloud.google.com/kms/docs/kms-autokey
- https://docs.cloud.google.com/compute/docs/disks/customer-supplied-encryption
- https://docs.cloud.google.com/secret-manager/docs/overview
- https://docs.cloud.google.com/sensitive-data-protection/docs/sensitive-data-protection-overview
- https://docs.cloud.google.com/sensitive-data-protection/docs/transformations-reference
- https://docs.cloud.google.com/confidential-computing/confidential-vm/docs/confidential-vm-overview
- https://docs.cloud.google.com/vpc-service-controls/docs/overview
- https://docs.cloud.google.com/access-context-manager/docs/overview
- https://docs.cloud.google.com/artifact-analysis/docs/artifact-analysis
- https://docs.cloud.google.com/binary-authorization/docs/overview
- https://docs.cloud.google.com/build/docs/securing-builds/view-build-provenance
- https://docs.cloud.google.com/assured-open-source-software/docs/overview
- https://docs.cloud.google.com/model-armor/overview
