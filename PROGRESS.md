# Progress

_Last updated: 2026-12-10_

## Done
- [x] **FA 01 Repo and CI:** FastAPI `/healthz`, pytest, ruff, GitHub Actions green on `master`. (story: `stories/day-01-kickoff.md`)
- [x] **FA 02 Data model:** `Device`, `Interface`, `Link` with `key()`, 4 tests. (story: `stories/day-01-kickoff.md`)
- [x] **FA 03 Lab fabric:** `lab/fabric.clab.yml`, 2 spines, 2 leaves, 2 hosts, FRR + lldpd, neighbors visible. (story: `stories/day-02-virtual-fabric.md`)

## In progress
- [ ] **FA 04 Collector** on branch `day-03-collector` (story: `stories/day-03-collector.md`)
  - Done: plumbing (runner, topology loading, `collect()`, `GET /observed`), real fixtures from all 6 nodes, whole-fabric and endpoint tests, diagram, plumbing quiz (10/10, notes in the story)
  - Left (`TODO(learn)`): `LLDP_COMMAND`, `parse_neighbors`, `dedupe`, 4 parser tests, the 502 note in `main.py`, live run (`/observed` returns 6 cables), then merge to `master`

## Next
**FA 04 Collector:** finish the TODOs above. Start with story task 1: compare `tests/fixtures/lldp/leaf1.json` and `host1.json`.

## Blockers
None.

Watch out for:
- CI on `day-03-collector` is **red on purpose** until the TODOs are done. Don't merge before it's green.
- lldpd isn't pinned (`apk add lldpd`): the switches run 1.0.19 and the hosts 1.0.18. The saved fixtures can drift from the live lab.

## Decisions
- **A cable has no direction:** `Link.key()` sorts the two ends. Models are frozen; bad input raises, never silently fixed.
- **`/healthz` is liveness only;** dependency checks go in `/readyz` (FA 09).
- **Python 3.12 pinned, dependencies locked** with `uv.lock`.
- **The lab runs in the OrbStack VM `clab`** (containerlab needs Linux). That's a fact about my Mac only, so the code reads it from the env var `FABRIC_AUDIT_EXEC` (default: `docker exec`).
- **Port convention:** `spineX:ethY ↔ leafY:ethX`, so a wrong port stands out.
- **`eth0` (management network) is silenced at the source** with `lldpd -I 'eth*,!eth0'`, not filtered later.
- **The node list is read from `fabric.clab.yml`,** never repeated in Python.
- **Tests never need the lab:** they run on real lldpcli output saved in `tests/fixtures/lldp/`. The live path is checked by hand for now (an integration test comes with FA 07).
- **Fail loudly:** a node that can't be asked gives HTTP 502, never a partial list (my reasoning still to be written in the FA 04 notes).
- **Story numbering:** stories are numbered by day (`day-NN`), and tickets by FA number. Day 1 = FA 01 + FA 02, Day 2 = FA 03, Day 3 = FA 04.
