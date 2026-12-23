# Hybrid & multicloud connectivity

Exam sections: 1.3 (integration with on-premises/multicloud), 2.1 (hybrid networking, multicloud, Google Cloud-to-Google Cloud), 1.4 (network planning for migration). Companion note: `networking.md` (VPC design, LB, network security).

## 1. Decision guide: which connectivity product?

| Question says... | Choose | Why |
|---|---|---|
| Low cost / small bandwidth / quick start / test a migration / no colocation | **HA VPN** | IPsec over the internet, SLA up to 99.99% with correct topology |
| High bandwidth, steady throughput, you can reach a Google colocation facility, own routing gear | **Dedicated Interconnect** | Direct physical link at 10/100/400 Gbps circuits |
| High bandwidth but no colocation access, or don't want to run equipment there; need <10 Gbps, e.g. 50 Mbps-50 Gbps | **Partner Interconnect** | Via supported service provider; attachment 50 Mbps to 50 Gbps |
| Connect to AWS / Azure / OCI / Alibaba privately | **Cross-Cloud Interconnect** | Google-provisioned physical link to the other CSP; 10/100 (/400 for AWS, OCI) Gbps |
| Interconnect AND IPsec encryption required (compliance) | **HA VPN over Cloud Interconnect** | Layer-3 IPsec on top of VLAN attachments |
| Layer-2 encryption on 100/400G Interconnect circuits | **MACsec for Cloud Interconnect** | Encrypts on-prem router <-> Google edge only; no extra cost |
| On-prem device cannot do BGP | **Classic VPN (static routes)** | Only remaining Classic use case; no BGP allowed anymore |
| Only need Google Workspace / public Google APIs, no VPC private IPs | **Direct Peering / Carrier Peering / Verified Peering Provider** | No SLA, no access to internal IPs of VPC; Google recommends Interconnect unless Workspace |
| Link many branch/on-prem sites to each other over Google backbone | **Network Connectivity Center (hybrid spokes + site-to-site data transfer)** | Google network as enterprise WAN |
| Connect many VPCs transitively | **NCC VPC spokes** (see networking.md) | VPC Peering is non-transitive |
| High-volume egress to a CDN provider | **CDN Interconnect** | Direct links to select CDN providers |

Quick rule of thumb: cost/low bandwidth -> VPN; bandwidth + colocation -> Dedicated; bandwidth without colo -> Partner; other cloud -> Cross-Cloud; encryption on Interconnect -> HA VPN over Interconnect (IPsec) or MACsec.

## 2. Cloud VPN

| Attribute | HA VPN | Classic VPN |
|---|---|---|
| Interfaces / external IPs | 2 interfaces, each own external IP | 1 interface, 1 external IP |
| Routing | **Dynamic (BGP) only**, via Cloud Router | **Static only** (policy-based or route-based). BGP deprecated 1 Aug 2025 |
| SLA | 99.99% in qualifying topologies; 99.9% in some; a tunnel on only one interface does not meet the 99.99% topology (docs give no lower tier for it) | 99.9% per overview page (BGP tunnels: no SLA) |
| IPv6 | Yes (dual-stack / IPv6-only) | No (IPv4 only) |
| Peers | Peer VPN device(s), another HA VPN gateway, Compute Engine VM with external IP | Peer gateway, other Classic gateway, VM |
| Per-tunnel throughput | Up to 250,000 packets/s (ingress+egress), roughly 1-3 Gbps depending on packet size | Same limit |

HA VPN SLA topologies (from the topologies page):
- Peer gateway with **two interfaces** (or two peers): tunnels pair interface 0->0 and 1->1 => **99.99%**.
- Peer gateway with **one interface**: two tunnels from both HA VPN interfaces to the single peer IP => **99.99%** (`SINGLE_IP_INTERNALLY_REDUNDANT`).
- **VPC-to-VPC (HA VPN to HA VPN), same region: 99.99%**; **different regions: 99.9%**.
- Peer = Compute Engine VMs in multiple zones: 99.9%.
- To get the 99.99% SLA you need **at least one tunnel on each of the two HA VPN gateway interfaces**. A single tunnel/interface does not meet the 99.99% topology.
- Cloud Router required (dynamic routing). Active-passive recommended for a single HA VPN gateway; active-active for multiple.
- To scale beyond one tunnel's throughput: add more tunnels (ECMP across tunnels with equal-cost routes).

