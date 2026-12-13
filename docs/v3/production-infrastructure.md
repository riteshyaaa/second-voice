# Future infrastructure requirements

No purchase, hosting selection or capacity commitment. Illustrative monthly USD budget arithmetic uses assumed units for comparison, no provider quotes. Validate regional pricing, support, traffic, taxes, egress, domain, storage growth, key custody and data residency before procurement.

| Option | Estimated resources and routing | Assumed monthly budget |
|---|---|---|
| Single private VM for engineering | 8 vCPU, 16 GiB, encrypted SSD, nginx TLS/WSS, two APIs, web, one local socket worker and PostgreSQL 16. One failure domain. | $65 compute + $15 disks/backups + $5 monitoring = $85 |
| VM plus managed PostgreSQL | Same application VM, private TLS database starting at 2 vCPU / 4 GiB, provider point-in-time restore, encrypted private local files with separate backups. | $65 compute + $45 database + $20 storage/backups + $10 monitoring = $140 |
| Managed app and independent inference | Two 1 vCPU / 1 GiB API tasks, web, private managed PostgreSQL, WS-capable edge with managed HTTPS, private object storage and dedicated inference starting at 4 CPU / 8 GiB. Requires new authenticated worker transport and object storage adapters. | $55 web/API/edge + $45 DB + $65 inference + $25 storage/telemetry = $190 |

For an authorized engineering sandbox start with one VM. Prefer managed PostgreSQL for a later low-volume evaluation if residency and recovery terms permit. Use restricted monitoring with external uptime checks and tested alerting. Require domain control, automatic certificate renewal and renewal alarms, verified client forwarding, WS duration and drain tests, private encrypted snapshots with restoration drills, identity separation, independent deletion records and incident response. A single application host cannot establish availability.

Keep PostgreSQL coordination until measured contention justifies Redis. The single Unix socket cannot scale across hosts unchanged. Profile native service demand before increasing worker count. GPU inference requires separate quality, memory and sustained cost trials. At a hypothetical $0.75/hour an always-on accelerator alone adds $547.50 per 730 hours. No Kubernetes requirement. [Phase 17 sizing and failure headroom](phase17-capacity.md) remain planning inputs. None of the budgets establish 50 active sessions, latency or pilot availability.
