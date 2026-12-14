"""
Compare what SHOULD be cabled (the plan) with what IS cabled (LLDP).

  load_plan()  fabric.clab.yml links: -> list[Link]        given
  audit()      plan + observed       -> list[Finding]      TODO(learn)

audit() is a pure function, like parse_neighbors: lists in, findings out, no I/O.
"""

from pathlib import Path

import yaml

from fabric_audit.models import Finding, Link


def load_plan(path: str | Path) -> list[Link]:
    """The planned cables: every `endpoints: ["a:ethX", "b:ethY"]` in the topology."""
    topo = yaml.safe_load(Path(path).read_text())
    links = []
    for cable in topo["topology"]["links"]:
        (dev_a, port_a), (dev_b, port_b) = (
            end.split(":") for end in cable["endpoints"]
        )
        links.append(
            Link(
                interface_a={"device": dev_a, "port": port_a},
                interface_b={"device": dev_b, "port": port_b},
            )
        )
    return links


def audit(expected: list[Link], observed: list[Link]) -> list[Finding]:
    """Every difference between the plan and the wires, as Findings.

    A perfect fabric gives []. Each real-world fault gives exactly ONE Finding:
    a swapped pair is one finding, not "2 missing + 2 unexpected".

    TODO(learn): work through these before writing code (answers go in the story notes):
      - Cables have no direction. What do you compare: Links, or something else?
      - Start simple: which cables are planned but not seen? Seen but not planned?
        That alone gives you `missing` and `unexpected`.
      - A wrong-port cable shows up in BOTH of those lists. What do the planned one
        and the seen one have in common, and what differs?
      - A swapped pair: 2 planned + 2 seen cables over the same 4 ports.
        Check the test's example: does it ALSO look like 2 wrong-port findings?
        So in what ORDER must you check the kinds?
      - Whatever is left over after the clever checks: what is it?
    Then make tests/test_audit.py pass.
    """
    raise NotImplementedError("TODO: audit")
