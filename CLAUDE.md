# fabric-audit: working rules

## Session flow
- **At session start:** read `PROGRESS.md` and propose the next ticket from `docs/tickets.md`. Do not start other work.
- **One ticket per session**, timeboxed to **90 minutes**. If it won't fit, split it and say so before starting.
- **Small commits:** one logical change each, with a message that says why.
- **Before ending:** update `PROGRESS.md` (done, next, blockers, decisions).

## Learning mode
This is a learning project. The goal is that I understand everything I ship.
- **Explain each new concept in 2 lines** as it comes up, while building.
- Fill in plumbing and boilerplate. Leave the core of each ticket as `TODO(learn)` with guiding questions, not answers.
- Each ticket gets a story in `stories/` (story, architecture diagram, tasks, "Think about it", folded hints, notes). Update its notes as I work: what I found, mistakes, decisions, quiz takeaways.
- When I ask to be quizzed, ask **one question at a time**, show the code it's about, and wait for my answer.

## Commands
```bash
uv sync                                              # install
uv run ruff check . && uv run ruff format --check .  # lint (same as CI)
uv run pytest -v                                     # tests (same as CI)

orb start clab                                                              # start the VM
orb -m clab sudo containerlab deploy -t lab/fabric.clab.yml --reconfigure   # lab up
orb -m clab sudo containerlab destroy -t lab/fabric.clab.yml                # lab down

FABRIC_AUDIT_EXEC="orb -m clab sudo docker exec" uv run uvicorn fabric_audit.main:app
```

## Conventions
- Work on a branch per ticket; `master` stays green. Merge when CI passes.
- Tests never need the lab: they use real output saved in `tests/fixtures/`.
- An audit tool must fail loudly. Never let "I couldn't look" pass as "there's nothing there".