## 3. Cloud Interconnect

| Attribute | Dedicated | Partner | Cross-Cloud |
|---|---|---|---|
| Connects | On-prem <-> VPC | On-prem <-> VPC via provider | Other CSP <-> VPC |
| Physical | You meet Google at colocation facility; your own routers | Provider's network; you may have no equipment at Google | Google connects its port to CSP port |
| Capacity | Circuits 10 / 100 / 400 Gbps, 1-8 per connection (max 80 / 800 / 3,200 Gbps) | VLAN attachment 50 Mbps-50 Gbps | AWS, OCI: 10/100/400G; Azure, Alibaba: 10/100G |
| BGP | You (Cloud Router peers with your router) | L2 partner: you run BGP; L3 partner: provider runs BGP | Cloud Router |
| Encryption | None by default; MACsec (100G/400G always supported; 10G depends on facility) or HA VPN over Interconnect | Same | MACsec supported |
| Requirements | Single-mode fiber (10GBASE-LR / 100GBASE-LR4 / 400GBASE-LR4), LACP even for a single circuit, eBGP multihop, 802.1Q VLANs; max fiber 10 km | Provider | Buy primary+redundant ports on both sides |

### Interconnect SLA topologies (memorize)
- **99.99% (critical production), Dedicated:** >=4 connections, 2 in each of 2 metros; in each metro the connections are in different edge availability domains (zone 1 and zone 2); >=4 VLAN attachments split across 2 regions; >=2 Cloud Routers (one per region); VPC **global dynamic routing**. (Single-region variant: 4 connections in one metro, `PRODUCTION_CRITICAL`, regional or global dynamic routing.)
- **99.9% (non-critical production), Dedicated:** >=2 connections in the **same metro**, in **different edge availability domains**.
- **No SLA:** a single connection (not recommended for production).
- **Partner 99.99%:** >=4 VLAN attachments across 2 metros, one per edge availability domain; 2 Cloud Routers (one per region); global routing. Layer 2: 4 virtual circuits and BGP sessions you configure; Layer 3: provider establishes BGP.
- **Cross-Cloud:** 99.9% = primary + redundant connection in different edge availability domains of one metro; 99.99% = two pairs in two metros (or single-region with Cloud Routers in the same region and attachments in different EADs). SLA covers Google up to the handoff to the other CSP.
- Redundancy of the physical connections alone is not enough: VLAN attachments must depend on distinct connections and on-prem routers must advertise the same prefixes on each BGP session (MED to steer traffic).

### Partner: Layer 2 vs Layer 3
- Layer 2: you configure BGP on your router for each VLAN attachment (no pre-activation benefit).
- Layer 3: provider runs BGP with Cloud Router; attachments can be pre-activated.

### Encryption options
| Need | Option | Layer | Notes |
|---|---|---|---|
| Encrypt Interconnect link between on-prem router and Google edge | MACsec | L2 | Dedicated/Cross-Site; Partner only between Google edge and provider edge; GCM-AES-256-XPN preferred; no encryption "within Google"; free |
| End-to-end IPsec on Interconnect | **HA VPN over Cloud Interconnect** | L3 | Choose IPsec when creating the VLAN attachment (cannot add later); separate Cloud Router per tier; each tunnel max 250k pps; one encrypted VLAN attachment max 50 Gbps; MTU 1440 gateway; no SLA with a single VLAN attachment; multi-region = 99.99%, single-region = 99.9%; Classic VPN not supported |
| Compliance on Partner via third-party provider | IPsec | L3 | per product selection guide |

