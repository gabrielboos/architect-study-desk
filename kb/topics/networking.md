# Networking: VPC design, load balancing, network security, container networking

Exam sections: 1.3 (cloud-native networking: VPC, peering, firewalls, LBs, routing, container networking, Shared VPC, PSC), 2.1 (VPC design, load balancing, security protection/IPS/firewalls), 2.3 (serverless networking, GKE networking), 3.1 (hierarchical firewall policy). Companion note: `hybrid_connectivity.md`.

## 1. Decision guide: load balancer

Step 1 traffic -> Step 2 external/internal -> Step 3 global/regional -> Step 4 tier.

| Requirement in question | Choose |
|---|---|
| HTTP(S), global users, single anycast IP, multi-region backends, CDN, Cloud Armor | **Global external Application LB** (Premium tier only) |
| HTTP(S), backends in one region only / data residency / TLS terminated in region / Standard tier to save cost | **Regional external Application LB** (Premium or Standard) |
| HTTP(S), internal clients (VPC, peered, VPN/Interconnect), one region | **Regional internal Application LB** (needs proxy-only subnet) |
| HTTP(S) internal, multi-region failover | **Cross-region internal Application LB** |
| Non-HTTP **TCP**, global, SSL offload, anycast | **Global external proxy Network LB** (Premium) |
| TCP only, single region external, proxy | Regional external proxy Network LB |
| TCP internal proxy | Regional / cross-region internal proxy Network LB (no SSL offload) |
| Need **client source IP preserved**, UDP, ESP, GRE, ICMP, any port/protocol, DSR / high throughput | **Passthrough Network LB** (external regional; global external is Preview) |
| Internal TCP/UDP load balancing inside VPC or from on-prem | **Internal passthrough Network LB** (always regional, Premium) |
| Cloud Run / App Engine / Cloud Run functions behind HTTP(S) LB | **Serverless NEG** backend |
| Backends on-prem / other cloud reachable via VPN/Interconnect | **Hybrid connectivity NEG** (`NON_GCP_PRIVATE_IP_PORT`) |
| Backend is public endpoint outside Google (origin for CDN) | **Internet NEG** |
| Publish/consume PSC service or Google API via LB | **Private Service Connect NEG** |
| GKE Pods as LB endpoints (container-native) | Zonal NEG (`GCE_VM_IP_PORT`), created by GKE Ingress/Gateway |

Facts:
- Proxy LBs terminate the client connection and open a new one to backends (client IP not preserved by default - use X-Forwarded-For for HTTP). Passthrough LBs preserve source IP; backends reply directly to clients.
- Global/cross-region scope survives zonal and regional outage; regional survives only zonal.
- **Internal LBs (all kinds) are always Premium tier.** Premium or Standard: regional external Application, proxy NLB and passthrough NLB. Classic Application/proxy LBs: global in Premium, regional in Standard. Global external Application LB, global external proxy NLB (and global external passthrough NLB, Preview) = Premium only.
- Regional internal LBs accept only same-region clients unless **global access** is enabled on the forwarding rule.
- **Proxy-only subnet** (`REGIONAL_MANAGED_PROXY` / `GLOBAL_MANAGED_PROXY`): required in each region/VPC for regional external & internal Application LBs, regional proxy NLBs, cross-region internal LBs; /26 minimum, /23 recommended; backend firewalls must allow it. Create before forwarding rule.
- **Health check** probes need ingress allow rules; source range 35.191.0.0/16 for most LB types (other ranges for regional external passthrough 209.85.152.0/22, 209.85.204.0/22). Without the rule, implied deny ingress => all backends unhealthy.
- Classic Application LB can be Standard tier (regional); Google recommends migrating classic to global external Application LB.
- **SSL policies**: COMPATIBLE (broadest, default behavior = min TLS 1.0), MODERN, RESTRICTED (needed for min TLS 1.3), FIPS_202205 (min TLS 1.2), CUSTOM. Apply only client-to-LB, not LB-to-backend. Global SSL policies on global external/classic Application and proxy NLBs, cross-region internal; regional policies on regional ALBs.

### CDN
| Need | Product |
|---|---|
| Accelerate websites/APIs/static assets via global external (or classic) Application LB; origins = backend services (GCE, GKE Ingress/Gateway) or Cloud Storage backend buckets | **Cloud CDN** |
| High-throughput video streaming / large file downloads, origins can be Cloud Storage, other cloud, or on-prem (public HTTP endpoint); HTTP/2 + QUIC; contact sales to enable | **Media CDN** |
| Direct links to a third-party CDN provider for egress | CDN Interconnect |
- Cloud CDN caching is reactive (no preloading); cache invalidation supported; Cloud Armor **edge** policies filter before the cache.

