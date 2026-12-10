# fabric-audit tickets

One ticket per session, about 90 minutes each. Status lives in [`PROGRESS.md`](../PROGRESS.md).

| # | Ticket | Scope |
|---|---|---|
| FA 01 | Repo and CI | FastAPI `/healthz`, pytest, ruff, GitHub Actions green |
| FA 02 | Data model | Device, Interface, Link, 3 tests |
| FA 03 | Lab fabric | containerlab 2 spine 2 leaf 2 host FRR, LLDP neighbors visible |
| FA 04 | Collector | lldpcli JSON to Link records, `GET /observed` |
| FA 05 | Audit engine | missing, unexpected, wrong port, swapped pair |
| FA 06 | Storage | Postgres in docker compose |
| FA 07 | Fault injection | swapped cable caught by integration test |
| FA 08 | Report | `GET /findings`, CLI report, README quickstart |
| FA 09 | Container | Dockerfile, `/readyz`, CI pushes image |
| FA 10 | Kubernetes | kind, probes, rolling update |
| FA 11 | Metrics | Prometheus counters and histogram |
| FA 12 | Dashboard and SLO | Grafana, alert, runbook |
| FA 13 | Degrading links | error counters, tc netem |
| FA 14 | Scale test | 10,000 links, indexes, before and after numbers |
| FA 15 | AI triage | LLM likely cause as validated JSON |
| FA 16 | Evals | 20 labeled cases, accuracy table |
| FA 17 | Demo | architecture diagram and 3 minute video |
| FA 18 | Write up and resume line | |