Jumbo frames: VLAN attachment MTU 1440/1460/1500/**8896** (8896 only on unencrypted attachments).

## 4. Cloud Router and routing

- Cloud Router = managed **BGP speaker** (control plane only; packet forwarding is done by Andromeda). Required for HA VPN, Dedicated/Partner/Cross-Cloud Interconnect, Router appliance; optional for Classic VPN; provides control plane for Cloud NAT (no BGP for NAT).
- Supports BFD and MD5 authentication; **custom route advertisements** (e.g., advertise `restricted.googleapis.com` range 199.36.153.4/30 or Cloud DNS range 35.199.192.0/19 to on-prem); BGP route policies.
- **Dynamic routing mode** is a VPC-network setting: *regional* = Cloud Router only advertises/learns for subnets in its own region; *global* = across all regions (required for the 99.99% multi-region Dedicated/Partner topologies). Cross-region use carries a priority penalty (details page not retrieved; see Open questions).
- Route selection (simplified): policy-based routes -> subnet routes -> (PSC endpoints for global Google APIs) -> longest prefix match -> local > NCC dynamic > peering routes -> highest priority (lowest number) -> instance > dynamic > ILB > default internet gateway; ties = ECMP.
- Failover design: use MED / route priority on advertisements for active-passive; equal for active-active (ECMP).

## 5. Network Connectivity Center (hybrid spokes)

- Hub (global) + spokes. Spoke types: **VPC spokes**, **hybrid spokes** (HA VPN tunnels, Interconnect VLAN attachments, Router appliance VMs), producer VPC spokes, NCC Gateway spokes.
- Hybrid spokes must be in the **same project as the hub**; each hybrid spoke uses one resource type.
- **Site-to-site data transfer**: traffic from one on-prem site to another across Google's backbone (hybrid spokes in one VPC; dynamic routes from one spoke re-advertised to others) - "Google Cloud as your WAN".
- With VPC + hybrid spokes, any-to-any connectivity is supported across spokes (transitive), unlike VPC Network Peering.

## 6. Multicloud and Google-to-Google patterns

| Scenario | Pattern |
|---|---|
| Private, high-bandwidth to AWS/Azure/OCI | Cross-Cloud Interconnect (add MACsec if encryption needed) |
| Quick/cheap link to another cloud | HA VPN to the other cloud's VPN gateway (needs BGP-capable peer with static external IP) |
| Two Google VPCs, one org, simple | VPC Network Peering or Shared VPC (see networking.md) |
| Many VPCs + on-prem with transitive routing | NCC hub with VPC + hybrid spokes |
| Overlapping IP ranges between VPC and on-prem/other VPC | **Private NAT** (Cloud NAT; Hybrid NAT for Cloud VPN/Interconnect rewrites VPC source addresses so VMs can reach the NON-overlapping destination subnets; overlapping destination subnets stay unreachable) or Private Service Connect |
| Publish a service to many consumers without IP coordination | Private Service Connect |
| Google VPC <-> VPC over VPN | HA VPN VPC-to-VPC (same region = 99.99%) |

## 7. Private access to Google APIs from on-premises (hybrid)

- On-prem hosts reach Google APIs over VPN/Interconnect using `private.googleapis.com` (199.36.153.8/30; all APIs except Workspace web apps) or `restricted.googleapis.com` (199.36.153.4/30; only APIs supported by VPC Service Controls - exfiltration control).
- Google does not publish routes for those VIPs: add a **custom advertised route** on Cloud Router and a VPC static route to the default internet gateway; DNS: map `*.googleapis.com` CNAME to the chosen domain via on-prem DNS or a Cloud DNS private zone. VIPs support HTTP-based TCP only.
- Alternative: **Private Service Connect endpoint for Google APIs** with your own internal IP, reachable from on-prem.
- Do NOT enable Private Google Access on a subnet for on-prem hosts - it's a VM-subnet setting; on-prem uses DNS + routes.

## 8. Hybrid DNS (Cloud DNS)

- **Inbound server policy** in the hub VPC: on-prem resolvers forward `gcp.example.com` to the Cloud DNS inbound forwarder IPs.
- **Outbound forwarding zone** for `corp.example.com` -> on-prem DNS servers; Cloud DNS does not cache/sync on-prem records beyond 60 s.
- Allow **35.199.192.0/19** (Cloud DNS query source, UDP/TCP 53) through on-prem firewalls and advertise it via Cloud Router custom advertisement.
- Hub-and-spoke: one VPC does outbound forwarding; others use a **DNS peering zone** to it (DNS peering is one-way, does not need VPC Peering, supports only a single transitive hop; forwarding cannot traverse VPC Network Peering). **Cross-project binding** lets Shared VPC service projects own zones.

## Common traps
- "99.99% HA VPN with one tunnel" - wrong; needs a tunnel on **each** of the two interfaces (and, for VPC-to-VPC, same region).
- "Classic VPN with BGP" - no longer creatable (deprecated 1 Aug 2025); BGP needs HA VPN. Classic only for static routing where peer cannot do BGP.
- "Dedicated Interconnect is encrypted" - not by default. MACsec (L2) or HA VPN over Interconnect (IPsec).
- "Two connections = 99.99%" - need four connections over two metros; two connections in one metro with different edge availability domains = 99.9%.
- "Partner Interconnect for 100 Gbps" - max attachment 50 Gbps (Dedicated for more).
- "Direct/Carrier Peering to reach VPC private IPs" - not possible; use Interconnect.
- "Regional dynamic routing is fine for multi-region 99.99%" - no, global dynamic routing required.
- Using the Interconnect Cloud Router for the HA VPN tier of HA VPN over Interconnect - not allowed.
- Cloud Router does not forward packets; it only exchanges routes.

## Open questions (not verified)
- Cross-region priority penalty value for global dynamic routing and Cloud Router ASN/prefix limits: dynamic-routing-mode page returned 404; not asserted.
- Partner Interconnect 99.9% topology requirements: linked tutorial not opened (commonly: 2 attachments in the same metro, different EADs).
- Cross-Cloud Interconnect has no SLA language on the overview page, but a dedicated page states 99.9/99.99 (used above).
- Network Service Tiers page lists "Cloud VPN gateways" as Premium-only; not independently confirmed elsewhere.
- Interconnect capacity on Partner page mentions 1-8 circuits at 10/100G "port capacity" - appears to describe Dedicated ordering; relied on 50 Mbps-50 Gbps attachment sizes.

## Sources
- https://docs.cloud.google.com/network-connectivity/docs/how-to/choose-product
- https://docs.cloud.google.com/network-connectivity/docs/interconnect/concepts/overview
- https://docs.cloud.google.com/network-connectivity/docs/interconnect/concepts/dedicated-overview
- https://docs.cloud.google.com/network-connectivity/docs/interconnect/tutorials/dedicated-creating-9999-availability
- https://docs.cloud.google.com/network-connectivity/docs/interconnect/concepts/partner-overview
- https://docs.cloud.google.com/network-connectivity/docs/interconnect/concepts/cci-overview
- https://docs.cloud.google.com/network-connectivity/docs/interconnect/concepts/ha-vpn-interconnect
- https://docs.cloud.google.com/network-connectivity/docs/interconnect/concepts/macsec-overview
- https://docs.cloud.google.com/network-connectivity/docs/vpn/concepts/overview
- https://docs.cloud.google.com/network-connectivity/docs/vpn/concepts/topologies
- https://docs.cloud.google.com/network-connectivity/docs/vpn/deprecations/classic-vpn-deprecation
- https://docs.cloud.google.com/network-connectivity/docs/router/concepts/overview
- https://docs.cloud.google.com/network-connectivity/docs/network-connectivity-center/concepts/overview
- https://docs.cloud.google.com/vpc/docs/routes
- https://docs.cloud.google.com/vpc/docs/private-google-access-hybrid
- https://docs.cloud.google.com/vpc/docs/configure-private-google-access
- https://docs.cloud.google.com/dns/docs/best-practices
- https://docs.cloud.google.com/dns/docs/zones/zones-overview
- https://docs.cloud.google.com/nat/docs/overview
- https://docs.cloud.google.com/nat/docs/about-hybrid-nat
- https://docs.cloud.google.com/network-tiers/docs/overview