### GKE Ingress vs Gateway
- Google recommends moving to **Gateway API** (Gateway + HTTPRoute): role separation (cluster operators vs app developers), header matching, traffic weighting, CORS without annotations. GatewayClasses: `gke-l7-global-external-managed`, `gke-l7-regional-external-managed`, `gke-l7-rilb`, `gke-l7-cross-regional-internal-managed-mc`; `-mc` classes for multi-cluster (needs fleet + MCI API).
- Ingress and Gateway can coexist in a cluster.

## 2. Decision guide: VPC design

| Question says... | Choose |
|---|---|
| Production network, controlled IP plan, hybrid/peering planned | **Custom mode VPC** (Google recommends custom for production) |
| Quick test, no IP planning | Auto mode (one subnet/region from 10.128.0.0/9; can convert to custom, one-way; cannot peer two auto-mode VPCs; not usable as NCC spoke) |
| Central network/security team, many project teams, one shared network, least privilege | **Shared VPC** (host + service projects) |
| Two separate VPCs (maybe different orgs) need private RFC1918 reachability, no transit | **VPC Network Peering** |
| Many VPCs (+ on-prem) need any-to-any transitive connectivity, scale | **Network Connectivity Center (VPC spokes)** |
| Consume/publish a single service across VPCs/orgs, overlapping IPs, no peering, consumer sees only service IP | **Private Service Connect** |
| Reach Cloud SQL/Memorystore/AlloyDB via private IP | **Private services access** (allocated range + peering with Google producer VPC) or PSC if the service supports it |
| VM without external IP reaches Google APIs | **Private Google Access** (per-subnet toggle) |
| On-prem reaches Google APIs privately | `private.googleapis.com`/`restricted.googleapis.com` over VPN/Interconnect, or PSC endpoint for Google APIs |
| VM without external IP needs internet egress (updates, SaaS) | **Cloud NAT** (egress only; regional; configured on Cloud Router) |
| Overlapping IP ranges between networks | **Private NAT**, or PSC |
| Fixed source IPs for allow-listing at a partner | Cloud NAT with manually assigned external IPs |
| Cloud Run needs to reach VPC resources by private IP | **Direct VPC egress** (recommended) vs Serverless VPC Access connector (/28 subnet; use when IP conservation matters) |

### VPC fundamentals
- VPC network, routes, firewall rules are **global**; subnets are **regional**; a subnet spans all zones in the region. Subnet primary range + optional secondary ranges (alias IPs, GKE Pods/Services); 4 unusable IPv4 addresses per primary range; all ranges in a VPC must be unique.
- Implied rules: deny all ingress, allow all egress (lowest priority). Default network has `default-allow-internal`, ssh, rdp, icmp at priority 65534.
- Routes: system default route 0.0.0.0/0 -> default internet gateway; subnet routes automatic; static; dynamic (BGP); policy-based routes. Longest prefix wins first; then priority.
- Plan CIDRs **non-overlapping** with on-prem and other VPCs before peering/VPN/Interconnect; auto-mode 10.128.0.0/9 often collides.

### Shared VPC roles
| Role | Does |
|---|---|
| Organization Admin | Nominates Shared VPC Admins |
| Shared VPC Admin (`compute.xpnAdmin` + `resourcemanager.projectIamAdmin`) | Enables host project, attaches service projects, delegates subnet access |
| Service Project Admin (`compute.networkUser` on host/subnets) | Creates resources in service project using shared subnets |
| Network Admin (`compute.networkAdmin`) | Network resources, **not** firewall rules/SSL certs |
| Security Admin (`compute.securityAdmin`) | Firewall rules and SSL certs |
- Host and service projects in same org; a project cannot be both; each service project attaches to **one** host; org can have multiple hosts. Grant `networkUser` per subnet for least privilege. Org policy `compute.restrictSharedVpcHostProjects` / `restrictSharedVpcSubnetworks`. Existing resources must be recreated to use shared subnets. GKE in Shared VPC: host Network Admin creates subnet and secondary ranges manually.

### VPC Network Peering
- Non-transitive. Same project, same org or **different orgs**. Subnet ranges must not overlap; peering fails otherwise. Two auto-mode networks can't peer.
- Each VPC stays administratively separate; **firewall rules are not shared**; network tags/service accounts don't match across peers. Subnet routes exchanged; custom (static/dynamic) route export/import is opt-in. Internal DNS names don't resolve across peers - use DNS peering zones.
- Internal LBs in a peer are reachable from the other network. Peering quota `PEERINGS_PER_NETWORK` applies per VPC (value not verified; see Open questions).

