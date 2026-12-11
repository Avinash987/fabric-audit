# Progress

_Last updated: 2026-12-11_

## Done
- [x] **FA 01 Repo and CI:** FastAPI `/healthz`, pytest, ruff, GitHub Actions green on `master`. (story: `stories/day-01-kickoff.md`)
- [x] **FA 02 Data model:** `Device`, `Interface`, `Link` with `key()`, 4 tests. (story: `stories/day-01-kickoff.md`)
- [x] **FA 03 Lab fabric:** `lab/fabric.clab.yml`, 2 spines, 2 leaves, 2 hosts, FRR + lldpd, neighbors visible. (story: `stories/day-02-virtual-fabric.md`)

## In progress
- [ ] **FA 04 Collector** on branch `day-03-collector` (story: `stories/day-03-collector.md`). **Code done 2026-12-11, waiting to merge.**
  - Done: `parse_neighbors` (json0, eth0 guard), `dedupe` (seen-set of `Link.key()`), 4 parser tests, 10/10 tests green, lint clean, 502 note answered
  - Live run: `/observed` returned **6 cables, 200 OK**, matching `fabric.clab.yml`
  - Left: push, CI green, merge to `master`, tick FA 04 Done. Optional: the story's TL;DR (5 things to remember)

## Next
**Ship FA 04:** `git push`, wait for CI to go green on `day-03-collector`, merge to `master`. Then propose FA 05 from `docs/tickets.md`.

## Blockers
None.

Watch out for:
- lldpd isn't pinned (`apk add lldpd`): the switches run 1.0.19 and the hosts 1.0.18. The saved fixtures can drift from the live lab.
- **After a VM restart, redeploy the lab** (`--reconfigure`). Docker restarts the containers, but containerlab's `exec:` (which starts lldpd) only runs at deploy: containers show Up while lldpd is dead, and `/observed` gives 502.
- Fixtures and `LLDP_COMMAND` must use the same format (`json0`). Changing the command means re-saving the fixtures.

## Decisions
- **A cable has no direction:** `Link.key()` sorts the two ends. Models are frozen; bad input raises, never silently fixed.
- **`/healthz` is liveness only;** dependency checks go in `/readyz` (FA 09).
- **Python 3.12 pinned, dependencies locked** with `uv.lock`.
- **The lab runs in the OrbStack VM `clab`** (containerlab needs Linux). That's a fact about my Mac only, so the code reads it from the env var `FABRIC_AUDIT_EXEC` (default: `docker exec`).
- **Port convention:** `spineX:ethY ↔ leafY:ethX`, so a wrong port stands out.
- **`eth0` (management network) is silenced at the source** with `lldpd -I 'eth*,!eth0'`, not filtered later.
- **The node list is read from `fabric.clab.yml`,** never repeated in Python.
- **Tests never need the lab:** they run on real lldpcli output saved in `tests/fixtures/lldp/`. The live path is checked by hand for now (an integration test comes with FA 07).
- **`lldpcli -f json0`, not `-f json`:** `json` collapses one-item lists, so `interface` changes shape (list / dict / missing) with the neighbor count. `json0` always uses lists.
- **eth0 guarded in the parser too,** on top of `lldpd -I`: don't trust the lab you're auditing.
- **Fail loudly:** a node that can't be asked gives HTTP 502, never a partial list. 502 not 500: our code is fine, an upstream node didn't answer. No partial list: a missing cable must mean "not cabled", never "couldn't look" (FA 04 notes).
- **Dedupe by `Link.key()`:** first report of each cable wins (canonical key + seen-set).
- **Story numbering:** stories are numbered by day (`day-NN`), and tickets by FA number. Day 1 = FA 01 + FA 02, Day 2 = FA 03, Day 3 = FA 04.
