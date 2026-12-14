"""
The audit's finish line: one test per finding kind.

Every test starts from the REAL plan (lab/fabric.clab.yml), breaks one thing the
way a technician would on the floor, and checks the audit reports exactly that.
"""

from pathlib import Path

import pytest

from fabric_audit.audit import audit, load_plan
from fabric_audit.models import Link

TOPOLOGY = Path(__file__).parent.parent / "lab" / "fabric.clab.yml"
PLAN = load_plan(TOPOLOGY)


def link(a: str, b: str) -> Link:
    """link("leaf1:eth3", "host1:eth1"), written like the plan."""
    (dev_a, port_a), (dev_b, port_b) = a.split(":"), b.split(":")
    return Link(
        interface_a={"device": dev_a, "port": port_a},
        interface_b={"device": dev_b, "port": port_b},
    )


def without(links: list[Link], *drop: Link) -> list[Link]:
    """The plan minus some cables (compared by key, so direction doesn't matter)."""
    keys = {d.key() for d in drop}
    return [cable for cable in links if cable.key() not in keys]


def keys(links: list[Link]) -> set:
    return {cable.key() for cable in links}


# ---------------------------------------------------------------------------
# Given
# ---------------------------------------------------------------------------
def test_plan_has_six_cables():
    assert len(PLAN) == 6


def test_perfect_fabric_has_no_findings():
    # LLDP reports cables from the other end, so flip every one. Still perfect.
    flipped = [Link(interface_a=c.interface_b, interface_b=c.interface_a) for c in PLAN]
    assert audit(PLAN, flipped) == []


def test_missing_cable():
    # Someone unplugged host1.
    gone = link("leaf1:eth3", "host1:eth1")
    findings = audit(PLAN, without(PLAN, gone))

    assert [f.kind for f in findings] == ["missing"]
    assert keys(findings[0].expected) == {gone.key()}
    assert findings[0].observed == []


def test_unexpected_cable():
    # Someone patched leaf1 straight to leaf2. Not in the plan at all.
    extra = link("leaf1:eth4", "leaf2:eth4")
    findings = audit(PLAN, [*PLAN, extra])

    assert [f.kind for f in findings] == ["unexpected"]
    assert findings[0].expected == []
    assert keys(findings[0].observed) == {extra.key()}


def test_wrong_port():
    # host1 is on the right switch, but in eth4 instead of eth3.
    planned = link("leaf1:eth3", "host1:eth1")
    found = link("leaf1:eth4", "host1:eth1")
    findings = audit(PLAN, [*without(PLAN, planned), found])

    assert [f.kind for f in findings] == ["wrong_port"]
    assert keys(findings[0].expected) == {planned.key()}
    assert keys(findings[0].observed) == {found.key()}


def test_swapped_pair():
    # On spine1, the two leaf cables went into each other's ports.
    planned = [link("spine1:eth1", "leaf1:eth1"), link("spine1:eth2", "leaf2:eth1")]
    found = [link("spine1:eth1", "leaf2:eth1"), link("spine1:eth2", "leaf1:eth1")]
    findings = audit(PLAN, [*without(PLAN, *planned), *found])

    # ONE finding, not two wrong ports and not 2 missing + 2 unexpected.
    assert [f.kind for f in findings] == ["swapped_pair"]
    assert keys(findings[0].expected) == keys(planned)
    assert keys(findings[0].observed) == keys(found)


# ---------------------------------------------------------------------------
# TODO(learn): your own edge case. Pick ONE, write it, watch it pass (or not!).
#   - Two unrelated faults at once (host1 unplugged AND an extra cable). 2 findings?
#   - A wrong port where the OTHER end moved (host1:eth2 instead of host1:eth1).
#   - An empty `observed` (the collector saw nothing). What should the audit say?
# Put the reason you picked it in the story notes.
# ---------------------------------------------------------------------------
def test_my_edge_case():
    pytest.skip("TODO: your edge case")