### NCC vs peering
NCC: global hub, VPC spokes exchange all subnet routes (any-to-any, transitive), export filters, supports cross-project/org; static routes not exchanged; auto-mode VPCs not supported as spokes; a spoke attaches to one hub. Presets: mesh and star.

### Private Service Connect
- Consumer **endpoint** = internal IP (forwarding rule) to a service attachment, Google APIs bundle, or regional API. Consumer **backend** (PSC NEG) behind an LB for custom domains/certs/failover. Producer **service attachment** targets producer LB, has consumer accept list, NAT subnet. PSC **interface** lets producer initiate to consumer (transitive).
- Advantages vs peering: unidirectional, service-level access, no IP coordination (NAT), explicit authorization.
- vs **Private services access**: PSA = VPC peering to a Google/third-party producer network via reserved range (non-transitive, one consumer network per instance); PSC = service-oriented, no range reservation.

### Private Google Access (PGA)
- Subnet-level; lets VMs with no external IP reach Google APIs (source = primary internal IP/alias IP). Domain options: default `*.googleapis.com`; `private.googleapis.com` 199.36.153.8/30; `restricted.googleapis.com` 199.36.153.4/30 (VPC-SC supported APIs only; reduces exfiltration). Need own DNS zones for gcr.io, pkg.dev, run.app. HTTP-based TCP only.

### Serverless networking
- **Direct VPC egress** (Cloud Run): no connector to manage, lower latency/higher throughput, per-service tags/firewall, pays only egress, scales to zero; slower autoscale, more IPs. **Connector**: /28 dedicated subnet, min 2 / max 10 instances (e2-micro default), shared tags, VM charges. Neither supports NGFW Enterprise L7 inspection. Inbound from VPC to Cloud Run goes through a load balancer (e.g., internal ALB + serverless NEG), not through these.

### Cloud NAT
- Public NAT (internet egress for no-external-IP resources) and Private NAT (private-to-private, overlapping ranges, NCC/hybrid). Regional; on a Cloud Router; supports GCE, GKE, Cloud Run, Cloud Run functions, App Engine standard. **No unsolicited inbound**. Manual or automatic NAT IPs.

### Cloud DNS
| Zone | Use |
|---|---|
| Public | Internet-facing |
| Private | Internal names, visible only in authorized VPCs (private zone suffix match does not fall back to public) |
| Forwarding | Send queries for a domain to on-prem/other DNS servers (no records held; no transitive) |
| Peering | Resolve names using another VPC's resolution order (one-way; no VPC peering needed) |
| Inbound server policy | On-prem resolves Cloud DNS names |
| Cross-project binding | Shared VPC service projects own zones bound to host network |
Prefer forwarding zones over alternative name servers (keeps internal DNS names working). See hybrid note for 35.199.192.0/19.

## 3. Decision guide: network security

| Question says... | Choose |
|---|---|
| Block/allow by IP/port/protocol for VMs inside a VPC | VPC firewall rule / network firewall policy (stateful) |
| Org-wide or folder-wide mandatory guardrails across projects | **Hierarchical firewall policy** (org/folder) |
| Reusable policy across many VPCs/regions with address groups, FQDN, geo, threat intel, secure tags | **Global / regional network firewall policy** (Cloud NGFW Standard) |
| Intrusion **prevention** (block) with L7 inspection, TLS inspection, URL filtering | **Cloud NGFW Enterprise** (firewall endpoints + security profile group + policy rule `apply_security_profile_group`) |
| Intrusion **detection** only (alerts), mirrored traffic, no inline blocking | **Cloud IDS** |
| Capture full packets for third-party IDS/forensics/troubleshooting | **Packet Mirroring** (collector = internal passthrough NLB, same region) |
| Block SQLi/XSS (OWASP), geo/IP rules, L7 DDoS on external HTTP(S) apps | **Cloud Armor** backend security policy |
| Rate-limit/throttle or ban abusive clients | Cloud Armor rate limiting (throttle / rate-based ban; backend policies only) |
| ML-based detection of L7 DDoS with suggested rules | **Cloud Armor Adaptive Protection** (Enterprise tier for full signatures) |
| Filter before CDN cache | Cloud Armor **edge** policy |
| Protect external passthrough NLB / VMs with public IP from network DDoS | Cloud Armor network edge policy (advanced network DDoS protection) |
| Network traffic analytics, capacity planning, forensics, cost | **VPC Flow Logs** |
| Troubleshoot "why can't A reach B" without sending traffic | **Network Intelligence Center - Connectivity Tests** (config analysis; optional live data-plane probes) |
| Continuous packet loss/latency monitoring | NIC Performance Dashboard |

### Firewall evaluation order (default AFTER_CLASSIC_FIREWALL)
1. Hierarchical policies (org -> folders top-down) 2. Regional system policies 3. **VPC firewall rules** 4. Global network firewall policy 5. Regional network firewall policy 6. Implied rules. (`BEFORE_CLASSIC_FIREWALL` puts network policies before VPC rules.) Within a policy: lowest priority number wins; actions allow, deny, `goto_next`, `apply_security_profile_group` (not in regional policies). No match => implied `goto_next`. Implied: ingress deny, egress allow. Hierarchical policies can delegate downward via `goto_next`.
- Rules are **stateful**; return traffic is allowed automatically. Targets: all instances, network tags (anyone with instance edit can change), service accounts (more secure; no mixing with tags), **secure tags** (IAM-governed, micro-segmentation). Metadata server 169.254.169.254 always allowed.
- Cloud NGFW tiers: Essentials (free; IP/port/protocol), Standard (+FQDN, geo, threat intelligence, address groups), Enterprise (+L7: IPS via Palo Alto Networks signatures, TLS inspection, URL filtering). Enterprise features only via firewall policies (hierarchical/global), not VPC firewall rules. Firewall endpoints are **zonal**. Serverless egress (Direct VPC egress / connector) not inspected.
- Cloud IDS: detection-only (alerts), zonal IDS endpoint (up to 5 Gbps), mirrors via Packet Mirroring policies; if NGFW L7 policy matches same traffic, it is not mirrored.
- Packet Mirroring: sources by subnet/tag/instance; same project/VPC/region; collector behind internal passthrough NLB; uses extra VM bandwidth.

### Cloud Armor facts
- Policy types: Backend (`CLOUD_ARMOR`; WAF, rate limiting, bot mgmt, Adaptive Protection), Edge (`CLOUD_ARMOR_EDGE`; CDN-enabled backends/buckets, before cache), Network edge (`CLOUD_ARMOR_NETWORK`; regional external passthrough NLB, protocol forwarding, VMs with public IPs).
- Supports external Application LBs (incl. classic), regional internal ALB, proxy NLBs (global/classic external), regional external passthrough NLB.
- Preconfigured WAF rules based on OWASP CRS; Preview mode logs without enforcing (recommended before deploying). Geo rules by ISO region code; named IP lists.
- DDoS: L3/L4 always-on for all tiers; Enterprise adds L7 visibility, Adaptive Protection, Threat Intelligence, advanced network DDoS.

### VPC Flow Logs vs Firewall logs
Flow logs: sampled (primary sampling not controllable; secondary default 50%), default aggregation 5 s, enabled per subnet/VPC/VLAN attachment/VPN tunnel, 5-tuple aggregated, in Cloud Logging 30 days default; ingress packets denied by firewall are not sampled. Not full packet capture (use Packet Mirroring).

## 4. Container networking (GKE)
- **VPC-native** (alias IP) is default: nodes from primary range, Pods from secondary range, Services from separate secondary range. Pod IPs routable in VPC, peered VPCs and from on-prem (via Cloud Router); no static-route quota; NEGs/container-native LB require it. Size Pod range for growth (e.g., 900 nodes x 110 pods ~ /14; < /21 risks exhaustion). Service range fixed after creation.
- **Private clusters**: private nodes (internal IPs only) need Cloud NAT for internet egress and Private Google Access for Google APIs. Control plane access: **DNS-based endpoint (recommended)**, or IP-based (external+internal or internal-only) with **authorized networks** (up to 100 IPv4 ranges). Internal-only endpoint blocks internet access and requires bastion/hybrid connectivity.
- Shared VPC GKE: host project admin pre-creates subnet + secondary ranges.
- Container-native LB sends traffic directly to Pods via zonal NEGs; Gateway API preferred over Ingress.

## Common traps
- Choosing a **regional** LB when users are global and one anycast IP is needed -> global external ALB.
- Choosing **Network LB passthrough** for HTTP path routing/WAF -> Application LB. Choosing Application LB for UDP/GRE/ESP -> passthrough NLB.
- Standard tier + global external ALB: not possible (Premium only).
- **VPC Peering for transitive hub-and-spoke** -> not transitive; use NCC or hub appliance. Peering exchange does not share firewall rules.
- Overlapping CIDRs: peering fails; use PSC/Private NAT.
- Cloud NAT for inbound traffic - egress only.
- Cloud IDS "blocks" attacks - detection only; NGFW Enterprise prevents.
- Hierarchical firewall policy vs VPC rule: hierarchical evaluated first; Network Admin cannot manage firewalls (Security Admin does).
- Network tags as security boundary: editable by anyone with instance edit access; prefer service accounts or secure tags.
- Internal LB not reachable from another region: enable global access.
- Cloud Armor on internal passthrough NLB: not supported.
- Forgetting health-check firewall rule or proxy-only subnet firewall allow => unhealthy backends.
- `restricted.googleapis.com` blocks APIs not supported by VPC Service Controls; use `private.googleapis.com` if you need all APIs.

## Open questions (not verified)
- Default `PEERINGS_PER_NETWORK` value: widely cited as 25 but the official quota page fetched did not state it.
- Health-check range 130.211.0.0/22: still absent from the health-check concepts page on 2026-12-02 (only 35.191.0.0/16 etc.), but the MIG autohealing page (https://docs.cloud.google.com/compute/docs/instance-groups/autohealing-instances-in-migs) still tells you to allow both `130.211.0.0/22` and `35.191.0.0/16`. Google's pages disagree; allowing both is safe.
- Auto-mode subnet size (/20) not verified from the fetched VPC page.
- Cloud Armor Standard vs Enterprise tier names/pricing not retrieved (overview mentions "Enterprise" subscription only).
- Global external passthrough NLB is Preview per the LB-choosing page (state may change).
- Whether Cloud CDN supports regional external ALBs: not stated; page says global external or classic ALB.

## Sources
- https://docs.cloud.google.com/load-balancing/docs/choosing-load-balancer
- https://docs.cloud.google.com/load-balancing/docs/negs
- https://docs.cloud.google.com/load-balancing/docs/ssl-policies-concepts
- https://docs.cloud.google.com/load-balancing/docs/proxy-only-subnets
- https://docs.cloud.google.com/load-balancing/docs/health-check-concepts
- https://docs.cloud.google.com/network-tiers/docs/overview
- https://docs.cloud.google.com/cdn/docs/overview
- https://docs.cloud.google.com/media-cdn/docs/overview
- https://docs.cloud.google.com/vpc/docs/vpc
- https://docs.cloud.google.com/vpc/docs/shared-vpc
- https://docs.cloud.google.com/vpc/docs/vpc-peering
- https://docs.cloud.google.com/vpc/docs/quota
- https://docs.cloud.google.com/vpc/docs/private-service-connect
- https://docs.cloud.google.com/vpc/docs/private-services-access
- https://docs.cloud.google.com/vpc/docs/configure-private-google-access
- https://docs.cloud.google.com/vpc/docs/routes
- https://docs.cloud.google.com/vpc/docs/flow-logs
- https://docs.cloud.google.com/vpc/docs/packet-mirroring
- https://docs.cloud.google.com/vpc/docs/configure-serverless-vpc-access
- https://docs.cloud.google.com/run/docs/configuring/connecting-vpc
- https://docs.cloud.google.com/nat/docs/overview
- https://docs.cloud.google.com/dns/docs/zones/zones-overview
- https://docs.cloud.google.com/dns/docs/best-practices
- https://docs.cloud.google.com/network-connectivity/docs/network-connectivity-center/concepts/overview
- https://docs.cloud.google.com/network-connectivity/docs/network-connectivity-center/concepts/vpc-spokes-overview
- https://docs.cloud.google.com/firewall/docs/firewall-policies-overview
- https://docs.cloud.google.com/firewall/docs/firewall-policies-rule-eval-order
- https://docs.cloud.google.com/firewall/docs/firewall-policies-rule-details
- https://docs.cloud.google.com/firewall/docs/firewalls
- https://docs.cloud.google.com/firewall/docs/about-firewalls
- https://docs.cloud.google.com/firewall/docs/about-intrusion-prevention
- https://docs.cloud.google.com/armor/docs/cloud-armor-overview
- https://docs.cloud.google.com/armor/docs/security-policy-overview
- https://docs.cloud.google.com/armor/docs/adaptive-protection-overview
- https://docs.cloud.google.com/intrusion-detection-system/docs/overview
- https://docs.cloud.google.com/network-intelligence-center/docs/connectivity-tests/concepts/overview
- https://docs.cloud.google.com/kubernetes-engine/docs/concepts/alias-ips
- https://docs.cloud.google.com/kubernetes-engine/docs/concepts/private-cluster-concept
- https://docs.cloud.google.com/kubernetes-engine/docs/concepts/gateway-api
